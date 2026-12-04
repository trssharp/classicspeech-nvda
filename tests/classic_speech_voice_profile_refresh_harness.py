"""Programmatic refresh events must not become explicit Voice Profile edits."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
import classic_speech_voice_audition_harness as audition
from classic_speech_voice_profiles_harness import BooleanSetting, ChoiceInfo


class EmittingControl:
    """Native slider contract: SetValue synchronously dispatches, then notifies.

    Also emit for simulated checkbox/choice setters to protect the shared edit
    boundary even if another accessible control begins emitting these events.
    """
    def __init__(self, *args, **kwargs):
        self.handlers = []
        self.value = 0
        self.notifications = []
        self.after_set = None
        self.fail = False

    def Bind(self, event, callback): self.handlers.append(callback)
    def SetLineSize(self, value): pass
    def SetPageSize(self, value): pass
    def SetName(self, value): self.name = value
    def SetItems(self, value): self.items = value
    def IsBeingDeleted(self): return False
    def GetValue(self): return self.value
    def SetSelection(self, value): self.SetValue(value)

    def SetValue(self, value):
        self.value = value
        self.emit()
        self.notifications.append(value)
        if self.after_set:
            self.after_set()
        if self.fail:
            raise RuntimeError("setter failed after synchronous event")

    def emit(self):
        event = SimpleNamespace(GetSelection=lambda: self.value,
                                IsChecked=lambda: bool(self.value))
        for callback in self.handlers:
            callback(event)

    def user_edit(self, value):
        self.value = value
        self.emit()


class NativeChoiceControl(EmittingControl):
    def SetSelection(self, value): self.value = value


class RefreshTests(audition.AuditionFixture, unittest.TestCase):
    make_dialog = audition.AuditionDialogTests.make_dialog

    def build_emitting_controls(self, adapter, native_choices=False):
        import wx
        from gui import guiHelper, nvdaControls
        helper = SimpleNamespace(
            addLabeledControl=lambda label, cls, **kwargs: cls(None, **kwargs),
            addItem=lambda control: control)
        with patch.object(guiHelper, "BoxSizerHelper", return_value=helper), \
             patch.object(nvdaControls, "EnhancedInputSlider", EmittingControl), \
             patch.object(wx, "CheckBox", EmittingControl), \
             patch.object(wx, "Choice", NativeChoiceControl if native_choices else EmittingControl):
            adapter.build(None, None)
        return adapter._controls_by_setting_id

    def make_adapter(self):
        # make_dialog installs the GUI event stubs; only the adapter is under test.
        self.make_dialog()
        from globalPlugins._speech_core.settings.voice_profile_controls import VoiceProfileControls
        self.driver.supportedSettings += (BooleanSetting("boost", "Boost"),)
        self.driver.boost = False
        self.driver.availableVariants = {
            "variantA": ChoiceInfo("variantA", "A"),
            "variantB": ChoiceInfo("variantB", "B"),
        }
        changed = Mock()
        adapter = VoiceProfileControls(self.driver, self.values(), changed)
        controls = self.build_emitting_controls(adapter)
        return adapter, controls, changed

    def test_refresh_emits_native_notifications_but_no_edit_callbacks_or_snapshot_writes(self):
        adapter, controls, changed = self.make_adapter()
        adapter.snapshot = {**self.values(), "rate": 62, "boost": True}
        before = dict(adapter.snapshot)
        self.assertTrue(adapter.refresh_snapshot_values())
        self.assertEqual(adapter.snapshot, before)
        changed.assert_not_called()
        for key, control in controls.items():
            self.assertEqual(len(control.notifications), 2, key)
        controls["rate"].user_edit(64)
        changed.assert_called_once_with("rate", 64)
        self.assertEqual(adapter.snapshot["rate"], 64)
        controls["boost"].user_edit(False)
        controls["variant"].user_edit(0)
        self.assertEqual(changed.call_args_list[-2].args, ("boost", False))
        self.assertEqual(changed.call_args_list[-1].args, ("variant", "variantA"))

    def test_failed_setter_unwinds_guard_and_next_user_edit_is_real(self):
        adapter, controls, changed = self.make_adapter()
        controls["rate"].fail = True
        self.assertFalse(adapter.refresh_snapshot_values())
        changed.assert_not_called()
        controls["rate"].user_edit(69)
        changed.assert_called_once_with("rate", 69)
        self.assertEqual(adapter.snapshot["rate"], 69)
        controls["rate"].fail = False
        self.assertTrue(adapter.refresh_snapshot_values())
        self.assertEqual(changed.call_count, 1)

    def test_nested_refresh_keeps_outer_guard_until_last_setter_finishes(self):
        adapter, controls, changed = self.make_adapter()
        nested = []
        def reenter():
            controls["rate"].after_set = None
            nested.append(adapter.refresh_snapshot_values())
            # This is still inside the outer programmatic setter.
            adapter.set_value("rate", 99)
        controls["rate"].after_set = reenter
        before = dict(adapter.snapshot)
        self.assertTrue(adapter.refresh_snapshot_values())
        self.assertEqual(nested, [True])
        self.assertEqual(adapter.snapshot, before)
        changed.assert_not_called()
        controls["rate"].user_edit(67)
        changed.assert_called_once_with("rate", 67)

    def test_real_dialog_repeated_voice_variant_presets_do_not_pin_numeric_values_or_reapply(self):
        self.driver.availableVariants = {
            "variantA": ChoiceInfo("variantA", "A"),
            "variantB": ChoiceInfo("variantB", "B"),
        }
        dialog = self.make_dialog()
        adapter = dialog.currentControls
        controls = self.build_emitting_controls(adapter, native_choices=True)
        voice_control = controls["voice"]
        variant_control = controls["variant"]
        dialog._show_profile = Mock(side_effect=AssertionError("unexpected rebuild"))
        dialog._deferOwned = Mock()
        with patch.object(self.session, "select", wraps=self.session.select) as select, \
             patch.object(dialog.store, "set_value", wraps=dialog.store.set_value) as write:
            for voice_index, expected_rate in [(1, 70), (0, 40), (1, 70)]:
                select.reset_mock()
                write.reset_mock()
                voice_control.user_edit(voice_index)
                self.assertEqual(self.driver.rate, expected_rate)
                self.assertEqual(select.call_count, 1)
                self.assertEqual(write.call_count, 1)
                record = dialog.store._working_registry[self.driver.name]["focusNavigation"]
                self.assertLessEqual(set(record["overrides"]), {"voice"})
                self.assertIs(dialog.currentControls, adapter)
                self.assertIs(adapter._controls_by_setting_id["voice"], voice_control)
                self.assertEqual(adapter.snapshot, self.values())
            controls["rate"].user_edit(65)
            select.reset_mock()
            write.reset_mock()
            variant_control.user_edit(0)
            self.assertEqual((self.driver.rate, self.driver.pitch, self.driver.breath), (65, 80, 9))
            self.assertEqual(select.call_count, 1)
            self.assertEqual(write.call_count, 1)
            voice_control.user_edit(0)
            self.assertEqual((self.driver.rate, self.driver.pitch, self.driver.breath), (65, 10, 1))
            record = dialog.store._working_registry[self.driver.name]["focusNavigation"]
            self.assertEqual(record["overrides"], {"rate": 65, "variant": "variantA"})
        dialog._show_profile.assert_not_called()
        dialog._deferOwned.assert_not_called()
        self.assertTrue(controls["rate"].notifications)
        dialog.onCancel(None)
        self.assertEqual(self.values(), self.original)


if __name__ == "__main__":
    unittest.main()
