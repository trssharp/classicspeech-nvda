"""Main settings transaction with the real Custom Labels panel and library."""
import importlib
import json
from contextlib import ExitStack
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

NATIVE = "--native" in sys.argv
if NATIVE:
    sys.argv.remove("--native")
    import wx as real_wx
    import wx.lib.scrolledpanel

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import classic_speech_nvda_master_harness as nvda
from custom_labels_nvda_fixture import install_base_object

install_base_object(nvda.NVDA_SOURCE)


class CustomLabelsSettingsTests(unittest.TestCase):
    def setUp(self):
        case = nvda.ClassicSpeechNVDAConfigStartupTests()
        case.setUp()
        self.addCleanup(case.tearDown)
        self.plugin_module = nvda._import_classic_speech_like_nvda()
        prefix = self.plugin_module.__package__ + '._speech_core.'
        self.dialog_module = importlib.import_module(prefix + 'settings.dialog')
        self.panel_module = importlib.import_module(prefix + 'settings.custom_labels_panel')
        self.store = importlib.import_module(prefix + 'custom_labels.store')
        runtime = importlib.import_module(prefix + 'custom_labels.runtime')
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.lib = self.store.Library(Path(temp.name) / 'Labels')
        self.runtime = runtime.Runtime(self.lib, safe=lambda: True)
        self.selector = {'version': 1, 'app': 'example|example product', 'backend': 'UIA',
                         'role': 'BUTTON', 'id': '1', 'class': 'Button',
                         'container': {'role': 'DIALOG', 'id': '2', 'class': 'Dialog'}}
        self.say = self.enterContext(patch.object(self.panel_module, 'speak_message'))

    def open_settings(self):
        # Keep the real label panel, dialog constructor and transaction handlers.
        # Model the checkbox event/state; unrelated page content is out of scope.
        wx = self.dialog_module.wx

        class CheckBox(wx.CheckBox):
            def Bind(self, event, handler):
                self.bound_event, self.handler = event, handler

            def SetValue(self, value):
                self.value = value

            def GetValue(self):
                return self.value

            def Enable(self, enabled):
                self.enabled = enabled

            def IsEnabled(self):
                return self.enabled

        class ListBox(wx.ListBox):
            items = ()
            selection = wx.NOT_FOUND
            focused = False

            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                self.handlers = {}

            def Bind(self, event, handler):
                self.handlers[event] = handler

            def SetItems(self, items):
                self.items = tuple(items)
                self.selection = wx.NOT_FOUND

            def GetItems(self):
                return self.items

            def GetString(self, index):
                return self.items[index]

            def GetSelection(self):
                return self.selection

            def SetSelection(self, index):
                assert 0 <= index < len(self.items)
                self.selection = index

            def SetFocus(self):
                self.focused = True

            def HasFocus(self):
                return self.focused

        class TextCtrl(wx.TextCtrl):
            value = ''

            def Bind(self, event, handler):
                self.handler = handler

            def SetValue(self, value):
                self.value = value
                self.handler(None)

            def GetValue(self):
                return self.value

        class Button(wx.Button):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                self.handlers = {}
                self.focused = False

            def Bind(self, event, handler):
                self.handlers[event] = handler

            def Enable(self, value):
                self.enabled = value

            def IsEnabled(self):
                return self.enabled

            def HasFocus(self):
                return self.focused

        with ExitStack() as stack:
            for name, obj in vars(self.dialog_module).items():
                if name.endswith('Panel') and isinstance(obj, type) and name != 'CustomLabelsPanel':
                    stack.enter_context(patch.object(self.dialog_module, name, wx.Panel))
            for control in (CheckBox, ListBox, TextCtrl, Button):
                stack.enter_context(patch.object(wx, control.__name__, control))
            d = self.dialog_module.ClassicSpeechDialog(None, custom_label_runtime=self.runtime)
        d._saveOtherSettings = Mock()
        d.Destroy = Mock()
        index = d.CATEGORY_NAMES.index('Custom Labels')
        self.assertIs(d.dynamicPanels[index], d.customLabelsPanel)
        d._showPanelByIndex(index)
        self.assertEqual(d.CATEGORY_NAMES.count('Custom Labels'), 1)
        return d

    def test_automatic_dependencies_apply_cancel_ok_and_quick_edit(self):
        d = self.open_settings()
        p = d.customLabelsPanel
        boxes = (p.focusBox, p.reviewBox, p.notifyBox, p.descriptionBox, p.positionBox, p.numberBox)
        self.assertFalse(any(box.GetValue() or box.IsEnabled() for box in boxes))
        def check(box, value):
            box.SetValue(value)
            box.handler(None)
        check(p.enabledBox, True)
        self.assertTrue(p.focusBox.IsEnabled() and p.reviewBox.IsEnabled())
        self.assertFalse(p.notifyBox.IsEnabled())
        check(p.focusBox, True)
        self.assertTrue(p.notifyBox.IsEnabled())
        check(p.notifyBox, True)
        for option in (p.positionBox, p.descriptionBox, p.numberBox):
            self.assertTrue(option.IsEnabled())
            check(option, True)
        self.assertTrue(d.onApply(None))
        self.lib.commit(self.selector, "Saved", True)
        check(p.focusBox, False)
        self.assertFalse(p.notifyBox.IsEnabled())
        check(p.reviewBox, True)
        self.assertTrue(p.notifyBox.IsEnabled())
        d.onCancel(None)
        fresh = lambda: self.store.Library(self.lib.path.parent).automatic
        self.assertEqual(vars(fresh()), dict(focus=True, review=False, notify=True, descriptions=True, positional=True, numbers=True))
        d = self.open_settings()
        p = d.customLabelsPanel
        check(p.reviewBox, True)
        check(p.notifyBox, False)
        d.onOK(None)
        self.assertEqual(vars(fresh()), dict(focus=True, review=True, notify=False, descriptions=True, positional=True, numbers=True))
        d = self.open_settings()
        check(d.customLabelsPanel.focusBox, False)
        d.onClose(Mock())
        self.assertTrue(fresh().focus)

    def test_apply_rebases_and_ok_persists_without_replacing_records(self):
        d = self.open_settings()
        box = d.customLabelsPanel.enabledBox
        self.assertFalse(box.GetValue())
        self.assertEqual(box.ctorKwargs['label'], '&Enable custom labels')
        self.assertIs(box.bound_event, self.dialog_module.wx.EVT_CHECKBOX)
        d.applyBtn.Enable = Mock()
        box.SetValue(True)
        box.handler(None)
        d.applyBtn.Enable.assert_called_once_with(True)
        self.assertFalse(self.lib.path.exists())
        self.lib.commit(self.selector, 'Added after opening', False)
        with patch.object(self.store.os, 'replace', wraps=self.store.os.replace) as replace:
            self.assertTrue(d.onApply(None))
            self.assertEqual(replace.call_count, 1)
            self.assertTrue(self.lib.enabled)
            self.assertTrue(self.store.Library(self.lib.path.parent).enabled)
            self.assertTrue(d.onApply(None))
            self.assertEqual(replace.call_count, 1)
            box.SetValue(False)
            d.onOK(None)
            self.assertEqual(replace.call_count, 2)
        d.Destroy.assert_called_once_with()
        fresh = self.store.Library(self.lib.path.parent)
        self.assertFalse(fresh.enabled)
        self.assertEqual(fresh.lookup(self.selector), 'Added after opening')

    def test_cancel_and_close_never_write_and_leave_applied_state(self):
        for close in (False, True):
            with self.subTest(close=close):
                d = self.open_settings()
                d.customLabelsPanel.enabledBox.SetValue(True)
                with patch.object(self.lib, 'commit_batch') as commit:
                    event = Mock()
                    (d.onClose if close else d.onCancel)(event)
                    commit.assert_not_called()
                    if close:
                        event.Skip.assert_called_once_with()
                self.assertFalse(self.lib.path.exists())
        d = self.open_settings()
        d.customLabelsPanel.enabledBox.SetValue(True)
        self.assertTrue(d.onApply(None))
        self.lib.commit(self.selector, 'Later record', True)
        before = self.lib.path.read_bytes()
        d.customLabelsPanel.enabledBox.SetValue(False)
        d.onClose(Mock())
        self.assertTrue(self.lib.enabled)
        self.assertEqual(self.lib.path.read_bytes(), before)

    def test_untouched_preference_never_writes_or_overwrites_current_value(self):
        d = self.open_settings()
        with patch.object(self.lib, 'commit_batch') as commit:
            self.assertTrue(d.onApply(None))
            commit.assert_not_called()
        self.assertFalse(self.lib.path.exists())
        self.lib.commit(self.selector, 'Updated elsewhere', True)
        before = self.lib.path.read_bytes()
        d.onOK(None)
        self.assertTrue(self.lib.enabled)
        self.assertEqual(self.lib.path.read_bytes(), before)

    def test_failed_atomic_write_keeps_ok_open_and_can_retry(self):
        self.lib.commit(self.selector, 'Saved record', False)
        d = self.open_settings()
        before = self.lib.path.read_bytes()
        d.customLabelsPanel.enabledBox.SetValue(True)
        with patch.object(self.store.os, 'replace', side_effect=OSError('denied')):
            d.onOK(None)
        d.Destroy.assert_not_called()
        self.assertFalse(self.lib.enabled)
        self.assertEqual(self.lib.path.read_bytes(), before)
        self.assertEqual(list(self.lib.path.parent.iterdir()), [self.lib.path])
        self.say.assert_called_once_with('Custom Labels could not be saved. The previous library is unchanged.')
        d.onOK(None)
        self.assertTrue(self.lib.enabled)
        d.Destroy.assert_called_once_with()

    def test_read_only_and_disk_policy_block_edits_without_blocking_other_settings(self):
        self.lib.path.parent.mkdir()
        raw = b'{"schema": 2}'
        self.lib.path.write_bytes(raw)
        self.runtime.library = self.lib = self.store.Library(self.lib.path.parent)
        d = self.open_settings()
        self.assertFalse(d.customLabelsPanel.enabledBox.IsEnabled())
        self.assertTrue(d.onApply(None))
        self.assertEqual(self.lib.path.read_bytes(), raw)
        d = self.open_settings()
        d.customLabelsPanel.enabledBox.SetValue(True)
        self.assertFalse(d.onApply(None))
        d._saveOtherSettings.assert_not_called()
        self.say.assert_called_with('The Custom Labels library is read-only.')
        self.assertEqual(self.lib.path.read_bytes(), raw)
        self.lib.path.unlink()
        self.runtime.library = self.lib = self.store.Library(self.lib.path.parent)
        d = self.open_settings()
        d.customLabelsPanel.enabledBox.SetValue(True)
        self.runtime.can_write = lambda: False
        self.assertFalse(d.onApply(None))
        d._saveOtherSettings.assert_not_called()
        self.say.assert_called_with('Custom Labels cannot be saved while NVDA disk writes are disabled.')
        self.assertFalse(self.lib.path.exists())

    def test_unrelated_settings_failure_does_not_write_label_preference(self):
        d = self.open_settings()
        d.customLabelsPanel.enabledBox.SetValue(True)
        d._saveOtherSettings.side_effect = OSError('other save failed')
        self.assertFalse(d.onApply(None))
        self.assertFalse(self.lib.path.exists())
        self.assertFalse(self.lib.enabled)


    def choose(self, control, index):
        control.SetSelection(index)
        control.handlers[self.dialog_module.wx.EVT_LISTBOX](None)

    def select_label(self, panel, fragment):
        self.choose(panel.labelsList, next(i for i, row in enumerate(panel.labelsList.GetItems()) if fragment in row))

    def rename(self, panel, value):
        with patch.object(panel, '_prompt_name', return_value=value):
            panel.editBtn.handlers[self.dialog_module.wx.EVT_BUTTON](None)

    def remove(self, panel):
        panel.removeBtn.handlers[self.dialog_module.wx.EVT_BUTTON](None)

    def test_app_sort_identity_casefold_filter_duplicate_labels_and_selection(self):
        a = dict(self.selector, app='ztool|alpha product')
        b = dict(self.selector, app='btool|zulu product')
        c = dict(self.selector, app='ctool|alpha product')
        nested = dict(a, container={'role': 'DIALOG', 'id': '3', 'class': 'OtherDialog'})
        for selector, label in ((b, 'Other'), (nested, 'Straße'), (c, 'Straße'), (a, 'Straße')):
            self.lib.commit(selector, label, True)
        d = self.open_settings()
        panel = d.customLabelsPanel
        d.applyBtn.Enable = Mock()
        apps = panel.appList.GetItems()
        self.assertEqual(apps[0], 'All applications')
        self.assertTrue(all(row.startswith('Alpha Product') for row in apps[1:3]))
        self.assertNotEqual(apps[1], apps[2])
        self.assertEqual(apps[3:], ('Zulu Product',))
        self.assertEqual(len(panel.labelsList.GetItems()), 4)
        self.choose(panel.appList, next(i for i, name in enumerate(apps) if 'ztool' in name))
        rows = panel.labelsList.GetItems()
        self.assertEqual(len(rows), 2)
        self.assertTrue(all('Alpha Product' in row and 'button' in row.casefold() for row in rows))
        self.assertNotEqual(*rows)
        self.select_label(panel, 'OtherDialog')
        panel.searchBox.SetValue('STRASSE')
        self.assertIn('OtherDialog', panel.labelsList.GetItems()[panel.labelsList.GetSelection()])
        panel.searchBox.SetValue('Other')
        self.assertFalse(panel.labelsList.GetItems())
        self.assertFalse(panel.editBtn.IsEnabled())
        self.assertFalse(panel.removeBtn.IsEnabled())
        panel.searchBox.SetValue('')
        d.applyBtn.Enable.assert_not_called()
        self.select_label(panel, 'OtherDialog')
        self.rename(panel, 'Changed')
        self.assertEqual(self.lib.lookup(nested), 'Straße')
        self.assertTrue(d.onApply(None))
        self.assertEqual(self.lib.lookup(nested), 'Changed')
        self.assertEqual(self.lib.lookup(a), 'Straße')
        self.assertEqual(self.lib.lookup(c), 'Straße')
        self.assertEqual(panel.appList.GetItems(), apps)
        self.assertIn('Changed', panel.labelsList.GetItems()[panel.labelsList.GetSelection()])

    def test_atomic_rename_remove_enable_and_external_changes_with_native_fallback(self):
        other, third, external, added = (
            dict(self.selector, id=identifier) for identifier in ('second', 'third', 'fourth', 'fifth')
        )
        for selector, name in ((self.selector, 'First'), (other, 'Second'), (third, 'Third'), (external, 'Untouched')):
            self.lib.commit(selector, name, True)
        d = self.open_settings()
        panel = d.customLabelsPanel
        self.rename(panel, 'Renamed')
        self.select_label(panel, 'Second')
        self.rename(panel, ' \t ')
        self.select_label(panel, 'Third')
        panel.removeBtn.focused = True
        self.remove(panel)
        self.assertTrue(panel.labelsList.focused)
        self.assertIn('Untouched', panel.labelsList.GetItems()[panel.labelsList.GetSelection()])
        panel.enabledBox.SetValue(False)
        self.lib.commit(external, 'Quick editor update', True)
        self.lib.commit(added, 'Quick editor addition', True)
        overlay = importlib.import_module(self.plugin_module.__package__ + '._speech_core.custom_labels.runtime').NameOverlay

        class Native:
            states = set()
            def _get_name(self):
                return 'Current native name'

        class ExistingControl(overlay, Native):
            _customLabels = (self.runtime, other)

        obj = ExistingControl()
        self.assertEqual(obj._get_name(), 'Second')
        with patch.object(self.store.os, 'replace', wraps=self.store.os.replace) as replace:
            self.assertTrue(d.onApply(None))
            self.assertTrue(d.onApply(None))
            self.assertEqual(replace.call_count, 1)
        fresh = self.store.Library(self.lib.path.parent)
        self.assertFalse(fresh.enabled)
        for selector, value in (
            (self.selector, 'Renamed'), (other, ''), (third, ''),
            (external, 'Quick editor update'), (added, 'Quick editor addition'),
        ):
            self.assertEqual(fresh.lookup(selector), value)
        self.lib.commit(None, None, True)
        self.assertEqual(obj._get_name(), 'Current native name')

    def test_conflict_aborts_whole_batch_and_keeps_pending_changes(self):
        for changed in ('Newer', None):
            with self.subTest(changed=changed):
                other = dict(self.selector, id='other')
                self.lib.commit(self.selector, 'First', True)
                self.lib.commit(other, 'Other', True)
                d = self.open_settings()
                panel = d.customLabelsPanel
                self.rename(panel, 'My change')
                self.select_label(panel, 'Other')
                self.remove(panel)
                panel.enabledBox.SetValue(False)
                self.lib.commit(self.selector, changed, True)
                before = self.lib.path.read_bytes()
                d.onOK(None)
                d.Destroy.assert_not_called()
                self.assertEqual(self.lib.path.read_bytes(), before)
                self.assertTrue(self.lib.enabled)
                self.assertTrue(panel.labelsList.GetItems()[0].startswith('My change'))
                self.assertIn('changed', self.say.call_args.args[0])
                d.onCancel(None)
                self.assertEqual(self.lib.path.read_bytes(), before)

    def test_edit_remove_cancel_close_and_noops(self):
        other = dict(self.selector, id='other')
        self.lib.commit(self.selector, 'First', True)
        self.lib.commit(other, 'Second', True)
        before = self.lib.path.read_bytes()
        for handler in ('onCancel', 'onClose'):
            d = self.open_settings()
            panel = d.customLabelsPanel
            self.rename(panel, 'Changed')
            self.select_label(panel, 'Second')
            self.remove(panel)
            getattr(d, handler)(Mock())
            self.assertEqual(self.lib.path.read_bytes(), before)
        d = self.open_settings()
        panel = d.customLabelsPanel
        d.applyBtn.Enable = Mock()
        for value in ('First', None, 'a' * 257, 'Tab\there'):
            self.rename(panel, value)
        d.applyBtn.Enable.assert_not_called()
        self.rename(panel, 'Temporary')
        self.rename(panel, 'First')
        with patch.object(self.store.os, 'replace') as replace:
            d.onOK(None)
            replace.assert_not_called()
        d.Destroy.assert_called_once_with()
        self.assertEqual(self.lib.path.read_bytes(), before)

    def test_invalid_batch_and_unchanged_batch_never_replace_file(self):
        self.lib.commit(self.selector, 'First', True)
        other = dict(self.selector, id='other')
        self.lib.commit(other, 'Second', True)
        before = self.lib.path.read_bytes()
        first_key, other_key = map(self.store.canonical, (self.selector, other))
        with patch.object(self.store.os, 'replace') as replace:
            with self.assertRaises(ValueError):
                self.lib.commit_batch(False, {first_key: ('First', None), other_key: ('Second', '')})
            self.lib.commit_batch(True, {first_key: ('First', 'First')})
            replace.assert_not_called()
        self.assertTrue(self.lib.enabled)
        self.assertEqual(self.lib.lookup(self.selector), 'First')
        self.assertEqual(self.lib.lookup(other), 'Second')
        self.assertEqual(self.lib.path.read_bytes(), before)

    def test_failed_batch_write_keeps_staged_rows_and_can_retry(self):
        self.lib.commit(self.selector, 'First', True)
        d = self.open_settings()
        panel = d.customLabelsPanel
        panel.removeBtn.focused = True
        self.remove(panel)
        self.assertTrue(panel.labelsList.focused)
        panel.enabledBox.SetValue(False)
        before = self.lib.path.read_bytes()
        with patch.object(self.store.os, 'replace', side_effect=OSError('denied')):
            self.assertFalse(d.onApply(None))
        self.assertFalse(panel.labelsList.GetItems())
        self.assertTrue(self.lib.enabled)
        self.assertEqual(self.lib.path.read_bytes(), before)
        self.assertTrue(d.onApply(None))
        self.assertFalse(self.lib.enabled)
        self.assertEqual(self.lib.lookup(self.selector), '')
        self.assertEqual(panel.appList.GetItems(), ('All applications',))

    def transfer_file(self, rows):
        path = self.lib.path.parent.parent / 'import.json'
        path.write_text(json.dumps({'format': 'ClassicSpeech Custom Labels', 'version': 1, 'records': [
            {'selector': selector, 'label': label} for selector, label in rows
        ]}), encoding='utf-8')
        return path

    def import_file(self, panel, path, *, accept=True):
        with patch.object(panel, '_transfer_path', return_value=path), patch.object(
            panel, '_confirm_transfer', return_value=accept,
        ) as confirm:
            panel.importBtn.handlers[self.dialog_module.wx.EVT_BUTTON](None)
            return confirm

    def test_import_preview_pending_edit_removal_and_atomic_apply(self):
        removed, identical, new = (dict(self.selector, id=i) for i in ('removed', 'identical', 'new'))
        for target, label in ((self.selector, 'Before'), (removed, 'Delete me'), (identical, 'Identical')):
            self.lib.commit(target, label, False)
        d = self.open_settings()
        panel = d.customLabelsPanel
        self.rename(panel, 'My edit')
        self.select_label(panel, 'Delete me')
        self.remove(panel)
        rows = [(self.selector, 'Before'), (removed, 'Delete me'), (identical, 'Identical'), (new, 'Imported')]
        path = self.transfer_file(rows)
        before = self.lib.path.read_bytes()
        pending = panel.pending_change()
        preview = self.import_file(panel, path, accept=False)
        for text in ('New labels: 1', 'Identical labels: 1', 'Conflicts skipped: 2'):
            self.assertIn(text, preview.call_args.args[1])
        self.assertEqual(panel.pending_change(), pending)
        invalid = self.transfer_file(rows + [(dict(new, id='invalid'), '')])
        self.import_file(panel, invalid).assert_not_called()
        self.assertEqual(panel.pending_change(), pending)
        self.import_file(panel, self.transfer_file(rows)).assert_called_once()
        self.assertEqual(self.lib.path.read_bytes(), before)
        self.select_label(panel, 'Imported')
        self.rename(panel, 'Imported and edited')
        panel.enabledBox.SetValue(True)
        with patch.object(self.store.os, 'replace', wraps=self.store.os.replace) as replace:
            self.assertTrue(d.onApply(None))
            self.assertTrue(d.onApply(None))
            replace.assert_called_once()
        fresh = self.store.Library(self.lib.path.parent)
        self.assertTrue(fresh.enabled)
        for target, label in ((self.selector, 'My edit'), (removed, ''), (identical, 'Identical'),
                              (new, 'Imported and edited')):
            self.assertEqual(fresh.lookup(target), label)

    def test_import_cancel_and_late_conflict_at_preview_and_ok(self):
        new = dict(self.selector, id='new')
        path = self.transfer_file([(new, 'Imported')])
        d = self.open_settings()
        self.import_file(d.customLabelsPanel, path)
        d.onCancel(None)
        self.assertFalse(self.lib.path.exists())
        d = self.open_settings()
        panel = d.customLabelsPanel

        def insert_while_preview_open(*args):
            self.lib.commit(new, 'Quick editor', False)
            return True

        self.import_file(panel, path, accept=False).assert_called_once()
        with patch.object(panel, '_transfer_path', return_value=path), patch.object(
            panel, '_confirm_transfer', side_effect=insert_while_preview_open,
        ):
            panel._import_labels(None)
        self.assertIsNone(panel.pending_change())
        self.assertIn('changed', self.say.call_args.args[0])
        self.lib.commit(new, None, False)
        self.import_file(panel, path)
        panel.enabledBox.SetValue(True)
        self.lib.commit(new, 'Late change', False)
        before = self.lib.path.read_bytes()
        d.onOK(None)
        d.Destroy.assert_not_called()
        self.assertEqual(self.lib.path.read_bytes(), before)
        self.assertIn('changed', self.say.call_args.args[0])

    def test_export_committed_scope_ignores_search_and_pending_updates(self):
        other = dict(self.selector, app='other|other product')
        self.lib.commit(self.selector, 'Committed', True)
        self.lib.commit(other, 'Other', True)
        d = self.open_settings()
        panel = d.customLabelsPanel
        self.rename(panel, 'Pending rename')
        self.choose(panel.appList, 1)
        panel.searchBox.SetValue('nothing matches')
        path = self.lib.path.parent.parent / 'export.json'
        with patch.object(panel, '_transfer_path', return_value=path) as chooser, patch.object(
            panel, '_confirm_transfer', return_value=True,
        ) as confirm:
            panel.exportBtn.handlers[self.dialog_module.wx.EVT_BUTTON](None)
            chooser.assert_called_once()
            self.assertIn('Example Product', chooser.call_args.args[0])
            self.assertIn('personal', chooser.call_args.args[0])
            confirm.assert_not_called()
            self.assertEqual(self.panel_module.transfer.read(path), [{'selector': self.selector, 'label': 'Committed'}])
            self.choose(panel.appList, 0)
            confirm.return_value = False
            panel._export_labels(None)
            confirm.assert_called_once()
            self.assertEqual(len(self.panel_module.transfer.read(path)), 1)
            confirm.return_value = True
            panel._export_labels(None)
            self.assertEqual(len(self.panel_module.transfer.read(path)), 2)
        self.assertEqual(self.lib.lookup(self.selector), 'Committed')

    def test_removed_staged_import_is_not_resurrected_by_another_import(self):
        d = self.open_settings()
        panel = d.customLabelsPanel
        path = self.transfer_file([(self.selector, 'Imported')])
        self.import_file(panel, path)
        self.remove(panel)
        self.assertIsNone(panel.pending_change())
        preview = self.import_file(panel, path)
        self.assertIn('Conflicts skipped: 1', preview.call_args.args[1])
        self.assertTrue(d.onApply(None))
        self.assertFalse(self.lib.path.exists())

    def test_both_list_enter_keys_only_invoke_main_ok(self):
        self.lib.commit(self.selector, 'First', True)
        d = self.open_settings()
        panel = d.customLabelsPanel
        wx = self.dialog_module.wx
        for button in (panel.editBtn, panel.removeBtn, panel.importBtn, panel.exportBtn):
            self.assertNotIn(wx.EVT_CHAR_HOOK, button.handlers)
        for control in (panel.appList, panel.labelsList):
            with patch.object(wx, 'WXK_RETURN', 13, create=True), patch.object(wx, 'WXK_NUMPAD_ENTER', 370, create=True):
                hook = control.handlers[wx.EVT_CHAR_HOOK]
                with patch.object(d, 'onOK') as accept:
                    for key, mods in ((13, True), (32, False), (wx.WXK_UP, False), (13, False), (370, False)):
                        event = Mock()
                        event.GetKeyCode.return_value = key
                        event.HasAnyModifiers.return_value = mods
                        hook(event)
                        self.assertEqual(event.Skip.call_count, int(mods or key not in (13, 370)))
                    self.assertEqual(accept.call_count, 2)


if NATIVE:
    class NativeSettingsTests(unittest.TestCase):
        def test_hidden_native_widgets_in_main_dialog_transactions(self):
            app = real_wx.App(False)
            case = CustomLabelsSettingsTests()
            case.setUp()
            self.addCleanup(case.doCleanups)
            dialog = case.dialog_module
            wx = real_wx
            self.assertIs(dialog.wx, wx)
            second = dict(case.selector, app="another|another product")
            case.lib.commit(case.selector, "Saved example", True)
            case.lib.commit(second, "Other app", True)

            def open_native():
                with ExitStack() as stack:
                    for name, obj in vars(dialog).items():
                        if name.endswith('Panel') and isinstance(obj, type) and name != 'CustomLabelsPanel':
                            stack.enter_context(patch.object(dialog, name, wx.Panel))
                    stack.enter_context(patch.object(dialog.nvdaControls, 'AutoWidthColumnListCtrl', wx.ListCtrl))
                    stack.enter_context(patch.object(wx, 'CallAfter', lambda *args: None))
                    window = dialog.ClassicSpeechDialog(None, custom_label_runtime=case.runtime)
                    window._showPanelByIndex(window.CATEGORY_NAMES.index('Custom Labels'))
                window._saveOtherSettings = Mock()
                self.assertFalse(window.IsShown())
                return window

            def emit(control, binder):
                command = wx.CommandEvent(binder.typeId, control.GetId())
                command.SetEventObject(control)
                self.assertTrue(control.GetEventHandler().ProcessEvent(command))

            class AcceptName(wx.TextEntryDialog):
                def ShowModal(self):
                    self_result.assertFalse(self.IsShown())
                    self_result.assertTrue(self.shouldSuspendConfigProfileTriggers)
                    self_result.assertEqual(self.GetValue(), "Saved example")
                    self.SetValue("New example")
                    return wx.ID_OK

            self_result = self
            window = open_native()
            panel = window.customLabelsPanel
            fields = [panel.enabledBox, panel.focusBox, panel.reviewBox, panel.notifyBox, panel.descriptionBox, panel.positionBox, panel.numberBox, panel.searchBox, panel.appList, panel.labelsList, panel.editBtn,
                      panel.removeBtn, panel.importBtn, panel.exportBtn]
            self.assertEqual([child for child in panel.GetChildren() if child in fields], fields)
            self.assertEqual([child.GetName() for child in fields[7:10]], ["Search labels", "Applications", "Saved labels"])
            self.assertEqual(panel.appList.GetItems(), ["All applications", "Another Product", "Example Product"])
            self.assertFalse(panel.notifyBox.IsEnabled())
            for option in (panel.focusBox, panel.reviewBox, panel.notifyBox, panel.descriptionBox, panel.positionBox, panel.numberBox):
                self.assertTrue(option.IsEnabled())
                option.SetValue(True)
                emit(option, wx.EVT_CHECKBOX)
            third = dict(case.selector, id='new')
            path = case.transfer_file([(third, 'Imported with wx')])
            export_path = path.with_name('export.json')

            class ChooseFile(wx.FileDialog):
                def ShowModal(self):
                    if self.HasFlag(wx.FD_SAVE):
                        self.SetPath(str(export_path))
                        self_result.assertIn('All applications', self.GetMessage())
                    else:
                        self.SetPath(str(path))
                    return wx.ID_OK

            class ConfirmImport(wx.MessageDialog):
                def ShowModal(self):
                    self_result.assertIn('New labels: 1', self.GetMessage())
                    return wx.ID_OK

            with patch.object(wx, 'FileDialog', ChooseFile), patch.object(wx, 'MessageDialog', ConfirmImport):
                emit(panel.importBtn, wx.EVT_BUTTON)
                self.assertTrue(window.applyBtn.IsEnabled())
                self.assertEqual(case.lib.lookup(third), '')
                emit(panel.exportBtn, wx.EVT_BUTTON)
                self.assertEqual(len(case.panel_module.transfer.read(export_path)), 2)
            emit(window.applyBtn, wx.EVT_BUTTON)
            self.assertEqual(case.store.Library(case.lib.path.parent).lookup(third), 'Imported with wx')
            self.assertTrue(all(vars(case.store.Library(case.lib.path.parent).automatic).values()))
            case.lib.commit(third, None, True)
            emit(window.applyBtn, wx.EVT_BUTTON)
            panel.appList.SetSelection(2)
            emit(panel.appList, wx.EVT_LISTBOX)
            panel.searchBox.SetValue("OTHER APP")
            self.assertEqual(panel.labelsList.GetCount(), 0)
            self.assertEqual(panel.labelsList.GetName(), "Saved labels: No matching labels")
            self.assertFalse(panel.removeBtn.IsEnabled())
            self.assertFalse(window.applyBtn.IsEnabled())
            panel.searchBox.SetValue("")
            self.assertEqual(panel.labelsList.GetCount(), 1)
            with patch.object(wx, "TextEntryDialog", AcceptName):
                emit(panel.editBtn, wx.EVT_BUTTON)
            self.assertTrue(panel.labelsList.GetStringSelection().startswith("New example"))
            self.assertEqual(case.lib.lookup(case.selector), "Saved example")
            emit(window.applyBtn, wx.EVT_BUTTON)
            self.assertEqual(case.store.Library(case.lib.path.parent).lookup(case.selector), "New example")
            emit(panel.removeBtn, wx.EVT_BUTTON)
            emit(window.cancelBtn, wx.EVT_BUTTON)
            self.assertEqual(case.lib.lookup(case.selector), "New example")
            window = open_native()
            panel = window.customLabelsPanel
            panel.appList.SetSelection(2)
            emit(panel.appList, wx.EVT_LISTBOX)
            emit(panel.removeBtn, wx.EVT_BUTTON)
            window.Close()
            self.assertEqual(case.lib.lookup(case.selector), "New example")
            # wx's default Close behavior for this modeless dialog hides it.
            # The plugin drops its reference; explicitly destroy the test window.
            if window and not window.IsBeingDeleted():
                window.Destroy()
            window = open_native()
            panel = window.customLabelsPanel
            panel.appList.SetSelection(2)
            emit(panel.appList, wx.EVT_LISTBOX)
            emit(panel.removeBtn, wx.EVT_BUTTON)
            emit(window.okBtn, wx.EVT_BUTTON)
            self.assertEqual(case.store.Library(case.lib.path.parent).lookup(case.selector), "")
            self.assertEqual(case.lib.lookup(second), "Other app")
            app.ProcessPendingEvents()
            self.assertTrue(all(not window.IsShown() for window in wx.GetTopLevelWindows()))


if __name__ == '__main__':
    unittest.main(defaultTest='NativeSettingsTests' if NATIVE else None)