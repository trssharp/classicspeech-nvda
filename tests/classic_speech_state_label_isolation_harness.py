"""State-row isolation against actual NVDA enums/tables, without NVDA or audio.

Only host services are stubbed. No live settings, GUI, synth or network is used.
"""
from __future__ import annotations

import ast
import builtins
import importlib.util
import os
from pathlib import Path
import sys
import tempfile
import types
import unittest
from enum import Enum
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
NVDA = Path(os.environ.get("CLASSICSPEECH_NVDA_MASTER", ROOT.parent / "nvda master"))
sys.path.insert(0, str(ROOT))
# Do not import the core harness: that would import ClassicSpeech with stub enums.
tree = ast.parse((ROOT / "tests/classic_speech_core_harness.py").read_text(encoding="utf-8"))
installer = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "_install_nvda_stubs")
exec(compile(ast.Module(body=[installer], type_ignores=[]), "<host stubs>", "exec"))
_install_nvda_stubs()
builtins._ = lambda text: text
builtins.pgettext = lambda context, text: text
builtins.ngettext = lambda singular, plural, count: singular if count == 1 else plural


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


utils = types.ModuleType("utils")
utils.__path__ = [str(NVDA / "source/utils")]
sys.modules["utils"] = utils
load("utils.displayString", NVDA / "source/utils/displayString.py")
import controlTypes as ct
ct.__path__ = [str(NVDA / "source/controlTypes")]
for key in ("role", "state"):
    module = load("controlTypes." + key, NVDA / "source/controlTypes" / (key + ".py"))
    setattr(ct, key, module)
    setattr(ct, key.title(), getattr(module, key.title()))

from _speech_core import maps, nvda_settings_backup, focus_ancestry
from _speech_core.base_classifier import classify_tokens
from _speech_core.base_processor import BaseSpeechProcessor
from _speech_core.formatter import SpeechFormatter
from _speech_core.tokens import token
import api
from speech.commands import IndexCommand, PitchCommand


class StateLabelIsolationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scratch = tempfile.TemporaryDirectory(prefix="state-label-isolation-", dir=os.environ.get("TMPDIR"))
        cls.override = patch.object(nvda_settings_backup, "_CONFIG_FOLDER_OVERRIDE", Path(cls.scratch.name))
        cls.override.start()
        cls.pairs = [(s, ct.state._stateLabels[s].lower(), neg.lower())
                     for s, neg in ct.state._negativeStateLabels.items()]

    @classmethod
    def tearDownClass(cls):
        cls.override.stop()
        cls.scratch.cleanup()

    def render(self, tokens, **config):
        return [x for x in SpeechFormatter().format(tokens, {"globalPause": 0, **config}) if isinstance(x, str)]

    def test_all_advertised_pairs_are_independent(self):
        self.assertEqual(len(self.pairs), 5)
        for state, positive, negative in self.pairs:
            for changed, untouched in ((positive, negative), (negative, positive)):
                with self.subTest(state=state.name, changed=changed):
                    self.assertIn(changed, maps.SPOKEN_TO_STATE)
                    ts = classify_tokens([positive, negative])
                    self.assertEqual([t.raw for t in ts], [state.name.lower()] * 2)
                    expected = ["CHANGED" if label == changed else label for label in (positive, negative)]
                    self.assertEqual(self.render(ts, renames={changed: "CHANGED"}), expected)
                    self.assertEqual(self.render(ts, mutedLabels=[changed]), [untouched])

    def test_all_advertised_pair_mutes_are_independent(self):
        for state, positive, negative in self.pairs:
            for changed, untouched in ((positive, negative), (negative, positive)):
                with self.subTest(state=state.name, changed=changed):
                    self.assertEqual(self.render(classify_tokens([positive, negative]), mutedLabels=[changed]), [untouched])

    def test_canonical_positive_ids_do_not_target_negative_rows(self):
        for state, positive, negative in self.pairs:
            with self.subTest(state=state.name):
                ts = classify_tokens([positive, negative])
                self.assertEqual(self.render(ts, renames={state.name.lower(): "CANONICAL"}), ["CANONICAL", negative])
                self.assertEqual(self.render(ts, mutedLabels=[state.name.lower()]), [negative])

    def test_explicit_negative_precedence_and_combined_mutes(self):
        for state, positive, negative in self.pairs:
            with self.subTest(state=state.name):
                ts = classify_tokens([positive, negative])
                config = {"renames": {state.name.lower(): "CANONICAL", positive: "POS", negative.upper(): "NEG"}}
                self.assertEqual(self.render(ts, **config), ["POS", "NEG"])
                self.assertEqual(self.render(ts, **config, mutedLabels=[positive]), ["NEG"])
                self.assertEqual(self.render(ts, mutedLabels=[positive, negative]), [])
                self.assertEqual(self.render(ts), [positive, negative])

    def test_localized_negative_and_canonical_fallback(self):
        state = ct.State.CHECKED
        with patch.dict(ct.state._stateLabels, {state: "aktiviert"}), patch.dict(ct.state._negativeStateLabels, {state: "nicht aktiviert"}):
            positive = token("state", raw="checked", spoken="aktiviert")
            negative = token("state", raw="checked", spoken="nicht aktiviert")
            self.assertEqual(self.render([positive], renames={"checked": "CANONICAL"}), ["CANONICAL"])
            self.assertEqual(self.render([positive], mutedLabels=["checked"]), [])
            self.assertEqual(self.render([negative], renames={"checked": "WRONG"}), ["nicht aktiviert"])
            self.assertEqual(self.render([negative], mutedLabels=["checked"]), ["nicht aktiviert"])
            self.assertEqual(self.render([negative], renames={"checked": "WRONG", "nicht aktiviert": "NEG"}), ["NEG"])
        for kind, raw, spoken in (("state", "haspopup", "subMenu"), ("role", "checkbox", "Kontrollfeld")):
            with self.subTest(kind=kind):
                ts = [token(kind, raw=raw, spoken=spoken)]
                self.assertEqual(self.render(ts, renames={raw: "CANONICAL"}), ["CANONICAL"])
                self.assertEqual(self.render(ts, mutedLabels=[raw]), [])

    def test_object_query_identity_and_defaults(self):
        p = BaseSpeechProcessor()
        obj = types.SimpleNamespace(role=ct.Role.CHECKBOX, states=set())
        ts = p._safe_state_tokens(obj)
        self.assertEqual([(t.raw, t.text()) for t in ts], [("not checked", "not checked")])
        self.assertEqual(self.render(ts, renames={"checked": "WRONG"}, mutedLabels=["checked"]), ["not checked"])
        self.assertEqual(self.render(ts, renames={"not checked": "NEG"}), ["NEG"])
        self.assertEqual(self.render(ts, mutedLabels=["not checked"]), [])
        obj.states = {ct.State.HASPOPUP, ct.State.CHECKED}
        ts = p._safe_state_tokens(obj)
        checked = [t for t in ts if t.raw == "checked"]
        self.assertEqual(self.render(checked, renames={"checked": "POS"}), ["POS"])

    def test_kind_gate_and_synthetic_exemptions(self):
        for kind in ("name", "value", "description", "hotkey"):
            ts = [token(kind, raw="checked", spoken="not checked")]
            self.assertEqual(self.render(ts, renames={"not checked": "WRONG"}, mutedLabels=["not checked", "checked"]), ["not checked"])
        ts = [token("state", raw="checked", spoken="not checked")]
        self.assertEqual(self.render(ts, enabledTokens={"state": False}), [])
        ts = [token("state", raw="default", spoken="default", meta={"suppressRename": True, "suppressProfileLabelMute": True})]
        self.assertEqual(self.render(ts, renames={"default": "WRONG"}, mutedLabels=["default"]), ["default"])

    def test_processor_commands_and_literal_review(self):
        obj = types.SimpleNamespace(role=ct.Role.CHECKBOX, name="AuditName", states=set(), value="", parent=None, treeInterceptor=None, windowHandle=1, processID=1)
        with patch.object(api, "getFocusObject", return_value=obj):
            focus_ancestry.reset_cache()
            p = BaseSpeechProcessor()
            p.verbosity.get_profile_config = lambda: {"globalPause": 0, "renames": {"checked": "POS"}, "mutedLabels": ["checked"]}
            pitch, index = PitchCommand(offset=5), IndexCommand(42)
            out = p.process([pitch, "AuditName", "not checked", index])
            self.assertIs(out[0], pitch)
            self.assertIs(out[-1], index)
            self.assertEqual([s for s in out if isinstance(s, str)], ["AuditName", "not checked"])
            obj.role = ct.Role.EDITABLETEXT
            focus_ancestry.reset_cache()
            seq = ["checked", "not checked", index]
            out = p.process(seq.copy())
            self.assertEqual(len(out), len(seq))
            self.assertTrue(all(a is b for a, b in zip(out, seq)))

    def test_no_synth_or_audio_engines_loaded(self):
        self.assertFalse([n for n in sys.modules if n.startswith(("synthDrivers.", "nvwave"))])


if __name__ == "__main__":
    unittest.main(verbosity=2)
