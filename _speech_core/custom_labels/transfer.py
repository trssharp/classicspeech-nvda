"""Passive, versioned JSON interchange (not the live library format)."""
import json
import os
from pathlib import Path

from .store import MAX_BYTES, _atomic_write, _unique_object, validate

FORMAT = "ClassicSpeech Custom Labels"
VERSION = 1


def _encode(data):
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if len(raw) > MAX_BYTES:
        raise ValueError("Transfer file too large")
    return raw


def _records(data):
    if (not isinstance(data, dict) or set(data) != {"format", "version", "records"}
            or data["format"] != FORMAT or type(data["version"]) is not int or data["version"] != VERSION):
        raise ValueError("Unsupported label transfer format")
    records = data["records"]
    # Same closed selector and label schema, separate transfer envelope.
    validate({"schema": 1, "enabled": False, "records": records})
    return records


def export_data(library, app):
    if library.readonly:
        raise ValueError("Unreadable label library")
    data = {"format": FORMAT, "version": VERSION, "records": [
        record for record in library.data["records"] if app is None or record["selector"]["app"] == app
    ]}
    _records(data)
    return _encode(data)


def _file_path(path):
    path = Path(path)
    if os.name == "nt":
        # Device/extended namespaces and alternate streams are not JSON files.
        if (path.anchor.startswith(("\\\\.\\", "\\\\?\\"))
                or (path.drive.startswith("\\\\") and path.drive.rsplit("\\", 1)[-1].casefold() in ("pipe", "mailslot"))
                or any(_reserved(part) for part in path.parts if part not in (path.anchor, ".."))
        ):
            raise ValueError("Unsupported file path")
    return path


def _reserved(part):
    check = getattr(os.path, "isreserved", None)
    if check is not None:
        return check(part)
    # Python 3.11 (NVDA 2025.1) predates os.path.isreserved.
    return (getattr(Path(part), "is_reserved")() or part.endswith((" ", "."))
            or any(c in ':*?"<>|' or ord(c) < 32 for c in part))


def _resolve(path, *, strict=False):
    try:
        return path.resolve(strict=strict)
    except RuntimeError as error:  # symlink loop on older Python
        raise ValueError("Could not resolve file path") from error


def _regular_stat(path):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None
    if path.is_symlink() or not path.is_file():
        raise ValueError("Not a regular file")
    return info


def read(path):
    path = _resolve(_file_path(path), strict=True)
    if _regular_stat(path) is None:
        raise ValueError("Missing transfer file")
    with path.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("Transfer file too large")
    try:
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object)
    except RecursionError as error:
        raise ValueError("Transfer file nested too deeply") from error
    records = _records(data)
    # Escaped lone surrogates are accepted by json.loads but not valid UTF-8.
    _encode(data)
    return records


def _signature(info):
    return None if info is None else (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns)


class Destination:
    """Bind overwrite approval to the checked destination, not just its name."""
    def __init__(self, path, live_path):
        path = _file_path(path)
        # Resolve parent aliases but don't follow a final symlink for writes.
        self.path = _resolve(path.parent, strict=True) / path.name
        self._live_path = live_path
        self._expected = self._inspect()

    @property
    def exists(self):
        return self._expected is not None

    def _inspect(self):
        info = _regular_stat(self.path)
        live = _resolve(self._live_path)
        live_info = _regular_stat(live)
        if (os.path.normcase(_resolve(self.path)) == os.path.normcase(live)
                or (info is not None and live_info is not None and os.path.samestat(info, live_info))):
            raise ValueError("Export destination is the live label library")
        return _signature(info)

    def write(self, raw, *, overwrite=False):
        if self.exists and not overwrite:
            raise ValueError("Overwrite confirmation required")

        def publish(temporary, path):
            if self._inspect() != self._expected:
                raise ValueError("Export destination changed")
            if self.exists:
                os.replace(temporary, path)
            elif os.name == "nt":
                # Windows rename, unlike replace, fails if a target appeared.
                os.rename(temporary, path)
            else:
                os.link(temporary, path)

        _atomic_write(self.path, raw, publish)
