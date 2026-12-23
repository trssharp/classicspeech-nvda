"""Use verified sibling data for orientation, never infer an action from an ordinal."""
from ..localization import _
from .suggestions import caption, _edges, _clear, _pair, MAX_ITEMS


def ordinal(snapshot):
    controls = [r for r in snapshot.rows if r.kind == "control" and r.rect]
    if not controls or len(snapshot.rows) > MAX_ITEMS:
        return None
    if len({r.key for r in controls}) != len(controls):
        return None
    positions = [(r.rect[1], r.rect[0]) for r in controls]
    if len(set(positions)) != len(positions):
        return None
    for index, row in enumerate(controls):
        if row.key == snapshot.target:
            return sorted(positions).index(positions[index]) + 1
    return None


def numbered(sequence, number, role):
    # Never replace arbitrary text, state, or command fragments.
    try:
        from controlTypes import Role
        spoken = Role[role].displayString
    except (ImportError, KeyError, AttributeError):
        spoken = role.lower()
    for index, token in enumerate(sequence):
        if isinstance(token, str) and token.casefold() == spoken.casefold():
            replacement = _("{role} {number}").format(role=token, number=number)
            return [*sequence[:index], replacement, *sequence[index + 1:]]
    return sequence


def surroundings(snapshot):
    target = next((r for r in snapshot.rows if r.key == snapshot.target and r.kind == "control"), None)
    parts = []
    if caption(snapshot.group):
        parts.append(_("Group: {text}").format(text=snapshot.group))
    index = ordinal(snapshot)
    if index:
        ordered = sorted((r for r in snapshot.rows if r.kind == "control" and r.rect),
                         key=lambda r: (r.rect[1], r.rect[0]))
        parts.append(_("Position {number} of {count}").format(number=index, count=len(ordered)))
        names = dict(snapshot.neighbors)
        for offset, template in ((index - 2, _("Before in layout: {name}")), (index, _("After in layout: {name}"))):
            if 0 <= offset < len(ordered):
                name = caption(names.get(ordered[offset].key))
                if name:
                    parts.append(template.format(name=name))
    if target and target.rect:
        x, y, right, bottom = _edges(target.rect)
        for row in snapshot.rows:
            if row.kind != "text" or not caption(row.text):
                continue
            pair = _pair(target.rect, row.rect)
            if not pair or not _clear(target, row, pair[1], snapshot.rows):
                continue
            a, b, end, base = _edges(row.rect)
            template = (_("Left: {text}") if end <= x else _("Right: {text}") if a >= right
                        else _("Above: {text}") if base <= y else _("Below: {text}"))
            parts.append(template.format(text=row.text))
    if caption(snapshot.description):
        parts.append(_("Description: {text}").format(text=snapshot.description))
    return "\n".join(parts)