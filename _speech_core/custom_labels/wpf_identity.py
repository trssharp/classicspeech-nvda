"""Bounded WPF button paths, independent of captions and HWNDs."""
import hashlib
import os
import re

from .model import _text, _uia_adapter, _uia_id, _validate_app, unique_elements, app_identity

MAX_LEVELS = 4
LOCAL = "|@path:"


def local_app(name, path):
    _validate_app(name + "|local")
    path = os.path.normpath(path)
    if os.name == "nt" and (not re.fullmatch("[a-zA-Z]:", os.path.splitdrive(path)[0]) or ":" in path[2:]):
        raise ValueError("Not a local executable")
    return _text(name + LOCAL + hashlib.sha256(path.encode("utf-8")).hexdigest())


def validate(value):
    if (set(value) != {"version", "backend", "app", "class", "role", "id", "path"}
            or value["backend"] != "UIA" or value["role"] != "BUTTON" or value["class"] != "Button"):
        raise ValueError("Invalid WPF button")
    app = _text(value["app"])
    name, marker, digest = app.partition(LOCAL)
    if marker:
        _validate_app(name + "|local")
        if not re.fullmatch("[a-f0-9]{64}", digest):
            raise ValueError("Invalid installation key")
    else:
        _validate_app(app)
    path = value["path"]
    if not isinstance(path, list) or not 1 <= len(path) <= MAX_LEVELS:
        raise ValueError("Invalid WPF path")
    for index, part in enumerate(path):
        if (not isinstance(part, dict) or set(part) != {"class", "id"}
                or part["class"] not in (("Window",) if not index else ("GroupBox", "ToolBar", "Pane"))):
            raise ValueError("Invalid WPF container")
    for part in [value, *path]:
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.-]{0,127}", _text(part["id"])):
            raise ValueError("Unstable WPF ID")
    return value


def capture_button(obj, app, identifier):
    import UIAHandler as u
    handler, prop = _uia_adapter()
    walker, cache = handler.baseTreeWalker, handler.baseCacheRequest
    same = handler.clientObject.CompareElements
    pid = obj.processID
    if not pid or not obj.windowHandle or obj.treeInterceptor is not None:
        return None
    kinds = {u.UIA_WindowControlTypeId: "Window", u.UIA_GroupControlTypeId: "GroupBox",
             u.UIA_ToolBarControlTypeId: "ToolBar", u.UIA_PaneControlTypeId: "Pane"}

    def verify(element, expected):
        if (element.CurrentProcessId != pid or element.CurrentFrameworkId != "WPF"
                or element.CurrentClassName != expected):
            raise ValueError("Unexpected WPF owner or class")

    child = obj.UIAElement
    verify(child, "Button")
    if child.CurrentControlType != u.UIA_ButtonControlTypeId:
        return None
    path, links = [], []
    child_id = identifier
    for _ in range(MAX_LEVELS):
        parent = walker.GetParentElementBuildCache(child, cache)
        kind = kinds[parent.CurrentControlType]
        verify(parent, kind)
        parent_id = _uia_id(parent, prop)
        if not unique_elements(child, parent, child_id, parent_id, handler, prop):
            return None
        links.append((child, parent, child_id))
        path.append({"id": parent_id, "class": kind})
        if kind == "Window":
            root = handler.clientObject.ElementFromHandle(obj.windowHandle)
            if not same(root, parent) or _uia_id(root, prop) != parent_id:
                return None
            for element, owner, key in links:
                if _uia_id(element, prop) != key or not same(walker.GetParentElementBuildCache(element, cache), owner):
                    return None
            if app_identity(obj, allow_local=True) != app:
                return None
            return validate({"version": 4, "app": app, "backend": "UIA", "role": "BUTTON",
                             "class": "Button", "id": identifier, "path": path[::-1]})
        child, child_id = parent, parent_id
    return None
