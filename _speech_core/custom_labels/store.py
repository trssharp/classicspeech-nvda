"""Versioned personal library, separate from resettable ClassicSpeech settings.

The scoped enabled preference is committed with the labels so a failed write
cannot leave the runtime using an unpersisted library/preference combination.
"""
from __future__ import annotations
import copy
import json
import os
from pathlib import Path
import tempfile
from .model import validate_selector
from .automatic import Options

MAX_BYTES = 1024 * 1024
MAX_RECORDS = 1000


def canonical(selector):
    normalized = copy.deepcopy(validate_selector(selector))
    return json.dumps(normalized, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def validate_label(label):
    if not isinstance(label, str) or not label.strip() or len(label) > 256 or any(ord(c) < 32 for c in label):
        raise ValueError("Invalid custom name")


class LabelConflict(ValueError):
    """A staged row no longer has the value Settings originally displayed."""


def validate(data):
    if not isinstance(data, dict) or set(data) - {"automatic"} != {"schema", "enabled", "records"}:
        raise ValueError("Invalid library")
    if type(data["schema"]) is not int or data["schema"] != 1 or type(data["enabled"]) is not bool:
        raise ValueError("Unsupported library schema")
    if "automatic" in data:
        flags = data["automatic"]
        if (not isinstance(flags, dict) or set(flags) not in ({"focus", "review", "notify"}, set(vars(Options())))
                or any(type(v) is not bool for v in flags.values())):
            raise ValueError("Invalid automatic label settings")
    records = data["records"]
    if not isinstance(records, list) or len(records) > MAX_RECORDS:
        raise ValueError("Invalid record count")
    seen = set()
    for record in records:
        if not isinstance(record, dict) or set(record) != {"selector", "label"}:
            raise ValueError("Invalid label record")
        key = canonical(record["selector"])
        if key in seen:
            raise ValueError("Conflicting or duplicate selectors")
        seen.add(key)
        validate_label(record["label"])
    return data


def _atomic_write(path, raw, publish=None):
    descriptor, temporary = tempfile.mkstemp(prefix="labels-", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        (publish or os.replace)(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


class Library:
    def __init__(self, root):
        self.path = Path(root) / "library.json"
        self.data = {"schema": 1, "enabled": False, "records": []}
        self.readonly = False
        self._persisted = None
        try:
            raw = self._read_bytes()
            if raw is not None:
                if len(raw) > MAX_BYTES:
                    raise ValueError("Library too large")
                self.data = validate(json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object))
                self._persisted = raw
        except Exception:
            # Preserve the exact file, never silently repair/overwrite it.
            self.readonly = True
        self._reindex()

    def _read_bytes(self):
        try:
            with self.path.open("rb") as stream:
                return stream.read(MAX_BYTES + 1)
        except FileNotFoundError:
            return None

    def _reindex(self):
        self.index = {canonical(r["selector"]): r["label"] for r in self.data["records"]}
        self.apps = {r["selector"]["app"] for r in self.data["records"] if r["selector"]["version"] != 3}
        self.position_apps = {r["selector"]["app"] for r in self.data["records"] if r["selector"]["version"] == 3}

    @property
    def enabled(self):
        return self.data["enabled"] and not self.readonly

    @property
    def automatic(self):
        return Options(**self.data.get("automatic", {}))

    def lookup(self, selector):
        return self.index.get(canonical(selector), "") if selector else ""

    def commit(self, selector, label, enabled):
        if self.readonly:
            raise ValueError("Custom Labels library is unreadable or unsupported; original preserved")
        candidate = copy.deepcopy(self.data)
        candidate["enabled"] = enabled
        if selector is not None:
            key = canonical(selector)
            candidate["records"] = [r for r in candidate["records"] if canonical(r["selector"]) != key]
            if label is not None:
                candidate["records"].append({"selector": copy.deepcopy(selector), "label": label})
        self._write(candidate)

    def commit_batch(self, enabled, edits, additions=(), automatic=None):
        """Apply Settings' changes to the latest in-process library in one write.

        ``enabled`` is None when untouched. Edits map canonical selector keys
        to (expected label, new label), where a new label of None means delete.
        Additions must still be absent from the latest library. A conflict
        aborts the batch before changing the saved or runtime library.
        """
        if self.readonly:
            raise ValueError("Custom Labels library is unreadable or unsupported; original preserved")
        for key, (expected, _) in edits.items():
            if key not in self.index or self.index[key] != expected:
                raise LabelConflict
        for record in additions:
            if canonical(record["selector"]) in self.index:
                raise LabelConflict
        records = []
        for record in self.data["records"]:
            key = canonical(record["selector"])
            label = edits[key][1] if key in edits else record["label"]
            if label is not None:
                records.append({"selector": record["selector"], "label": label})
        records.extend(copy.deepcopy(additions))
        candidate = dict(self.data, enabled=self.enabled if enabled is None else enabled, records=records)
        if automatic is not None:
            candidate["automatic"] = vars(automatic).copy()
        self._write(candidate, self._publish_import if additions else None)

    def _publish_import(self, temporary, path):
        if self._read_bytes() != self._persisted:
            raise LabelConflict
        os.replace(temporary, path)

    def _write(self, candidate, publish=None):
        validate(candidate)
        if candidate == self.data:
            return
        raw = json.dumps(candidate, ensure_ascii=False, indent=2).encode("utf-8")
        if len(raw) > MAX_BYTES:
            raise ValueError("Library too large")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        _atomic_write(self.path, raw, publish)
        self.data = candidate
        self._persisted = raw
        self._reindex()