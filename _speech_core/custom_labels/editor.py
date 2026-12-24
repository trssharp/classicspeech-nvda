"""Captured-target editing transaction and accessible native wx dialog."""
from __future__ import annotations
from .model import protected
from .runtime import NameOverlay
from .suggestions import TARGET_ROLES, suggest as suggest_name
from ..localization import _
from ..message_priority import speak_message


def native_name(obj):
    # Do not use the overlay's name or cached native descriptor when editing.
    if isinstance(obj, NameOverlay):
        return super(NameOverlay, obj)._get_name()
    return obj._get_name()


class Ineligible(Exception):
    """A localized refusal that never includes provider text."""


def _read_target(runtime, target):
    if target is None:
        raise Ineligible(_("There is no control to label."))
    if protected(target):
        raise Ineligible(_("This protected control cannot be labeled."))
    selector = runtime.capture(target)
    if not selector and runtime.library.enabled and runtime.library.automatic.positional:
        from .position import for_editor
        if not native_name(target):
            selector = for_editor(runtime, target)
    if not selector:
        return "", None
    name = native_name(target)
    if name is not None and not isinstance(name, str):
        raise Ineligible(_("This control cannot be labeled safely."))
    # A native name is potential prefill, not a restriction or identity field.
    return name or "", selector


def _check_writable(runtime):
    if not runtime.can_write():
        raise Ineligible(_("Custom Labels cannot be saved while NVDA disk writes are disabled."))
    if runtime.library.readonly:
        raise Ineligible(_("The Custom Labels library is read-only."))


class EditSession:
    def __init__(self, runtime, target, source="focus"):
        self.source = source
        self.runtime = runtime
        self.generation = runtime.generation
        self.target = target
        if not self.valid():
            raise Ineligible(_("Custom Labels is unavailable in this context."))
        self.native, self.selector = _read_target(runtime, target)
        if not self.selector:
            raise Ineligible(_("ClassicSpeech can't reliably find this control again. No label was saved."))
        self.label = runtime.library.lookup(self.selector)

    @property
    def prefill(self):
        return self.label or self.native

    def valid(self):
        return self.runtime.alive and self.runtime.generation == self.generation and self.runtime.safe()

    def _check_target(self):
        native, current = _read_target(self.runtime, self.target)
        if current != self.selector:
            raise Ineligible(_("The captured control can no longer be identified safely."))
        return native

    def prepare(self):
        """Recheck after deferral; the editor starts with the current record."""
        if not self.valid() or self.runtime.dialog is not None:
            return False
        try:
            self.native = self._check_target()
            self.label = self.runtime.library.lookup(self.selector)
            _check_writable(self.runtime)
        except Ineligible as error:
            speak_message(str(error))
            return False
        except Exception:
            speak_message(_("This control cannot be labeled safely."))
            return False
        return True

    @property
    def can_suggest(self):
        return self.selector["role"] in TARGET_ROLES

    def _details(self):
        # Opening the editor must not introduce an unbounded provider wait.
        from .arrival_provider import collect, describe
        description = describe(self.target, review=self.source == "review")
        if description:
            options = self.runtime.library.automatic
            app = self.selector["app"] if self.selector.get("version") == 3 else None
            pair = self.runtime.arrivals.worker.run(lambda: collect(description, options, app, context=True), 0.15)
            if isinstance(pair, tuple) and pair[0] == pair[1]:
                return pair[0]

    def _verified(self):
        def ready():
            return (self.valid() and self.runtime.dialog is None and self.can_suggest
                    and not self.runtime.library.lookup(self.selector))
        try:
            if ready() and not self._check_target():
                _check_writable(self.runtime)
                snapshot = self._details()
                if snapshot and ready() and not self._check_target() and ready():
                    _check_writable(self.runtime)
                    return snapshot
        except Exception:
            pass
        return None

    def opening_fields(self):
        """Use one bounded, verified snapshot for both fields."""
        from .context import surroundings
        from .suggestions import candidate
        library = self.runtime.library
        options = library.automatic
        snapshot = self._verified() if not self.prefill and self.can_suggest else None
        if not snapshot:
            return "", self.prefill
        name = self.prefill
        if library.enabled and library.automatic == options and getattr(options, self.source):
            name = candidate(snapshot) or (snapshot.description if options.descriptions else "") or ""
        return surroundings(snapshot), name

    def suggest(self, dialog):
        def eligible():
            if dialog is None or self.runtime.dialog is not dialog or not self.valid() or not self.can_suggest:
                return False
            _check_writable(self.runtime)
            if self._check_target() != self.native:
                return False
            _check_writable(self.runtime)
            return (self.runtime.dialog is dialog and self.valid()
                    and self.runtime.library.lookup(self.selector) == self.label)

        try:
            if eligible():
                result = suggest_name(self.target, self.selector, self.native)
                if eligible():
                    return result
        except Exception:
            pass
        return None

    def commit(self, label, *, remove=False):
        if not self.valid():
            return False
        try:
            self._check_target()
            _check_writable(self.runtime)
            library = self.runtime.library
            if library.lookup(self.selector) != self.label:
                raise Ineligible(_("The saved custom name changed. Reopen the editor to try again."))
            remove = remove or label is None or (isinstance(label, str) and not label.strip())
            if remove and not self.label:
                speak_message(_("No custom label to remove."))
                return True
            # Preserve the current enable state, not its state at dialog open.
            library.commit(self.selector, None if remove else label, library.enabled)
        except Ineligible as error:
            speak_message(str(error))
            return False
        except Exception:
            speak_message(_("Custom Labels could not be saved. The previous library is unchanged."))
            return False
        self.label = library.lookup(self.selector)
        # Attachment failure after saving is not a failed disk transaction.
        try:
            if self.selector.get("version") != 3:
                self.runtime.attach_existing(self.target, self.selector)
        except Exception:
            speak_message(_("Custom Labels saved. Recreate the control to use the saved label."))
            return True
        speak_message(_("Custom label removed.") if remove else _("Custom Labels saved."))
        return True


def request_editor(plugin, target, source="focus"):
    runtime = getattr(plugin, "_customLabelRuntime", None)
    if runtime is None or not runtime.alive or not runtime.safe():
        speak_message(_("Custom Labels is unavailable in this context."))
        return
    try:
        session = EditSession(runtime, target, source)
        _check_writable(runtime)
    except Ineligible as error:
        speak_message(str(error))
        return
    except Exception:
        speak_message(_("This control cannot be labeled safely."))
        return
    plugin._outside_nvda_core(lambda: show_editor(session))


def show_editor(session):
    # Called only via GlobalPlugin._outside_nvda_core (wx.CallAfter).
    if not session.prepare():
        return
    import wx
    import gui
    import gui.guiHelper

    class Editor(wx.Dialog):
        shouldSuspendConfigProfileTriggers = True

        def __init__(self):
            super().__init__(gui.mainFrame, title=_("ClassicSpeech Custom Labels"))
            outer = wx.BoxSizer(wx.VERTICAL)
            helper = gui.guiHelper.BoxSizerHelper(self, orientation=wx.VERTICAL)
            selector = session.selector
            app = selector["app"]
            if "|@path:" in app:
                app = _("{app} (this installation path)").format(app=app.split("|", 1)[0])
            info = _("Application: {app}\nNative role: {role}").format(app=app, role=selector["role"])
            if selector.get("version") == 3:
                info += _("\nPosition {slot} of {count}. This label follows the position, not the action.").format(
                    slot=selector["slot"], count=len(selector["layout"]))
            context, name = session.opening_fields()
            if context:
                info += "\n" + context
            self.information = helper.addLabeledControl(
                _("Control information (Alt+X):"), wx.TextCtrl, value=info,
                style=wx.TE_READONLY | wx.TE_MULTILINE, size=self.FromDIP((440, 140)))
            self.infoCommand = wx.NewIdRef()
            self.SetAcceleratorTable(wx.AcceleratorTable([(wx.ACCEL_ALT, ord("X"), int(self.infoCommand))]))
            self.Bind(wx.EVT_MENU, lambda event: self.information.SetFocus(), id=int(self.infoCommand))
            self.custom = helper.addLabeledControl(_("&Custom name:"), wx.TextCtrl, value=name)
            # Translators: Button in the Custom Labels quick editor; fills an empty name field.
            suggest = helper.addItem(wx.Button(self, label=_("Su&ggest name")))
            suggest.Enable(session.can_suggest)
            suggest.Bind(wx.EVT_BUTTON, self.on_suggest)
            self._suggesting = False
            buttons = wx.StdDialogButtonSizer()
            save = wx.Button(self, wx.ID_SAVE, label=_("&Save"))
            cancel = wx.Button(self, wx.ID_CANCEL, label=_("Cancel"))
            buttons.AddButton(save)
            remove = wx.Button(self, label=_("&Remove custom label"))
            remove.Enable(bool(session.label))
            buttons.Add(remove, 0, wx.LEFT | wx.RIGHT, 5)
            remove.Bind(wx.EVT_BUTTON, lambda event: self.persist(remove=True))
            # wx's stock cancellation can bypass a Python EndModal override.
            self.Bind(wx.EVT_BUTTON, self._cancel, id=wx.ID_CANCEL)
            self.Bind(wx.EVT_CLOSE, self._cancel)
            buttons.AddButton(cancel)
            buttons.Realize()
            helper.addItem(buttons)
            outer.Add(helper.sizer, 1, wx.ALL | wx.EXPAND, 12)
            self.SetSizerAndFit(outer)
            save.SetDefault()
            save.Bind(wx.EVT_BUTTON, lambda event: self.persist())
            self.custom.SelectAll()
            self.information.SetInsertionPoint(0)
            self.information.SetFocus()

        _returningFocus = False

        def _cancel(self, event):
            if self.IsModal():
                self._finish(wx.ID_CANCEL)
            else:
                event.Skip()

        def _finish(self, retCode):
            # Native dismissal can restore application focus inside EndModal,
            # before ShowModal returns. Retain ownership until normal cleanup.
            if self._returningFocus:
                return
            self._returningFocus = True
            try:
                return self.EndModal(retCode)
            except Exception:
                self._returningFocus = False
                raise

        def _active(self):
            return (not self._returningFocus and session.runtime.dialog is self and not self.IsBeingDeleted()
                    and self.IsModal() and session.valid())

        def on_suggest(self, event):
            # Native wx event, synchronous on the GUI/main thread; no worker or queued result.
            if not wx.IsMainThread() or self._suggesting or not self._active():
                return
            if self.custom.GetValue():
                speak_message(_("Clear Custom name before requesting a suggestion."))
                return
            self._suggesting = True
            try:
                result = session.suggest(self)
                if not self._active() or self.custom.GetValue():
                    return
                if not result:
                    speak_message(_("No reliable name suggestion was found."))
                    return
                self.custom.ChangeValue(result)
                self.custom.SetFocus()
                if not self._active() or self.custom.GetValue() != result:
                    return
                self.custom.SelectAll()
                # Translators: The suggested name has been inserted for review, not saved.
                speak_message(_("Suggested name: {name}").format(name=result))
            finally:
                self._suggesting = False

        def persist(self, *, remove=False):
            if session.commit(self.custom.GetValue(), remove=remove):
                self._finish(wx.ID_OK)

    gui.mainFrame.prePopup()
    dialog = None
    try:
        if not session.valid():
            return
        dialog = Editor()
        session.runtime.dialog = dialog
        dialog.ShowModal()
    finally:
        session.runtime.dialog = None
        if dialog is not None:
            dialog.Destroy()
        gui.mainFrame.postPopup()