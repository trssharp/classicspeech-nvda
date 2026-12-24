"""Resolve plain target identifiers on a separate COM apartment, never an NVDA object."""
from types import SimpleNamespace
from .model import backend_name
from .win32_identity import stable_class, capture_path
from .suggestion_providers import UIAReader, MSAAReader, _is_hung
from .suggestions import MAX_ITEMS, candidate


class Rejected(Exception):
    """Only fixed diagnostic codes; never include a provider message."""


# Narrow fallback for native child windows when navigation supplied no event ID.
# Never reuse it for persistent identity or treat arbitrary canvases as controls.
_REVIEW_CLASSES = {
    "BUTTON": ("button", "PUSHBUTTON"), "CHECKBOX": ("button", "CHECKBUTTON"),
    "RADIOBUTTON": ("button", "RADIOBUTTON"), "SPLITBUTTON": ("button", "SPLITBUTTON"),
    "EDITABLETEXT": ("edit", "TEXT"), "COMBOBOX": ("combobox", "COMBOBOX"),
    "LIST": ("listbox", "LIST"), "TREEVIEW": ("systreeview32", "OUTLINE"),
    "SLIDER": ("msctls_trackbar32", "SLIDER"), "SPINBUTTON": ("msctls_updown32", "SPINBUTTON"),
    "PROGRESSBAR": ("msctls_progress32", "PROGRESSBAR"), "TABCONTROL": ("systabcontrol32", "PAGETABLIST"),
}


def describe(obj, *, review=False):
    kind = backend_name(obj)
    hwnd, pid = obj.windowHandle, obj.processID
    if not hwnd or not pid:
        raise Rejected("missing-window")
    if _is_hung(hwnd):
        raise Rejected("hung-window")
    cls = stable_class(obj.windowClassName)
    if kind == "UIA":
        element = obj.UIAElement
        if element.cachedFrameworkId not in ("WPF", "WinForm", "Win32", "XAML"):
            return None
        key = tuple(element.getRuntimeId())
        if not key or len(key) > 64 or any(type(v) is not int for v in key):
            return None
        return kind, hwnd, pid, key, element.cachedControlType
    if kind == "IAccessible":
        from comInterfaces import IAccessible2Lib as IA2
        if obj.IAccessibleChildID != 0 or obj.event_childID != 0:
            raise Rejected("msaa-child")
        if obj.event_windowHandle != hwnd:
            raise Rejected("msaa-window-mismatch")
        if isinstance(obj.IAccessibleObject, IA2.IAccessible2):
            raise Rejected("msaa-ia2")
        if obj.event_objectID == -4:
            return kind, hwnd, pid, cls, obj.windowControlID
        if obj.event_objectID is not None:
            raise Rejected("msaa-non-client")
        if not review:
            raise Rejected("msaa-missing-client-id")
        role = obj._speakObjectPropertiesCache["role"]
        role = getattr(role, "name", role)
        if role not in _REVIEW_CLASSES:
            raise Rejected("msaa-review-role")
        native = _REVIEW_CLASSES[role][0]
        if cls.lower() != native and not cls.lower().startswith(f"windowsforms10.{native}.app."):
            raise Rejected("msaa-review-class")
        return kind, hwnd, pid, cls, obj.windowControlID, role
    raise Rejected("unsupported-backend")


def _uia(target, key, control_type):
    import UIAHandler as u
    import comtypes
    client = comtypes.CoCreateInstance(u.CUIAutomation8._reg_clsid_, interface=u.IUIAutomation,
                                        clsctx=comtypes.CLSCTX_INPROC_SERVER)
    walker = client.RawViewWalker
    cache = client.CreateCacheRequest()
    cache.AddProperty(u.UIA_NativeWindowHandlePropertyId)
    handler = SimpleNamespace(clientObject=client, baseTreeWalker=walker, baseCacheRequest=cache,
                              reservedNotSupportedValue=client.ReservedNotSupportedValue)
    root = client.ElementFromHandle(target.windowHandle)
    # Restrict UIA to the HWND itself or a direct raw child. Never scan a window subtree.
    element = root
    for index in range(MAX_ITEMS + 1):
        if not element:
            break
        if tuple(element.getRuntimeId()) == key:
            if element.CurrentProcessId != target.processID or element.CurrentControlType != control_type:
                return None
            if (control_type == u.UIA_EditControlTypeId
                    and element.getCurrentPropertyValueEx(u.UIA_IsPasswordPropertyId, True) is not False):
                return None
            target.UIAElement = element
            return UIAReader(target, handler)
        element = (walker.GetFirstChildElementBuildCache(root, cache) if not index
                   else walker.GetNextSiblingElementBuildCache(element, cache))
    return None


def _snapshots(description, options=None, position_app=None, only_saved=False, *, context=False):
    position = None
    kind, hwnd, pid, key, detail, *review_role = description
    target = SimpleNamespace(windowHandle=hwnd, processID=pid)
    if kind == "UIA":
        reader = _uia(target, key, detail)
    elif kind == "IAccessible":
        import oleacc
        target.IAccessibleChildID = target.event_childID = 0
        target.event_objectID = -4
        target.event_windowHandle = hwnd
        target.windowClassName, target.windowControlID = key, detail
        try:
            capture_path(target)
        except ValueError:
            if not position_app:
                raise Rejected("msaa-native-path") from None
            from .position import identify
            try:
                position = identify(target, position_app)
            except ValueError:
                raise Rejected("msaa-unsafe-layout") from None
            review_role = ["BUTTON"]
        if only_saved and not position:
            return None
        target.IAccessibleObject = oleacc.AccessibleObjectFromWindow(hwnd, -4)
        if review_role:
            expected = getattr(oleacc, "ROLE_SYSTEM_" + _REVIEW_CLASSES[review_role[0]][1])
            if oleacc.WindowFromAccessibleObject(target.IAccessibleObject) != hwnd:
                raise Rejected("msaa-client-window")
            if target.IAccessibleObject.accRole(0) != expected:
                raise Rejected("msaa-client-role")
        reader = MSAAReader(target)
        if review_role:
            reader.expected_role = expected
    else:
        return None
    if reader is not None:
        reader.context = context
        reader.descriptions = context or bool(options and options.descriptions and not only_saved)
        before = reader.snapshot()
        if context or position or candidate(before) or before.description or (options and options.numbers):
            after = reader.snapshot()
            if position:
                from dataclasses import replace
                if identify(target, position_app) != position:
                    raise Rejected("msaa-layout-changed")
                before, after = (replace(s, position=position) for s in (before, after))
            return before, after
    return None


def collect(description, options=None, position_app=None, only_saved=False, *, context=False):
    import comtypes
    comtypes.CoInitializeEx(comtypes.COINIT_MULTITHREADED)
    try:
        try:
            return _snapshots(description, options, position_app, only_saved, context=context)
        except Rejected as error:
            return Rejected(error.args[0])
        except Exception:
            # Drop COM exception frames before uninitializing this apartment.
            pass
        raise RuntimeError("Automatic lookup failed")
    finally:
        comtypes.CoUninitialize()