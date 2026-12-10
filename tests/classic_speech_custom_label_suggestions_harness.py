"""Suggestion ranking and opt-in editor transaction contracts."""
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch
from types import SimpleNamespace as NS

sys.path.insert(0, str(Path(__file__).resolve().parent))
import classic_speech_custom_labels_harness as baseline
from _speech_core.custom_labels import editor, suggestions
from _speech_core.custom_labels.runtime import Runtime
from _speech_core.custom_labels.store import Library


def box(x, y, w=60, h=24):
    return (x, y, w, h)


def item(key, rect, *, kind="control", text=None):
    return suggestions.Item(key, kind, rect, text)


class Ranking(unittest.TestCase):
    def choose(self, target, *neighbors):
        return suggestions.choose("target", (item("target", target), *neighbors))

    def test_above_below_and_beside_without_word_heuristics(self):
        for caption, rect in (("日本語", box(100, 70)), ("Reprendre", box(100, 132)),
                              ("Άνοιγμα", box(170, 100)), ("Återgå", box(30, 100))):
            with self.subTest(caption=caption):
                self.assertEqual(self.choose(box(100, 100), item("clue", rect, kind="text", text=caption)), caption)

    def test_equally_good_clues_abstain_even_if_order_or_text_swaps(self):
        for left, right in (("Left", "Right"), ("Right", "Left"), ("Same", "Same")):
            a = item(1, box(30, 100), kind="text", text=left)
            b = item(2, box(170, 100), kind="text", text=right)
            for clues in ((a, b), (b, a)):
                self.assertIsNone(self.choose(box(100, 100), *clues))

    def test_clue_prefers_other_control_including_a_named_one_no_runner_up(self):
        best = item("best", box(100, 130), kind="text", text="Best")
        runner_up = item("runner-up", box(192, 100), kind="text", text="Other")
        for other in (item("nearer", box(100, 156)), item("nearer", box(100, 156), text="Named")):
            self.assertIsNone(self.choose(box(100, 100), best, runner_up, other))

    def test_disagreement_is_not_resolved_by_second_choice(self):
        clue = item("clue", box(100, 130), kind="text", text="One")
        other = item("other", box(100, 160))
        self.assertIsNone(self.choose(box(100, 100), clue, other))

    def test_intervening_obstacle_and_distant_or_diagonal_text(self):
        self.assertIsNone(self.choose(box(100, 100), item("block", box(100, 130, 60, 10), kind="obstacle"),
                                     item("clue", box(100, 147), kind="text", text="Blocked"),
                                     item("runner-up", box(194, 100), kind="text", text="Other")))
        for rect in (box(100, 250), box(170, 134), box(110, 105)):
            self.assertIsNone(self.choose(box(100, 100), item(1, rect, kind="text", text="No")))


class Lookup(unittest.TestCase):
    def collect(self, first, second=None):
        reader = Mock(side_effect=[first, first if second is None else second])
        with patch.object(suggestions, "_reader", return_value=reader):
            result = suggestions.suggest(object(), {"backend": "UIA"})
        return result, reader

    def test_explicit_wins_without_geometry_or_sibling_scan(self):
        explicit = suggestions.Snapshot("target", "container", "Native label", ())
        self.assertEqual(self.collect(explicit)[0], "Native label")

    def test_unusable_explicit_relation_does_not_fall_back(self):
        self.assertIsNone(self.collect(suggestions.Snapshot("target", "container", "", ()))[0])

    def test_membership_bounds_churn_and_provider_error(self):
        rows = (item("target", box(100, 100)), item("clue", box(100, 70), kind="text", text="Close task"))
        stable = suggestions.Snapshot("target", "container", None, rows)
        self.assertEqual(self.collect(stable)[0], "Close task")
        for after in (suggestions.Snapshot("target", "other", None, rows),
                      suggestions.Snapshot("target", "container", None, rows[:1]),
                      suggestions.Snapshot("target", "container", None, rows + (rows[-1],)), OSError()):
            self.assertIsNone(self.collect(stable, after)[0])

    def test_clue_text_rejects_control_chars_and_unusable_strings(self):
        for value in (None, "   ", "A\u202eB", "A\nB", "A" * 257, "...", 5):
            self.assertIsNone(suggestions.caption(value))


class UiaProvider(unittest.TestCase):
    def setUp(self):
        from _speech_core.custom_labels.suggestion_providers import UIAReader
        props = ("ProcessId", "IsOffscreen", "IsPassword", "ControlType", "IsKeyboardFocusable",
                 "IsEnabled", "LabeledBy", "Name", "BoundingRectangle")
        self.uia = NS(**{f"UIA_{p}PropertyId": p for p in props}, IUIAutomationElement=object)
        for t in ("Text", "Button", "CheckBox", "RadioButton", "SplitButton", "Edit", "Window"):
            setattr(self.uia, f"UIA_{t}ControlTypeId", t)
        self.parent = self.node(1, "Window", box(0, 0, 350, 300), focusable=False)
        self.target = self.node(2, "Button", box(100, 100), parent=self.parent)
        self.clue = self.node(3, "Text", box(100, 72), parent=self.parent, name="Proceed", focusable=False)
        self.parent.firstChild = self.target
        self.target.next = self.clue
        with patch.dict(sys.modules, {"UIAHandler": self.uia}), \
                patch("_speech_core.custom_labels.suggestion_providers._uia_adapter", return_value=(baseline.handler, 0)), \
                patch("_speech_core.custom_labels.suggestion_providers._is_hung", return_value=False):
            self.reader = UIAReader(NS(UIAElement=self.target.UIAElement, processID=8, windowHandle=42))
        self.reader.handler.reservedNotSupportedValue = object()

    def node(self, key, kind, rect, *, parent=None, name="", focusable=True):
        props = {"ProcessId": 8, "IsOffscreen": False, "IsPassword": False, "ControlType": kind,
                 "IsKeyboardFocusable": focusable, "IsEnabled": True, "LabeledBy": None, "Name": name,
                 "BoundingRectangle": rect, 30173: 80050}
        obj = NS(parent=parent, next=None, props=props)
        obj.UIAElement = NS(owner=obj, getRuntimeId=lambda: [key], QueryInterface=lambda _: obj.UIAElement,
                            getCurrentPropertyValueEx=Mock(side_effect=lambda prop, _: props[prop]))
        return obj

    def lookup(self):
        with patch.object(suggestions, "_reader", return_value=self.reader.snapshot):
            return suggestions.suggest(self.target, {"backend": "UIA"})

    def test_raw_labeled_by_takes_priority_without_sibling_walk_or_bounds(self):
        self.target.props["LabeledBy"] = self.clue.UIAElement
        with patch.object(self.reader, "first", side_effect=AssertionError("No scan for labeledBy")) as first:
            self.target.props.pop("BoundingRectangle")
            self.assertEqual(self.lookup(), "Proceed")
            first.assert_not_called()

    def test_ineligible_static_text_or_field_never_reads_its_name(self):
        self.assertEqual(self.lookup(), "Proceed")
        for prop, value in ((30173, 80051), ("IsOffscreen", True), ("IsPassword", True),
                            ("ControlType", "Edit"), ("IsKeyboardFocusable", True)):
            with self.subTest(prop=prop):
                read = self.clue.UIAElement.getCurrentPropertyValueEx
                read.reset_mock()
                with patch.dict(self.clue.props, {prop: value}):
                    self.assertIsNone(self.lookup())
                self.assertNotIn(unittest.mock.call("Name", False), read.call_args_list)

    def test_cross_process_or_container_vetoes_explicit_and_spatial_clues(self):
        for explicit in (None, self.clue.UIAElement):
            self.target.props["LabeledBy"] = explicit
            with patch.dict(self.clue.props, {"ProcessId": 9}):
                self.assertIsNone(self.lookup())
            other = self.node(4, "Window", box(0, 0, 350, 300))
            with patch.object(self.clue, "parent", other):
                self.assertIsNone(self.lookup())

    def test_raw_relation_error_does_not_fall_back_and_walk_abstains_on_cycle_or_cap(self):
        with patch.object(self.reader, "relation", side_effect=OSError), patch.object(self.reader, "first") as first:
            self.assertIsNone(self.lookup())
            first.assert_not_called()
        with patch.object(self.clue, "next", self.clue):
            self.assertIsNone(self.lookup())
        previous = self.clue
        for key in range(50, 50 + suggestions.MAX_ITEMS):
            previous.next = self.node(key, "Text", box(260, 180), parent=self.parent, focusable=False)
            previous = previous.next
        self.assertIsNone(self.lookup())


class EditorFixture(unittest.TestCase):
    def setUp(self):
        import tempfile
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.lib = Library(temp.name)
        self.target = baseline.Node()
        self.runtime = Runtime(self.lib, capture=lambda obj: baseline.capture(obj, backend=lambda o: o.backend, safe=lambda: True),
                               safe=lambda: True)
        self.session = editor.EditSession(self.runtime, self.target)
        self.runtime.dialog = self.dialog = object()


class EditorTransaction(EditorFixture):
    def test_suggest_is_read_only_until_explicit_save(self):
        with patch.object(editor, "suggest_name", return_value="Start task") as lookup, patch.object(editor, "speak_message"):
            self.assertEqual(self.session.suggest(self.dialog), "Start task")
            lookup.assert_called_once_with(self.target, self.session.selector)
            self.assertFalse(self.lib.path.exists())
            self.assertEqual(self.lib.lookup(self.session.selector), "")
            self.assertTrue(self.session.commit("Edited by user"))
        self.assertEqual(Library(self.lib.path.parent).lookup(self.session.selector), "Edited by user")

    def test_no_scan_at_all_for_native_override_or_disposed_editor(self):
        with patch.object(editor, "suggest_name") as lookup:
            self.assertIsNone(self.session.suggest(object()))
            self.target.native = "Native name now"
            self.assertIsNone(self.session.suggest(self.dialog))
            self.target.native = ""
            self.lib.commit(self.session.selector, "Other editor's label", False)
            self.assertIsNone(self.session.suggest(self.dialog))
            lookup.assert_not_called()

    def test_no_result_on_changes_during_scan(self):
        for invalidate in (lambda: setattr(self.target, "states", {"PROTECTED"}),
                           lambda: setattr(self.target, "UIAAutomationId", "replacement"),
                           lambda: setattr(self.runtime, "dialog", None),
                           lambda: setattr(self.runtime, "generation", 1)):
            with self.subTest(invalidate=invalidate), patch.object(editor, "suggest_name", side_effect=lambda *args: invalidate() or "Do not offer"):
                self.assertIsNone(self.session.suggest(self.dialog))
            self.target.states = set(); self.target.UIAAutomationId = "refresh"
            self.runtime.dialog = self.dialog; self.runtime.generation = 0
        self.assertFalse(self.lib.path.exists())


class ModalEditor(EditorFixture):
    def show(self, exercise):
        case = self
        custom = Mock()
        custom.GetValue.side_effect = lambda: custom.value
        custom.ChangeValue.side_effect = lambda value: setattr(custom, "value", value)
        custom.value = ""
        buttons = {}

        class Dialog:
            def __init__(self, *args, **kwargs):
                self.modal = True

            IsModal = lambda self: self.modal
            IsBeingDeleted = lambda self: False
            SetSizerAndFit = Mock()
            Destroy = Mock()
            def EndModal(self, code):
                self.modal = False

            def ShowModal(self):
                suggest, save = buttons["Su&ggest name"], buttons["&Save"]
                suggest.Enable.assert_called_once_with(True)
                save.SetDefault.assert_called_once_with()
                exercise(self, custom, suggest.Bind.call_args.args[1], save.Bind.call_args.args[1])
                case.closed = suggest.Bind.call_args.args[1]

        def button(*args, label):
            return buttons.setdefault(label, Mock())

        helper = Mock()
        helper.addItem.side_effect = lambda item: item
        helper.addLabeledControl.return_value = custom
        gui_helper = NS(BoxSizerHelper=lambda *a, **kw: helper)
        gui = NS(mainFrame=Mock(), guiHelper=gui_helper)
        wx = NS(Dialog=Dialog, Button=button, IsMainThread=lambda: True, BoxSizer=Mock(),
                StdDialogButtonSizer=Mock(), StaticText=Mock(), TextCtrl=Mock(),
                ID_SAVE=1, ID_CANCEL=2, ID_OK=3, EVT_BUTTON=4, VERTICAL=1, ALL=2, EXPAND=4, LEFT=8, RIGHT=16)
        self.runtime.dialog = None
        with patch.dict(sys.modules, {"wx": wx, "gui": gui, "gui.guiHelper": gui_helper}):
            editor.show_editor(self.session)
        self.assertIsNone(self.runtime.dialog)
        return custom

    def test_bound_suggest_selects_and_speaks_cancel_discards_closed_callback_inert(self):
        def exercise(dialog, field, suggest, save):
            suggest(None)
            self.assertEqual(field.value, "Start task")
            self.assertEqual(field.SelectAll.call_count, 2)  # initial prefill + suggestion
            say.assert_called_once_with("Suggested name: Start task")
            self.assertFalse(self.lib.path.exists())
            dialog.EndModal(2)  # native cancellation closes without calling the Save binding
        with patch.object(editor, "suggest_name", return_value="Start task") as lookup, patch.object(editor, "speak_message") as say:
            custom = self.show(exercise)
            custom.value = ""
            self.closed(None)
            lookup.assert_called_once()
            say.assert_called_once()
        self.assertFalse(self.lib.path.exists())

    def test_bound_suggest_refuses_typed_text_then_explicit_save_can_save_an_edit(self):
        def exercise(dialog, field, suggest, save):
            field.value = "  user text  "
            suggest(None)
            lookup.assert_not_called()
            self.assertEqual(field.value, "  user text  ")
            field.value = ""
            suggest(None)
            field.value = "Edited name"
            self.assertFalse(self.lib.path.exists())
            save(None)
        with patch.object(editor, "suggest_name", return_value="Start task") as lookup, patch.object(editor, "speak_message"):
            self.show(exercise)
        self.assertEqual(Library(self.lib.path.parent).lookup(self.session.selector), "Edited name")

    def test_bound_suggest_does_not_change_field_or_speak_if_modal_closes_mid_query(self):
        def exercise(dialog, field, suggest, save):
            lookup.side_effect = lambda *args: dialog.EndModal(2) or "Do not speak"
            suggest(None)
            field.ChangeValue.assert_not_called()
        with patch.object(editor, "suggest_name") as lookup, patch.object(editor, "speak_message") as say:
            self.show(exercise)
            say.assert_not_called()
        self.assertFalse(self.lib.path.exists())

    def test_bound_suggest_abstains_without_touching_empty_or_concurrent_input(self):
        def exercise(dialog, field, suggest, save):
            lookup.return_value = None
            suggest(None)
            say.assert_called_once_with("No reliable name suggestion was found.")
            self.assertEqual(field.value, "")
            lookup.side_effect = lambda *args: setattr(field, "value", "New input") or "Do not offer"
            suggest(None)
            self.assertEqual(field.value, "New input")
            field.ChangeValue.assert_not_called()
            say.assert_called_once()
        with patch.object(editor, "suggest_name") as lookup, patch.object(editor, "speak_message") as say:
            self.show(exercise)
        self.assertFalse(self.lib.path.exists())


if __name__ == "__main__":
    unittest.main()
