"""Request-only caption suggestions. Nothing here selects or names saved records."""
from __future__ import annotations
from dataclasses import dataclass
import unicodedata

MAX_ITEMS = 24
MAX_GAP = 36  # screen pixels; intentionally abstain on some scaled layouts
MIN_LEAD = 6
TARGET_ROLES = frozenset({
    "BUTTON", "CHECKBOX", "RADIOBUTTON", "TOGGLEBUTTON", "SPLITBUTTON",
    "EDITABLETEXT", "COMBOBOX", "LIST", "TREEVIEW", "SLIDER", "SPINBUTTON", "PROGRESSBAR", "TABCONTROL",
})


@dataclass(frozen=True)
class Item:
    key: object
    kind: str
    rect: tuple[int, int, int, int] | None
    text: str | None = None


@dataclass(frozen=True)
class Snapshot:
    target: object
    container: object
    explicit: str | None
    rows: tuple[Item, ...]
    relation: object = None


def caption(value):
    if not isinstance(value, str) or len(value) > 256 or any(unicodedata.category(c)[0] == "C" for c in value):
        return None
    if any(c in value for c in "\u2028\u2029") or not any(c.isalnum() for c in value):
        return None
    return value.strip()


def _edges(rect):
    x, y, w, h = rect
    return x, y, x + w, y + h


def _pair(a, b):
    """Distance and open corridor of an aligned, disjoint pair, without direction bias."""
    if a is None or b is None:
        return None
    ax, ay, ar, ab = _edges(a)
    bx, by, br, bb = _edges(b)
    for (al, at, aright, abottom, bl, bt, bright, bbottom, horizontal) in (
            (ax, ay, ar, ab, bx, by, br, bb, True), (ay, ax, ab, ar, by, bx, bb, br, False)):
        top, bottom = max(at, bt), min(abottom, bbottom)
        if 2 * (bottom - top) < min(abottom - at, bbottom - bt):
            continue
        # Prefer nearly centered neighbors, but allow unequal widths/heights.
        offset = abs(at + abottom - bt - bbottom) / 2
        if offset > 14:
            continue
        start, end = min(aright, bright), max(al, bl)
        gap = end - start
        if not 0 <= gap <= MAX_GAP:
            continue
        corridor = (start, top, end, bottom) if horizontal else (top, start, bottom, end)
        return gap + offset / 2, corridor
    return None


def _clear(a, b, corridor, rows):
    l, t, r, bottom = corridor
    for ob in rows:
        if ob.key in (a.key, b.key) or ob.rect is None:
            continue
        x, y, right, end = _edges(ob.rect)
        # Include blockers overlaid on either endpoint as well as the gap itself.
        for cl, ct, cr, cb in ((l, t, r, bottom), _edges(a.rect), _edges(b.rect)):
            if max(cl, x) < min(cr, right) and max(ct, y) < min(cb, end):
                return False
    return True


def _rank(origin, choices):
    hits = []
    for candidate in choices:
        pair = _pair(origin.rect, candidate.rect)
        if pair is not None:
            hits.append((pair, candidate))
    hits.sort(key=lambda h: h[0][0])
    if not hits or (len(hits) > 1 and hits[1][0][0] - hits[0][0][0] < MIN_LEAD):
        return None
    return hits[0]


def choose(target_key, rows):
    if len(rows) > MAX_ITEMS or len({row.key for row in rows}) != len(rows):
        return None
    controls = [row for row in rows if row.kind in ("control", "protected-control")]
    target = next((row for row in controls if row.key == target_key and row.kind == "control"), None)
    if target is None:
        return None
    first = _rank(target, (row for row in rows if row.kind == "text" and caption(row.text)))
    if first is None:
        return None
    (_, corridor), clue = first
    owner = _rank(clue, controls)
    if owner is None or owner[1] is not target or not _clear(target, clue, corridor, rows):
        return None  # Never promote a runner-up.
    return caption(clue.text)


def _reader(target, backend):
    from .suggestion_providers import MSAAReader, UIAReader
    if backend == "UIA":
        return UIAReader(target).snapshot
    if backend == "IAccessible":
        return MSAAReader(target).snapshot
    raise ValueError("Unqualified suggestion backend")


def candidate(before):
    """Rank already captured data only; the caller verifies snapshot stability."""
    return caption(before.explicit) if before.explicit is not None else choose(before.target, before.rows)


def suggest(target, selector):
    """Called synchronously from the quick editor's native button handler only."""
    try:
        read = _reader(target, selector["backend"])
        before = read()
        result = candidate(before)
        if result is not None and read() == before:
            return result
    except Exception:
        # Fail closed; never log provider captions or failures containing text.
        pass
    return None
