"""Current provider facts for one suggestion request; no NVDA object construction."""
from __future__ import annotations
import math
from time import monotonic

from .model import _uia_adapter
from .suggestions import MAX_ITEMS, Item, Snapshot, _pair, _above, caption
from .win32_identity import NativeQueries, stable_class

_SCAN_SECONDS = 0.35


def _is_hung(hwnd):
    # Use the Win32 API directly: NVDA 2026.1.1 lacks the later wrapper for it.
    from ctypes import windll
    from ctypes.wintypes import HWND
    return not hwnd or bool(windll.user32.IsHungAppWindow(HWND(hwnd)))


def _rect(value):
    if len(value) != 4 or not all(type(v) in (int, float) and math.isfinite(v) for v in value):
        raise ValueError("Unqualified rectangle")
    x, y, w, h = map(round, value)
    if w <= 0 or h <= 0:
        raise ValueError("Empty rectangle")
    return x, y, w, h


def _inside(inner, outer):
    x, y, w, h = inner
    l, t, a, b = outer
    return l <= x and t <= y and x + w <= l + a and y + h <= t + b


def _unnamed(name):
    return name is None or (isinstance(name, str) and not name.strip())


class Reader:
    # Only the explicit editor request may accept an already named target.
    manual_name = ""

    def _target_name_ok(self, target):
        name = self.name(target)
        if self.manual_name:
            return isinstance(name, str) and name == self.manual_name
        return _unnamed(name)

    def __init__(self):
        self.deadline = monotonic() + _SCAN_SECONDS

    def check_budget(self):
        if monotonic() > self.deadline:
            raise TimeoutError("Suggestion scan budget expired")

    def snapshot(self):
        from dataclasses import replace
        from .suggestions import candidate
        snap = _snapshot(self)
        if getattr(self, "descriptions", False) and not candidate(snap):
            try:
                description = caption(self.description(self.target))
                if description and len(description) <= 120:
                    snap = replace(snap, description=description)
            except Exception:
                pass
        if getattr(self, "context", False) and snap.rows:
            group = caption(self.group(self.parent(self.target)))
            snap = replace(snap, neighbors=tuple(self.neighbors), group=group if group and len(group) <= 80 else None)
        self.check_budget()
        return snap


def _snapshot(provider):
    provider.check_budget()
    target = provider.target
    container = provider.parent(target)
    container_key = provider.key(container)
    target_key = provider.key(target)
    if not provider.container_ok(container) or not provider.target_ok(target):
        raise ValueError("Unsuitable or stale suggestion context")
    label = provider.relation(target)
    if label is not None:
        # First pass: a provider link alone does not establish shared dialog
        # ownership across containers. Keep the same-process/same-parent gate
        # before reading any linked text; don't fall back on an unsafe link.
        if not provider.member(label, container) or provider.kind(label) != "text":
            raise ValueError("Unsafe labeled-by source")
        snapshot = Snapshot(target_key, container_key, caption(provider.name(label)) or "", (), provider.key(label))
        provider.check_budget()
        return snapshot

    target_rect = provider.rect(target)
    container_rect = provider.rect(container)
    if not _inside(target_rect, container_rect):
        raise ValueError("Clipped target")
    rows = []
    provider.neighbors = []
    seen = set()
    child = provider.first(container)
    while child:
        provider.check_budget()
        if len(seen) == MAX_ITEMS:
            raise ValueError("Suggestion sibling limit exceeded")
        key = provider.key(child)
        if key in seen or not provider.member(child, container):
            raise ValueError("Invalid suggestion sibling chain")
        seen.add(key)
        if key == target_key and not provider.same(child, target):
            raise ValueError("Invalid target membership")
        kind = provider.kind(child)
        rect = provider.rect(child) if kind != "hidden" else None
        # Only request a name for eligible, locally aligned static text.
        text = None
        if kind == "text" and _inside(rect, container_rect) and (_pair(target_rect, rect) or _above(target_rect, rect)):
            text = caption(provider.name(child))
        if getattr(provider, "context", False) and kind == "control" and rect:
            # Only named non-input buttons. Never request text, values or selections.
            if key != target_key and provider.action(child) and _inside(rect, container_rect):
                name = caption(provider.name(child))
                if name and len(name) <= 80:
                    provider.neighbors.append((key, name))
        rows.append(Item(key, kind, rect, text))
        child = provider.next(child)
    if not any(row == Item(target_key, "control", target_rect) for row in rows):
        raise ValueError("Target absent or moved during scan")
    provider.check_budget()
    return Snapshot(target_key, (container_key, container_rect), None, tuple(rows))


class UIAReader(Reader):
    def __init__(self, obj, handler=None):
        super().__init__()
        import UIAHandler as u
        if _is_hung(obj.windowHandle):
            raise ValueError("Target window not responding")
        self.u = u
        self.handler = handler if handler is not None else _uia_adapter()[0]
        self.walker = self.handler.baseTreeWalker
        self.cache = self.handler.baseCacheRequest
        self.target = obj.UIAElement
        self.pid = obj.processID
        self.types = (u.UIA_ButtonControlTypeId, u.UIA_CheckBoxControlTypeId,
                      u.UIA_RadioButtonControlTypeId, u.UIA_SplitButtonControlTypeId,
                      u.UIA_EditControlTypeId, u.UIA_ComboBoxControlTypeId, u.UIA_ListControlTypeId,
                      u.UIA_TreeControlTypeId, u.UIA_SliderControlTypeId, u.UIA_SpinnerControlTypeId,
                      u.UIA_ProgressBarControlTypeId, u.UIA_TabControlTypeId)

    @staticmethod
    def raw(element, prop):
        return element.getCurrentPropertyValueEx(prop, False)

    def key(self, element):
        rid = tuple(element.getRuntimeId())
        if not rid or len(rid) > 64 or any(type(v) is not int for v in rid):
            raise ValueError("Unqualified UIA runtime ID")
        return rid

    def same(self, a, b):
        return bool(self.handler.clientObject.CompareElements(a, b))

    def first(self, element):
        return self.walker.GetFirstChildElementBuildCache(element, self.cache)

    def next(self, element):
        return self.walker.GetNextSiblingElementBuildCache(element, self.cache)

    def parent(self, element):
        return self.walker.GetParentElementBuildCache(element, self.cache)

    def _owner(self, element):
        return self.raw(element, self.u.UIA_ProcessIdPropertyId) == self.pid

    def member(self, element, container):
        return self._owner(element) and self.same(self.parent(element), container)

    def _flag(self, element, prop):
        value = self.raw(element, prop)
        if type(value) is not bool:
            raise ValueError("Unqualified UIA flag")
        return value

    def kind(self, element):
        u = self.u
        if self._flag(element, u.UIA_IsOffscreenPropertyId):
            return "hidden"
        kind = self.raw(element, u.UIA_ControlTypePropertyId)
        focusable = self._flag(element, u.UIA_IsKeyboardFocusablePropertyId)
        if self._flag(element, u.UIA_IsPasswordPropertyId):
            return "protected-control" if focusable else "obstacle"
        if kind == u.UIA_TextControlTypeId:
            # UIAutomationClient.h: default HeadingLevel_None (80050).
            if not focusable and self.raw(element, 30173) == 80050:
                return "text"
            return "obstacle"
        return "control" if focusable or kind in self.types else "obstacle"

    def target_ok(self, target):
        u = self.u
        return (self._owner(target) and self.raw(target, u.UIA_ControlTypePropertyId) in self.types
                and self.kind(target) == "control" and self._flag(target, u.UIA_IsEnabledPropertyId)
                and self._target_name_ok(target))

    def container_ok(self, container):
        return self._owner(container) and not self._flag(container, self.u.UIA_IsOffscreenPropertyId)

    def relation(self, target):
        u = self.u
        value = self.raw(target, u.UIA_LabeledByPropertyId)
        if value is None or value == self.handler.reservedNotSupportedValue:
            return None
        return value.QueryInterface(u.IUIAutomationElement)

    def group(self, element):
        u = self.u
        if (self.raw(element, u.UIA_ControlTypePropertyId) == u.UIA_GroupControlTypeId
                and not self._flag(element, u.UIA_IsPasswordPropertyId)):
            return self.name(element)

    def action(self, element):
        return self.raw(element, self.u.UIA_ControlTypePropertyId) in self.types[:4]

    def description(self, element):
        if self.action(element):
            return element.getCurrentPropertyValueEx(self.u.UIA_HelpTextPropertyId, True)

    def name(self, element):
        return self.raw(element, self.u.UIA_NamePropertyId)

    def rect(self, element):
        return _rect(self.raw(element, self.u.UIA_BoundingRectanglePropertyId))


class MSAAReader(Reader):
    def __init__(self, obj):
        super().__init__()
        import oleacc
        from comInterfaces import IAccessible2Lib as IA2
        if isinstance(obj.IAccessibleObject, IA2.IAccessible2):
            # IA2 relation arrays/virtual children are not qualified as native HWND captions.
            raise ValueError("Unsupported IA2 suggestion target")
        self.q = NativeQueries()
        self.ole = oleacc
        self.client = lambda hwnd: oleacc.AccessibleObjectFromWindow(hwnd, -4)
        self.visible = oleacc.user32.IsWindowVisible
        self.target = obj.windowHandle
        if _is_hung(self.target):
            raise ValueError("Target window not responding")
        self.pid = obj.processID
        self.types = (oleacc.ROLE_SYSTEM_PUSHBUTTON, oleacc.ROLE_SYSTEM_CHECKBUTTON,
                      oleacc.ROLE_SYSTEM_RADIOBUTTON, oleacc.ROLE_SYSTEM_SPLITBUTTON,
                      oleacc.ROLE_SYSTEM_TEXT, oleacc.ROLE_SYSTEM_COMBOBOX, oleacc.ROLE_SYSTEM_LIST,
                      oleacc.ROLE_SYSTEM_OUTLINE, oleacc.ROLE_SYSTEM_SLIDER, oleacc.ROLE_SYSTEM_SPINBUTTON,
                      oleacc.ROLE_SYSTEM_PROGRESSBAR, oleacc.ROLE_SYSTEM_PAGETABLIST)

    def snapshot(self):
        # Reuse only the COM interface, not its properties. Each verification
        # pass must reacquire clients, even if the previous pass raised.
        acquire = self.client
        clients = {}

        def client(hwnd):
            if hwnd not in clients:
                clients[hwnd] = acquire(hwnd)
            return clients[hwnd]

        self.client = client
        try:
            return super().snapshot()
        finally:
            self.client = acquire
            clients.clear()

    def key(self, hwnd):
        cls, identifier, parent, pid, child = self.q.read(hwnd)
        stable_class(cls)
        if pid != self.pid:
            raise ValueError("Cross-process MSAA provider")
        return hwnd, cls, identifier, parent, pid, child

    @staticmethod
    def same(a, b):
        return a == b

    def first(self, hwnd):
        return self.q.first(hwnd)

    def next(self, hwnd):
        return self.q.next(hwnd)

    def parent(self, hwnd):
        _, _, _, parent, _, child = self.key(hwnd)
        if not child or not parent:
            raise ValueError("Missing immediate native container")
        return parent

    def member(self, hwnd, container):
        return self.parent(hwnd) == container

    def _properties(self, hwnd):
        client = self.client(hwnd)
        role, state = client.accRole(0), client.accState(0)
        if type(role) is not int or type(state) is not int:
            raise ValueError("Unqualified MSAA role/state")
        return role, state

    def kind(self, hwnd):
        ole = self.ole
        if not self.visible(hwnd):
            return "hidden"
        role, state = self._properties(hwnd)
        if state & (ole.STATE_SYSTEM_INVISIBLE | ole.STATE_SYSTEM_OFFSCREEN):
            return "hidden"
        if state & ole.STATE_SYSTEM_PROTECTED:
            return "protected-control" if state & ole.STATE_SYSTEM_FOCUSABLE else "obstacle"
        if role == ole.ROLE_SYSTEM_STATICTEXT:
            return "obstacle" if state & ole.STATE_SYSTEM_FOCUSABLE else "text"
        return "control" if role in self.types or state & ole.STATE_SYSTEM_FOCUSABLE else "obstacle"

    def target_ok(self, target):
        role, state = self._properties(target)
        return (role == getattr(self, "expected_role", role) and role in self.types
                and not state & (self.ole.STATE_SYSTEM_UNAVAILABLE | self.ole.STATE_SYSTEM_PROTECTED)
                and self.kind(target) == "control" and self._target_name_ok(target))

    def container_ok(self, container):
        return bool(self.visible(container))

    def relation(self, target):
        from comtypes import COMError, IUnknown
        from ctypes import cast, c_void_p
        try:
            # Same MSAA extension as NVDA's IAccessible._get_labeledBy, but
            # distinguish unsupported navigation from an unexpected COM failure.
            result = self.client(target).accNavigate(0x1003, 0)
        except COMError as e:
            if (e.hresult & 0xFFFFFFFF) in (0x80004001, 0x80020003, 0x80070057):
                # E_NOTIMPL, DISP_E_MEMBERNOTFOUND, or E_INVALIDARG for this
                # fixed extension direction (including ordinary WinForms MSAA).
                return None
            raise
        if result is None or type(result) is int and result == 0:
            return None
        if isinstance(result, int):
            raise ValueError("Virtual labeled-by source")
        acc = result.QueryInterface(self.ole.IAccessible)
        hwnd = self.ole.WindowFromAccessibleObject(acc)
        ole = self.ole
        if (not hwnd or acc.accRole(0) != ole.ROLE_SYSTEM_STATICTEXT
                or acc.accState(0) & (ole.STATE_SYSTEM_INVISIBLE | ole.STATE_SYSTEM_OFFSCREEN
                                      | ole.STATE_SYSTEM_PROTECTED | ole.STATE_SYSTEM_FOCUSABLE)):
            raise ValueError("Unqualified native labeled-by source")
        client = self.client(hwnd)
        # WindowFromAccessibleObject alone also returns HWNDs for virtual
        # objects. Require canonical COM identity with the exact native client.
        expected, actual = client.QueryInterface(IUnknown), acc.QueryInterface(IUnknown)
        if cast(expected, c_void_p).value != cast(actual, c_void_p).value:
            raise ValueError("Labeled-by source is not the native client")
        # Only Reader.snapshot can read a caption, after checking exact native
        # parent/process membership and the actual OBJID_CLIENT role/state.
        return hwnd

    def group(self, hwnd):
        role, state = self._properties(hwnd)
        if role == self.ole.ROLE_SYSTEM_GROUPING and not state & self.ole.STATE_SYSTEM_PROTECTED:
            return self.name(hwnd)

    def action(self, hwnd):
        role, state = self._properties(hwnd)
        return role in self.types[:4] and not state & self.ole.STATE_SYSTEM_PROTECTED

    def description(self, hwnd):
        if self.action(hwnd):
            return self.client(hwnd).accDescription(0)

    def name(self, hwnd):
        return self.client(hwnd).accName(0)

    def rect(self, hwnd):
        return _rect(self.client(hwnd).accLocation(0))