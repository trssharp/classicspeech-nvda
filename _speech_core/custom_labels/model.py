"""Bounded, deliberately narrow desktop identities; never used by name getters.

UIA uses stable-ID dialogs or verified WPF button paths. Win32 uses bounded native container paths.
Sibling checks reject repeated IDs; this is not an application-wide tree scan.
"""
from __future__ import annotations
import os.path
import re

SHARED_HOSTS = frozenset(("applicationframehost", "runtimebroker", "svchost", "dllhost", "rundll32", "explorer", "wwahost"))
MAX_SIBLINGS = 64


def safe_context():
    try:
        from utils.security import isRunningOnSecureDesktop
        from winAPI.sessionTracking import isLockScreenModeActive
        return not (isRunningOnSecureDesktop() or isLockScreenModeActive())
    except Exception:
        return False


def role_name(obj):
    role = obj.role
    return getattr(role, "name", str(role))


def protected(obj):
    return any(getattr(s, "name", str(s)) in ("PROTECTED", "PASSWORD_EDIT") for s in obj.states)


def app_identity(obj, *, allow_local=False):
    module = obj.appModule
    name = module.appName.casefold()
    path = os.path.normcase(os.path.normpath(module.appPath))
    if not name or name in SHARED_HOSTS or not os.path.isabs(path) or os.path.basename(path) != name + ".exe":
        raise ValueError("Unknown or shared-host application")
    # NVDA AppModule.productName comes from executable version info or package
    # metadata (appModuleHandler._setProductInfo), not the installation directory.
    # Missing/generic metadata cannot safely distinguish same-named executables.
    raw = module.productName
    if allow_local and (raw is None or raw == ""):
        from .wpf_identity import local_app
        return local_app(name, path)
    product = _text(raw).strip().casefold()
    identity = name + "|" + product
    _validate_app(identity)
    return identity


def _validate_app(value):
    _text(value)
    parts = value.split("|")
    if (len(parts) != 2 or not re.fullmatch(r"[a-z0-9_.-]+", parts[0])
            or parts[0] in SHARED_HOSTS or not parts[1].strip()
            or parts[1] in ("unknown", "none", "n/a", "application")
            or any(c in value for c in ("/", "\\", ":"))
            or value != value.strip().casefold()):
        raise ValueError("Missing portable application identity")


def backend_name(obj):
    # Use actual provider types, not devInfo, display text, or inferred roles.
    from NVDAObjects.UIA import UIA
    from NVDAObjects.IAccessible import IAccessible
    if isinstance(obj, UIA):
        return "UIA"
    if isinstance(obj, IAccessible):
        return "IAccessible"
    return None


def _text(value):
    if not isinstance(value, str) or not value.strip() or len(value) > 256 or any(ord(c) < 32 for c in value):
        raise ValueError("Missing or invalid stable property")
    return value


def _uia_adapter():
    """Source-bound UIA relation seam, qualified against NVDA 161905d38.

    Do not use normalized NVDA relation/AutomationId getters as evidence of
    absence. Guard the internal base walker contract; unknown layouts reject.
    No monkeypatch, NVDA object construction, or error normalization occurs here.
    """
    import UIAHandler
    from NVDAObjects.UIA import UIA
    for getter, operation in (("_get_parent", "GetParentElementBuildCache"),
                              ("_get_firstChild", "GetFirstChildElementBuildCache"),
                              ("_get_next", "GetNextSiblingElementBuildCache")):
        names = getattr(getattr(UIA, getter, None), "__code__", None)
        if names is None or not {"baseTreeWalker", "baseCacheRequest", operation}.issubset(names.co_names):
            raise ValueError("Unqualified UIA relation contract")
    handler = UIAHandler.handler
    return handler, UIAHandler.UIA_AutomationIdPropertyId


def _uia_id(element, property_id, *, allow_absent=False):
    # Current public COM property read preserves provider errors, unlike NVDA's
    # _get_UIAAutomationId and its per-cycle property cache.
    value = element.getCurrentPropertyValueEx(property_id, False)
    if allow_absent and value == "":
        return None
    return _text(value)


def _uia_unique(obj, parent, identifier, parent_id):
    handler, property_id = _uia_adapter()
    return unique_elements(obj.UIAElement, parent.UIAElement, identifier, parent_id, handler, property_id)


def unique_elements(target, container, identifier, parent_id, handler, property_id):
    walker = handler.baseTreeWalker
    request = handler.baseCacheRequest
    same = handler.clientObject.CompareElements
    if not same(walker.GetParentElementBuildCache(target, request), container):
        return False
    child = walker.GetFirstChildElementBuildCache(container, request)
    matches = targets = 0
    for _ in range(MAX_SIBLINGS):
        if not child:
            break
        # Verify every link belongs to the selected immediate container, including
        # target membership. Runtime COM identity is checked, never persisted.
        if not same(walker.GetParentElementBuildCache(child, request), container):
            return False
        matches += _uia_id(child, property_id, allow_absent=True) == identifier
        targets += bool(same(child, target))
        child = walker.GetNextSiblingElementBuildCache(child, request)
    else:
        return False
    # Recheck selected IDs and target parent after enumeration (provider churn).
    return (matches == targets == 1
            and _uia_id(target, property_id) == identifier
            and _uia_id(container, property_id) == parent_id
            and same(walker.GetParentElementBuildCache(target, request), container))


def _id(obj, backend, *, allow_absent=False):
    if backend == "UIA":
        _, property_id = _uia_adapter()
        return _uia_id(obj.UIAElement, property_id, allow_absent=allow_absent)
    # Window control IDs do not identify virtual MSAA children.
    if obj.IAccessibleChildID != 0:
        raise ValueError("Virtual MSAA child")
    value = obj.windowControlID
    if allow_absent and type(value) is int and value in (0, -1):
        return None
    if type(value) is not int or not 0 < value < 65535:
        raise ValueError("Missing stable Win32 control ID")
    return str(value)


def _plain_edit(obj, kind):
    # Require affirmative native evidence even if NVDA normalized a state error.
    # Never query a text/value pattern, field contents or selection.
    if kind == "UIA":
        import UIAHandler as u
        read = obj.UIAElement.getCurrentPropertyValueEx
        return (read(u.UIA_ControlTypePropertyId, True) == u.UIA_EditControlTypeId
                and read(u.UIA_IsPasswordPropertyId, True) is False)
    import oleacc
    if obj.IAccessibleChildID != 0:
        return False
    client = obj.IAccessibleObject
    state = client.accState(0)
    return (type(state) is int and not state & oleacc.STATE_SYSTEM_PROTECTED
            and client.accRole(0) == oleacc.ROLE_SYSTEM_TEXT)


def capture(obj, *, backend=backend_name, safe=safe_context, native_queries=None):
    """Read selected underlying properties once; fail closed on any provider error."""
    try:
        if obj is None or not safe() or protected(obj):
            return None
        kind = backend(obj)
        if kind not in ("UIA", "IAccessible"):
            return None
        # Reject web/document providers, including Chromium desktop accessibility.
        cls = _text(obj.windowClassName)
        if re.search(r"chrome|chromium|mozilla|internet explorer|webview", cls, re.I):
            return None
        if kind == "UIA" and obj.UIAFrameworkId not in ("WPF", "WinForm", "Win32", "XAML"):
            return None
        role = role_name(obj)
        wpf = kind == "UIA" and role == "BUTTON" and obj.UIAFrameworkId == "WPF"
        app = app_identity(obj, allow_local=wpf)
        if role in ("DOCUMENT", "PASSWORDTEXT", "UNKNOWN"):
            return None
        if role == "EDITABLETEXT" and not _plain_edit(obj, kind):
            return None
        if kind == "IAccessible":
            from .win32_identity import capture_path
            cls, identifier, path = capture_path(obj, native_queries)
            return {"version": 2, "app": app, "backend": kind, "role": _text(role),
                    "id": identifier, "class": cls, "path": path}
        identifier = _id(obj, kind)
        if wpf and "|@path:" in app:
            from .wpf_identity import capture_button
            return capture_button(obj, app, identifier)
        parent = obj.parent
        if wpf and parent is not None and backend(parent) == kind and role_name(parent) != "DIALOG":
            from .wpf_identity import capture_button
            return capture_button(obj, app, identifier)
        if parent is None or backend(parent) != kind or role_name(parent) != "DIALOG" or app_identity(parent) != app:
            return None
        parent_id = _id(parent, kind)
        parent_class = _text(parent.windowClassName)
        if re.search(r"chrome|chromium|mozilla|webview", parent_class, re.I):
            return None
        # The bounded native sibling chain must terminate and contain exactly one
        # occurrence of this ID, regardless of role. Never materialize .children.
        if not _uia_unique(obj, parent, identifier, parent_id):
            return None
        return {"version": 1, "app": app, "backend": kind, "role": _text(role),
                "id": identifier, "class": cls,
                "container": {"id": parent_id, "class": parent_class, "role": "DIALOG"}}
    except Exception:
        return None


def validate_selector(value):
    if isinstance(value, dict) and type(value.get("version")) is int and value["version"] == 4:
        from .wpf_identity import validate
        return validate(value)
    if isinstance(value, dict) and type(value.get("version")) is int and value["version"] == 3:
        from .position import validate
        return validate(value)
    if isinstance(value, dict) and type(value.get("version")) is int and value["version"] == 2:
        from .win32_identity import MAX_DEPTH, stable_id, stable_class
        if set(value) != {"version", "app", "backend", "role", "id", "class", "path"} or value["backend"] != "IAccessible":
            raise ValueError("Invalid native selector")
        _validate_app(value["app"])
        _text(value["role"])
        stable_class(value["class"])
        if not isinstance(value["id"], str) or not re.fullmatch(r"[1-9][0-9]{0,4}", value["id"]):
            raise ValueError("Invalid native identifier")
        stable_id(int(value["id"]))
        path = value["path"]
        if not isinstance(path, list) or not 1 <= len(path) < MAX_DEPTH:
            raise ValueError("Invalid native context")
        for index, part in enumerate(path):
            if not isinstance(part, dict) or set(part) != ({"class"} if index == 0 else {"id", "class"}):
                raise ValueError("Invalid native context segment")
            stable_class(part["class"])
            if index:
                identifier = part["id"]
                if not isinstance(identifier, str) or not re.fullmatch(r"[1-9][0-9]{0,4}", identifier):
                    raise ValueError("Invalid container ID")
                stable_id(int(identifier))
        return value
    if not isinstance(value, dict) or set(value) != {"version", "app", "backend", "role", "id", "class", "container"}:
        raise ValueError("Invalid selector")
    if type(value["version"]) is not int or value["version"] != 1 or value["backend"] not in ("UIA", "IAccessible"):
        raise ValueError("Unsupported selector")
    for key in ("app", "role", "id", "class"):
        _text(value[key])
    _validate_app(value["app"])
    parent = value["container"]
    if not isinstance(parent, dict) or set(parent) != {"id", "class", "role"} or parent["role"] != "DIALOG":
        raise ValueError("Invalid container")
    _text(parent["id"]); _text(parent["class"])
    return value