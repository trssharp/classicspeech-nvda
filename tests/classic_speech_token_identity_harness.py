"""Native role collisions and generated negative sort labels; no live NVDA/audio.

Loads actual local NVDA enums, labels and native state generator, then imports the
plugin using its NVDA globalPlugins path. Host services/config are isolated fakes.
"""
from __future__ import annotations

from collections import defaultdict
import copy
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
# Reuse the actual-enum loader, not its test class.
import classic_speech_submenu_rename_harness as native
from classic_speech_menu_speech_harness import SpeechTestBase, FakeObject

ct = native.controlTypes
native._load("controlTypes.outputReason", native.NVDA / "source/controlTypes/outputReason.py")
generator = native._load("controlTypes.processAndLabelStates", native.NVDA / "source/controlTypes/processAndLabelStates.py")
Reason = sys.modules["controlTypes.outputReason"].OutputReason


class TokenIdentityTests(SpeechTestBase):
    def setUp(self):
        super().setUp()
        from globalPlugins._speech_core import maps, nvda_settings_backup
        from globalPlugins._speech_core.schemes import store
        from globalPlugins._speech_core.base_classifier import classify_tokens
        self.maps = maps
        self.classify = classify_tokens
        self.folder = tempfile.TemporaryDirectory(prefix="token-identity-", dir=os.environ.get("TMPDIR"))
        self.addCleanup(self.folder.cleanup)
        for override in (patch.object(nvda_settings_backup, "_CONFIG_FOLDER_OVERRIDE", self.folder.name),
                         patch.object(store, "_ROOT_OVERRIDE", str(Path(self.folder.name) / "Schemes"))):
            override.start()
            self.addCleanup(override.stop)
        native.config.conf["presentation"]["reportMultiSelect"] = True
        native.config.conf["documentFormatting"]["reportLinkType"] = True
        self.p = self.plugin()
        self.shape = {"globalPause": 0}
        self.p.processor.verbosity.get_profile_config = lambda: copy.deepcopy(self.shape)

    def process(self, role, label, hook=False):
        self.focus(FakeObject(role.name, "AuditName"))
        self.p._menuHints.reset()
        fn = self.p._filterSpeechSequence if hook else self.p.processor.process
        return self.words(fn(["AuditName", label]))

    def negative_sort(self):
        return generator.processAndLabelStates(ct.Role.TABLECOLUMNHEADER, set(), Reason.CHANGE,
                                              positiveStates=set(), negativeStates={ct.State.SORTED_ASCENDING})

    def test_frame_and_internalframe_rename_mute_restore_through_plugin(self):
        for role in (ct.Role.FRAME, ct.Role.INTERNALFRAME):
            for hook in (False, True):
                with self.subTest(role=role, hook=hook):
                    label = role.displayString.lower()
                    self.shape = {"globalPause": 0, "renames": {label: "RENAMED"}}
                    self.assertEqual(self.process(role, role.displayString, hook), ["AuditName", "RENAMED"])
                    self.shape["mutedLabels"] = [label]
                    self.assertEqual(self.process(role, role.displayString, hook), ["AuditName"])
                    self.shape = {"globalPause": 0}
                    self.assertEqual(self.process(role, role.displayString, hook), ["AuditName", label])

    def test_every_duplicate_label_resolves_only_to_matching_focus(self):
        groups = defaultdict(list)
        for role, label in ct.role._roleLabels.items():
            groups[label.strip().lower()].append(role)
        duplicates = {label: roles for label, roles in groups.items() if len(roles) > 1}
        self.assertTrue(duplicates)
        for label, roles in duplicates.items():
            for role in roles:
                with self.subTest(label=label, role=role):
                    self.focus(FakeObject(role.name, "AuditName"))
                    ts = self.p.processor._validate_roles(self.classify([label]))
                    expected = self.p.processor._normalize_role_key(role.name)
                    self.assertEqual([(t.kind, self.p.processor._normalize_role_key(t.raw)) for t in ts], [("role", expected)])
            self.focus(FakeObject("BUTTON", "AuditName"))
            ts = self.p.processor._validate_roles(self.classify([label]))
            self.assertTrue(all(t.kind != "role" for t in ts))

    def test_unrelated_role_validation_remains_enabled(self):
        self.focus(FakeObject("BUTTON", "AuditName"))
        ts = self.p.processor._validate_roles(self.classify([ct.Role.FRAME.displayString]))
        self.assertEqual(ts[0].kind, "name")

    def test_native_generator_negative_sorted_map_and_ui_inventory(self):
        labels = self.negative_sort()
        self.assertEqual(labels, [ct.State.SORTED.negativeDisplayString])
        label = labels[0].lower()
        self.assertIn(label, self.maps.SPOKEN_TO_STATE)
        self.assertEqual([(t.kind, t.raw) for t in self.classify(labels)], [("state", "sorted")])
        # The real editor constructs its state rows from this imported map.
        panel = sys.modules.get("globalPlugins._speech_core.settings.token_editor_panel")
        if panel is None:
            import importlib
            panel = importlib.import_module("globalPlugins._speech_core.settings.token_editor_panel")
        self.assertIn(label, panel.SPOKEN_TO_STATE)
        positives = {str(s).strip().lower() for s in ct.state._stateLabels.values()}
        explicit = {str(s).strip().lower() for s in ct.state._negativeStateLabels.values()}
        self.assertEqual(set(self.maps.SPOKEN_TO_STATE) - positives - explicit,
                         {label, "has aria details", "indeterminate", "partially checked"})

    def test_sort_positive_negative_settings_are_independent(self):
        positive, negative = ct.State.SORTED.displayString.lower(), self.negative_sort()[0].lower()
        for changed, untouched in ((positive, negative), (negative, positive)):
            with self.subTest(changed=changed):
                self.shape = {"globalPause": 0, "renames": {changed: "CHANGED"}}
                self.assertEqual(self.process(ct.Role.TABLECOLUMNHEADER, untouched), ["AuditName", untouched])
                self.assertEqual(self.process(ct.Role.TABLECOLUMNHEADER, changed), ["AuditName", "CHANGED"])
                self.shape["mutedLabels"] = [changed]
                self.assertEqual(self.process(ct.Role.TABLECOLUMNHEADER, untouched), ["AuditName", untouched])
                self.assertEqual(self.process(ct.Role.TABLECOLUMNHEADER, changed), ["AuditName"])

    def test_sort_order_commands_and_literal_review(self):
        from speech.commands import PitchCommand, IndexCommand
        positive, negative = ct.State.SORTED.displayString.lower(), self.negative_sort()[0].lower()
        self.focus(FakeObject("TABLECOLUMNHEADER", "AuditName"))
        self.shape = {"globalPause": 0, "order": ["state", "name", "role", "value", "hotkey", "position", "description"],
                      "renames": {positive: "POS", negative: "NEG"}}
        pitch, index = PitchCommand(offset=3), IndexCommand(7)
        out = self.p.processor.process([pitch, "AuditName", negative, index])
        self.assertEqual(self.words(out), ["NEG", "AuditName"])
        self.assertIs(out[0], pitch)
        self.assertIs(out[-1], index)
        self.focus(FakeObject("EDITABLETEXT", "Editor"))
        seq = [positive, negative, index]
        out = self.p.processor.process(seq.copy())
        self.assertTrue(all(a is b for a, b in zip(seq, out)))
        self.assertEqual(len(seq), len(out))

    def test_menu_structural_policy_remains(self):
        for role in (ct.Role.MENU, ct.Role.POPUPMENU):
            self.shape = {"globalPause": 0, "renames": {role.displayString.lower(): "WRONG"}}
            self.assertNotIn("WRONG", self.process(role, role.displayString))

    def test_translated_collision_and_native_generated_negative(self):
        # Translation fixture, not a claim of installed translated-catalog coverage.
        with patch.dict(ct.role._roleLabels, {ct.Role.FRAME: "cadre traduit", ct.Role.INTERNALFRAME: "cadre traduit"}), \
             patch.object(ct.state, "_", lambda text: "sans %s" if text == "not %s" else text, create=True):
            candidates = self.maps._get_nvda_role_candidates()
            self.assertEqual(set(candidates["cadre traduit"]), {"frame", "internalframe"})
            classifier = sys.modules[self.classify.__module__]
            with patch.dict(self.maps.SPOKEN_TO_ROLE, {"cadre traduit": "cadre traduit"}), \
                 patch.dict(self.maps.ROLE_LABEL_CANDIDATES, {"cadre traduit": candidates["cadre traduit"]}), \
                 patch.object(classifier, "ALL_SPOKEN_ROLES_LOWER", self.maps.ALL_SPOKEN_ROLES_LOWER | {"cadre traduit"}):
                for role in (ct.Role.FRAME, ct.Role.INTERNALFRAME):
                    self.shape = {"globalPause": 0, "renames": {"cadre traduit": "CADRE"}}
                    self.assertEqual(self.process(role, "cadre traduit", True), ["AuditName", "CADRE"])
                    self.shape["mutedLabels"] = ["cadre traduit"]
                    self.assertEqual(self.process(role, "cadre traduit", True), ["AuditName"])
            negatives = self.maps.get_native_negative_state_labels()
            label = ct.State.SORTED.negativeDisplayString.lower()
            self.assertEqual(label, "sans sorted")
            self.assertEqual(negatives[ct.State.SORTED].lower(), label)
            with patch.dict(self.maps.SPOKEN_TO_STATE, {label: "sorted"}), \
                 patch.object(sys.modules[self.classify.__module__], "ALL_SPOKEN_STATES_LOWER", self.maps.ALL_SPOKEN_STATES_LOWER | {label}):
                self.shape = {"globalPause": 0, "renames": {"sorted": "WRONG", label: "NEG"}}
                self.assertEqual(self.process(ct.Role.TABLECOLUMNHEADER, label), ["AuditName", "NEG"])
                self.shape["renames"].pop(label)
                self.assertEqual(self.process(ct.Role.TABLECOLUMNHEADER, label), ["AuditName", label])

    def test_delete_clears_rename_but_preserves_mute(self):
        from globalPlugins._speech_core.settings.rename_list_panel import RenameListPanel
        import types
        for label, role in (("frame", ct.Role.FRAME), ("frame", ct.Role.INTERNALFRAME),
                            ("sorted", ct.Role.TABLECOLUMNHEADER),
                            (ct.State.SORTED.negativeDisplayString.lower(), ct.Role.TABLECOLUMNHEADER)):
            with self.subTest(label=label, role=role):
                # Exercise actual Delete handler using an inert control shell.
                panel = types.SimpleNamespace(_workingRenames={label: "CHANGED"}, _workingMuted={label},
                                              _getSelectedLabel=lambda: label, _getSelectedIndex=lambda: 0,
                                              populate=lambda: None, _selectIndex=lambda i: None,
                                              _notifyChanged=lambda: None)
                panel.onClearRename = lambda evt: RenameListPanel.onClearRename(panel, evt)
                import wx
                RenameListPanel.onListKeyDown(panel, types.SimpleNamespace(GetKeyCode=lambda: wx.WXK_DELETE))
                self.assertNotIn(label, panel._workingRenames)
                self.assertIn(label, panel._workingMuted)
                self.shape = {"globalPause": 0, "renames": panel._workingRenames,
                              "mutedLabels": list(panel._workingMuted)}
                self.assertEqual(self.process(role, label), ["AuditName"])
                self.shape["mutedLabels"] = []
                self.assertEqual(self.process(role, label), ["AuditName", label])

    def test_ambiguous_role_without_focus_is_not_trusted(self):
        import api
        with patch.object(api, "getFocusObject", return_value=None):
            ts = self.p.processor._validate_roles(self.classify([ct.Role.FRAME.displayString]))
            self.assertEqual(ts[0].kind, "name")

    def test_no_audio_engines_loaded(self):
        self.assertFalse([n for n in sys.modules if n.startswith(("synthDrivers.", "nvwave"))])


if __name__ == "__main__":
    unittest.main(verbosity=2)
