"""Live subMenu regression: text preprocessing must not erase token identity.

No live settings are read or written. Fixture reproduces the loaded Window Eyes
presentation domains plus the separately configured mixed-case text processor.
"""
from __future__ import annotations

import copy
import importlib.util
import os
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
from classic_speech_menu_speech_harness import SpeechTestBase, FakeObject
import config
import controlTypes

# Use NVDA's actual labels, including State.HASPOPUP == "subMenu".
NVDA = Path(os.environ.get("CLASSICSPEECH_NVDA_MASTER", ROOT.parent / "nvda master"))
def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module
import builtins
builtins._ = lambda text: text
builtins.pgettext = lambda context, text: text
builtins.ngettext = lambda singular, plural, count: singular if count == 1 else plural
utils = types.ModuleType("utils")
utils.__path__ = [str(NVDA / "source/utils")]
sys.modules["utils"] = utils
_load("utils.displayString", NVDA / "source/utils/displayString.py")
for _name in ("role", "state"):
    _module = _load("controlTypes." + _name, NVDA / ("source/controlTypes/" + _name + ".py"))
    setattr(controlTypes, _name, _module)
    setattr(controlTypes, _name.title(), getattr(_module, _name.title()))


class SubmenuRenameTests(SpeechTestBase):
    def setUp(self):
        super().setUp()
        from globalPlugins._speech_core import nvda_settings_backup
        from globalPlugins._speech_core.schemes import store
        self.folder = tempfile.TemporaryDirectory(prefix="submenu-", dir=os.environ.get("TMPDIR"))
        self.addCleanup(self.folder.cleanup)
        self.overrides = [
            patch.object(nvda_settings_backup, "_CONFIG_FOLDER_OVERRIDE", self.folder.name),
            patch.object(store, "_ROOT_OVERRIDE", str(Path(self.folder.name) / "Schemes")),
        ]
        for override in self.overrides:
            override.start()
            self.addCleanup(override.stop)
        self.p = self.plugin()
        from globalPlugins._speech_core.settings.presets import model
        self.model = model
        shape = model.defaults()
        shape.update(
            order=["name", "hotkey", "value", "role", "state", "position", "description"],
            renames={"document": "edit", "edit": "edit box", "list": "list view", "submenu": "pulldown", "toggle button": "button"},
            mutedLabels=["editable", "has auto complete", "invalid entry", "multi line", "read only", "window"],
            globalPause=100, pauseAfterFinalToken=True, pauseMode="global", pausePlacement="before",
        )
        lib = model.Library("", shape)
        self.key = lib.save_as("window eyes", shape)
        self.raw = lib.serialize()
        self.shape = shape
        self.p.processor.verbosity.get_profile_config = lambda: copy.deepcopy(self.shape)
        config.conf["classicSpeech"] = config.conf.profiles[0].setdefault("classicSpeech", {})
        config.conf["classicSpeech"].update(
            announceMenuOpen=False, announceMenuBarFocus=False, announceMenuClose=True,
            hotkeyMode="both", hotkeyFormat="expandedNoPlus", hotkeyTypes="both",
            textProcessingData={"splitMixedCaseWords": True, "suppressWordInternalDashes": True,
                                "repeatedCharacterMode": "3", "spellAlphanumericData": "off"},
        )
        self.menu = FakeObject("POPUPMENU", "NVDA")
        self.focus(self.menu)
        self.assertEqual(self.words(self.p._filterSpeechSequence(["NVDA", "menu"])), ["NVDA", "menu"])

    def item_sequence(self, name="Preferences"):
        from speech.commands import CharacterModeCommand
        self.focus(FakeObject("MENUITEM", name, self.menu), self.menu)
        return [name, controlTypes.State.HASPOPUP.displayString,
                CharacterModeCommand(True), name[0].lower(), CharacterModeCommand(False)]

    def test_direct_processor_native_label_baseline(self):
        output = self.p.processor.process(self.item_sequence())
        self.assertIn("pulldown", self.words(output))

    def test_live_hook_renames_after_mixed_case_preprocessing(self):
        output = self.p._filterSpeechSequence(self.item_sequence())
        self.assertIn("pulldown", self.words(output), repr(output))
        self.assertNotIn("Preferences sub Menu", self.words(output))

    def test_disabling_mixed_case_is_a_control_not_a_fix(self):
        config.conf["classicSpeech"]["textProcessingData"]["splitMixedCaseWords"] = False
        self.assertIn("pulldown", self.words(self.p._filterSpeechSequence(self.item_sequence())))

    def test_passive_preset_roundtrip_keeps_rename_and_independent_text_setting(self):
        before = copy.deepcopy(config.conf["classicSpeech"]["textProcessingData"])
        lib = self.model.Library(self.raw, self.model.defaults())
        self.assertEqual(lib.load(self.key), self.shape)
        self.assertEqual(config.conf["classicSpeech"]["textProcessingData"], before)
        self.shape = lib.load(self.key)
        self.assertIn("pulldown", self.words(self.p._filterSpeechSequence(self.item_sequence())))

    def test_literal_review_does_not_apply_token_rename(self):
        self.focus(FakeObject("EDITABLETEXT", "Editor"))
        sequence = ["submenu"]
        self.assertEqual(self.words(self.p._filterSpeechSequence(sequence)), ["submenu"])

    def test_menu_anti_silence_remains_intentional(self):
        self.focus(FakeObject("MENUITEM", "", self.menu), self.menu)
        self.shape["mutedLabels"].append("submenu")
        self.assertTrue(self.words(self.p.processor.process(["subMenu"])))

    def test_non_hotkey_commands_retain_identity_and_order(self):
        from speech.commands import PitchCommand, IndexCommand
        sequence = self.item_sequence()
        pitch, index = PitchCommand(offset=3), IndexCommand(7)
        output = self.p._filterSpeechSequence([pitch] + sequence + [index])
        self.assertIs(output[0], pitch)
        self.assertIn("pulldown", self.words(output))
        self.assertIs(output[output.index(index)], index)
        self.assertGreater(output.index(index), max(i for i, item in enumerate(output) if isinstance(item, str)))

    def test_translated_multiword_state_retains_exact_semantics(self):
        from globalPlugins._speech_core import maps
        classifier = sys.modules["globalPlugins._speech_core.base_classifier"]
        label = "sous menuDéroulant"
        self.focus(FakeObject("MENUITEM", "Preferences", self.menu), self.menu)
        with patch.dict(maps.SPOKEN_TO_STATE, {label.lower(): "haspopup"}), \
             patch.object(classifier, "ALL_SPOKEN_STATES_LOWER", maps.ALL_SPOKEN_STATES_LOWER | {label.lower()}):
            self.shape["renames"][label.lower()] = "STATE_RENAMED"
            self.assertEqual(self.words(self.p._filterSpeechSequence(["Preferences", label])),
                             ["Preferences", "STATE_RENAMED"])
            self.shape["mutedLabels"].append(label.lower())
            self.assertEqual(self.words(self.p._filterSpeechSequence(["Preferences", label])), ["Preferences"])

    def test_configured_replacement_is_not_reprocessed(self):
        self.shape["renames"]["submenu"] = "myPulldown"
        self.assertIn("myPulldown", self.words(self.p._filterSpeechSequence(self.item_sequence())))

    def test_equal_name_and_state_have_distinct_preprocessing_slots(self):
        self.focus(FakeObject("MENUITEM", "subMenu", self.menu), self.menu)
        sequence = ["subMenu", "subMenu"]
        self.p._apply_text_processing(sequence)
        self.assertEqual(sequence, ["sub Menu", "subMenu"])

    def test_name_value_description_text_still_splits(self):
        sequence = ["helloWorld", "button", "SayAll", "moreDetails"]
        self.focus(FakeObject("BUTTON", "helloWorld"))
        self.p._apply_text_processing(sequence)
        self.assertEqual(sequence, ["hello World", "button", "Say All", "more Details"])

    def test_simultaneous_state_rename_and_mute_through_hook(self):
        self.shape["mutedLabels"].append("submenu")
        output = self.words(self.p._filterSpeechSequence(self.item_sequence()))
        self.assertEqual(output, ["Preferences", "P"])

    def test_translated_multiword_role_retains_exact_semantics(self):
        from globalPlugins._speech_core import maps
        self.focus(FakeObject("BUTTON", "MyControl"))
        self.p._menuHints.reset()
        label = "bouton multiMot"
        with patch.dict(maps.SPOKEN_TO_ROLE, {label.lower(): "button"}), \
             patch.object(sys.modules["globalPlugins._speech_core.base_classifier"],
                          "ALL_SPOKEN_ROLES_LOWER", maps.ALL_SPOKEN_ROLES_LOWER | {label.lower()}):
            self.shape["renames"][label.lower()] = "ROLE_RENAMED"
            self.assertEqual(self.words(self.p._filterSpeechSequence(["MyControl", label])),
                             ["My Control", "ROLE_RENAMED"])
            self.shape["mutedLabels"].append(label.lower())
            self.assertEqual(self.words(self.p._filterSpeechSequence(["MyControl", label])), ["My Control"])

    def test_literal_caret_and_review_keep_text_transformations(self):
        self.focus(FakeObject("EDITABLETEXT", "Editor"))
        for script in ("script_caret_moveByLine", "script_review_currentLine"):
            with self.subTest(script=script), patch.object(self.p, "_current_speech_script_name", return_value=script):
                self.assertEqual(self.words(self.p._filterSpeechSequence(["subMenu multiWord"])),
                                 ["sub Menu multi Word"])

    def test_control_name_matching_native_state_still_transforms(self):
        self.focus(FakeObject("BUTTON", "subMenu"))
        self.p._menuHints.reset()
        self.assertEqual(self.words(self.p._filterSpeechSequence(["subMenu", "button"])),
                         ["sub Menu", "button"])

    def test_preprocessor_preserves_identity_before_semantic_processing(self):
        sequence = self.item_sequence()
        commands = sequence[2:]
        self.p._apply_text_processing(sequence)
        self.assertEqual(sequence[:2], ["Preferences", "subMenu"])
        self.assertTrue(all(a is b for a, b in zip(sequence[2:], commands)))

    def test_literal_user_text_is_not_a_token_rename_target(self):
        self.focus(FakeObject("EDITABLETEXT", "Editor"))
        self.assertEqual(self.words(self.p._filterSpeechSequence(["a submenu in my document"])),
                         ["a submenu in my document"])

    def test_structural_menubar_is_still_suppressed(self):
        self.focus(FakeObject("MENUBAR", "Menu Bar"))
        self.assertEqual(self.p._filterSpeechSequence(["Menu Bar", "tool bar"]), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
