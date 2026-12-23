"""Speech-only inference for a single desktop control visit.

The event adapter must submit only deliberate control arrivals, not text
review steps or automatic navigator tracking. No NVDA object queries, file
access, or synchronous suggestion requests are allowed here.
"""
from __future__ import annotations
from dataclasses import dataclass

from ..localization import _
from .suggestions import TARGET_ROLES, candidate


@dataclass(frozen=True)
class Options:
    focus: bool = False
    review: bool = False
    notify: bool = False
    descriptions: bool = False
    positional: bool = False
    numbers: bool = False


@dataclass(frozen=True)
class Presentation:
    label: str
    notify: bool
    number: int = 0

    def properties(self, props):
        """Use a speech-only copy, never NVDA's cached object properties."""
        if self.notify or props.get("name") not in (None, ""):
            return props
        return dict(props, name=self.label)

    def complete(self, sequence):
        if not self.notify:
            return sequence
        # Translators: Announced after the normal speech for an unnamed control.
        return [*sequence, _("{label} detected").format(label=self.label)]


def _eligible(source, *, options, enabled, safe, protected, role, native, saved):
    return (enabled and safe and not protected and role in TARGET_ROLES
            and native in (None, "") and saved in (None, "")
            and ((source == "focus" and options.focus) or (source == "review" and options.review)
                 or (options.positional and role == "BUTTON" and source in ("focus", "review"))))


class Visit:
    """One outstanding request per runtime. Never retain captions or provider snapshots."""
    def __init__(self):
        self.cancel()

    def cancel(self):
        self._pending = None

    def begin(self, obj, source, **state):
        self.cancel()
        if obj is None or not _eligible(source, **state):
            return None
        ticket = object()
        self._pending = (ticket, obj, source, state["role"], state["options"])
        return ticket

    def consume(self, ticket, current, before, after, *, positional_label=None, **state):
        """Recheck current eligibility and two independently captured snapshots."""
        pending = self._pending
        if pending is None or ticket is not pending[0]:
            return None  # An obsolete callback must not cancel a newer visit.
        self.cancel()
        _, obj, source, role, options = pending
        if (current is not obj or state["role"] != role or state["options"] != options
                or not _eligible(source, **state)):
            return None
        try:
            if before is None or before != after:
                return None
            if positional_label and options.positional and before.position:
                return Presentation(positional_label, False)
            if not getattr(options, source):
                return None
            label = candidate(before)
            if label:
                return Presentation(label, options.notify)
            if options.descriptions and before.description:
                from .suggestions import caption
                description = caption(before.description)
                if description:
                    return Presentation(description, options.notify)
            if options.numbers:
                from .context import ordinal
                position = ordinal(before)
                if position:
                    return Presentation("", False, position)
        except Exception:
            # Do not log potentially sensitive provider data.
            pass
        return None