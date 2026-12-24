"""Production bridge contracts; --native adds hidden external-provider replay.

Uses real NVDA AutoPropertyType, not a running NVDA instance.
"""
from pathlib import Path
from types import SimpleNamespace as NS
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
import classic_speech_custom_labels_harness as baseline
from _speech_core.custom_labels.model import capture
from _speech_core.custom_labels.store import Library
from _speech_core.custom_labels.runtime import Runtime, NameOverlay

NATIVE = "--native" in sys.argv
if NATIVE:
    sys.argv.remove("--native")


def runner():
    spec = importlib.util.spec_from_file_location("native_fixture", ROOT / "scripts/custom_labels_test_app/fixture.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ProviderNode(baseline.baseObject.AutoPropertyObject):
    _cache_name = False
    _get_name = lambda self: self.native
    backend = "IAccessible"
    IAccessibleChildID = 0
    states = set()


def provider_node(row, app, pid):
    obj = ProviderNode()
    obj.native = row["name"]
    obj.role = {43: "BUTTON", 44: "CHECKBOX", 62: "SPLITBUTTON"}.get(row["role"], "GROUPING")
    obj.states = {"CHECKED"} if row["state"] & 16 else set()
    obj.windowHandle = row["hwnd"]
    # Probe requested OBJID_CLIENT / CHILDID_SELF on this exact native HWND.
    obj.event_windowHandle = row["hwnd"]
    obj.event_objectID = -4
    obj.event_childID = 0
    obj.processID = pid
    obj.windowControlID = row["id"]
    obj.windowClassName = row["class"]
    obj.appModule = app
    return obj


class FakeQueries:
    """Pure injected native contract, never presented as external evidence."""
    def __init__(self):
        self.rows = {1: ("FormClass", 0, 0, 42, False),
                     2: ("GroupClass", 100, 1, 42, True),
                     3: ("ButtonClass", 101, 2, 42, True),
                     4: ("StaticClass", 0, 2, 42, True)}
        self.children = {1: [2], 2: [3, 4]}
    def read(self, hwnd): return self.rows[hwnd]
    def first(self, hwnd): return next(iter(self.children.get(hwnd, [])), 0)
    def next(self, hwnd):
        siblings = self.children[self.rows[hwnd][2]]
        index = siblings.index(hwnd) + 1
        return siblings[index] if index < len(siblings) else 0


class NativeContracts(unittest.TestCase):
    def setUp(self):
        self.q = FakeQueries()
        self.obj = provider_node({"name": "", "role": 43, "state": 0,
                                 "hwnd": 3, "id": 101, "class": "ButtonClass"},
                                NS(appName="example", appPath=str(ROOT / "example.exe"), productName="Example Product"), 42)
    def capture(self):
        return capture(self.obj, backend=lambda o: "IAccessible", safe=lambda: True, native_queries=self.q)
    def change(self, hwnd, index, value):
        row = list(self.q.rows[hwnd]); row[index] = value; self.q.rows[hwnd] = tuple(row)
    def test_edit_identity_requires_unprotected_native_client(self):
        from unittest.mock import patch
        self.obj.role = "EDITABLETEXT"
        ole = NS(ROLE_SYSTEM_TEXT=42, STATE_SYSTEM_PROTECTED=0x20000000)
        with patch.dict(sys.modules, {"oleacc": ole}):
            for role, state, allowed in ((42, 0, True), (42, 0x20000000, False), (43, 0, False), (42, None, False)):
                self.obj.IAccessibleObject = NS(accRole=lambda _: role, accState=lambda _: state)
                self.assertEqual(bool(self.capture()), allowed)

    def test_positional_guards_move_reorder_overlap_and_weak_parent(self):
        from _speech_core.custom_labels.position import identify
        from _speech_core.custom_labels.model import validate_selector
        q = self.q
        self.obj.windowClassName = "Button"
        q.rows[3] = q.rows[4] = ("Button", 101, 2, 42, True)
        rects = {2: (100, 100, 300, 80), 3: (110, 110, 80, 25), 4: (210, 110, 80, 25)}
        q.bounds = rects.__getitem__
        def read():
            return identify(self.obj, "example|example product", q)
        self.assertIsNone(self.capture())
        first = read()
        self.assertEqual(first["slot"], 1)
        self.assertEqual(validate_selector(first), first)
        with self.assertRaises(ValueError):
            validate_selector(dict(first, slot=0))
        for key, (x, y, w, h) in rects.copy().items():
            rects[key] = x + 75, y - 25, w, h
        self.assertEqual(read(), first)
        q.children[2].reverse()
        self.assertNotEqual(read(), first)
        q.children[2].reverse()
        rects[3], rects[4] = rects[4], rects[3]
        self.assertNotEqual(read(), first)
        rects[2] = (175, 75, 350, 80)
        self.assertNotEqual(read(), first)
        previous = rects[4]
        rects[4] = rects[3]
        with self.assertRaises(ValueError):
            read()
        rects[4] = previous
        self.change(2, 1, 0)
        with self.assertRaises(ValueError):
            read()

    def test_zero_root_group_path_and_no_normalized_relations(self):
        class NoRelations(ProviderNode):
            @property
            def parent(self): raise AssertionError("normalized parent")
            @property
            def firstChild(self): raise AssertionError("normalized firstChild")
            @property
            def next(self): raise AssertionError("normalized next")
        self.obj.__class__ = NoRelations
        selector = self.capture()
        self.assertEqual(selector["version"], 2)
        self.assertEqual(selector["path"], [{"class": "FormClass"}, {"id": "100", "class": "GroupClass"}])
        from _speech_core.custom_labels.model import validate_selector
        self.assertEqual(validate_selector(selector), selector)
    def test_missing_intermediate_target_and_wrong_process(self):
        for hwnd, index, value in ((2, 1, 0), (3, 1, 0), (2, 3, 43), (1, 0, "Chrome_WidgetWin"),
                                   (1, 2, 8), (3, 0, "OtherClass"), (3, 2, 0)):
            before = self.q.rows[hwnd]
            self.change(hwnd, index, value)
            self.assertIsNone(self.capture(), (hwnd, index, value))
            self.q.rows[hwnd] = before
    def test_duplicate_target_and_container_identifiers(self):
        self.q.rows[4] = ("StaticClass", 101, 2, 42, True)
        self.assertIsNone(self.capture())
        self.q.rows[4] = ("StaticClass", -1, 2, 42, True)
        self.assertIsNotNone(self.capture())
        self.q.rows[5] = ("OtherGroup", 100, 1, 42, True)
        self.q.children[1].append(5)
        self.assertIsNone(self.capture())
    def test_absent_membership_cycle_and_bound(self):
        self.q.children[2] = [4]
        self.assertIsNone(self.capture())
        self.q.children[2] = [3, 4]
        self.q.next = lambda hwnd: hwnd
        self.assertIsNone(self.capture())
        self.q = FakeQueries()
        for hwnd in range(5, 70):
            self.q.rows[hwnd] = ("Static", 0, 2, 42, True)
            self.q.children[2].append(hwnd)
        self.assertIsNone(self.capture())
    def test_virtual_or_unproven_event_origin(self):
        for key, value in (("IAccessibleChildID", 1), ("event_objectID", 0),
                           ("event_childID", 2), ("event_windowHandle", 9)):
            before = getattr(self.obj, key)
            setattr(self.obj, key, value)
            self.assertIsNone(self.capture())
            setattr(self.obj, key, before)
    def test_query_errors_and_context_mutation(self):
        original = self.q.read
        self.q.read = lambda hwnd: (_ for _ in ()).throw(OSError("query failed"))
        self.assertIsNone(self.capture())
        counts = {}
        def mutate(hwnd):
            counts[hwnd] = counts.get(hwnd, 0) + 1
            row = original(hwnd)
            return ("Changed", *row[1:]) if hwnd == 1 and counts[hwnd] > 1 else row
        self.q.read = mutate
        self.assertIsNone(self.capture())
    def test_depth_and_invalid_selector_validation(self):
        self.q.rows[1] = ("Middle", 90, 5, 42, True)
        for hwnd in range(5, 14):
            self.q.rows[hwnd] = ("Middle", hwnd, hwnd + 1, 42, True)
        self.assertIsNone(self.capture())
        self.q = FakeQueries()
        from _speech_core.custom_labels.model import validate_selector
        selector = self.capture()
        for key, value in (("path", []), ("id", "0"), ("id", "0101"),
                           ("path", [{"class": "FormClass", "hwnd": 1}]), ("backend", "UIA")):
            invalid = dict(selector); invalid[key] = value
            with self.assertRaises(ValueError): validate_selector(invalid)
    def test_name_lookup_never_queries_native_context(self):
        scratch = runner().SCRATCH if sys.platform == "win32" else None
        with tempfile.TemporaryDirectory(dir=scratch) as directory:
            lib = Library(directory); selector = self.capture(); lib.commit(selector, "Unicode ✓", True)
            runtime = Runtime(lib, capture=lambda o: self.capture(), safe=lambda: True)
            runtime.attach_existing(self.obj, selector)
            self.q.read = lambda hwnd: (_ for _ in ()).throw(AssertionError("getter traversal"))
            self.assertEqual(self.obj.name, "Unicode ✓")


class BridgeContracts(unittest.TestCase):
    @unittest.skipUnless(NATIVE and sys.platform == "win32", "Use --native on Windows for the external WPF provider")
    def test_external_uia_explicit_relation(self):
        import ctypes
        from ctypes import wintypes as w

        fixture = runner()
        user = ctypes.WinDLL("user32", use_last_error=True)
        user.GetForegroundWindow.restype = w.HWND
        user.GetWindowRect.argtypes = (w.HWND, ctypes.POINTER(w.RECT))
        foreground = user.GetForegroundWindow()
        with tempfile.TemporaryDirectory(prefix="smart-labels-uia-", dir=fixture.SCRATCH) as temp:
            work = Path(temp)
            ready, exe = work / "ready", work / "UiaFixture.exe"
            wpf = fixture.CSC.parent / "WPF"
            refs = [f"/reference:{wpf / (name + '.dll')}" for name in
                    ("WindowsBase", "PresentationCore", "PresentationFramework", "UIAutomationTypes", "UIAutomationProvider")]
            subprocess.run([str(fixture.CSC), "/nologo", "/target:winexe", "/reference:System.Xaml.dll", *refs, f"/out:{exe}",
                            str(fixture.HERE / "UiaFixture.cs")], check=True, timeout=30)
            for reopen in (False, True):
                ready.unlink(missing_ok=True)
                proc = subprocess.Popen([str(exe), str(ready)], creationflags=subprocess.CREATE_NO_WINDOW)
                try:
                    fixture.await_condition(lambda: ready.exists() and ready.stat().st_size > 0)
                    hwnd = int(ready.read_text())
                    rect = w.RECT()
                    self.assertTrue(user.GetWindowRect(hwnd, ctypes.byref(rect)))
                    self.assertLessEqual(rect.right, user.GetSystemMetrics(76))  # SM_XVIRTUALSCREEN
                    self.assertEqual(user.GetForegroundWindow(), foreground)
                    self._exercise_uia_relation(proc.pid, hwnd, work, exe, reopen)
                finally:
                    if proc.poll() is None:
                        proc.terminate()
                    proc.wait(timeout=5)
                    self.assertEqual(user.GetForegroundWindow(), foreground)

    def _nested_button(self, find, obj, work, reopen, client, walker, cache):
        from unittest.mock import patch
        from _speech_core.custom_labels import editor
        button = find("home-action")
        self.assertEqual(button.CurrentName, "")
        parent = walker.GetParentElementBuildCache(button, cache)
        self.assertTrue(client.CompareElements(parent, find("tools")))
        node = ProviderNode()
        node.__dict__.update(vars(obj))
        node.treeInterceptor = None
        node.backend, node.UIAElement, node.native = "UIA", button, button.CurrentName
        node.parent = NS(role="GROUPING", backend="UIA", UIAElement=parent)
        node.appModule = NS(**dict(vars(obj.appModule), productName=None))
        node.windowClassName = f"HwndWrapper[fixture;;{obj.processID}]"
        lib = Library(work / "nested")
        runtime = Runtime(lib, capture=lambda o: capture(o, backend=lambda x: x.backend, safe=lambda: True), safe=lambda: True)
        if not reopen:
            lib.commit(None, None, True)
        with patch.object(editor, "speak_message"):
            session = editor.EditSession(runtime, node)
            self.assertEqual([p["id"] for p in session.selector["path"]], ["relation-dialog", "tools"])
            if reopen:
                self.assertEqual(session.label, "Home")
                classes = []
                runtime.choose(node, classes)
                self.assertTrue(classes)
                node.__class__ = type("NestedOverlay", (*classes, ProviderNode), {})
                node.initOverlayClass()
            else:
                self.assertTrue(session.commit("Home"))
            self.assertEqual(node.name, "Home")
            self.assertNotIn(str(work.name), lib.path.read_text(encoding="utf-8"))
            print("Nested WPF button:", "reopened" if reopen else "saved", node.name)

    def _exercise_uia_relation(self, pid, hwnd, work, exe, reopen):
        from unittest.mock import patch
        import comtypes.client as com
        from _speech_core.custom_labels import editor, suggestions
        from _speech_core.custom_labels.suggestion_providers import UIAReader

        with patch.object(com, "gen_dir", None):
            u = com.GetModule("UIAutomationCore.dll")
            client = com.CreateObject(u.CUIAutomation, interface=u.IUIAutomation)
            walker = client.RawViewWalker
            cache = client.CreateCacheRequest()
            cache.AddProperty(u.UIA_NativeWindowHandlePropertyId)
            handler = NS(clientObject=client, baseTreeWalker=walker, baseCacheRequest=cache,
                         reservedNotSupportedValue=client.ReservedNotSupportedValue)
            root = client.ElementFromHandle(hwnd)

            def find(identifier):
                condition = client.CreatePropertyCondition(u.UIA_AutomationIdPropertyId, identifier)
                element = root.FindFirst(u.TreeScope_Descendants, condition)
                self.assertTrue(element, identifier)
                return element

            button, label = find("relation-target"), find("relation-label")
            parent = walker.GetParentElementBuildCache(button, cache)
            self.assertTrue(client.CompareElements(parent, root))
            self.assertEqual(button.CurrentControlType, u.UIA_ButtonControlTypeId)
            self.assertEqual(button.CurrentName, "")
            self.assertEqual(button.CurrentProcessId, pid)
            self.assertEqual(button.CurrentFrameworkId, "WPF")
            self.assertEqual(label.CurrentControlType, u.UIA_TextControlTypeId)
            self.assertEqual(label.CurrentName, "Explicit task label")
            self.assertEqual(label.CurrentProcessId, pid)
            self.assertFalse(button.CurrentIsOffscreen)
            self.assertFalse(label.CurrentIsOffscreen)
            app = NS(appName=exe.stem, appPath=str(exe), productName="UIA relation fixture")
            obj = NS(UIAElement=button, backend="UIA", processID=pid, windowHandle=hwnd,
                     UIAFrameworkId=button.CurrentFrameworkId, windowClassName=root.CurrentClassName,
                     role="BUTTON", states=set(), appModule=app, _get_name=lambda: button.CurrentName,
                     parent=NS(UIAElement=parent, backend="UIA", role="DIALOG", appModule=app,
                               windowClassName=parent.CurrentClassName))
            # Real COM, in-memory stand-in for NVDA's running UIAHandler.
            with patch.object(u, "handler", handler, create=True), patch.dict(sys.modules, {"UIAHandler": u}):
                lib = Library(work / "labels")
                runtime = Runtime(lib, capture=lambda o: capture(o, backend=lambda x: x.backend, safe=lambda: True), safe=lambda: True)
                self._nested_button(find, obj, work, reopen, client, walker, cache)
                session = editor.EditSession(runtime, obj)
                runtime.dialog = dialog = object()
                reader = UIAReader(obj)
                self.assertTrue(client.CompareElements(reader.relation(button), label))
                self.assertIsNone(suggestions._pair(reader.rect(button), reader.rect(label)))
                with patch.object(UIAReader, "first", side_effect=AssertionError("Do not scan geometric clues")) as first:
                    self.assertEqual(session.suggest(dialog), "Explicit task label")
                    first.assert_not_called()
                saved = Library(work / "persisted-edits")
                saved_runtime = Runtime(saved, capture=runtime.capture, safe=lambda: True)
                for key in ("single", "multi", "protected"):
                    field = find(key)
                    self.assertEqual(field.CurrentControlType, u.UIA_EditControlTypeId)
                    self.assertEqual(bool(field.CurrentIsPassword), key == "protected")
                    self.assertEqual(field.CurrentName, "")
                    control = NS(**dict(vars(obj), UIAElement=field, role="EDITABLETEXT",
                                        _get_name=lambda: field.CurrentName))
                    from _speech_core.custom_labels.arrivals import Arrivals
                    from _speech_core.custom_labels.automatic import Options
                    from _speech_core.custom_labels import arrival_provider
                    from time import monotonic
                    control.treeInterceptor = None
                    control._speakObjectPropertiesCache = dict(name="", role="EDITABLETEXT", states=set())
                    module = NS(getObjectSpeech=lambda *a: ["edit", "blank"])
                    options = Options(focus=True, notify=True)
                    transient = Library(work / "automatic")
                    transient.commit_batch(True, {}, automatic=options)
                    arrivals = Arrivals(Runtime(transient, safe=lambda: True))
                    arrivals.install(module)
                    api = NS(getFocusObject=lambda: control)
                    try:
                        cache.AddProperty(u.UIA_FrameworkIdPropertyId)
                        cache.AddProperty(u.UIA_ControlTypePropertyId)
                        control.UIAElement = field.BuildUpdatedCache(cache)
                        with patch.dict(sys.modules, {"api": api, "speech": NS()}), patch.object(arrival_provider, "backend_name", return_value="UIA"):
                            start = monotonic()
                            output = module.getObjectSpeech(control, NS(name="FOCUS"))
                            print("Automatic UIA", key, output, round((monotonic()-start)*1000, 1), "ms", flush=True)
                            expected = ["edit", "blank"]
                            if key != "protected":
                                expected.append(key + " caption detected")
                            self.assertEqual(output, expected)
                    finally:
                        arrivals.close()
                    if key == "protected":
                        with self.assertRaises(editor.Ineligible):
                            editor.EditSession(runtime, control)
                    else:
                        request = editor.EditSession(runtime, control)
                        self.assertEqual(request.suggest(dialog), key + " caption")
                        # Real provider and disk; only the stand-in object's overlay attachment is replaced.
                        persistent = editor.EditSession(saved_runtime, control)
                        if reopen:
                            self.assertEqual(persistent.prefill, key + " saved")
                            self.assertTrue(persistent.can_suggest)
                            saved_runtime.dialog = dialog
                            self.assertEqual(persistent.suggest(dialog), key + " caption")
                            self.assertEqual(saved.lookup(persistent.selector), key + " saved")
                        else:
                            with patch.object(saved_runtime, "attach_existing"), patch.object(editor, "speak_message") as say:
                                self.assertTrue(persistent.commit(key + " saved"))
                                say.assert_called_once_with("Custom Labels saved.")
                        self.assertNotIn("not a caption", saved.path.read_text(encoding="utf-8"))
                self.assertFalse(lib.path.exists())
            print("UIA WPF: single and multiline captions, password refused", flush=True)
            print("UIA WPF: Name empty, real same-parent LabeledBy -> 'Explicit task label'; no geometry bypass, sibling scan or save", flush=True)

    def test_grouped_native_provider_capture(self):
        # Deliberately actual external rows: this is RED before native expansion.
        if not NATIVE or sys.platform != "win32":
            self.skipTest("Use --native on Windows for actual HWND/provider capture")
        self.native_connection()

    def qualify_suggestions(self, rows, find, capture_actual, work):
        from unittest.mock import patch
        from _speech_core.custom_labels import editor, suggestions
        from _speech_core.custom_labels.suggestion_providers import MSAAReader
        import comtypes.client

        # Load NVDA's real oleacc helpers and the system typelib. This reference
        # checkout lacks the generated IA2 typelib, which this fixture never uses.
        reference = str(baseline.master / "source")
        ia2 = NS(IAccessible2=type("NotUsedByWinForms", (), {}))
        with patch.object(sys, "path", [reference, *sys.path]), patch.object(comtypes.client, "gen_dir", None):
            comtypes.client.GetModule("oleacc.dll")
            # Importing all of winUser starts NVDA's global state on older test
            # interpreters. oleacc only needs these two Win32 message constants.
            win_user = NS(WM_GETOBJECT=0x003D, SMTO_ABORTIFHUNG=0x0002)
            with patch.dict(sys.modules, {"comInterfaces.IAccessible2Lib": ia2, "winUser": win_user}):
                import oleacc
                lib = Library(work / "suggestion-labels")
                runtime = Runtime(lib, capture=capture_actual, safe=lambda: True)
                # Exercise native role/state filters using real oleacc constants and
                # a synthetic client. Never substitute a value for a caption.
                target = find(100, 101)
                target.IAccessibleObject = oleacc.AccessibleObjectFromWindow(target.windowHandle, -4)
                probe = MSAAReader(target)
                probe.visible = lambda hwnd: True
                for role in (oleacc.ROLE_SYSTEM_TEXT, oleacc.ROLE_SYSTEM_COMBOBOX, oleacc.ROLE_SYSTEM_LIST,
                             oleacc.ROLE_SYSTEM_OUTLINE, oleacc.ROLE_SYSTEM_SLIDER, oleacc.ROLE_SYSTEM_SPINBUTTON,
                             oleacc.ROLE_SYSTEM_PROGRESSBAR, oleacc.ROLE_SYSTEM_PAGETABLIST):
                    for state in (0, oleacc.STATE_SYSTEM_PROTECTED):
                        client = NS(accRole=lambda _: role, accState=lambda _: state, accName=lambda _: "")
                        probe.client = lambda hwnd: client
                        self.assertEqual(probe.target_ok(probe.target), state == 0)
                self.exercise_positions(work, rows, find, capture_actual, oleacc)
                actual = []
                for parent, identifier, expected in ((100, 101, "Start task"), (100, 102, "Enable alerts"),
                                                     (100, 106, "More tasks"), (100, 107, None),
                                                     (200, 101, "Stop task"), (200, 103, None), (200, 104, None)):
                    with self.subTest(suggestion=(parent, identifier)):
                        obj = find(parent, identifier)
                        obj.IAccessibleObject = oleacc.AccessibleObjectFromWindow(obj.windowHandle, -4)
                        session = editor.EditSession(runtime, obj)
                        runtime.dialog = dialog = object()
                        self.assertIsNone(session.suggest(dialog), "A truly hidden control must abstain")

                        def hidden_geometry_replay(target, backend, manual_name):
                            self.assertEqual(backend, "IAccessible")
                            reader = MSAAReader(target)
                            reader.manual_name = manual_name
                            # Bypass *only* HWND visibility in this pass. COM
                            # role/state/name/rect/relation and the HWND tree are live.
                            self.assertFalse(reader.visible(target.windowHandle))
                            reader.visible = lambda hwnd: True
                            return reader.snapshot

                        external = next(row for row in rows if row["hwnd"] == obj.windowHandle)
                        if identifier == 106:
                            self.assertEqual(external["role"], oleacc.ROLE_SYSTEM_SPLITBUTTON)
                            self.assertTrue(session.can_suggest)
                        self.assertEqual(external["labeled_by"], "80070057")
                        with patch.object(suggestions, "_reader", side_effect=hidden_geometry_replay):
                            result = session.suggest(dialog)

                        self.assertEqual(result, expected)
                        if identifier in (101, 102):
                            # Model NVDA's accNavigate construction without focus-event
                            # metadata. The worker still reads the external HWND and COM.
                            from _speech_core.custom_labels import arrival_provider as provider
                            from _speech_core.custom_labels.arrivals import SingleFlight
                            obj._speakObjectPropertiesCache = {"role": obj.role}
                            with patch.object(obj, "event_objectID", None), patch.object(
                                provider, "backend_name", return_value="IAccessible"
                            ):
                                description = provider.describe(obj, review=True)
                                with self.assertRaisesRegex(provider.Rejected, "missing-client-id"):
                                    provider.describe(obj)
                                self.assertIsNone(capture_actual(obj))
                            class HiddenReader(MSAAReader):
                                def __init__(self, target):
                                    super().__init__(target)
                                    self.visible = lambda hwnd: True
                            worker = SingleFlight()
                            with patch.object(provider, "MSAAReader", HiddenReader):
                                # Generous test deadline for slow CI; timing measured separately.
                                pair = worker.run(lambda: provider.collect(description), 1)
                                self.assertIsInstance(pair, tuple)
                                self.assertEqual(pair[0], pair[1])
                                self.assertEqual(suggestions.candidate(pair[0]), expected)
                                wrong = (*description[:-1], "BUTTON" if identifier == 102 else "CHECKBOX")
                                rejection = worker.run(lambda: provider.collect(wrong), 1)
                                self.assertIsInstance(rejection, provider.Rejected)
                                self.assertEqual(str(rejection), "msaa-client-role")
                        actual.append((parent, identifier, result))
                        self.assertFalse(lib.path.exists())
                        runtime.dialog = None
                print(f"MSAA suggestion qualification (hidden, visibility bypass for geometry only): {actual}", flush=True)

    def exercise_positions(self, work, rows, find, capture_actual, oleacc):
        from unittest.mock import patch
        from _speech_core.custom_labels import editor
        import importlib
        arrival_provider = importlib.import_module("_speech_core.custom_labels.arrival_provider")
        from _speech_core.custom_labels.automatic import Options
        from _speech_core.custom_labels.arrivals import Arrivals
        from _speech_core.custom_labels.suggestion_providers import MSAAReader
        class Hidden(MSAAReader):
            def __init__(self, target):
                super().__init__(target)
                self.visible = lambda hwnd: True
        lib = Library(work / "manual-slots")
        runtime = Runtime(lib, capture=capture_actual, safe=lambda: True)
        control = find(300, 0)
        control.IAccessibleObject = oleacc.AccessibleObjectFromWindow(control.windowHandle, -4)
        control.treeInterceptor = None
        control._speakObjectPropertiesCache = dict(role="BUTTON", name="", states=set())
        api = NS(getNavigatorObject=lambda: control, getFocusObject=lambda: control)
        speech = NS(getObjectSpeech=lambda obj, reason: ["button"])
        modules = {"api": api, "speech": speech, "controlTypes": NS(Role={"BUTTON": NS(displayString="button")})}
        arrivals = Arrivals(runtime)
        arrivals.install(speech)
        runtime.arrivals = arrivals
        self.addCleanup(arrivals.close)
        with patch.dict(sys.modules, modules), patch.object(arrival_provider, "MSAAReader", Hidden), \
                patch.object(arrival_provider, "backend_name", return_value="IAccessible"), \
                patch.object(editor, "speak_message"):
            def review():
                arrivals.navigator(control, False)
                return speech.getObjectSpeech(control, NS(name="FOCUS"))
            # Only the provider test deadline differs from production.
            run = arrivals.worker.run
            arrivals.worker.run = lambda job, *args: run(job, 1)
            original = control
            control = find(100, 107)
            control.IAccessibleObject = oleacc.AccessibleObjectFromWindow(control.windowHandle, -4)
            control.treeInterceptor = None
            control._speakObjectPropertiesCache = dict(role="BUTTON", name="", states=set())
            lib.commit_batch(True, {}, automatic=Options(review=True, descriptions=True))
            self.assertEqual(review(), ["Pause task", "button"])
            info, name = editor.EditSession(runtime, control, "review").opening_fields()
            self.assertEqual(name, "Pause task")
            self.assertIn("Group: Container A", info)
            self.assertIn("Description: Pause task", info)
            self.assertFalse(editor.EditSession(runtime, control, "focus").opening_fields()[1])
            control = find(200, 103)
            control.IAccessibleObject = oleacc.AccessibleObjectFromWindow(control.windowHandle, -4)
            info, name = editor.EditSession(runtime, control, "review").opening_fields()
            self.assertFalse(name)
            self.assertIn("Left: Left", info)
            self.assertIn("Right: Right", info)
            control = original
            lib.commit_batch(True, {}, automatic=Options(review=True, numbers=True))
            self.assertEqual(review(), ["button 3"])
            with self.assertRaises(editor.Ineligible):
                editor.EditSession(runtime, control)
            lib.commit_batch(True, {}, automatic=Options(positional=True))
            session = editor.EditSession(runtime, control)
            self.assertEqual(session.selector["slot"], 3)
            if not session.label:
                self.assertTrue(session.commit("My third button"))
            self.assertEqual(review(), ["My third button", "button"])
            self.assertEqual(speech.getObjectSpeech(control, NS(name="FOCUS")), ["My third button", "button"])
            lib.commit_batch(True, {}, automatic=Options())
            self.assertEqual(review(), ["button"])
            self.assertFalse(session.commit("Changed while disabled"))

    def native_connection(self):
        module = runner()
        work = Path(tempfile.mkdtemp(prefix="native-connection-", dir=module.SCRATCH))
        exe = module.build(work / "Fixture.exe")
        metadata = json.loads(subprocess.run([str(exe), "--metadata"], capture_output=True, text=True,
                              check=True, timeout=10, creationflags=subprocess.CREATE_NO_WINDOW).stdout)
        app = NS(appName=exe.stem.lower(), appPath=str(exe), productName=metadata["product"])
        import ctypes
        user = ctypes.WinDLL("user32")
        user.GetForegroundWindow.restype = ctypes.c_void_p
        user.IsWindowVisible.argtypes = [ctypes.c_void_p]
        user.IsWindow.argtypes = [ctypes.c_void_p]
        user.GetWindowTextW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_int]
        class RECT(ctypes.Structure):
            _fields_ = [(key, ctypes.c_long) for key in ("left", "top", "right", "bottom")]
        user.GetWindowRect.argtypes = [ctypes.c_void_p, ctypes.POINTER(RECT)]
        foreground = user.GetForegroundWindow()
        snapshots = []
        selectors = None
        labels = ["Démarrer 日本語", "Arrêter Ω", "Alertes ✓"]
        evidence = []
        for variant in ([], ["--alternate"]):
            ready, command = work / "ready", work / "command"
            ready.unlink(missing_ok=True)
            proc = subprocess.Popen([str(exe), "--hidden", "--ready", str(ready), "--command", str(command), *variant],
                                    creationflags=subprocess.CREATE_NO_WINDOW)
            try:
                module.await_condition(lambda: ready.exists() and ready.stat().st_size)
                hwnd = int(ready.read_text())
                self.assertFalse(user.IsWindowVisible(hwnd))
                self.assertEqual(user.GetForegroundWindow(), foreground)
                rows = module.probe(exe, hwnd)
                title = ctypes.create_unicode_buffer(256)
                user.GetWindowTextW(hwnd, title, len(title))
                rect = RECT()
                self.assertTrue(user.GetWindowRect(hwnd, ctypes.byref(rect)))
                from _speech_core.custom_labels.win32_identity import NativeQueries
                root_data = NativeQueries().read(hwnd)
                self.assertEqual(root_data[1], 0)
                evidence.append({"pid": proc.pid, "hwnd": hwnd, "metadata": metadata, "rows": rows,
                                 "title": title.value, "position": [rect.left, rect.top], "root_native": root_data})
                (work / "provider-evidence.json").write_text(json.dumps(evidence, indent=2), encoding="utf-8")
                objects = [provider_node(r, app, proc.pid) for r in rows]
                def find(parent, identifier):
                    return next(o for o, r in zip(objects, rows) if r["parent_id"] == parent and r["id"] == identifier)
                capture_actual = lambda o: capture(o, backend=lambda x: x.backend, safe=lambda: True)
                self.qualify_suggestions(rows, find, capture_actual, work)
                from _speech_core.custom_labels.position import identify
                from _speech_core.custom_labels.model import app_identity
                positions = Library(work / "position-test")
                for o, row in zip(objects, rows):
                    if row["parent_id"] != 300 or row["role"] != 43:
                        continue
                    selector = identify(o, app_identity(o))
                    name = "Position " + str(selector["slot"])
                    if not variant:
                        positions.commit(selector, name, True)
                    else:
                        self.assertEqual(positions.lookup(selector), name)
                self.assertEqual(len(positions.data["records"]), 3)
                targets = [find(100, 101), find(200, 101), find(100, 102)]
                current = [capture_actual(o) for o in targets]
                self.assertTrue(all(current), "Production capture rejected actual grouped MSAA controls: " + repr(current))
                self.assertNotEqual(current[0], current[1])
                from unittest.mock import patch
                from _speech_core.custom_labels import editor
                lib = Library(work / "labels")
                runtime = Runtime(lib, capture=capture_actual, safe=lambda: True)
                pending = []
                plugin = NS(_customLabelRuntime=runtime, _outside_nvda_core=pending.append)
                named = find(200, 105)
                named_selector = capture_actual(named)
                self.assertTrue(named_selector)
                if selectors is None:
                    selectors = current
                    with patch.object(editor, "speak_message") as speak, patch.object(editor, "show_editor") as show:
                        lib.commit(None, None, True)
                        for obj, selector, label in zip([*targets, named], [*selectors, named_selector], [*labels, "Useful action"]):
                            editor.request_editor(plugin, obj)
                            self.assertEqual(len(pending), 1)
                            pending.pop()()
                            session = show.call_args.args[0]
                            self.assertIs(session.target, obj)
                            self.assertEqual(session.selector, selector)
                            if obj is named:
                                self.assertEqual(session.prefill, "Already named action")
                            self.assertTrue(session.commit(label))
                            speak.assert_called_with("Custom Labels saved.")
                else:
                    self.assertEqual(current, selectors)
                    self.assertTrue(lib.enabled)
                    for obj in [*targets, named]:
                        classes = [ProviderNode]
                        runtime.choose(obj, classes)
                        obj.__class__ = type("NativeReplay", tuple(classes), {})
                        NameOverlay.initOverlayClass(obj)
                for obj, label in zip(targets, labels):
                    self.assertEqual(obj.name, label)
                self.assertEqual(named.name, "Useful action")
                before = lib.path.read_bytes()
                with patch.object(editor, "speak_message") as speak:
                    for obj, row in zip(objects, rows):
                        if row["parent_id"] == 300 and row["role"] == 43:
                            editor.request_editor(plugin, obj)
                            self.assertFalse(pending)
                            speak.assert_called_with("ClassicSpeech can't reliably find this control again. No label was saved.")
                self.assertEqual(lib.path.read_bytes(), before)
                snapshots.append(current)
                for obj, row in zip(objects, rows):
                    if row["parent_id"] == 300 and row["role"] == 43:
                        self.assertIsNone(capture_actual(obj))

                wrong = dict(selectors[0]); wrong["app"] = "other|other product"
                self.assertFalse(lib.lookup(wrong))
                wrong = dict(selectors[0]); wrong["path"] = [dict(p) for p in wrong["path"]]
                wrong["path"][-1]["id"] = "777"
                self.assertFalse(lib.lookup(wrong))
                module.publish_command(command, "toggle")
                updated = module.await_condition(lambda: next((r for r in module.probe(exe, hwnd)
                    if r["parent_id"] == 100 and r["id"] == 102 and r["state"] & 16), None))
                targets[2].states = {"CHECKED"} if updated["state"] & 16 else set()
                self.assertEqual(targets[2].name, labels[2])
                self.assertIn("CHECKED", targets[2].states)
                module.publish_command(command, "named")
                updated = module.await_condition(lambda: next((r for r in module.probe(exe, hwnd)
                    if r["parent_id"] == 100 and r["id"] == 101 and r["name"]), None))
                targets[0].native = updated["name"]
                evidence[-1]["updated_rows"] = module.probe(exe, hwnd)
                evidence[-1]["selectors"] = current
                (work / "provider-evidence.json").write_text(json.dumps(evidence, indent=2), encoding="utf-8")
                self.assertEqual(targets[0].name, labels[0])
                lib.commit(selectors[1], "Modifié", True)
                self.assertEqual(targets[1].name, "Modifié")
                lib.commit(None, None, False)
                self.assertEqual(targets[1].name, "")
                self.assertEqual(targets[0].name, "Native Start task")
                self.assertEqual(named.name, "Already named action")
                lib.commit(None, None, True)
                lib.commit(selectors[1], None, True)
                self.assertEqual(targets[1].name, "")
                # Restore restart baseline after exercising live-object transactions.
                lib.commit(selectors[1], labels[1], True)
                if variant:
                    with patch.object(editor, "speak_message") as speak:
                        self.assertTrue(editor.EditSession(runtime, named).commit(None, remove=True))
                        speak.assert_called_once_with("Custom label removed.")
                    self.assertEqual(named.name, "Already named action")
                text = lib.path.read_text(encoding="utf-8")
                for forbidden in (str(exe), str(proc.pid), str(hwnd), "position", "hwnd", "processID", "appPath", "Native Start task", "Custom label fixture"):
                    self.assertNotIn(forbidden, text)
                runtime.close()
                self.assertEqual(targets[0].name, "Native Start task")
                self.assertEqual(named.name, "Already named action")
                self.assertFalse(user.IsWindowVisible(hwnd))
                self.assertEqual(user.GetForegroundWindow(), foreground)
            finally:
                if proc.poll() is None:
                    try:
                        module.publish_command(command, "exit")
                        proc.wait(timeout=4)
                    except (OSError, subprocess.TimeoutExpired):
                        proc.kill(); proc.wait(timeout=4)
                self.assertEqual(proc.returncode, 0)
                self.assertFalse(user.IsWindow(hwnd))
        self.assertEqual(snapshots[0], snapshots[1])
        self.assertNotEqual(evidence[0]["pid"], evidence[1]["pid"])
        self.assertNotEqual(evidence[0]["hwnd"], evidence[1]["hwnd"])
        self.assertNotEqual(evidence[0]["title"], evidence[1]["title"])
        self.assertNotEqual(evidence[0]["position"], evidence[1]["position"])
        self.assertNotEqual([r["id"] for r in evidence[0]["rows"] if r["parent_id"] == 200],
                            [r["id"] for r in evidence[1]["rows"] if r["parent_id"] == 200])
        self.assertNotEqual(next(r["hwnd"] for r in evidence[0]["rows"] if r["id"] == 101),
                            next(r["hwnd"] for r in evidence[1]["rows"] if r["id"] == 101))
        print("PASS provider-backed production capture/Library/NameOverlay replay; two fresh hidden launches; " + str(work))


if __name__ == "__main__":
    unittest.main()