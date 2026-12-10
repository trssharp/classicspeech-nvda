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
    obj.role = {43: "BUTTON", 44: "CHECKBOX"}.get(row["role"], "GROUPING")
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
    def test_grouped_native_provider_capture(self):
        # Deliberately actual external rows: this is RED before native expansion.
        if not NATIVE or sys.platform != "win32":
            self.skipTest("Use --native on Windows for actual HWND/provider capture")
        self.native_connection()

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
