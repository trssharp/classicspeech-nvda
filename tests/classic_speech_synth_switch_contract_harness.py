"""Behavioral NVDA source contract for queue-owned same-synth profiles."""
from __future__ import annotations

import ast
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from classic_speech_nvda_master_harness import NVDA_SOURCE


class NVDAMasterFullSynthOverlayContractTests(unittest.TestCase):
    def native_switch(self, selected="testSynth", output="testDevice"):
        """Execute the actual reference handler without loading NVDA or audio."""
        path = NVDA_SOURCE / "synthDriverHandler.py"
        tree = ast.parse(path.read_text(encoding="utf-8"))
        method = next(node for node in tree.body
                      if isinstance(node, ast.FunctionDef)
                      and node.name == "handlePostConfigProfileSwitch")
        driver = SimpleNamespace(name="testSynth", loadSettings=Mock())
        select = Mock(return_value=True)
        env = {
            "config": SimpleNamespace(conf={
                "speech": {"synth": selected},
                "audio": {"outputDevice": output},
            }),
            "_curSynth": driver,
            "_audioOutputDevice": "testDevice",
            # Old/new upstream implementations use different internal entry points.
            "setSynth": select,
            "_setSynth": select,
            "synthChanged": SimpleNamespace(notify=Mock()),
            "defaultSynthPriorityList": ["testSynth"],
        }
        exec(compile(ast.Module(body=[method], type_ignores=[]), str(path), "exec"), env)
        return env["handlePostConfigProfileSwitch"], driver, select

    def test_speech_manager_preserves_queue_profile_switch_contract(self):
        manager = (NVDA_SOURCE / "speech" / "manager.py").read_text(encoding="utf-8")
        self.assertIn("isinstance(command, ConfigProfileTriggerCommand)", manager)
        self.assertIn("handlePostConfigProfileSwitch(resetSpeechIfNeeded=False)", manager)
        self.assertIn("while queue.pendingSequences and isinstance(", manager)

    def test_same_synth_and_output_reload_changed_settings_without_replacing_driver(self):
        switch, driver, select = self.native_switch()
        switch(resetSpeechIfNeeded=False)
        driver.loadSettings.assert_called_once_with(onlyChanged=True)
        select.assert_not_called()

    def test_changed_synth_does_not_use_same_synth_reload(self):
        switch, driver, select = self.native_switch(selected="differentSynth")
        switch(resetSpeechIfNeeded=False)
        select.assert_called_once_with("differentSynth")
        driver.loadSettings.assert_not_called()

    def test_changed_audio_output_does_not_use_same_synth_reload(self):
        switch, driver, select = self.native_switch(output="differentDevice")
        switch(resetSpeechIfNeeded=False)
        select.assert_called_once_with("testSynth")
        driver.loadSettings.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
