"""Standalone fixture contract tests; --native opts into hidden Windows MSAA smoke."""
from pathlib import Path
import json
import importlib.util
import sys
import tempfile
import unittest
from unittest import mock


def load_runner():
    spec = importlib.util.spec_from_file_location("fixture_runner", FIXTURE / "fixture.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "scripts" / "custom_labels_test_app"


class FixtureContract(unittest.TestCase):
    def test_manifest_contract(self):
        manifest = json.loads((FIXTURE / "cases.json").read_text(encoding="utf-8"))
        cases = manifest["cases"]
        self.assertGreaterEqual(sum(c["role"] == 43 and c["native_name"] == "" for c in cases), 2)
        self.assertTrue(any(c["role"] == 44 and c["native_name"] == "" for c in cases))
        self.assertTrue(any(c["native_name"] for c in cases))
        identities = [(c["container_id"], c["control_id"]) for c in cases]
        self.assertEqual(len(identities), len(set(identities)))
        self.assertIn("duplicate", manifest["unsupported"])
        self.assertIn("missing", manifest["unsupported"])
        self.assertNotIn("user_label", (FIXTURE / "cases.json").read_text(encoding="utf-8"))

    def test_atomic_command_publication(self):
        module = load_runner()
        scratch = module.SCRATCH if sys.platform == "win32" else None
        with tempfile.TemporaryDirectory(dir=scratch) as directory:
            target = Path(directory) / "command"
            target.write_text("previous", encoding="utf-8")
            import os
            real_replace = os.replace
            def inspect_replace(source, destination):
                self.assertEqual(Path(source).parent, target.parent)
                self.assertNotEqual(Path(source), target)
                self.assertEqual(Path(source).read_text(encoding="utf-8"), "toggle")
                self.assertEqual(target.read_text(encoding="utf-8"), "previous")
                real_replace(source, destination)
            with mock.patch.object(module.os, "replace", side_effect=inspect_replace) as replace:
                module.publish_command(target, "toggle")
                replace.assert_called_once()
            self.assertEqual(target.read_text(encoding="utf-8"), "toggle")
            self.assertEqual(list(Path(directory).iterdir()), [target])

    def test_failed_publication_removes_temporary_file(self):
        module = load_runner()
        scratch = module.SCRATCH if sys.platform == "win32" else None
        with tempfile.TemporaryDirectory(dir=scratch) as directory:
            target = Path(directory) / "command"
            target.write_text("previous", encoding="utf-8")
            with mock.patch.object(module.os, "replace", side_effect=OSError("publication failed")):
                with self.assertRaisesRegex(OSError, "publication failed"):
                    module.publish_command(target, "named")
            self.assertEqual(target.read_text(encoding="utf-8"), "previous")
            self.assertEqual(list(Path(directory).iterdir()), [target])

    def test_distinctive_assembly_metadata(self):
        source = (FIXTURE / "Fixture.cs").read_text(encoding="utf-8")
        self.assertIn('[assembly: AssemblyProduct("ClassicSpeech Custom Labels Test Fixture")]', source)
        self.assertIn('[assembly: AssemblyTitle("ClassicSpeech Custom Labels Test Fixture")]', source)
        self.assertIn('[assembly: AssemblyCompany("ClassicSpeech Project")]', source)

    def test_source_and_runner_present(self):
        self.assertTrue((FIXTURE / "Fixture.cs").is_file())
        self.assertTrue((FIXTURE / "fixture.py").is_file())


if __name__ == "__main__":
    import sys
    if "--native" in sys.argv:
        sys.argv.remove("--native")
        module = load_runner()
        class NativeFixture(unittest.TestCase):
            @unittest.skipUnless(sys.platform == "win32", "Native MSAA fixture requires Windows; pure contracts still run")
            def test_native_smoke(self):
                module.smoke()
    unittest.main()
