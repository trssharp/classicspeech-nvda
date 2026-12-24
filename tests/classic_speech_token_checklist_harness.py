"""Execute actual panel constructors/methods with emitting native-contract doubles.

No wx App, GUI key injection, NVDA imports, speech or active configuration writes.
Contract: wxWidgets v3.3.4 src/msw/checklst.cpp Check/Toggle notify even when
unchanged; mouse/Space/add/subtract update state BEFORE SendEvent. NVDA's
CustomCheckListBox only installs ListCtrlAccessible; it does not defer the flip.
"""
import ast
import copy
from pathlib import Path
from types import SimpleNamespace as NS
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Event:
    def __init__(self, source=None, index=-1, key=0):
        self.source, self.index, self.key = source, index, key
        self.skipped = False
    def GetEventObject(self): return self.source
    def GetInt(self): return self.index
    def GetKeyCode(self): return self.key
    def GetPosition(self): return (-1, -1)
    def Skip(self): self.skipped = True


class Widget:
    def __init__(self, parent=None, *args, **kwargs):
        self.bindings, self.focus = {}, 0
    def Bind(self, event, handler, *args):
        self.bindings.setdefault(event, []).append(handler)
    def emit(self, kind, event):
        event.source = self
        for handler in reversed(self.bindings.get(kind, [])):
            event.skipped = False
            handler(event)
            if not event.skipped: break
        return event
    def SetName(self, name): pass
    def SetSizer(self, sizer): pass
    def SetFocus(self): self.focus += 1
    def PopupMenu(self, menu): self.menu = menu


class Sizer:
    def __init__(self, *args): pass
    def Add(self, *args): pass


class Checklist(Widget):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.items, self.data, self.checked, self.access = [], [], [], []
        self.selection, self.selects = -1, 0
    def Clear(self):
        self.items, self.data, self.checked, self.selection = [], [], [], -1
    def Append(self, text, clientData=None):
        self.items.append(text); self.data.append(clientData); self.checked.append(False)
    def GetSelection(self): return self.selection
    def SetSelection(self, index): self.selection = index; self.selects += 1
    def GetCount(self): return len(self.items)
    def GetClientData(self, index): return self.data[index]
    def SetString(self, index, text): self.items[index] = text
    def IsChecked(self, index): return self.checked[index]
    def Check(self, index, check=True):
        self.checked[index] = bool(check)
        self.access.append((index, bool(check)))
    def native(self, index, checked=None, mouse=False):
        if mouse: self.SetFocus()  # native mouse focus, not application reselection
        self.Check(index, not self.IsChecked(index) if checked is None else checked)
        return self.emit('check', Event(index=index))
    def key(self, key):
        event = self.emit('key', Event(key=key))
        if event.skipped and self.selection != -1:
            if key == 32: self.native(self.selection)
            elif key in (43, 388): self.native(self.selection, True)
            elif key in (45, 390): self.native(self.selection, False)
        return event


class Menu:
    def __init__(self): self.items, self.actions, self.destroyed = [], {}, False
    def Append(self, ident, label): self.items.append(label); return len(self.items) - 1
    def Bind(self, event, handler, item): self.actions[item] = handler
    def Destroy(self): self.destroyed = True


class Prompt:
    value, answer = '  café 中文  ', 1
    def __init__(self, *args, **kwargs): self.destroyed = False
    def ShowModal(self): return self.answer
    def GetValue(self): return self.value
    def Destroy(self): self.destroyed = True


class ChecklistTests(unittest.TestCase):
    def setUp(self):
        self.queue, self.notices, self.live = [], [], {}
        wx = NS(Panel=Widget, ListBox=Checklist, BoxSizer=Sizer, StaticText=Widget,
                Menu=Menu, TextEntryDialog=Prompt, VERTICAL=0, HORIZONTAL=0, ALL=0,
                EXPAND=0, LEFT=0, RIGHT=0, TOP=0, BOTTOM=0, LB_SINGLE=0,
                NOT_FOUND=-1, ID_ANY=-1, ID_OK=1, WXK_DELETE=127, WXK_F2=113,
                WXK_UP=315, WXK_DOWN=317, EVT_LISTBOX='select', EVT_CHECKLISTBOX='check',
                EVT_KEY_DOWN='key', EVT_CONTEXT_MENU='context', EVT_WINDOW_DESTROY='destroy',
                EVT_MENU='menu', Bell=lambda: None,
                CallAfter=lambda fn, *args: self.queue.append((fn, args)),
                GetTopLevelParent=lambda panel: NS(_markDirty=lambda: None))
        self.env = dict(wx=wx, copy=copy, _=lambda text: text, check_list_class=lambda: Checklist,
                        _set_panel_description=lambda *args: None,
                        SPOKEN_TO_ROLE={'button': 1, 'edit': 2, 'link': 3},
                        SPOKEN_TO_STATE={'checked': 1, 'expanded': 2},
                        _clone_shape_from_manager=lambda: copy.deepcopy(self.live),
                        _preview_shape_config=lambda shape: self.live.update(copy.deepcopy(shape)),
                        _save_shape_config=lambda shape: self.fail('unexpected save'),
                        logHandler=NS(log=NS(exception=lambda *args: None)))
        for filename in ('constants.py', 'rename_list_panel.py', 'token_editor_panel.py'):
            path = ROOT / '_speech_core/settings' / filename
            tree = ast.parse(path.read_text(encoding='utf-8'))
            tree.body = [node for node in tree.body if not isinstance(node, (ast.Import, ast.ImportFrom))]
            exec(compile(tree, str(path), 'exec'), self.env)
        self.live.update(order=list(self.env['TOKEN_ORDER_KINDS']), renames={}, mutedLabels=[])
        self.token = self.env['TokenEditorPanel'](None)
        self.panel = self.token.rolePanel
        self.panel._onChange = lambda: self.notices.append(self.panel.getMutedLabels())
        Prompt.answer = 1

    def drain(self):
        while self.queue:
            fn, args = self.queue.pop(0)
            fn(*args)

    def test_one_notification_and_immediate_model_per_native_edit(self):
        p = self.panel
        p.listCtrl.access.clear()
        p.listCtrl.native(0)
        self.assertEqual(p.getMutedLabels(), ['button'])
        self.assertEqual(self.notices, [['button']])
        self.drain()
        self.assertEqual(p.listCtrl.access, [(0, False)])
        self.assertEqual(self.queue, [])

    def test_native_notification_count_after_drain(self):
        c = self.panel.listCtrl; c.access.clear()
        c.native(0); self.drain()
        self.assertEqual(c.access, [(0, False)])

    def test_refresh_cannot_discard_delivered_edit(self):
        for key in (113, 127):
            with self.subTest(key=key):
                p = self.panel
                p.loadData({'button': 'old'}, [])
                p.listCtrl.native(0)
                p.listCtrl.key(key)
                self.drain()
                self.assertEqual(p.getMutedLabels(), ['button'])
                self.assertFalse(p.listCtrl.IsChecked(0))

    def test_mouse_event_index_not_selected_row(self):
        p = self.panel; c = p.listCtrl
        selected, selects = c.selection, c.selects
        c.native(2, mouse=True)
        self.assertEqual(p.getMutedLabels(), ['link'])
        self.assertEqual((c.selection, c.selects, c.focus), (selected, selects, 1))

    def test_space_add_subtract_and_numpad_contract(self):
        p = self.panel; c = p.listCtrl
        for key, checked in ((32, False), (43, True), (388, True), (45, False), (390, False), (32, True)):
            c.access.clear()
            self.assertTrue(c.key(key).skipped)
            self.assertEqual(c.IsChecked(0), checked)
            self.assertEqual('button' in p.getMutedLabels(), not checked)
            self.assertEqual(c.access, [(0, checked)])

    def test_rapid_toggles_capture_each_delivered_edit(self):
        c = self.panel.listCtrl; c.access.clear()
        c.native(0); c.native(0); c.native(1)
        self.assertEqual(self.notices, [['button'], [], ['edit']])
        self.drain()
        self.assertEqual(self.panel.getMutedLabels(), ['edit'])
        self.assertEqual(c.access, [(0, False), (0, True), (1, False)])

    def test_snapshot_and_refresh_before_deferred_processing(self):
        for action in ('populate', 'delete', 'F2'):
            with self.subTest(action=action):
                p = self.panel
                p.loadData({'button': 'old'}, [])
                p.listCtrl.native(0)
                self.assertEqual(self.token.get_working_muted_labels(), ['button'])
                if action == 'populate': p.populate()
                else: p.listCtrl.key(127 if action == 'delete' else 113)
                self.drain()
                self.assertEqual(p.getMutedLabels(), ['button'])
                self.assertFalse(p.listCtrl.IsChecked(0))
                self.assertEqual(p.listCtrl.GetSelection(), 0)

    def test_suspended_events_propagate_without_sync(self):
        p = self.panel; p._suspendEvents = True
        event = p.listCtrl.native(0)
        self.assertTrue(event.skipped)
        self.drain()
        self.assertEqual((p.getMutedLabels(), self.notices, self.queue), ([], [], []))

    def test_reload_and_destroy_have_no_pending_edits(self):
        p = self.panel
        p.listCtrl.native(0)
        p.loadData({'edit': 'new'}, ['edit'])
        self.drain()
        self.assertEqual(p.getMutedLabels(), ['edit'])
        p.emit('destroy', Event())
        before = len(self.notices)
        p.listCtrl.emit('check', Event(index=0))
        self.drain()
        self.assertEqual(len(self.notices), before)
        self.assertEqual(p.getMutedLabels(), ['edit'])

    def test_invalid_indices_no_selection_empty_and_preserved_checks(self):
        p = self.panel
        for index in (-2, -1, 99): p.listCtrl.emit('check', Event(index=index))
        self.drain()
        self.assertEqual(p.getMutedLabels(), [])
        p.loadData({'edit': 'entry'}, ['edit'])
        p.listCtrl.SetSelection(2); p.populate()
        self.assertEqual((p.listCtrl.selection, p.listCtrl.checked), (2, [True, False, True]))
        p.listCtrl.SetSelection(-1)
        for key in (113, 127, 32): p.listCtrl.key(key)
        p.onToggleMute(None); p.onListContextMenu(Event())
        self.assertEqual(p.getMutedLabels(), ['edit'])
        p._labels = []; p.populate()
        p.listCtrl.key(32); p.listCtrl.key(127); p.listCtrl.key(113)
        p.onListContextMenu(Event()); self.drain()
        self.assertEqual(p.listCtrl.GetCount(), 0)

    def test_row_refresh_never_rechecks_unchanged_state(self):
        c = self.panel.listCtrl; c.access.clear()
        self.panel._refreshSingleRow(0)
        self.assertEqual(c.access, [])
        self.panel._setMutedState('button', True)
        self.assertEqual(c.access, [(0, False)])

    def test_context_menu_rename_clear_toggle(self):
        p = self.panel
        p.listCtrl.emit('context', Event())
        menu = p.menu
        self.assertEqual(menu.items, ['Rename\tF2', 'Clear Rename\tDelete', 'Mute'])
        self.assertTrue(menu.destroyed)
        menu.actions[0](Event()); self.assertEqual(p.getRenames(), {'button': 'café 中文'})
        menu.actions[1](Event()); self.assertEqual(p.getRenames(), {})
        menu.actions[2](Event()); self.assertEqual(p.getMutedLabels(), ['button'])
        p.onListContextMenu(Event()); self.assertEqual(p.menu.items[-1], 'Unmute')
        p.menu.actions[2](Event()); self.assertEqual(p.getMutedLabels(), [])


if __name__ == '__main__':
    unittest.main(verbosity=2)
