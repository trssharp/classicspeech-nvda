"""Real dialog/panel reset transactions with isolated ConfigObj disk roundtrips.

Controls are doubles; this does not exercise live wx dispatch or ConfigManager.save.
"""
import copy
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
import classic_speech_presentation_presets_ui_harness as fixtures
from configobj import ConfigObj


class TokenResetTests(unittest.TestCase):
    _controls = fixtures.PresetUITests._controls
    section = fixtures.PresetUITests.section
    general_dialog = fixtures.PresetUITests.general_dialog
    event = fixtures.PresetUITests.event
    tearDown = fixtures.PresetUITests.tearDown

    def setUp(self):
        fixtures.PresetUITests.setUp(self)
        import config
        import wx
        from globalPlugins._speech_core import nvda_settings_backup as backup
        self.folder = Path(self.stack.enter_context(tempfile.TemporaryDirectory()))
        self.stack.enter_context(patch.object(backup, '_CONFIG_FOLDER_OVERRIDE', str(self.folder)))
        config.conf.profiles[0] = ConfigObj(copy.deepcopy(dict(config.conf.profiles[0])), encoding='UTF-8')
        base = wx.Panel.__mro__[1]
        self.stack.enter_context(patch.object(base, 'SetString', lambda c, i, s: c.items.__setitem__(i, (s, c.items[i][1])), create=True))
        self.stack.enter_context(patch.object(base, 'IsChecked', lambda c, i: i in c.__dict__.get('checked', set()), create=True))
        self.manager = self.plugin.processor.verbosity

    def shape(self):
        return self.manager.get_shape_config()

    def edit_tokens(self, dialog):
        import wx
        for panel, label, value in ((dialog.tokenEditorPanel.rolePanel, 'button', 'push'),
                                    (dialog.tokenEditorPanel.statePanel, 'checked', 'chosen')):
            panel.listCtrl.SetSelection(panel._labels.index(label))
            prompt = type('Prompt', (), {'ShowModal': lambda s: wx.ID_OK,
                          'GetValue': lambda s: value, 'Destroy': lambda s: None})()
            with patch.object(wx, 'TextEntryDialog', return_value=prompt):
                panel.onRenameFromList(None)
            panel.onToggleMute(None)
        dialog.tokenEditorPanel.tokenOrderList.SetSelection(0)
        dialog.tokenEditorPanel._moveSelectedOrderItem(1)

    def edit_other(self, dialog):
        timing = dialog.speechTimingPanel
        timing.globalPauseChoice.SetSelection(0)
        timing.pausePlacementChoice.SetSelection(1)
        timing.pauseAfterFinalToken.SetValue(False)
        timing.tokenPauseChoices['role'].SetSelection(2)
        timing.onInlineChanged()
        verbosity = dialog.verbosityPanel
        verbosity.tokenList.Check(0, check=False)
        verbosity.positionModeChoice.SetSelection(0)
        verbosity.readEditFieldContentsCheckBox.SetValue(False)
        verbosity.onInlineProfileChanged()
        panel = dialog.keyLabelsPanel.keyPanel
        panel._workingRenames[panel._labels[0]] = 'pending key'
        dialog.keyLabelsPanel.onInlineChanged()

    def edits(self, dialog, order):
        for action in ((self.edit_tokens, self.edit_other) if order == 'tokens-first'
                       else (self.edit_other, self.edit_tokens)):
            action(dialog)

    def seed(self):
        from globalPlugins._speech_core.settings.profile_config import _save_profile_behavior
        from globalPlugins._speech_core.settings.key_labels_config import _save_key_label_config
        shape = copy.deepcopy(self.manager.DEFAULT_SHAPE)
        shape.update(renames={'button': 'accepted'}, mutedLabels=['checked'], globalPause=177)
        shape['order'][0], shape['order'][1] = shape['order'][1], shape['order'][0]
        self.manager.set_shape_config(shape, save=True)
        profile = self.manager.get_profile_config()
        profile['enabledTokens']['name'] = True
        profile['enabledTokens']['description'] = False
        self.manager.set_profile_config_for('Beginner', profile, save=True)
        _save_profile_behavior('Beginner', {'positionMode': 'off', 'readEditFieldContents': False})
        _save_key_label_config({'renames': {'enter': 'accepted key'}, 'mutedLabels': ['enter']})
        self.section()['presentationPresets'] = 'opaque library preserved'
        self.section()['unrelatedResetSentinel'] = {'opaque': 'keep'}
        self.manager.load_from_config()

    def snapshot(self, dialog):
        from globalPlugins._speech_core.settings.config_core import _to_plain_data
        import config
        return (self.manager.current_profile, self.manager.get_profile_config(),
                _to_plain_data(self.section()), copy.deepcopy(dialog._originalClassicSpeech),
                copy.deepcopy(dialog._originalVerbosityRuntime),
                _to_plain_data(config.conf.profiles[0].get('presentation', {})))

    def reset(self, dialog, category, accepted):
        import wx
        dialog.categoryList.SetSelection(category)
        with patch.object(wx, 'MessageBox', return_value=wx.YES if accepted else 0):
            dialog.onResetCurrentProfile(None)

    def roundtrip(self, expected_shape):
        import config
        from globalPlugins._speech_core import settings_file
        from globalPlugins._speech_core.settings.config_core import _ensure_classic_speech_section
        from globalPlugins._speech_core.settings.key_labels_config import _clone_key_label_config
        base = config.conf.profiles[0]
        base.filename = str(self.folder / 'nvda.ini')
        settings_file._wrap_nvda_ini_write(base)
        before = copy.deepcopy(self.section().dict())
        with patch.object(settings_file, '_may_write_files', return_value=True), patch.object(
                settings_file, 'settings_path', return_value=str(self.folder / 'settings.ini')):
            base.write()
        self.assertNotIn('classicSpeech', ConfigObj(base.filename, encoding='UTF-8'))
        loaded = settings_file.load_settings_file(str(self.folder / 'settings.ini'))
        self.assertEqual(ConfigObj(loaded).dict(), ConfigObj(ConfigObj(before).write()).dict())
        base['classicSpeech'] = loaded
        _ensure_classic_speech_section()
        self.manager.load_from_config()
        self.assertEqual(self.shape(), expected_shape)
        reopened = self.general_dialog()
        self.assertEqual(reopened.get_working_shape(), expected_shape)
        self.assertEqual(reopened.keyLabelsPanel.get_working_key_label_config(), _clone_key_label_config())
        self.assertEqual(reopened.verbosityPanel.get_working_profile_config()['enabledTokens'],
                         self.manager.get_profile_config()['enabledTokens'])

    def test_declined_reset_is_entirely_inert(self):
        for category in (0, 1, 7):
            for order in ('tokens-first', 'other-first'):
                for terminal in ('onApply', 'onOK', 'onCancel', 'onClose'):
                    with self.subTest(category=category, order=order, terminal=terminal):
                        self.seed()
                        dialog = self.general_dialog()
                        original = self.shape()
                        self.edits(dialog, order)
                        edited = dialog.get_working_shape()
                        before = self.snapshot(dialog)
                        self.reset(dialog, category, False)
                        self.assertEqual(self.snapshot(dialog), before)
                        getattr(dialog, terminal)(self.event())
                        expected = edited if terminal in ('onApply', 'onOK') else original
                        self.assertEqual(self.shape(), expected)
                        dialog.onClose(self.event())
                        self.roundtrip(expected)

    def test_confirmed_reset_commits_only_declared_domain(self):
        from globalPlugins._speech_core.settings.constants import TOKEN_ORDER_KINDS
        for category in (0, 1, 7):
            for order in ('tokens-first', 'other-first'):
                for terminal in ('onApply', 'onOK', 'onCancel', 'onClose'):
                    with self.subTest(category=category, order=order, terminal=terminal):
                        self.seed()
                        dialog = self.general_dialog()
                        baseline = copy.deepcopy(dialog._originalClassicSpeech)
                        original = self.shape()
                        self.edits(dialog, order)
                        edited = dialog.get_working_shape()
                        self.reset(dialog, category, True)
                        expected = copy.deepcopy(edited if terminal in ('onApply', 'onOK') else original)
                        if category == 1:
                            expected.update(order=list(TOKEN_ORDER_KINDS), renames={}, mutedLabels=[])
                        # Reset must retain the unrelated working preview, not silently discard it.
                        preview = copy.deepcopy(edited)
                        if category == 1:
                            preview.update(order=list(TOKEN_ORDER_KINDS), renames={}, mutedLabels=[])
                        self.assertEqual(self.shape(), preview)
                        self.assertEqual(dialog.get_working_shape(), preview)
                        # No unrelated shape fields may be committed by an immediate reset.
                        raw = self.section().dict()
                        if category != 1:
                            self.assertEqual(raw['shapeData'], baseline['shapeData'])
                        else:
                            wanted = copy.deepcopy(baseline['shapeData'])
                            wanted.update(order=list(TOKEN_ORDER_KINDS), renames={}, mutedLabels=[])
                            self.assertEqual(raw['shapeData'], wanted)
                        self.assertEqual(raw['presentationPresets'], baseline['presentationPresets'])
                        self.assertEqual(raw['unrelatedResetSentinel'], baseline['unrelatedResetSentinel'])
                        getattr(dialog, terminal)(self.event())
                        self.assertEqual(self.shape(), expected)
                        enabled = self.manager.get_profile_config()['enabledTokens']
                        self.assertEqual(enabled['name'], category == 0 or terminal in ('onCancel', 'onClose'))
                        self.assertEqual(enabled['description'], category == 0)
                        if terminal in ('onCancel', 'onClose'):
                            raw = self.section().dict()
                            for field in ('profileData', 'profileBehaviorData', 'keyLabelData'):
                                if field == 'keyLabelData' and category == 7:
                                    continue
                                if field in ('profileData', 'profileBehaviorData') and category == 0:
                                    self.assertFalse(raw[field].get('Beginner', {}))
                                else:
                                    self.assertEqual(raw.get(field), baseline.get(field))
                        if category == 7:
                            self.assertEqual(dialog.keyLabelsPanel.get_working_key_label_config(),
                                             {'renames': {}, 'mutedLabels': []})
                        dialog.onClose(self.event())
                        self.roundtrip(expected)

    def test_inactive_profile_reset_does_not_accept_profile_switch_or_other_profile_edits(self):
        from globalPlugins._speech_core.settings.profile_config import _save_profile_behavior
        self.seed()
        profile = self.manager.get_profile_config_for('Intermediate')
        profile['enabledTokens']['name'] = False
        self.manager.set_profile_config_for('Intermediate', profile, save=True)
        _save_profile_behavior('Intermediate', {'positionMode': 'off', 'readEditFieldContents': False})
        dialog = self.general_dialog()
        accepted = copy.deepcopy(dialog._originalClassicSpeech)
        accepted_runtime = copy.deepcopy(dialog._originalVerbosityRuntime)
        self.edits(dialog, 'tokens-first')
        dialog.verbosityPanel.activeProfileChoice.SetSelection(1)
        dialog.verbosityPanel.onActiveProfileChanged()
        self.reset(dialog, 0, True)
        self.assertEqual(self.manager.current_profile, 'Intermediate')
        self.assertEqual(self.section()['defaultProfile'], accepted['defaultProfile'])
        self.assertFalse(dialog.verbosityPanel.get_working_profile_config()['enabledTokens']['name'] is False)
        dialog.onCancel(None)
        self.assertEqual((self.manager.current_profile, self.manager.get_profile_config()), accepted_runtime)
        current = self.section().dict()
        for key in ('profileData', 'profileBehaviorData'):
            self.assertFalse(current[key].get('Intermediate', {}))
            self.assertEqual(current[key]['Beginner'], accepted[key]['Beginner'])
        self.roundtrip({key: accepted_runtime[1][key] for key in self.manager.DEFAULT_SHAPE})

    def test_reset_preserves_unrelated_raw_presence_and_native_targets(self):
        from globalPlugins._speech_core.settings.config_core import _to_plain_data
        import config
        for category in (0, 1, 7):
            with self.subTest(category=category):
                self.seed()
                self.section().pop('presentationPresets', None)
                self.section().pop('hotkeyFormat', None)
                if category != 1:
                    self.section().pop('shapeData', None)
                dialog = self.general_dialog()
                baseline = copy.deepcopy(dialog._originalClassicSpeech)
                native = _to_plain_data(config.conf.profiles[0].get('keyboard', {}))
                self.edits(dialog, 'other-first')
                self.reset(dialog, category, True)
                dialog.onCancel(None)
                current = self.section().dict()
                self.assertNotIn('presentationPresets', current)
                self.assertNotIn('hotkeyFormat', current)
                if category != 1:
                    self.assertNotIn('shapeData', current)
                self.assertEqual(current['unrelatedResetSentinel'], baseline['unrelatedResetSentinel'])
                self.assertEqual(_to_plain_data(config.conf.profiles[0].get('keyboard', {})), native)

    def preview_enter(self, dialog):
        import keyLabels
        panel = dialog.keyLabelsPanel.keyPanel
        panel._workingRenames['enter'] = 'pending Enter'
        panel._workingMuted = set()
        dialog.keyLabelsPanel.onInlineChanged()
        self.assertEqual(keyLabels.localizedKeyLabels['enter'], 'pending Enter')
        return dict(keyLabels.localizedKeyLabels)

    def test_reset_restores_actual_key_label_preview_without_accepting_it(self):
        import keyLabels
        from globalPlugins._speech_core.key_labels import apply_key_labels_live
        apply_key_labels_live({'renames': {}, 'mutedLabels': []})
        defaults = dict(keyLabels.localizedKeyLabels)
        for category in (0, 1, 7):
            for terminal in ('onApply', 'onOK', 'onCancel', 'onClose'):
                with self.subTest(category=category, terminal=terminal):
                    self.seed()
                    dialog = self.general_dialog()
                    saved = copy.deepcopy(self.section()['keyLabelData'].dict())
                    preview = self.preview_enter(dialog)
                    self.reset(dialog, category, True)
                    wanted = defaults if category == 7 else preview
                    self.assertEqual(dict(keyLabels.localizedKeyLabels), wanted)
                    if category != 7:
                        self.assertEqual(self.section()['keyLabelData'].dict(), saved)
                        self.assertEqual(dialog._originalClassicSpeech['keyLabelData'], saved)
                    getattr(dialog, terminal)(self.event())
                    if category != 7 and terminal in ('onCancel', 'onClose'):
                        self.assertEqual(keyLabels.localizedKeyLabels['enter'], '')
                        self.assertEqual(self.section()['keyLabelData'].dict(), saved)
                    else:
                        self.assertEqual(dict(keyLabels.localizedKeyLabels), wanted)
                    dialog.onClose(self.event())

    def test_key_label_preview_survives_reset_save_and_restore_exceptions(self):
        import keyLabels
        from globalPlugins._speech_core.key_labels import apply_key_labels_live
        apply_key_labels_live({'renames': {}, 'mutedLabels': []})
        defaults = dict(keyLabels.localizedKeyLabels)
        for category in (0, 1, 7):
            for failure in ('save', 'restore'):
                with self.subTest(category=category, failure=failure):
                    self.seed()
                    dialog = self.general_dialog()
                    saved = copy.deepcopy(self.section()['keyLabelData'].dict())
                    preview = self.preview_enter(dialog)
                    accept = dialog._acceptImmediateReset
                    restore = dialog._restoreTransactionBaseline
                    calls = []

                    def fail_save(saved_reset, preview_reset, paths):
                        def fail():
                            raise RuntimeError('injected reset save failure')
                        return accept(fail, preview_reset, paths)

                    def fail_restore():
                        restore()
                        calls.append(True)
                        if len(calls) == 2:
                            raise RuntimeError('injected preview restore failure')

                    target = '_acceptImmediateReset' if failure == 'save' else '_restoreTransactionBaseline'
                    replacement = fail_save if failure == 'save' else fail_restore
                    with patch.object(dialog, target, replacement):
                        with self.assertRaisesRegex(RuntimeError, 'injected'):
                            self.reset(dialog, category, True)
                    self.assertEqual(dict(keyLabels.localizedKeyLabels), defaults if category == 7 else preview)
                    if category != 7:
                        self.assertEqual(self.section()['keyLabelData'].dict(), saved)
                        self.assertEqual(dialog._originalClassicSpeech['keyLabelData'], saved)
                    dialog.onCancel(None)
                    if category != 7 or failure == 'save':
                        self.assertEqual(keyLabels.localizedKeyLabels['enter'], '')
                    else:
                        self.assertEqual(dict(keyLabels.localizedKeyLabels), defaults)

    def test_apply_then_reset_then_cancel_keeps_accepted_unrelated_edits(self):
        for category in (0, 1, 7):
            with self.subTest(category=category):
                self.seed()
                dialog = self.general_dialog()
                self.edits(dialog, 'other-first')
                self.assertTrue(dialog.onApply(None))
                accepted = self.shape()
                self.edit_tokens(dialog)
                self.reset(dialog, category, True)
                dialog.onCancel(None)
                if category == 1:
                    from globalPlugins._speech_core.settings.constants import TOKEN_ORDER_KINDS
                    accepted.update(order=list(TOKEN_ORDER_KINDS), renames={}, mutedLabels=[])
                self.assertEqual(self.shape(), accepted)
                self.roundtrip(accepted)


if __name__ == '__main__':
    unittest.main(verbosity=2)
