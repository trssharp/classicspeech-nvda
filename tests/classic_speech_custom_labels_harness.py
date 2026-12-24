"""Synthetic desktop providers; not evidence from a running application."""
from pathlib import Path
import sys
import tempfile
import unittest
from nvda_source_ast import parse_nvda
from unittest.mock import patch
from types import SimpleNamespace as NS
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import os
import types
from custom_labels_nvda_fixture import install_base_object
# Exercise NVDA's real AutoPropertyType/Getter, with only OS-independent imports stubbed.
master = Path(os.environ["CLASSICSPEECH_NVDA_MASTER"])
log_handler = types.ModuleType("logHandler")
log_handler.__dict__["log"] = NS(warning=lambda *a: None)
sys.modules["logHandler"] = log_handler
baseObject = install_base_object(master / "source")
from _speech_core.custom_labels.model import capture
from _speech_core.custom_labels.store import Library
from _speech_core.custom_labels.runtime import Runtime, NameOverlay

def fixture_exe(directory, name="example"):
    # Synthetic paths use the host's syntax; native harnesses supply real Windows paths.
    return str(ROOT / directory / (name + ".exe"))

class Node(baseObject.AutoPropertyObject):
    _get_name = lambda self: self.native
    native = ""
    backend = "UIA"
    role = "BUTTON"
    states = set()
    windowClassName = "DesktopDialog"
    UIAFrameworkId = "WPF"
    UIAAutomationId = "refresh"
    processID = 12
    windowHandle = 33
    appModule = NS(appName="example", appPath=fixture_exe("Example"), productName="Example Product")
    def __init__(self):
        self.parent = NS(backend="UIA", role="DIALOG", UIAAutomationId="settings", windowClassName="SettingsDialog", appModule=self.appModule)
        self.parent.firstChild = self
        self.next = None

# Load the actual baseline normalization bodies, not look-alike properties.
import ast
uia_tree = parse_nvda((master / "source/NVDAObjects/UIA/__init__.py").read_text(encoding="utf-8"))
uia_class = next(n for n in uia_tree.body if isinstance(n, ast.ClassDef) and n.name == "UIA")
class ProviderError(Exception): pass
class Element:
    def __init__(self, owner): self.owner = owner
    def getCurrentPropertyValueEx(self, prop, ignoreDefault=False):
        if getattr(self.owner, "id_error", False): raise ProviderError("AutomationId unavailable")
        return self.owner.UIAAutomationId
class Walker:
    def _read(self, element, relation):
        owner = element.owner
        if getattr(owner, relation + "_error", False): raise ProviderError("walker unavailable")
        result = owner.__dict__[relation] if relation in owner.__dict__ else getattr(owner, relation, None)
        return result.UIAElement if result is not None else None
    def GetParentElementBuildCache(self, e, request): return self._read(e, "parent")
    def GetFirstChildElementBuildCache(self, e, request): return self._read(e, "firstChild")
    def GetNextSiblingElementBuildCache(self, e, request): return self._read(e, "next")
handler = NS(baseTreeWalker=Walker(), baseCacheRequest=object(), clientObject=NS(CompareElements=lambda a, b: a.owner is b.owner))
uia_handler = types.ModuleType("UIAHandler")
uia_handler.handler = handler
uia_handler.UIA_AutomationIdPropertyId = 30011
getter_globals = {"COMError": ProviderError, "UIAHandler": uia_handler, "log": NS(debugWarning=lambda *a, **kw: None)}
for method in ("_get_UIAAutomationId", "_get_next", "_get_parent", "_get_firstChild"):
    fn = next(n for n in uia_class.body if isinstance(n, ast.FunctionDef) and n.name == method)
    # Annotation evaluation is irrelevant to getter behavior.
    exec(compile(ast.fix_missing_locations(ast.Module(body=[ast.ImportFrom(module="__future__", names=[ast.alias(name="annotations")], level=0), fn], type_ignores=[])),  str(master / "source/NVDAObjects/UIA/__init__.py"), "exec"), getter_globals)
BaselineUIA = type("UIA", (), {name: getter_globals[name] for name in ("_get_UIAAutomationId", "_get_next", "_get_parent", "_get_firstChild")})
getter_globals["UIA"] = lambda UIAElement: UIAElement.owner
uia_module = types.ModuleType("NVDAObjects.UIA"); uia_module.UIA = BaselineUIA
sys.modules["UIAHandler"] = uia_handler
sys.modules["NVDAObjects.UIA"] = uia_module
# All ordinary fixtures supply the raw provider seam too.
Node.UIAElement = property(lambda self: Element(self))
_old_node_init = Node.__init__
def _node_init(self):
    _old_node_init(self)
    self.parent.UIAElement = Element(self.parent)
    self.parent.parent = None
Node.__init__ = _node_init

class LabelsTests(unittest.TestCase):
    def normalized_target(self):
        target = Node(); duplicate = Node(); duplicate.parent = target.parent
        target.next = duplicate
        # UIA's actual getter catches COMError and returns the misleading default.
        class Normalized(Node):
            @property
            def UIAAutomationId(self): return getter_globals["_get_UIAAutomationId"](self)
            def _getUIACacheablePropertyValue(self, prop):
                if getattr(self, "id_error", False): raise ProviderError("duplicate hidden")
                return "refresh"
        duplicate.__class__ = Normalized
        return target, duplicate

    def test_baseline_hidden_duplicate_automation_id_error(self):
        target, duplicate = self.normalized_target()
        self.assertIsNone(self.capture(target))
        duplicate.id_error = True
        self.assertEqual(duplicate.UIAAutomationId, "")
        self.assertIsNone(self.capture(target))

    def test_baseline_early_next_error(self):
        target, duplicate = self.normalized_target()
        class NormalizedNext(Node):
            @property
            def next(self): return getter_globals["_get_next"](self)
        target.__class__ = NormalizedNext
        target.next_error = True
        self.assertIsNone(target.next)
        self.assertIsNone(self.capture(target))

    def test_raw_uia_errors_and_relation_contract_fail_closed(self):
        for owner, flag in ((self.obj, "id_error"), (self.obj.parent, "id_error"),
                            (self.obj, "parent_error"), (self.obj.parent, "firstChild_error")):
            setattr(owner, flag, True)
            self.assertIsNone(self.capture(self.obj), flag)
            delattr(owner, flag)
        with patch.object(BaselineUIA, "_get_next", lambda self: None):
            self.assertIsNone(self.capture(self.obj))
        self.assertIsNotNone(self.capture(self.obj))

    def test_raw_uia_membership_parent_consistency_and_bounds(self):
        target = Node(); sibling = Node(); sibling.UIAAutomationId = ""
        target.next = sibling
        # A walker returning a node from another dialog is not a sibling proof.
        self.assertIsNone(self.capture(target))
        sibling.parent = target.parent
        self.assertIsNotNone(self.capture(target))
        target.parent.firstChild = sibling
        self.assertIsNone(self.capture(target))  # target absent, even with one matching ID
        sibling.UIAAutomationId = target.UIAAutomationId
        self.assertIsNone(self.capture(target))
        target.parent.firstChild = target; sibling.UIAAutomationId = ""
        sibling.next = sibling
        self.assertIsNone(self.capture(target))  # bounded cycle
        sibling.next = None
        target.parent.role = "GROUP"
        self.assertIsNone(self.capture(target))  # no group-scope expansion

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.lib = Library(Path(self.temp.name))
        self.obj = Node()
        self.capture = lambda o: capture(o, backend=lambda x: x.backend, safe=lambda: True)
    def wpf_target(self):
        self.enterContext(patch.dict(vars(uia_handler), UIA_WindowControlTypeId=1, UIA_GroupControlTypeId=2,
                          UIA_ButtonControlTypeId=3, UIA_ToolBarControlTypeId=4, UIA_PaneControlTypeId=5))
        button = self.obj
        button.treeInterceptor = None
        button.appModule = NS(appName="example", appPath=fixture_exe("Local"), productName=None)
        button.UIAAutomationId = "GlobalHomeControl"
        button.native = "\ue80f"
        root = NS(UIAAutomationId="tablet", parent=None, firstChild=button.parent)
        group = button.parent
        group.role, group.parent = "GROUPING", root
        root.UIAElement = Element(root)
        for owner, kind, name in ((root, 1, "Window"), (group, 2, "GroupBox"), (button, 3, "Button")):
            element = owner.UIAElement
            if owner is button:
                self.enterContext(patch.object(Node, "UIAElement", element))
            element.CurrentProcessId, element.CurrentFrameworkId = 12, "WPF"
            element.CurrentControlType, element.CurrentClassName = kind, name
        self.enterContext(patch.object(handler.clientObject, "ElementFromHandle", lambda hwnd: root.UIAElement, create=True))
        return root, group, button

    def test_wpf_installation_scope_and_revalidation(self):
        from _speech_core.custom_labels import editor, model
        root, group, button = self.wpf_target()
        runtime = Runtime(self.lib, capture=self.capture, safe=lambda: True)
        session = editor.EditSession(runtime, button)
        original = session.selector
        self.assertEqual(original["version"], 4)
        self.assertNotIn("Local", str(original))
        self.assertEqual(original, model.validate_selector(original))
        for kw in (dict(app="example|@path:bad"), dict(path=[]), dict(role="EDITABLETEXT"), dict(id="")):
            with self.assertRaises(ValueError):
                model.validate_selector(dict(original, **kw))
        for owner, field, value in ((button.appModule, "appPath", fixture_exe("Other")),
                                    (group, "UIAAutomationId", "another"), (root, "UIAAutomationId", "newWindow"),
                                    (button, "UIAAutomationId", "anotherButton")):
            with patch.object(owner, field, value), patch.object(editor, "speak_message"):
                self.assertNotEqual(original, self.capture(button))
                self.assertFalse(session.commit("Home"))
                self.assertFalse(self.lib.path.exists())
        button.appModule.productName = "Example Product"
        self.assertEqual(self.capture(button)["app"], "example|example product")

    def test_wpf_rejects_ambiguous_paths_and_provider_errors(self):
        root, group, button = self.wpf_target()
        self.assertTrue(self.capture(button))
        for obj in (button, group):
            twin = NS(parent=obj.parent, UIAAutomationId=obj.UIAAutomationId)
            twin.UIAElement = Element(twin)
            with patch.object(obj, "next", twin, create=True):
                self.assertIsNone(self.capture(button))
        for owner, field, value in ((root, "UIAAutomationId", ""), (group, "UIAAutomationId", ""),
                                    (button, "UIAAutomationId", ""), (group, "next_error", True),
                                    (group.UIAElement, "CurrentProcessId", 999), (button, "states", {"PROTECTED"}),
                                    (button, "treeInterceptor", object()), (button, "UIAFrameworkId", "Chrome"),
                                    (button, "role", "EDITABLETEXT"), (button.appModule, "appPath", "example.exe")):
            with patch.object(owner, field, value, create=True):
                self.assertIsNone(self.capture(button))
        self.assertFalse(self.lib.path.exists())

    def test_portable_identity_relocation_and_distinct_product(self):
        first = self.capture(self.obj)
        self.assertIsNotNone(first)
        self.obj.appModule = NS(appName="example", appPath=fixture_exe("Portable"), productName="Example Product")
        self.obj.parent.appModule = self.obj.appModule
        self.assertEqual(first, self.capture(self.obj))
        self.lib.commit(first, "Portable", True)
        text = self.lib.path.read_text()
        self.assertNotIn("example.exe", text.lower())
        self.assertNotIn(":", first["app"])
        self.obj.appModule = NS(appName="example", appPath=fixture_exe("Portable"), productName="Distinct Product")
        self.obj.parent.appModule = self.obj.appModule
        self.assertNotEqual(first, self.capture(self.obj))
        self.obj.appModule = NS(appName="different", appPath=fixture_exe("Portable", "different"), productName="Example Product")
        self.obj.parent.appModule = self.obj.appModule
        self.assertNotEqual(first, self.capture(self.obj))
        self.obj.appModule = NS(appName="example", appPath=fixture_exe("Portable"))
        self.obj.parent.appModule = self.obj.appModule
        self.assertIsNone(self.capture(self.obj))

    def test_absent_sibling_ids_not_duplicates_but_errors_fail_closed(self):
        # MSAA no longer trusts normalized NVDA sibling/ID getters; its v2
        # native-query equivalent is covered by the native bridge contracts.
        for backend in ("UIA",):
            for missing in ("",) if backend == "UIA" else (0, -1):
                target = Node(); sibling = Node(); sibling.parent = target.parent
                target.next = sibling
                if backend == "UIA":
                    sibling.UIAAutomationId = missing
                else:
                    for obj, identifier in ((target, 101), (target.parent, 201), (sibling, missing)):
                        obj.backend = backend; obj.IAccessibleChildID = 0; obj.windowControlID = identifier
                self.assertIsNotNone(self.capture(target), (backend, missing))
                if backend == "UIA": sibling.UIAAutomationId = target.UIAAutomationId
                else: sibling.windowControlID = target.windowControlID
                self.assertIsNone(self.capture(target))
                class Broken(Node):
                    @property
                    def UIAAutomationId(self): raise RuntimeError("provider failed")
                    @property
                    def windowControlID(self): raise RuntimeError("provider failed")
                sibling = Broken(); sibling.backend = backend; sibling.IAccessibleChildID = 0
                target.next = sibling
                self.assertIsNone(self.capture(target))

    def test_finalized_construction_identity(self):
        class NativeOverlay(baseObject.AutoPropertyObject):
            cachePropertiesByDefault = True
            _get_role = lambda self: "CHECKBOX"
            def initOverlayClass(obj):
                obj.windowClassName = "FinalClass"
                obj.UIAAutomationId = "final-id"
                obj.UIAFrameworkId = "Win32"
        saved = Node()
        saved.__class__ = type("Saved", (NativeOverlay, Node), {})
        NativeOverlay.initOverlayClass(saved)
        selector = self.capture(saved)
        self.lib.commit(selector, "Final label", True)
        runtime = Runtime(self.lib, capture=self.capture, safe=lambda: True)
        fresh = Node(); classes = [NativeOverlay, Node]
        old_mro = frozenset(type(fresh).__mro__)
        runtime.choose(fresh, classes)
        fresh.__class__ = type("Constructed", tuple(classes), {})
        # NVDAObjects.DynamicNVDAObjectType: assign class, then reversed MRO init.
        for cls in reversed(type(fresh).__mro__):
            if cls not in old_mro and (init := cls.__dict__.get("initOverlayClass")):
                init(fresh)
        self.assertEqual(fresh.name, "Final label")
        self.assertEqual(fresh._customLabels[1], selector)

    def test_first_save_failure_does_not_attach_or_invalidate(self):
        from _speech_core.custom_labels import editor
        runtime = Runtime(self.lib, capture=self.capture, safe=lambda: True)
        session = editor.EditSession(runtime, self.obj)
        before_class = type(self.obj); before_dict = self.obj.__dict__.copy()
        before_data = self.lib.data.copy(); before_index = self.lib.index.copy()
        with patch.object(editor, "speak_message"), patch("os.replace", side_effect=OSError("denied")):
            self.assertFalse(session.commit("Not saved"))
        self.assertIs(type(self.obj), before_class)
        self.assertEqual(self.obj.__dict__, before_dict)
        self.assertEqual(self.lib.data, before_data)
        self.assertEqual(self.lib.index, before_index)
        self.assertEqual(self.lib.apps, set())
        self.assertFalse(self.lib.path.exists())

    def test_draft_path_identity_is_preserved_readonly(self):
        import json
        selector = self.capture(self.obj)
        selector["app"] = "C:\\Example\\example.exe"
        text = json.dumps({"schema": 1, "enabled": True, "records": [{"selector": selector, "label": "Draft"}]})
        self.lib.path.write_text(text)
        library = Library(Path(self.temp.name))
        self.assertTrue(library.readonly)
        self.assertFalse(library.enabled)
        with self.assertRaises(ValueError): library.commit(None, None, False)
        self.assertEqual(self.lib.path.read_text(), text)

    def test_saved_but_attachment_failure_is_reported_as_saved(self):
        from _speech_core.custom_labels import editor
        runtime = Runtime(self.lib, capture=self.capture, safe=lambda: True)
        session = editor.EditSession(runtime, self.obj)
        with patch.object(editor, "speak_message") as say, patch.object(runtime, "attach_existing", side_effect=TypeError("class layout")):
            self.assertTrue(session.commit("Saved"))
        self.assertEqual(Library(Path(self.temp.name)).lookup(session.selector), "Saved")
        self.assertIn("saved", say.call_args.args[0])
        self.assertIn("Recreate", say.call_args.args[0])
        self.assertNotIsInstance(self.obj, NameOverlay)

    def test_name_getter_does_not_capture_or_read_parent(self):
        selector = self.capture(self.obj); self.lib.commit(selector, "Safe", True)
        runtime = Runtime(self.lib, capture=self.capture, safe=lambda: True)
        runtime.attach_existing(self.obj, selector)
        with patch.object(runtime, "capture", side_effect=AssertionError("getter capture")), patch.object(Node, "parent", property(lambda self: (_ for _ in ()).throw(AssertionError("parent read"))), create=True):
            self.assertEqual(self.obj.name, "Safe")

    def test_roundtrip_unicode_and_default_off(self):
        s = self.capture(self.obj)
        self.assertFalse(self.lib.enabled)
        self.lib.commit(s, "Réactualiser", True)
        other = Library(Path(self.temp.name))
        self.assertEqual(other.lookup(s), "Réactualiser")
        self.assertTrue(other.enabled)
    def test_wrong_identity(self):
        s = self.capture(self.obj)
        self.lib.commit(s, "Refresh", True)
        for key, val in (("UIAAutomationId", "other"), ("role", "CHECKBOX"), ("backend", "IAccessible")):
            o = Node(); setattr(o, key, val)
            candidate = self.capture(o)
            self.assertFalse(candidate and self.lib.lookup(candidate))
        o = Node(); o.appModule = NS(appName="other", appPath=fixture_exe("Example", "other"))
        self.assertIsNone(self.capture(o))  # parent app mismatch
        self.obj.parent.UIAAutomationId = "otherDialog"
        self.assertFalse(self.lib.lookup(self.capture(self.obj)))
    def test_process_handles_not_identity(self):
        first = self.capture(self.obj)
        self.obj.processID = 999; self.obj.windowHandle = 999
        self.assertEqual(first, self.capture(self.obj))
        self.assertNotIn("process", str(first).lower())
    def test_duplicate_missing_web_protected_fail_closed(self):
        duplicate = Node(); self.obj.next = duplicate
        self.assertIsNone(self.capture(self.obj))
        self.obj.next = None
        for key, value in (("UIAAutomationId", ""), ("UIAFrameworkId", "Chrome"), ("states", {"PROTECTED"}), ("backend", "web")):
            o = Node(); setattr(o, key, value)
            self.assertIsNone(self.capture(o))
    def test_atomic_failure_preserves_memory_and_disk(self):
        s = self.capture(self.obj); self.lib.commit(s, "Old", True)
        before = self.lib.path.read_bytes()
        with patch("os.replace", side_effect=OSError("denied")):
            with self.assertRaises(OSError): self.lib.commit(s, "New", False)
        self.assertEqual(self.lib.lookup(s), "Old")
        self.assertTrue(self.lib.enabled)
        self.assertEqual(self.lib.path.read_bytes(), before)
    def test_corrupt_and_future_preserved(self):
        for text in ("broken", '{"schema":999}', '{"schema":1,"enabled":false,"records":[{},{}]}'):
            self.lib.path.parent.mkdir(parents=True, exist_ok=True)
            self.lib.path.write_text(text)
            library = Library(Path(self.temp.name))
            with self.assertRaises(ValueError): library.commit(None, None, True)
            self.assertEqual(self.lib.path.read_text(), text)
    def test_fast_path(self):
        runtime = Runtime(self.lib, capture=self.capture, safe=lambda: True)
        with patch.object(runtime, "capture", side_effect=AssertionError("provider traversal")):
            classes = []; runtime.choose(self.obj, classes)
        self.assertEqual(classes, [])
    def test_existing_overlay_updates_without_cache_or_parent_reads(self):
        s = self.capture(self.obj); self.lib.commit(s, "Refresh", True)
        runtime = Runtime(self.lib, capture=self.capture, safe=lambda: True)
        class Native(baseObject.AutoPropertyObject):
            cachePropertiesByDefault = True
            states = set()
            _get_name = lambda self: self.native
        class Overlay(NameOverlay, Native): pass
        obj = Overlay(); obj.native = ""; obj._customLabels = (runtime, s)
        self.assertEqual(obj.name, "Refresh")
        self.lib.commit(s, "Reload", True)
        self.assertEqual(obj.name, "Reload")
        obj.native = "  "
        self.assertEqual(obj.name, "Reload")
        obj.native = " Native "
        self.assertEqual(obj.name, "Reload")
        self.lib.commit(s, None, True)
        self.assertEqual(obj.name, " Native ")
        self.lib.commit(s, "Again", False)
        obj.native = "Current native"
        self.assertEqual(obj.name, "Current native")
        self.lib.commit(s, "Again", True); runtime.close()
        self.assertEqual(obj.name, "Current native")

    def test_editor_save_remove_cancel_failure_and_lifetime(self):
        from _speech_core.custom_labels import editor
        runtime = Runtime(self.lib, capture=self.capture, safe=lambda: True)
        with patch.object(editor, "speak_message") as say:
            session = editor.EditSession(runtime, self.obj)
            # Cancel is no transaction.
            self.assertFalse(self.lib.path.exists())
            self.lib.commit(None, None, True)
            self.assertTrue(session.commit("Refresh"))
            self.assertEqual(self.obj.name, "Refresh")
            self.assertTrue(session.commit("Reload"))
            self.assertEqual(self.obj.name, "Reload")
            with patch("os.replace", side_effect=OSError("denied")):
                self.assertFalse(session.commit("Bad"))
            self.assertIn("could not be saved", say.call_args.args[0])
            self.assertEqual(self.obj.name, "Reload")
            self.assertTrue(session.commit(None, remove=True))
            self.assertEqual(self.obj.name, "")
            runtime.close()
            self.assertFalse(session.commit("stale"))
    def test_deferred_editor_captures_original_target_and_unload(self):
        from _speech_core.custom_labels import editor
        runtime = Runtime(self.lib, capture=self.capture, safe=lambda: True)
        callbacks = []
        plugin = NS(_customLabelRuntime=runtime, _outside_nvda_core=callbacks.append)
        editor.request_editor(plugin, self.obj)
        self.assertEqual(len(callbacks), 1)
        with patch.object(editor, "show_editor") as show:
            callbacks[0]()
            session = show.call_args.args[0]
            self.assertIs(session.target, self.obj)
        runtime.close()
        # Real show_editor must return before importing wx or opening anything.
        editor.show_editor(session)

    def test_deferred_editor_rechecks_target_before_constructing_dialog(self):
        from _speech_core.custom_labels import editor
        runtime = Runtime(self.lib, capture=self.capture, safe=lambda: True)
        callbacks = []
        plugin = NS(_customLabelRuntime=runtime, _outside_nvda_core=callbacks.append)
        editor.request_editor(plugin, self.obj)
        self.assertEqual(len(callbacks), 1)
        self.obj.states = {"PROTECTED"}
        with patch.object(editor, "speak_message") as say, patch.object(editor, "native_name") as native:
            callbacks.pop()()  # Real show_editor must stop before GUI construction.
            say.assert_called_once_with("This protected control cannot be labeled.")
            native.assert_not_called()
        self.assertFalse(self.lib.path.exists())

    def test_modal_inventories_focus_and_current_prefill(self):
        from unittest.mock import Mock
        from _speech_core.custom_labels import editor
        runtime = Runtime(self.lib, capture=self.capture, safe=lambda: True)
        callbacks = []
        plugin = NS(_customLabelRuntime=runtime, _outside_nvda_core=callbacks.append)
        self.obj.native = "Provider name"
        editor.request_editor(plugin, self.obj)
        self.lib.commit(self.capture(self.obj), "Current saved name", False)

        class Dialog:
            __init__ = Mock(return_value=None)
            SetSizerAndFit = Mock()
            FromDIP = staticmethod(lambda size: size)
            Bind = Mock()
            SetAcceleratorTable = Mock()
            Destroy = Mock()
            def ShowModal(self):
                self_test.assertIs(runtime.dialog, self)
                seen.append(self)

        self_test = self
        seen = []
        helper = Mock()
        helper.addItem.side_effect = lambda item: item
        buttons = {}
        def button(*args, **kwargs):
            return buttons.setdefault(kwargs["label"], Mock())
        wx = NS(TE_READONLY=32, TE_MULTILINE=64, NewIdRef=lambda: 42, ACCEL_ALT=1, EVT_MENU=5, EVT_CLOSE=6, AcceleratorTable=Mock(),
                Dialog=Dialog, VERTICAL=1, ALL=2, EXPAND=4, LEFT=8, RIGHT=16,
                ID_SAVE=1, ID_CANCEL=2, EVT_BUTTON=3, BoxSizer=Mock(),
                CheckBox=Mock(), StaticText=Mock(), TextCtrl=Mock(),
                StdDialogButtonSizer=Mock(), Button=Mock(side_effect=button))
        gui_helper = NS(BoxSizerHelper=Mock(return_value=helper))
        gui = NS(mainFrame=Mock(), guiHelper=gui_helper)
        with patch.dict(sys.modules, {"wx": wx, "gui": gui, "gui.guiHelper": gui_helper}):
            callbacks.pop()()
            helper.addLabeledControl.assert_called_with("&Custom name:", wx.TextCtrl, value="Current saved name")
            helper.addLabeledControl.return_value.SetFocus.assert_called_once_with()
            helper.addLabeledControl.return_value.SelectAll.assert_called_once_with()
            wx.CheckBox.assert_not_called()
            self.assertEqual([call.kwargs["label"] for call in wx.Button.call_args_list],
                             ["Su&ggest name", "&Save", "Cancel", "&Remove custom label"])
            # Manual suggestion remains reachable even with a saved name.
            buttons["Su&ggest name"].Enable.assert_called_once_with(True)
            buttons["Su&ggest name"].SetDefault.assert_not_called()
            buttons["&Save"].SetDefault.assert_called_once_with()
            self.assertEqual(helper.addLabeledControl.call_count, 2)
            buttons["&Remove custom label"].Enable.assert_called_once_with(True)
        self.assertEqual(len(seen), 1)
        self.assertIsNone(runtime.dialog)
        self.assertEqual(self.lib.lookup(self.capture(self.obj)), "Current saved name")
        self.assertFalse(self.lib.enabled)

    def test_changed_identity_at_save_is_rejected(self):
        from _speech_core.custom_labels import editor
        runtime = Runtime(self.lib, capture=self.capture, safe=lambda: True)
        session = editor.EditSession(runtime, self.obj)
        self.obj.native = "Private provider text"
        self.obj.UIAAutomationId = "changed"
        with patch.object(editor, "speak_message") as say:
            self.assertFalse(session.commit("Wrong"))
            say.assert_called_once_with("The captured control can no longer be identified safely.")
        self.assertFalse(self.lib.path.exists())

    def test_request_rejections_are_read_only_and_never_queue(self):
        from _speech_core.custom_labels import editor
        runtime = Runtime(self.lib, capture=self.capture, safe=lambda: True)
        callbacks = []
        plugin = NS(_customLabelRuntime=runtime, _outside_nvda_core=callbacks.append)
        self.obj.native = "Private provider text"
        self.obj.UIAAutomationId = ""
        for target, protected, safe, expected in (
            (None, False, True, "There is no control to label."),
            (self.obj, True, True, "This protected control cannot be labeled."),
            (self.obj, False, False, "Custom Labels is unavailable in this context."),
        ):
            with self.subTest(expected=expected), patch.object(editor, "speak_message") as say, \
                    patch.object(runtime, "safe", return_value=safe), patch.object(runtime, "capture") as identify, \
                    patch.object(editor, "native_name", wraps=editor.native_name) as native:
                self.obj.states = {"PROTECTED"} if protected else set()
                editor.request_editor(plugin, target)
                say.assert_called_once_with(expected)
                identify.assert_not_called()
                self.assertEqual(native.call_count, int(target is not None and not protected and safe))
                self.assertEqual(callbacks, [])
        with patch.object(editor, "speak_message") as say:
            editor.request_editor(plugin, self.obj)
            say.assert_called_once_with("ClassicSpeech can't reliably find this control again. No label was saved.")
        self.assertEqual(callbacks, [])
        self.assertFalse(self.lib.path.exists())

    def test_named_request_prefills_and_can_override_even_if_native_changes_before_save(self):
        from _speech_core.custom_labels import editor
        runtime = Runtime(self.lib, capture=self.capture, safe=lambda: True)
        callbacks = []
        plugin = NS(_customLabelRuntime=runtime, _outside_nvda_core=callbacks.append)
        self.obj.native = "Provider name"
        with patch.object(editor, "speak_message") as say, patch.object(editor, "show_editor") as show:
            editor.request_editor(plugin, self.obj)
            say.assert_not_called()
            self.assertFalse(self.lib.path.exists())
            self.assertEqual(len(callbacks), 1)
            callbacks.pop()()
            session = show.call_args.args[0]
            self.assertTrue(session.prepare())
            self.assertEqual(session.prefill, "Provider name")
            self.obj.native = "Current provider name"
            self.assertTrue(session.commit("Useful name"))
            self.assertFalse(self.lib.enabled)
            self.assertEqual(self.obj.name, "Current provider name")
            self.assertEqual(editor.EditSession(runtime, self.obj).prefill, "Useful name")
            self.lib.commit(None, None, True)
            self.assertEqual(self.obj.name, "Useful name")
            self.assertTrue(session.commit(None, remove=True))
            self.assertEqual(self.obj.name, "Current provider name")

    def test_saving_blank_or_whitespace_removes_override(self):
        from _speech_core.custom_labels import editor
        runtime = Runtime(self.lib, capture=self.capture, safe=lambda: True)
        self.obj.native = "Native name"
        with patch.object(editor, "speak_message") as say:
            for text in ("", " \t "):
                with self.subTest(text=text):
                    self.lib.commit(None, None, True)
                    session = editor.EditSession(runtime, self.obj)
                    self.assertTrue(session.commit("Override"))
                    self.assertEqual(self.obj.name, "Override")
                    self.obj.native = "Current native name"
                    self.assertTrue(session.commit(text))
                    say.assert_called_with("Custom label removed.")
                    self.assertEqual(self.obj.name, "Current native name")
                    self.assertEqual(Library(self.lib.path.parent).lookup(session.selector), "")
                    self.assertTrue(self.lib.enabled)

    def test_saving_blank_without_override_does_not_write(self):
        from _speech_core.custom_labels import editor
        runtime = Runtime(self.lib, capture=self.capture, safe=lambda: True)
        with patch.object(editor, "speak_message") as say:
            self.assertTrue(editor.EditSession(runtime, self.obj).commit(""))
            say.assert_called_once_with("No custom label to remove.")
        self.assertFalse(self.lib.path.exists())

    def test_native_provider_failure_does_not_queue_or_write(self):
        from _speech_core.custom_labels import editor
        runtime = Runtime(self.lib, capture=self.capture, safe=lambda: True)
        callbacks = []
        plugin = NS(_customLabelRuntime=runtime, _outside_nvda_core=callbacks.append)
        session = editor.EditSession(runtime, self.obj)
        with patch.object(editor, "speak_message") as say, patch.object(editor, "native_name", side_effect=ProviderError("private")):
            editor.request_editor(plugin, self.obj)
            say.assert_called_once_with("This control cannot be labeled safely.")
            self.assertFalse(session.commit("Wrong"))
        self.assertEqual(callbacks, [])
        self.assertFalse(self.lib.path.exists())

    def test_control_save_preserves_latest_enable_and_rejects_stale_record(self):
        from _speech_core.custom_labels import editor
        runtime = Runtime(self.lib, capture=self.capture, safe=lambda: True)
        selector = self.capture(self.obj)
        self.lib.commit(selector, "Stored", True)
        session = editor.EditSession(runtime, self.obj)
        self.assertEqual(session.label, "Stored")
        self.lib.commit(None, None, False)
        with patch.object(editor, "speak_message") as say:
            self.assertTrue(session.commit("Edited"))
            self.assertFalse(self.lib.enabled)
            self.assertEqual(self.lib.lookup(selector), "Edited")
            stale = editor.EditSession(runtime, self.obj)
            self.lib.commit(selector, "Current", True)
            before = self.lib.path.read_bytes()
            self.assertFalse(stale.commit(None, remove=True))
            say.assert_called_with("The saved custom name changed. Reopen the editor to try again.")
            self.assertEqual(self.lib.path.read_bytes(), before)

    def test_protected_target_at_save_is_not_read_or_written(self):
        from _speech_core.custom_labels import editor
        runtime = Runtime(self.lib, capture=self.capture, safe=lambda: True)
        session = editor.EditSession(runtime, self.obj)
        self.obj.states = {"PROTECTED"}
        with patch.object(editor, "speak_message") as say, patch.object(editor, "native_name") as native:
            self.assertFalse(session.commit("Private"))
            say.assert_called_once_with("This protected control cannot be labeled.")
            native.assert_not_called()
        self.assertFalse(self.lib.path.exists())
    def test_choose_and_reentrant_capture(self):
        s = self.capture(self.obj); self.lib.commit(s, "Refresh", True)
        runtime = Runtime(self.lib, capture=self.capture, safe=lambda: True)
        classes = [Node]; runtime.choose(self.obj, classes)
        self.assertIs(classes[0], NameOverlay)
        self.obj.__class__ = type("Dynamic", tuple(classes), {})
        NameOverlay.initOverlayClass(self.obj)
        self.assertEqual(self.obj.name, "Refresh")
        def reentrant(obj):
            nested = []; runtime.choose(obj, nested)
            self.assertEqual(nested, [])
            return s
        runtime._capture = reentrant
        self.assertEqual(runtime.capture(self.obj), s)
    def test_duplicate_canonical_selectors_readonly(self):
        import json
        s = self.capture(self.obj)
        self.lib.path.parent.mkdir(parents=True, exist_ok=True)
        record = {"selector": s, "label": "One"}
        self.lib.path.write_text(json.dumps({"schema":1, "enabled":True, "records":[record, record]}))
        self.assertTrue(Library(Path(self.temp.name)).readonly)
    def test_no_default_gestures_and_exact_script_target_dispatch(self):
        import ast
        tree = ast.parse((ROOT / "classicSpeech.py").read_text(encoding="utf-8"))
        scripts = {n.name:n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
        for name, getter in (("labelFocusedControl", "getFocusObject"), ("labelNavigatorObject", "getNavigatorObject")):
            fn = scripts["script_" + name]
            self.assertIn(getter, ast.unparse(fn))
            self.assertNotIn("gesture=", ast.unparse(fn))
        self.assertNotIn("onClassicSpeechCustomLabelsMenu", scripts)

    def test_reset_and_uninstall_data_cleanup_preserves_library(self):
        from _speech_core import nvda_settings_backup as backup
        root = Path(self.temp.name) / "ClassicSpeech"
        labels = root / "Labels"; labels.mkdir(parents=True)
        (labels / "library.json").write_text("personal")
        (root / "settings.ini").write_text("setting")
        with patch.object(backup, "data_folder", return_value=str(root)), patch.object(backup, "_may_write_files", return_value=True):
            self.assertIsNone(backup.remove_classic_speech_data({}))
        self.assertEqual((labels / "library.json").read_text(), "personal")
        self.assertFalse((root / "settings.ini").exists())

    def test_win32_native_control_identity_and_virtual_child_rejection(self):
        self.obj.backend = "IAccessible"
        self.obj.IAccessibleChildID = 0
        self.obj.windowControlID = 101
        self.obj.parent.backend = "IAccessible"
        self.obj.parent.IAccessibleChildID = 0
        self.obj.parent.windowControlID = 201
        # Unreleased v1 MSAA records stay readable/preserved, but production
        # capture never reuses their weaker normalized-dialog selector.
        self.assertIsNone(self.capture(self.obj))
        s = {"version": 1, "app": "example|example product", "backend": "IAccessible",
             "role": "BUTTON", "id": "101", "class": "DesktopDialog",
             "container": {"id": "201", "class": "SettingsDialog", "role": "DIALOG"}}
        self.lib.commit(s, "Native refresh", True)
        self.assertEqual(Library(Path(self.temp.name)).lookup(s), "Native refresh")
        self.obj.IAccessibleChildID = 2
        self.assertIsNone(self.capture(self.obj))
        self.obj.IAccessibleChildID = 0; self.obj.parent.windowControlID = 0
        self.assertIsNone(self.capture(self.obj))
    def test_provider_error_secure_host_and_other_app_fast_path(self):
        runtime = Runtime(self.lib, capture=self.capture, safe=lambda: False)
        from _speech_core.custom_labels import editor
        with self.assertRaisesRegex(editor.Ineligible, "unavailable"):
            editor.EditSession(runtime, self.obj)
        self.assertFalse(self.lib.path.exists())
        self.obj.appModule = NS(appName="runtimebroker", appPath=fixture_exe("Example", "runtimebroker"))
        self.assertIsNone(self.capture(self.obj))
        self.obj = Node(); s = self.capture(self.obj); self.lib.commit(s, "Refresh", True)
        self.obj.appModule = NS(appName="different", appPath=fixture_exe("Example", "different"))
        with patch.object(runtime, "capture", side_effect=AssertionError("no traversal")):
            classes=[]; runtime.choose(self.obj, classes)
        self.assertEqual(classes, [])
        self.obj = Node(); self.obj.parent = object()
        self.assertIsNone(self.capture(self.obj))
    def test_disk_policy_prevents_editor_write(self):
        from _speech_core.custom_labels import editor
        runtime = Runtime(self.lib, capture=self.capture, safe=lambda: True, can_write=lambda: False)
        with patch.object(editor, "speak_message") as say:
            self.assertFalse(editor.EditSession(runtime, self.obj).commit("Override"))
            say.assert_called_once_with("Custom Labels cannot be saved while NVDA disk writes are disabled.")
        self.assertFalse(self.lib.path.exists())

if __name__ == "__main__": unittest.main()