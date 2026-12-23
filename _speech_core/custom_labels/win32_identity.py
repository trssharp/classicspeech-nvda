"""Bounded native HWND identity queries, capture-time only.

No NVDA normalized relation getters, accessibility tree scans or global ctypes
prototype mutations. Handles/process IDs are transient consistency checks only.
"""
from __future__ import annotations
import re

MAX_DEPTH = 8
MAX_SIBLINGS = 64
WEB_CLASS = re.compile(r"chrome|chromium|mozilla|internet explorer|webview", re.I)


class NativeQueries:
    def __init__(self):
        import ctypes as c
        from ctypes import wintypes as w
        self.c = c
        dll = c.WinDLL("user32", use_last_error=True)
        def bind(name, result, *args):
            return c.WINFUNCTYPE(result, *args, use_last_error=True)((name, dll))
        self.is_window = bind("IsWindow", w.BOOL, w.HWND)
        self.parent = bind("GetParent", w.HWND, w.HWND)
        self.window = bind("GetWindow", w.HWND, w.HWND, w.UINT)
        self.control_id = bind("GetDlgCtrlID", c.c_int, w.HWND)
        self.class_name = bind("GetClassNameW", c.c_int, w.HWND, w.LPWSTR, c.c_int)
        self.process = bind("GetWindowThreadProcessId", w.DWORD, w.HWND, c.POINTER(w.DWORD))
        self.style = bind("GetWindowLongW", w.LONG, w.HWND, c.c_int)

    def bounds(self, hwnd):
        from ctypes import wintypes as w
        rect = w.RECT()
        func = self.c.WINFUNCTYPE(w.BOOL, w.HWND, self.c.POINTER(w.RECT))(
            ("GetWindowRect", self.c.WinDLL("user32")))
        if not func(hwnd, self.c.byref(rect)):
            raise ValueError("Unavailable native bounds")
        return rect.left, rect.top, rect.right - rect.left, rect.bottom - rect.top

    def read(self, hwnd):
        c = self.c
        from ctypes import wintypes as w
        if not self.is_window(hwnd):
            raise ValueError("Destroyed native window")
        text = c.create_unicode_buffer(257)
        length = self.class_name(hwnd, text, len(text))
        if not 0 < length < 256:
            raise ValueError("Missing native class")
        pid = w.DWORD()
        if not self.process(hwnd, c.byref(pid)) or not pid.value:
            raise ValueError("Missing owning process")
        c.set_last_error(0)
        style = self.style(hwnd, -16)
        if not style and c.get_last_error():
            raise OSError(c.get_last_error(), "GetWindowLongW failed")
        c.set_last_error(0)
        identifier = self.control_id(hwnd)
        if not identifier and c.get_last_error():
            raise OSError(c.get_last_error(), "GetDlgCtrlID failed")
        # GetParent distinguishes an owned popup from a genuinely unowned root.
        # Owned popups are intentionally unsupported, rather than losing owner context.
        c.set_last_error(0)
        parent = self.parent(hwnd) or 0
        if not parent and c.get_last_error():
            raise OSError(c.get_last_error(), "GetParent failed")
        if not self.is_window(hwnd):
            raise ValueError("Window disappeared during query")
        return (text.value, identifier, parent, pid.value, bool(style & 0x40000000))

    def _relation(self, hwnd, command):
        if not self.is_window(hwnd):
            raise ValueError("Destroyed relation source")
        self.c.set_last_error(0)
        result = self.window(hwnd, command) or 0
        if not result and self.c.get_last_error():
            raise OSError(self.c.get_last_error(), "GetWindow failed")
        return result

    def first(self, hwnd):
        return self._relation(hwnd, 5)  # GW_CHILD

    def next(self, hwnd):
        return self._relation(hwnd, 2)  # GW_HWNDNEXT


def stable_class(value):
    if (not isinstance(value, str) or not value.strip() or len(value) > 256
            or any(ord(c) < 32 for c in value) or WEB_CLASS.search(value)):
        raise ValueError("Unsupported native class")
    return value


def stable_id(value):
    if type(value) is not int or not 0 < value < 65535:
        raise ValueError("Missing native ID")
    return str(value)


def capture_path(obj, queries=None):
    """Return target class/ID and root-to-immediate-container stable native path.

    queries is injectable for pure failure/mutation fixtures. A second full read
    detects observed changes but cannot make external provider mutation atomic.
    """
    if obj.IAccessibleChildID != 0:
        raise ValueError("Virtual MSAA child")
    # Only OBJID_CLIENT objects are qualified; e.g. virtual OBJID_CARET objects
    # with CHILDID_SELF must not borrow the enclosing window's control ID.
    if (obj.event_objectID != -4 or obj.event_childID != 0
            or obj.event_windowHandle != obj.windowHandle):
        raise ValueError("Not a native client object")
    q = queries if queries is not None else NativeQueries()
    hwnd = obj.windowHandle
    pid = obj.processID
    if type(hwnd) is not int or not hwnd or type(pid) is not int or not pid:
        raise ValueError("Missing native handle/process")
    chain = []
    seen = set()
    current = hwnd
    for _ in range(MAX_DEPTH):
        if current in seen:
            raise ValueError("Native parent cycle")
        seen.add(current)
        row = q.read(current)
        cls, identifier, parent, process, child = row
        stable_class(cls)
        if process != pid:
            raise ValueError("Cross-process native context")
        chain.append((current, row))
        if not child:
            if parent or len(chain) < 2:
                raise ValueError("Owned popup or top-level target")
            break
        stable_id(identifier)
        if not parent:
            raise ValueError("Missing child parent")
        current = parent
    else:
        raise ValueError("Native context depth exceeded")
    # Cross-check target's provider-derived window fields with live native data.
    if obj.windowControlID != chain[0][1][1] or obj.windowClassName != chain[0][1][0]:
        raise ValueError("Stale or inconsistent provider window properties")
    # At every level, require unique IDs regardless of sibling role or class.
    # All direct native children count, including invisible/static controls.
    for index, (target, row) in enumerate(chain[:-1]):
        parent = chain[index + 1][0]
        sibling = q.first(parent)
        visited = set()
        matches = membership = 0
        for _ in range(MAX_SIBLINGS):
            if not sibling:
                break
            if sibling in visited:
                raise ValueError("Native sibling cycle")
            visited.add(sibling)
            sibling_row = q.read(sibling)
            stable_class(sibling_row[0])
            if sibling_row[2] != parent or sibling_row[3] != pid or not sibling_row[4]:
                raise ValueError("Invalid direct sibling membership")
            matches += sibling_row[1] == row[1]
            membership += sibling == target
            sibling = q.next(sibling)
        if sibling:
            raise ValueError("Native sibling limit exceeded")
        if matches != 1 or membership != 1:
            raise ValueError("Ambiguous native ID or absent target")
    for handle, before in chain:
        if q.read(handle) != before:
            raise ValueError("Native context changed during capture")
    target = chain[0][1]
    root = chain[-1][1]
    path = [{"class": stable_class(root[0])}]
    path.extend({"id": stable_id(row[1]), "class": stable_class(row[0])}
                for _, row in reversed(chain[1:-1]))
    return stable_class(target[0]), stable_id(target[1]), path
