"""Optional, fail-closed slots for otherwise indistinguishable native push buttons.

A slot identifies a place, not the action. No names, text, absolute coordinates,
HWNDs or process IDs are persisted. Never call from a name getter.
"""
from types import SimpleNamespace
from .win32_identity import NativeQueries, capture_path, stable_class


def _button(cls):
    cls = stable_class(cls).lower()
    return cls == "button" or cls.startswith("windowsforms10.button.app.")


def _verify(layout, slot, size):
    if (not isinstance(layout, list) or not 2 <= len(layout) <= 24
            or type(slot) is not int or not 1 <= slot <= len(layout)
            or not isinstance(size, list) or len(size) != 2
            or any(type(n) is not int or not 0 < n <= 65535 for n in size)):
        raise ValueError("Invalid group")
    seen = set()
    for index, row in enumerate(layout):
        if not isinstance(row, list) or len(row) != 6 or any(type(n) is not int for n in row):
            raise ValueError("Invalid slot")
        identifier, order, x, y, width, height = row
        if (not 0 <= identifier < 65535 or order in seen or not 0 <= order < len(layout)
                or not 0 <= x < x + width <= size[0] or not 0 <= y < y + height <= size[1]):
            raise ValueError("Invalid sibling")
        seen.add(order)
        for _, _, a, b, w, h in layout[:index]:
            if (y, x) <= (b, a) or (x < a + w and a < x + width and y < b + h and b < y + height):
                raise ValueError("Ambiguous sibling layout")
    identifier = layout[slot - 1][0]
    if identifier and sum(r[0] == identifier for r in layout) == 1:
        raise ValueError("Prefer stable identity")


def validate(value):
    from .model import validate_selector
    if (set(value) != {"app", "class", "role", "backend", "version", "slot", "size", "layout", "path"}
            or value["role"] != "BUTTON" or not _button(value["class"])
            or not isinstance(value["path"], list) or len(value["path"]) < 2):
        raise ValueError("Invalid positional identity")
    _verify(value["layout"], value["slot"], value["size"])
    parent = value["path"][-1]
    if not isinstance(parent, dict) or set(parent) != {"class", "id"}:
        raise ValueError("Invalid positional parent")
    validate_selector(dict(parent, app=value["app"], backend=value["backend"], role="GROUPING",
                           version=2, path=value["path"][:-1]))
    return value


def _layout(obj, app, q):
    hwnd, pid = obj.windowHandle, obj.processID
    cls, identifier, parent, owner, child = q.read(hwnd)
    if (not child or owner != pid or not _button(cls) or obj.windowClassName != cls
            or obj.windowControlID != identifier or obj.IAccessibleChildID != 0
            or obj.event_childID != 0 or obj.event_objectID != -4 or obj.event_windowHandle != hwnd):
        raise ValueError("Not a native button client")
    group, number, _, _, _ = q.read(parent)
    context = SimpleNamespace(windowHandle=parent, processID=pid, windowClassName=group, windowControlID=number,
                              event_windowHandle=parent, event_childID=0, event_objectID=-4, IAccessibleChildID=0)
    kind, stable, path = capture_path(context, q)
    path.append({"class": kind, "id": stable})
    left, top, width, height = q.bounds(parent)
    members = {}
    current = q.first(parent)
    while current:
        if current in members or len(members) >= 24:
            raise ValueError("Invalid sibling chain")
        sibling, key, container, process, is_child = q.read(current)
        if sibling != cls or container != parent or process != pid or not is_child:
            raise ValueError("Not a homogeneous button group")
        x, y, w, h = q.bounds(current)
        members[current] = [key, len(members), x - left, y - top, w, h]
        current = q.next(current)
    order = sorted(members, key=lambda h: (members[h][3], members[h][2]))
    if hwnd not in members or members[hwnd][0] != identifier:
        raise ValueError("Missing target")
    selector = {"version": 3, "backend": "IAccessible", "app": app, "role": "BUTTON", "class": cls,
                "slot": order.index(hwnd) + 1, "size": [width, height], "path": path,
                "layout": [members[h] for h in order]}
    return validate(selector), parent, order


def for_editor(runtime, obj):
    from .model import app_identity, role_name
    from .arrival_provider import describe, collect
    try:
        if role_name(obj) != "BUTTON" or getattr(obj, "treeInterceptor", None) is not None:
            return None
        description = describe(obj, review=True)
        if not description or description[0] != "IAccessible":
            return None
        app = app_identity(obj)
        pair = runtime.arrivals.worker.run(lambda: collect(description, None, app, True), 0.15)
        if isinstance(pair, tuple) and pair[0] == pair[1] and describe(obj, review=True) == description:
            return pair[0].position
    except Exception:
        pass
    return None


def identify(obj, app, queries=None):
    q = queries if queries is not None else NativeQueries()
    result = _layout(obj, app, q)
    if _layout(obj, app, q) != result:
        raise ValueError("Changing button group")
    return result[0]
