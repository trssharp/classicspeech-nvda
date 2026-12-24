"""Voice Profile Preview lifecycle and sharing regressions."""
from __future__ import annotations
import json
import tempfile
import types
import unittest
from pathlib import Path
from classic_speech_voice_profiles_harness import FakeDriver, VoiceDefaultDriver, FakeAction, FakeTimer, nvda_harness, config


class PreviewLifecycleTests(unittest.TestCase):
	def setUp(self):
		from _speech_core.settings.voice_profiles_preview import PreviewEvents

		self.driver = FakeDriver()
		self.other_driver = FakeDriver("other")
		self.driver.cancel_calls = 0
		self.other_driver.cancel_calls = 0
		self.driver.cancel = lambda: setattr(self.driver, "cancel_calls", self.driver.cancel_calls + 1)
		self.other_driver.cancel = lambda: setattr(self.other_driver, "cancel_calls", self.other_driver.cancel_calls + 1)
		self.index = FakeAction()
		self.done = FakeAction()
		self.changed = FakeAction()
		self.canceled = FakeAction()
		self.events = PreviewEvents(self.index, self.done, self.changed, self.canceled)
		self.active_driver = self.driver
		self.timers = []
		self.spoken = []
		self.finished = []
		self.restore_errors = []
		self.next_token = 700

	def _controller(self, snapshot=None, speak=None, driver_getter=None):
		from _speech_core.settings.voice_profiles_preview import VoiceProfilePreviewController

		def schedule(seconds, callback):
			timer = FakeTimer(seconds, callback)
			self.timers.append(timer)
			return timer

		def token_factory():
			self.next_token += 1
			return self.next_token

		return VoiceProfilePreviewController(
			snapshot or {"voice": "voiceB", "rate": 80, "rateBoost": True},
			"A test preview.",
			speak=speak or self.spoken.append,
			index_command_factory=lambda token: ("index", token),
			events=self.events,
			scheduler=schedule,
			token_factory=token_factory,
			active_synth_getter=driver_getter or (lambda: self.active_driver),
			on_restore_error=self.restore_errors.append,
			on_finished=self.finished.append,
		)

	def _assert_restored(self):
		self.assertEqual((self.driver.voice, self.driver.rate, self.driver.rateBoost), ("voiceA", 45, False))

	def test_success_requires_matching_index_then_matching_done(self):
		controller = self._controller()
		self.assertTrue(controller.start())
		self.assertEqual(self.spoken, [["A test preview.", ("index", controller.token)]])
		self.assertEqual((self.driver.voice, self.driver.rate, self.driver.rateBoost), ("voiceB", 80, True))
		self.done.emit(synth=self.driver)  # Completion before our terminal index.
		self.index.emit(synth=self.other_driver, index=controller.token)
		self.index.emit(synth=self.driver, index=controller.token + 1)
		self.assertTrue(controller.active)
		self.index.emit(synth=self.driver, index=controller.token)
		self.done.emit(synth=self.other_driver)
		self.assertTrue(controller.active)
		self.done.emit(synth=self.driver)
		self.assertFalse(controller.active)
		self.assertEqual(self.finished, ["completed"])
		self.assertTrue(self.timers[0].stopped)
		self._assert_restored()

	def test_preview_uses_selected_voice_native_defaults_then_explicit_overrides(self):
		from _speech_core.settings.voice_profiles_preview import VoiceProfilePreviewController

		driver = VoiceDefaultDriver()
		observed = []
		controller = VoiceProfilePreviewController(
			{"voice": "voiceB", "variant": "variantA", "pitch": 33},
			"A test preview.",
			speak=lambda sequence: observed.append((driver.voice, driver.rate, driver.pitch, driver.breath)),
			index_command_factory=lambda token: ("index", token),
			events=self.events,
			scheduler=lambda seconds, callback: FakeTimer(seconds, callback),
			token_factory=lambda: 901,
			active_synth_getter=lambda: driver,
		)
		controller.start()
		self.assertEqual(observed, [("voiceB", 70, 33, 9)])
		controller.cancel()
		self.assertEqual((driver.voice, driver.rate, driver.pitch, driver.breath), ("voiceA", 40, 10, 1))

	def test_global_cancel_race_is_terminal_and_late_events_are_noops(self):
		controller = self._controller()
		controller.start()
		self.canceled.emit()
		self._assert_restored()
		self.assertEqual(self.finished, ["speechCanceled"])
		self.index.emit(synth=self.driver, index=controller.token)
		self.done.emit(synth=self.driver)
		self.timers[0].fire()
		self.assertEqual(self.finished, ["speechCanceled"])
		self.assertEqual(self.driver.cancel_calls, 0)

	def test_cancel_during_speak_restores_without_arming_a_late_timeout(self):
		controller = self._controller(speak=lambda sequence: self.canceled.emit())
		self.assertTrue(controller.start())
		self.assertFalse(controller.active)
		self.assertEqual(self.finished, ["speechCanceled"])
		self.assertEqual(self.timers, [])
		self._assert_restored()

	def test_explicit_cancel_cancels_only_captured_active_driver_and_restores(self):
		controller = self._controller()
		controller.start()
		controller.cancel()
		self.assertEqual(self.driver.cancel_calls, 1)
		self.assertEqual(self.other_driver.cancel_calls, 0)
		self.assertEqual(self.finished, ["canceled"])
		self._assert_restored()
		self.assertEqual(len(self.index.handlers), 0)
		controller.cancel()
		self.assertEqual(self.driver.cancel_calls, 1)

	def test_timeout_cancels_only_captured_active_driver_then_restores(self):
		controller = self._controller()
		controller.start()
		self.assertGreaterEqual(self.timers[0].seconds, 15)
		self.assertLessEqual(self.timers[0].seconds, 30)
		self.timers[0].fire()
		self.assertEqual(self.driver.cancel_calls, 1)
		self.assertEqual(self.finished, ["timedOut"])
		self._assert_restored()

	def test_start_failures_restore_and_release_busy(self):
		controller = self._controller(speak=lambda sequence: (_ for _ in ()).throw(RuntimeError("speak failed")))
		with self.assertRaisesRegex(RuntimeError, "speak failed"):
			controller.start()
		self.assertFalse(controller.active)
		self._assert_restored()
		self.assertEqual(self.finished, ["startError"])

		class ApplyFailingDriver(FakeDriver):
			def __init__(self):
				super().__init__()
				self.fail_apply = True
			def __setattr__(self, name, value):
				if name == "rate" and value == 80 and getattr(self, "fail_apply", False):
					raise RuntimeError("apply failed")
				super().__setattr__(name, value)

		failing = ApplyFailingDriver()
		self.active_driver = failing
		controller = self._controller()
		with self.assertRaisesRegex(RuntimeError, "apply failed"):
			controller.start()
		self.assertFalse(controller.active)
		self.assertEqual((failing.voice, failing.rate, failing.rateBoost), ("voiceA", 45, False))

	def test_restore_error_continues_duplicate_start_rejected_and_synth_change_ends_preview(self):
		class RestoreFailingDriver(FakeDriver):
			def __init__(self):
				super().__init__()
				self.fail_restore = True
			def __setattr__(self, name, value):
				if name == "rate" and value == 45 and getattr(self, "fail_restore", False):
					raise RuntimeError("restore failed")
				super().__setattr__(name, value)

		self.driver = RestoreFailingDriver()
		self.driver.cancel_calls = 0
		self.driver.cancel = lambda: setattr(self.driver, "cancel_calls", self.driver.cancel_calls + 1)
		self.active_driver = self.driver
		controller = self._controller()
		self.assertTrue(controller.start())
		self.assertFalse(controller.start())
		self.changed.emit(synth=self.other_driver)
		self.assertEqual(self.finished, ["synthChanged"])
		self.assertEqual(self.restore_errors, ["rate"])
		self.assertEqual(self.driver.voice, "voiceA")
		self.assertFalse(self.driver.rateBoost)



class VoiceProfileSharingTests(unittest.TestCase):
	def setUp(self):
		nvda_harness.ClassicSpeechNVDAConfigStartupTests().setUp()
		nvda_harness._import_classic_speech_like_nvda()
		self.driver = FakeDriver()
		self.folder = tempfile.TemporaryDirectory()
		self.addCleanup(self.folder.cleanup)

	def tearDown(self):
		nvda_harness._reset_global_plugin_imports()

	def path(self, name="mine"):
		return str(Path(self.folder.name) / f"{name}.classicspeech-voices")

	def test_export_then_import_on_another_computer(self):
		from globalPlugins._speech_core.settings import voice_profile_packages as packages
		from globalPlugins._speech_core.settings.voice_profiles_config import VoiceProfileStore

		store = VoiceProfileStore(self.driver)
		store.set_value("mouse", "rate", 80)
		written = packages.write_voice_profiles(self.path(), store.shareable_profiles())
		self.assertEqual(written["fakeSynth"]["mouse"]["overrides"], {"rate": 80})
		self.assertEqual(sorted(written["fakeSynth"]), ["mouse"])
		# Another computer already has profiles for another synthesizer.
		config.conf.profiles[0].setdefault("classicSpeech", {})["voiceProfileData"] = json.dumps({
			"otherSynth": {"mouse": {"baseline": {"rate": 20}, "overrides": {"rate": 30}}},
		})
		receiver = VoiceProfileStore(FakeDriver("otherSynth"))
		self.assertEqual(receiver.import_profiles(packages.read_voice_profiles(self.path())), ["fakeSynth"])
		receiver.apply()
		persisted = json.loads(config.conf.profiles[0]["classicSpeech"]["voiceProfileData"])
		self.assertEqual(persisted["fakeSynth"]["mouse"]["overrides"], {"rate": 80})
		self.assertEqual(persisted["otherSynth"]["mouse"]["overrides"], {"rate": 30})

	def test_cancel_after_import_keeps_the_saved_profiles(self):
		from globalPlugins._speech_core.settings import voice_profile_packages as packages
		from globalPlugins._speech_core.settings.voice_profiles_config import VoiceProfileStore

		packages.write_voice_profiles(self.path(), {
			"fakeSynth": {"mouse": {"baseline": {"rate": 45}, "overrides": {"rate": 99}}},
		})
		store = VoiceProfileStore(self.driver)
		store.import_profiles(packages.read_voice_profiles(self.path()))
		self.assertEqual(store.get_snapshot("mouse")["rate"], 99)
		store.cancel()
		self.assertNotEqual(store.get_snapshot("mouse").get("rate"), 99)

	def test_imported_profiles_keep_only_known_categories_and_plain_values(self):
		from globalPlugins._speech_core.settings import voice_profile_packages as packages

		Path(self.path()).write_text(json.dumps({
			"format": packages.VOICES_FORMAT,
			"version": 1,
			"synthesizers": {"fakeSynth": {
				"mouse": {
					"baseline": {"rate": 40, "voice": "voiceA", "bad": [1, 2]},
					"overrides": {"rate": 90, "nested": {"x": 1}},
				},
				"notACategory": {"baseline": {}, "overrides": {"rate": 1}},
			}},
		}), encoding="utf-8")
		self.assertEqual(packages.read_voice_profiles(self.path()), {"fakeSynth": {"mouse": {
			"baseline": {"rate": 40, "voice": "voiceA"},
			"overrides": {"rate": 90},
		}}})

	def test_files_that_are_not_voice_profiles_are_refused(self):
		from globalPlugins._speech_core.settings import voice_profile_packages as packages

		cases = {
			"text": "not json",
			"other": json.dumps({"format": "something else", "synthesizers": {}}),
			"empty": json.dumps({"format": packages.VOICES_FORMAT, "synthesizers": {}}),
			"unknown": json.dumps({"format": packages.VOICES_FORMAT, "synthesizers": {
				"fakeSynth": {"notACategory": {"rate": 1}},
			}}),
		}
		for name, text in cases.items():
			Path(self.path(name)).write_text(text, encoding="utf-8")
			with self.assertRaises(packages.VoiceProfilesFileError, msg=name):
				packages.read_voice_profiles(self.path(name))

	def test_import_button_marks_changes_and_refreshes_the_category(self):
		from globalPlugins._speech_core.settings import voice_profile_packages as packages
		from globalPlugins._speech_core.settings import voice_profiles_dialog as dialog_module
		from globalPlugins._speech_core.settings.voice_profiles_config import VoiceProfileStore

		packages.write_voice_profiles(self.path(), {
			"otherSynth": {"mouse": {"baseline": {"rate": 45}, "overrides": {"rate": 99}}},
		})
		calls = []
		messages = []
		dialog = types.SimpleNamespace(
			store=VoiceProfileStore(self.driver),
			currentProfileId="mouse",
			_cancelPreview=lambda: None,
			_markDirty=lambda: calls.append("dirty"),
			_show_profile=lambda row: calls.append(("show", row.profile_id)),
			_message=lambda text, title, icon=None: messages.append(text),
		)
		original = dialog_module.choose_import_path
		dialog_module.choose_import_path = lambda *args, **kwargs: self.path()
		try:
			dialog_module.VoiceProfilesDialog.onImportProfiles(dialog, None)
		finally:
			dialog_module.choose_import_path = original
		self.assertEqual(calls, ["dirty", ("show", "mouse")])
		self.assertEqual(len(messages), 1)
		self.assertIn("Imported voice profiles for otherSynth. Press OK or Apply to keep them.", messages[0])
		self.assertIn("no voice profiles for your current synthesizer", messages[0])


if __name__ == "__main__":
	unittest.main()
