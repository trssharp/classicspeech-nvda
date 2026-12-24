"""Literal rename transactions, real ConfigObj and disk; control doubles, not live wx."""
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
from configobj import ConfigObj, Section

LITERALS = ('%(missing)s', '%(button)s', '%(defaultProfile)s', '100% %% café 日本語',
            '%(missing', '%(__import__("os").system("echo bad"))s', '%(checked)s')


class LiteralRenameTests(unittest.TestCase):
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
        from globalPlugins._speech_core.schemes import store
        self.folder = Path(self.stack.enter_context(tempfile.TemporaryDirectory(
            prefix='literal-rename-', dir=os.environ.get('TMPDIR'))))
        self.stack.enter_context(patch.object(backup, '_CONFIG_FOLDER_OVERRIDE', str(self.folder)))
        self.stack.enter_context(patch.object(store, '_ROOT_OVERRIDE', str(self.folder / 'Schemes')))
        config.conf.profiles[0] = ConfigObj(copy.deepcopy(dict(config.conf.profiles[0])), encoding='UTF-8')
        config.conf.profiles[0]['native'] = {'value': 'native value', 'ref': '%(value)s'}
        base = wx.Panel.__mro__[1]
        self.stack.enter_context(patch.object(base, 'SetString', lambda c, i, s: c.items.__setitem__(i, (s, c.items[i][1])), create=True))
        self.stack.enter_context(patch.object(base, 'IsChecked', lambda c, i: i in c.__dict__.get('checked', set()), create=True))
        self.manager = self.plugin.processor.verbosity

    def rename(self, dialog, value, state=False):
        import wx
        panel = dialog.tokenEditorPanel.statePanel if state else dialog.tokenEditorPanel.rolePanel
        panel.listCtrl.SetSelection(panel._labels.index('checked' if state else 'button'))
        prompt = type('Prompt', (), {'ShowModal': lambda s: wx.ID_OK,
                      'GetValue': lambda s: value, 'Destroy': lambda s: None})()
        with patch.object(wx, 'TextEntryDialog', return_value=prompt):
            panel.onRenameFromList(None)

    def roundtrip(self, expected):
        import config
        from globalPlugins._speech_core import settings_file
        from globalPlugins._speech_core.settings.config_core import _ensure_classic_speech_section
        base = config.conf.profiles[0]
        base.filename = str(self.folder / 'nvda.ini')
        path = str(self.folder / 'ClassicSpeech' / 'settings.ini')
        settings_file._wrap_nvda_ini_write(base)
        with patch.object(settings_file, '_may_write_files', return_value=True), patch.object(
                settings_file, 'settings_path', return_value=path):
            base.write()
        self.assertNotIn('classicSpeech', ConfigObj(base.filename, encoding='UTF-8'))
        # A new ConfigObj and the real settings loader model a fresh startup.
        config.conf.profiles[0] = ConfigObj(base.filename, encoding='UTF-8')
        with patch.object(settings_file, 'settings_path', return_value=path):
            settings_file.load_into_nvda(config.conf)
        _ensure_classic_speech_section()
        self.manager.load_from_config()
        self.assertEqual(self.manager.get_shape_config(), expected)
        self.assertEqual(self.general_dialog().get_working_shape(), expected)
        self.assertTrue(config.conf.profiles[0].interpolation)
        self.assertEqual(config.conf.profiles[0]['native']['ref'], 'native value')
        self.assertFalse(Path(path + '.corrupted.bak').exists())

    def test_prompt_apply_ok_cancel_close_roundtrip(self):
        for literal in LITERALS:
            for terminal in ('onApply', 'onOK', 'onCancel', 'onClose'):
                with self.subTest(literal=literal, terminal=terminal):
                    self.manager.set_shape_config(self.manager.DEFAULT_SHAPE, save=True)
                    original = self.manager.get_shape_config()
                    dialog = self.general_dialog()
                    self.rename(dialog, literal)
                    self.rename(dialog, '%(button)s', state=True)
                    wanted = dialog.get_working_shape()
                    self.assertEqual(wanted['renames']['button'], literal)
                    result = getattr(dialog, terminal)(self.event())
                    if terminal == 'onApply':
                        self.assertTrue(result)
                    expected = wanted if terminal in ('onApply', 'onOK') else original
                    self.assertEqual(self.manager.get_shape_config(), expected)
                    self.roundtrip(expected)

    def test_apply_then_pending_rename_cancel_preserves_accepted_literal(self):
        dialog = self.general_dialog()
        self.rename(dialog, '%(missing)s')
        self.assertTrue(dialog.onApply(None))
        accepted = self.manager.get_shape_config()
        self.rename(dialog, '%(button)s')
        dialog.onCancel(None)
        self.roundtrip(accepted)

    def test_existing_saved_cyclic_and_parent_references_recover_literally(self):
        from globalPlugins._speech_core import settings_file
        from globalPlugins._speech_core.settings.config_core import _to_plain_data
        self.section()['shapeData'] = {'renames': {
            'button': '%(checked)s', 'checked': '%(button)s',
            'literal % 日本語': '%(defaultProfile)s', 'self': '%(self)s'}}
        expected_renames = {'button': '%(checked)s', 'checked': '%(button)s',
                           'literal % 日本語': '%(defaultProfile)s', 'self': '%(self)s'}
        # Existing broken values can already be saved by the raw disk writer.
        path = str(self.folder / 'saved.ini')
        with patch.object(settings_file, '_may_write_files', return_value=True):
            self.assertTrue(settings_file.write_settings_file(self.section(), path))
        self.section()['shapeData'] = settings_file.load_settings_file(path)['shapeData']
        self.manager.load_from_config()
        self.assertEqual(self.manager.get_renames(), expected_renames)
        self.assertEqual(_to_plain_data(self.section())['shapeData']['renames'], expected_renames)
        self.roundtrip(self.manager.get_shape_config())

    def test_raw_copy_nested_section_subclasses_and_lists_is_detached(self):
        from globalPlugins._speech_core.settings.config_core import _to_plain_data
        class StrictSection(Section):
            def dict(self):
                raise AssertionError('must not use interpolating Section.dict')
            def items(self):
                raise AssertionError('must not use interpolating Section.items')
            def __getitem__(self, key):
                raise AssertionError('must not use interpolating Section.__getitem__')
        base = ConfigObj()
        section = StrictSection(base, 1, base, name='literal')
        dict.__setitem__(section, 'leaf', '%(missing)s')
        dict.__setitem__(section, 'nested', ConfigObj({'value': '%(value)s'}))
        dict.__setitem__(section, 'list', ['%(missing)s', {'unicode': 'é %'}])
        plain = _to_plain_data({'wrapped': section})
        self.assertEqual(plain, {'wrapped': {'leaf': '%(missing)s',
            'nested': {'value': '%(value)s'}, 'list': ['%(missing)s', {'unicode': 'é %'}]}})
        plain['wrapped']['list'][1]['unicode'] = 'changed'
        self.assertEqual(dict.__getitem__(section, 'list')[1]['unicode'], 'é %')


if __name__ == '__main__':
    unittest.main(verbosity=2)
