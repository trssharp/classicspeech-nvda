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


class AutomaticSpeech(unittest.TestCase):
    def setUp(self):
        from _speech_core.custom_labels.automatic import Options, Visit
        self.options = Options
        self.visit = Visit()
        self.obj = object()
        self.state = dict(enabled=True, safe=True, protected=False, role="BUTTON",
                          native="", saved=None, options=Options(focus=True, review=True))
        self.snapshot = suggestions.Snapshot(12, 4, "Submit", (), 27)

    def start(self, source="focus", **changes):
        return self.visit.begin(self.obj, source, **(self.state | changes))

    def finish(self, ticket, **changes):
        return self.visit.consume(ticket, self.obj, self.snapshot, self.snapshot, **(self.state | changes))

    def test_independent_opt_in_and_exclusions(self):
        for source in ("focus", "review"):
            self.assertIsNone(self.start(source, options=self.options()))
            other = "focus" if source == "review" else "review"
            self.assertIsNone(self.start(source, options=self.options(**{other: True})))
            self.assertIsNotNone(self.start(source, options=self.options(**{source: True})))
        for source in ("caret", "sayAll", "browse", "reviewFollowFocus", "reviewLine"):
            self.assertIsNone(self.start(source))
        for key, value in dict(enabled=False, safe=False, protected=True, role="DOCUMENT",
                               native="Native", saved="Saved").items():
            self.assertIsNone(self.start(**{key: value}))
            self.assertIsNone(self.finish(self.start(), **{key: value}))

    def test_normal_name_or_single_trailing_notification(self):
        marker = object()
        for detected in (False, True):
            self.state["options"] = self.options(review=True, notify=detected)
            ticket = self.start("review")
            result = self.finish(ticket)
            props = {"name": None, "role": "button"}
            native = [marker, "button"]
            rendered = result.properties(props)
            self.assertEqual(rendered["name"], None if detected else "Submit")
            self.assertIsNone(props["name"])
            self.assertEqual(result.complete(native), native + (["Submit detected"] if detected else []))
            self.assertEqual(native, [marker, "button"])
            self.assertIsNone(self.finish(ticket))

    def test_stale_changed_or_duplicate_results_are_discarded(self):
        first = self.start()
        second = self.start("review")
        self.assertIsNone(self.finish(first))
        self.assertIsNotNone(self.finish(second))
        self.assertIsNone(self.finish(self.start(), options=self.options()))
        self.assertIsNone(self.visit.consume(self.start(), object(), self.snapshot, self.snapshot, **self.state))
        changed = suggestions.Snapshot(12, 4, "Submit", (), 28)
        self.assertIsNone(self.visit.consume(self.start(), self.obj, self.snapshot, changed, **self.state))
        pending = self.start()
        self.visit.cancel()
        self.assertIsNone(self.finish(pending))

    def test_layout_uses_existing_ranking_without_provider_access(self):
        rows = (item(12, box(100, 100)), item(17, box(30, 100), kind="text", text="Go"))
        with patch.object(suggestions, "_reader") as reader:
            self.snapshot = suggestions.Snapshot(12, 4, None, rows)
            self.assertEqual(self.finish(self.start()).label, "Go")
            self.snapshot = suggestions.Snapshot(12, 4, None, rows + (item(18, box(170, 100), kind="text", text="No"),))
            self.assertIsNone(self.finish(self.start()))
            reader.assert_not_called()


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
        for t in ("Text", "Button", "CheckBox", "RadioButton", "SplitButton", "Edit", "Window",
                  "ComboBox", "List", "Tree", "Slider", "Spinner", "ProgressBar", "Tab"):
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

    def test_named_provider_requires_exact_manual_name_and_safe_target(self):
        self.target.props["Name"] = "btnSubmit"
        selector = {"backend": "UIA"}
        with patch("_speech_core.custom_labels.suggestion_providers.UIAReader", return_value=self.reader):
            self.assertIsNone(suggestions.suggest(self.target, selector))
            self.assertIsNone(suggestions.suggest(self.target, selector, "changed"))
            self.assertEqual(suggestions.suggest(self.target, selector, "btnSubmit"), "Proceed")
            self.target.props["IsPassword"] = True
            self.assertIsNone(suggestions.suggest(self.target, selector, "btnSubmit"))

    def test_more_desktop_targets_and_never_values(self):
        for native, role in (("Edit", "EDITABLETEXT"), ("ComboBox", "COMBOBOX"), ("List", "LIST"),
                             ("Tree", "TREEVIEW"), ("Slider", "SLIDER"), ("Spinner", "SPINBUTTON"),
                             ("ProgressBar", "PROGRESSBAR"), ("Tab", "TABCONTROL")):
            with self.subTest(native=native):
                self.assertIn(role, suggestions.TARGET_ROLES)
                self.target.props.update(ControlType=native, IsKeyboardFocusable=native != "ProgressBar")
                self.assertEqual(self.lookup(), "Proceed")
                with patch.dict(self.target.props, IsPassword=True):
                    self.assertIsNone(self.lookup())
                with patch.dict(self.target.props, Name="Native"):
                    self.assertIsNone(self.lookup())
        self.assertNotIn(unittest.mock.call("Value", False), self.target.UIAElement.getCurrentPropertyValueEx.call_args_list)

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


class ConnectedSpeech(EditorFixture):
    def setUp(self):
        super().setUp()
        from _speech_core.custom_labels.arrivals import Arrivals
        from _speech_core.custom_labels.automatic import Options
        self.options = Options
        self.runtime.dialog = None
        self.reason = NS(name="FOCUS")
        self.api = NS(getFocusObject=lambda: self.target, getNavigatorObject=lambda: self.target)
        self.enterContext(patch.dict(sys.modules, {"api": self.api, "speech": NS()}))
        self.marker = object()
        self.target.treeInterceptor = None
        self.native = [self.marker, "button", "not checked"]
        self.speech = NS(getObjectSpeech=self.original)
        self.arrivals = Arrivals(self.runtime)
        self.snap = suggestions.Snapshot(12, 4, "Proceed", (), 27)
        self.arrivals.read = Mock(return_value=(self.snap, self.snap))
        self.arrivals.install(self.speech)
        self.addCleanup(self.arrivals.close)

    def original(self, obj, reason):
        obj._speakObjectPropertiesCache = dict(name=obj.native, role=obj.role, states=obj.states,
                                               description=getattr(obj, "spokenDescription", None))
        return self.native

    def speak(self):
        return self.speech.getObjectSpeech(self.target, self.reason)

    def wpf_button(self, name="\ue80f", description="Home", **options):
        self.lib.commit_batch(True, {}, automatic=self.options(**options))
        self.target = NS(role="BUTTON", states=set(), treeInterceptor=None, UIAElement=NS(cachedFrameworkID="WPF"))
        self.target.native = name
        self.target.spokenDescription = description
        self.end = object()
        self.native = [self.marker, *([name] if name else []), "button", description, self.end]
        self.enterContext(patch.dict(sys.modules, {"controlTypes": NS(Role={"BUTTON": NS(displayString="button")})}))
        self.enterContext(patch("_speech_core.custom_labels.model.backend_name", return_value="UIA"))

    def test_wpf_icon_uses_only_spoken_description_on_focus(self):
        self.wpf_button(focus=True, descriptions=True)
        self.assertEqual(self.speak(), [self.marker, "Home", "button", self.end])
        self.assertEqual(self.target._speakObjectPropertiesCache["name"], "\ue80f")
        self.assertEqual(self.native[1], "\ue80f")
        self.assertFalse(self.lib.path.exists() and self.lib.lookup(self.session.selector))
        self.arrivals.read.assert_not_called()

    def test_wpf_description_review_rechecks_and_preserves_commands(self):
        self.wpf_button(review=True, descriptions=True, notify=True)
        self.assertIs(self.speak(), self.native)
        self.arrivals.navigator(self.target, False)
        self.assertEqual(self.speak(), [self.marker, "button", "Home detected", self.end])
        self.target.spokenDescription = self.native[3] = "Pause SOP automation"
        self.arrivals.navigator(self.target, False)
        self.assertEqual(self.speak(), [self.marker, "button", "Pause SOP automation detected", self.end])

    def test_wpf_blank_and_status_descriptions(self):
        self.wpf_button("", "Airline pilot career", focus=True, descriptions=True)
        self.arrivals.read.return_value = None
        self.assertEqual(self.speak(), [self.marker, "Airline pilot career", "button", self.end])
        for status in ("Email · 17 unread messages", "MSFS is not running or SimConnect is unavailable.",
                       "Speech is off — click here", "button", "a" * 100, "Home\nNext"):
            self.target.spokenDescription = self.native[2] = status
            self.assertIs(self.speak(), self.native)

    def test_wpf_icon_requires_opt_in_and_exact_current_safe_speech(self):
        self.wpf_button(focus=True)
        self.assertIs(self.speak(), self.native)
        self.lib.commit_batch(True, {}, automatic=self.options(focus=True, descriptions=True))
        for attr, value in (("states", {"PROTECTED"}), ("treeInterceptor", object()),
                            ("_customLabels", (self.runtime, self.session.selector)),
                            ("UIAElement", NS(cachedFrameworkID="Chrome")), ("spokenDescription", "Changed")):
            with patch.object(self.target, attr, value, create=True):
                self.assertIs(self.speak(), self.native)
        for name in ("\ue80f Home", "★", "btnSubmit"):
            self.target.native = self.native[1] = name
            self.assertIs(self.speak(), self.native)
        self.target.native = self.native[1] = "\ue80f"
        self.native.insert(3, "Home")
        self.assertIs(self.speak(), self.native)
        self.native.pop(3)
        self.native.pop(3)
        self.assertIs(self.speak(), self.native)

    def test_focus_return_before_modal_unwinds_rechecks_the_current_caption(self):
        self.lib.commit_batch(True, {}, automatic=self.options(focus=True, review=True, notify=True))
        self.assertEqual(self.speak(), self.native + ["Proceed detected"])
        self.runtime.dialog = NS(_returningFocus=False)
        self.assertIs(self.speak(), self.native)
        self.assertEqual(self.arrivals.outcome, "editor-open")
        self.arrivals.read.assert_called_once()
        self.runtime.dialog._returningFocus = True
        self.arrivals.navigator(self.target, False)
        self.assertIs(self.speak(), self.native)
        changed = suggestions.Snapshot(12, 4, "Pause", (), 27)
        self.arrivals.read.return_value = (changed, changed)
        self.assertEqual(self.speak(), self.native + ["Pause detected"])
        self.target.states = {"PROTECTED"}
        self.assertIs(self.speak(), self.native)
        self.target.states = set()
        self.target.native = "Saved name"
        self.assertIs(self.speak(), self.native)
        self.assertEqual(self.arrivals.read.call_count, 2)

    def test_public_current_object_query_only_and_restore(self):
        from _speech_core.custom_labels.arrivals import Arrivals
        self.arrivals.close()
        self.arrivals = Arrivals(self.runtime)
        self.addCleanup(self.arrivals.close)
        public = NS(getObjectSpeech=self.speech.getObjectSpeech)
        self.arrivals.install(self.speech, public)
        self.arrivals.read = Mock(return_value=(self.snap, self.snap))
        self.lib.commit_batch(True, {}, automatic=self.options(review=True, notify=True))
        script = NS(__name__="script_reportCurrentFocus")
        with patch.dict(sys.modules, {"scriptHandler": NS(getCurrentScript=lambda: script)}):
            query = NS(name="QUERY")
            self.assertIs(public.getObjectSpeech(self.target, reason=query), self.native)
            script.__name__ = "script_navigatorObject_current"
            for _ in range(2):
                self.assertEqual(public.getObjectSpeech(self.target, reason=query), self.native + ["Proceed detected"])
            self.lib.commit_batch(True, {}, automatic=self.options(focus=True))
            self.assertIs(public.getObjectSpeech(self.target, reason=query), self.native)
        self.arrivals.close()
        self.assertEqual(public.getObjectSpeech, self.original)
        self.assertEqual(self.speech.getObjectSpeech, self.original)

    def test_review_missing_event_id_only_for_verified_native_controls(self):
        from _speech_core.custom_labels import arrival_provider as provider
        target = NS(IAccessibleChildID=0, event_childID=0, event_windowHandle=42, windowHandle=42,
                    processID=7, event_objectID=None, windowClassName="WindowsForms10.BUTTON.app.0.test",
                    windowControlID=101, IAccessibleObject=object(), _speakObjectPropertiesCache={"role": "BUTTON"})
        interfaces = NS(IAccessible2Lib=NS(IAccessible2=type("IA2", (), {})))
        with patch.dict(sys.modules, {"comInterfaces": interfaces}), patch.object(provider, "_is_hung", return_value=False), \
                patch.object(provider, "backend_name", return_value="IAccessible"):
            description = provider.describe(target, review=True)
            self.assertEqual(description[-1], "BUTTON")
            self.assertIsNone(target.event_objectID)
            with self.assertRaisesRegex(provider.Rejected, "missing-client-id"):
                provider.describe(target)
            for field, value, why in (("event_objectID", 0, "non-client"), ("event_childID", 1, "child"),
                                      ("IAccessibleChildID", 3, "child"), ("event_windowHandle", 1, "window"),
                                      ("windowClassName", "CustomCanvas", "class"),
                                      ("IAccessibleObject", interfaces.IAccessible2Lib.IAccessible2(), "ia2")):
                with patch.object(target, field, value), self.assertRaisesRegex(provider.Rejected, why):
                    provider.describe(target, review=True)

    def test_description_then_number_without_changing_native_cache(self):
        self.lib.commit_batch(True, {}, automatic=self.options(focus=True, numbers=True, descriptions=True))
        self.enterContext(patch.dict(sys.modules, {"controlTypes": NS(Role={"BUTTON": NS(displayString="button")})}))
        self.native = [self.marker, "button"]
        rows = (item(1, box(200, 30)), item(2, box(20, 30)), item(3, box(110, 30)))
        plain = suggestions.Snapshot(3, 8, None, rows)
        self.arrivals.read.return_value = (plain, plain)
        self.assertEqual(self.speak(), [self.marker, "button 2"])
        self.runtime.dialog = NS(_returningFocus=True)
        self.assertEqual(self.speak(), [self.marker, "button 2"])
        described = suggestions.Snapshot(3, 8, None, rows, description="Pause playback")
        self.arrivals.read.return_value = (described, described)
        self.assertEqual(self.speak(), [self.marker, "Pause playback", "button"])
        self.arrivals.read.return_value = (plain, described)
        self.assertIs(self.speak(), self.native)
        self.assertEqual(self.target._speakObjectPropertiesCache["name"], "")

    def test_ambiguous_clues_report_direction_but_never_choose_by_guess(self):
        from _speech_core.custom_labels.context import surroundings
        rows = (item(1, box(90, 30)), item(2, box(20, 30), kind="text", text="Back"),
                item(3, box(160, 30), kind="text", text="Forward"),
                item(4, box(240, 30), kind="protected-control", text="Secret"))
        snapshot = suggestions.Snapshot(1, 7, None, rows)
        self.assertIsNone(suggestions.candidate(snapshot))
        report = surroundings(snapshot)
        self.assertIn("Left: Back", report)
        self.assertIn("Right: Forward", report)
        self.assertNotIn("Secret", report)

    def test_focus_review_following_and_unload(self):
        self.assertIs(self.speak(), self.native)
        self.arrivals.read.assert_not_called()
        self.lib.commit_batch(True, {}, automatic=self.options(review=True, notify=True))
        self.arrivals.navigator(self.target, True)
        self.assertIs(self.speak(), self.native)
        self.arrivals.navigator(self.target, False)
        self.assertEqual(self.speak(), self.native + ["Proceed detected"])
        self.assertIs(self.speak(), self.native)
        self.lib.commit_batch(True, {}, automatic=self.options(focus=True))
        self.assertEqual(self.speak(), [self.marker, "Proceed", "button", "not checked"])
        self.assertEqual(self.target._speakObjectPropertiesCache["name"], "")
        self.assertEqual(self.native, [self.marker, "button", "not checked"])
        self.arrivals.close()
        self.assertEqual(self.speech.getObjectSpeech, self.original)

    def test_never_touch_native_protected_document_or_stale(self):
        self.lib.commit_batch(True, {}, automatic=self.options(focus=True))
        for key, value in (("native", "Native"), ("states", {"PROTECTED"}), ("treeInterceptor", object())):
            with patch.object(self.target, key, value):
                self.assertIs(self.speak(), self.native)
        self.arrivals.read.assert_not_called()
        def move(obj):
            self.api.getFocusObject = object
            return self.snap, self.snap
        self.arrivals.read.side_effect = move
        self.assertIs(self.speak(), self.native)
        self.arrivals.read.assert_called_once()

    def test_msaa_client_reuse_is_scoped_to_one_snapshot_even_on_failure(self):
        from _speech_core.custom_labels import suggestion_providers as providers
        reader = object.__new__(providers.MSAAReader)
        providers.Reader.__init__(reader)
        factory = reader.client = Mock(side_effect=lambda hwnd: object())
        def scan(provider):
            client = provider.client(12)
            self.assertIs(client, provider.client(12))
            self.assertIsNot(client, provider.client(13))
            return client
        with patch.object(providers, "_snapshot", side_effect=scan):
            self.assertIsNot(reader.snapshot(), reader.snapshot())
        self.assertEqual(factory.call_count, 4)
        with patch.object(providers, "_snapshot", side_effect=OSError):
            with self.assertRaises(OSError):
                reader.snapshot()
        self.assertIs(reader.client, factory)

    def test_diagnostics_never_include_captions_or_exceptions(self):
        self.lib.commit_batch(True, {}, automatic=self.options(focus=True, notify=True))
        self.arrivals.debug = trace = Mock()
        self.assertEqual(self.speak(), self.native + ["Proceed detected"])
        self.arrivals.read.side_effect = OSError("Private information")
        self.assertIs(self.speak(), self.native)
        events = str(trace.call_args_list)
        for field in ("source=focus", "result=match", "result=provider-error", "elapsed_ms="):
            self.assertIn(field, events)
        self.assertNotIn("Proceed", events)
        self.assertNotIn("Private", events)
        trace.side_effect = RuntimeError()
        self.arrivals.read.side_effect = None
        self.assertEqual(self.speak(), self.native + ["Proceed detected"])

    def test_slow_provider_never_accumulates_jobs(self):
        from threading import Event
        from _speech_core.custom_labels.arrivals import SingleFlight
        release = Event()
        worker = SingleFlight()
        try:
            self.assertIsNone(worker.run(release.wait, 0.005))
            self.assertEqual(worker.status, "timeout")
            never = Mock()
            self.assertIsNone(worker.run(never, 0.005))
            never.assert_not_called()
            self.assertEqual(worker.status, "busy")
        finally:
            release.set()
            worker.thread.join(1)
        self.assertEqual(worker.run(lambda: "ok", 1), "ok")
        self.assertEqual(worker.status, "complete")


class EditorTransaction(EditorFixture):
    def test_context_and_prefill_never_commit(self):
        from _speech_core.custom_labels.automatic import Options
        rows = (item(1, box(0, 0)), item(2, box(100, 0)), item(3, box(200, 0)))
        snap = suggestions.Snapshot(2, 4, None, rows, description="Pause", group="Playback",
                                    neighbors=((1, "Previous"), (3, "Next")))
        reader = Mock()
        reader.snapshot.return_value = snap
        with patch.object(suggestions, "_reader", return_value=reader.snapshot):
            with patch.object(self.session, "_details", return_value=snap):
                self.assertFalse(self.session.opening_fields()[0])
                self.runtime.dialog = None
                report, name = self.session.opening_fields()
                self.assertFalse(name)
                for part in ("Group: Playback", "Position 2 of 3", "Previous", "Next", "Description: Pause"):
                    self.assertIn(part, report)
                self.assertIn("\nPosition 2 of 3", report)
                self.lib.commit_batch(True, {}, automatic=Options(focus=True, descriptions=True))
                self.assertEqual(self.session.opening_fields(), (report, "Pause"))
                self.assertFalse(self.lib.lookup(self.session.selector))
                self.runtime.close()
                self.assertFalse(any(self.session.opening_fields()))

    def test_repeated_left_aligned_fields_only(self):
        rows = []
        for i in range(3):
            rows.extend([item(i, box(10, 80*i+24, 220)),
                         item(i+4, box(10, 80*i, 60, 20), kind="text", text="Prompt " + str(i))])
        self.assertEqual(suggestions.choose(1, rows), "Prompt 1")
        self.assertIsNone(suggestions.choose(1, rows[:4]))
        self.assertIsNone(suggestions.choose(1, rows + [item(9, box(10, 80, 60, 20), kind="text", text="Other")]))

    def test_suggest_is_read_only_until_explicit_save(self):
        with patch.object(editor, "suggest_name", return_value="Start task") as lookup, patch.object(editor, "speak_message"):
            self.assertEqual(self.session.suggest(self.dialog), "Start task")
            lookup.assert_called_once_with(self.target, self.session.selector, "")
            self.assertFalse(self.lib.path.exists())
            self.assertEqual(self.lib.lookup(self.session.selector), "")
            self.assertTrue(self.session.commit("Edited by user"))
        self.assertEqual(Library(self.lib.path.parent).lookup(self.session.selector), "Edited by user")

    def test_manual_suggestion_preserves_saved_name_and_rechecks_record(self):
        self.target.native = "btnSubmit"
        self.lib.commit(self.session.selector, "Original", True)
        session = editor.EditSession(self.runtime, self.target)
        self.assertTrue(session.can_suggest)
        with patch.object(session, "_details") as scan:
            self.assertEqual(session.opening_fields(), ("", "Original"))
            scan.assert_not_called()
        with patch.object(editor, "suggest_name", return_value="Submit") as lookup:
            self.assertEqual(session.suggest(self.dialog), "Submit")
            lookup.assert_called_once_with(self.target, session.selector, "btnSubmit")
            self.assertEqual(Library(self.lib.path.parent).lookup(session.selector), "Original")
            lookup.side_effect = lambda *args: self.lib.commit(session.selector, "New", True) or "Submit"
            self.assertIsNone(session.suggest(self.dialog))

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

            FromDIP = staticmethod(lambda size: size)
            Bind = Mock()
            SetAcceleratorTable = Mock()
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
        wx = NS(TE_READONLY=32, TE_MULTILINE=64, NewIdRef=lambda: 42, ACCEL_ALT=1, EVT_MENU=5, EVT_CLOSE=6, AcceleratorTable=Mock(),
                Dialog=Dialog, Button=button, IsMainThread=lambda: True, BoxSizer=Mock(),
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