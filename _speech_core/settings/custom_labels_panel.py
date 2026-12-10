"""Staged Custom Labels library in ClassicSpeech General Settings."""
from collections import Counter

import wx

from ..custom_labels.store import LabelConflict, canonical, validate_label
from ..localization import _
from ..message_priority import speak_message
from .accessibility import _set_panel_description


def _role_name(role):
    try:
        from controlTypes import Role
        return Role[role].displayString
    except (ImportError, AttributeError, KeyError):
        return role.replace("_", " ").lower()


def _app_names(identities):
    # Stored product metadata is case-folded, so original casing is unavailable.
    names = {app: app.split("|", 1)[1].title() for app in identities}
    counts = Counter(name.casefold() for name in names.values())
    return {
        app: (_("{product} ({executable}.exe)").format(product=name, executable=app.split("|", 1)[0])
              if counts[name.casefold()] > 1 else name)
        for app, name in names.items()
    }


def _control_details(selector):
    def segment(part):
        if "id" not in part:
            return part["class"]
        return _("{kind} ({identifier})").format(kind=part["class"], identifier=part["id"])

    location = " / ".join(segment(part) for part in selector.get("path", []))
    if not location:
        location = segment(selector["container"])
    return _("{control} in {location}").format(control=segment(selector), location=location)


class CustomLabelsPanel(wx.Panel):
    def __init__(self, parent, runtime, mark_dirty, on_list_enter):
        super().__init__(parent)
        self._runtime = runtime
        self._mark_dirty = mark_dirty
        self._app_keys = []
        self._row_keys = []
        self._app_items = []
        self._row_items = []
        self._search = ""
        help_text = _("To add a label, assign a gesture to Label focused control or Label navigator object "
                      "in Input Gestures. Edit and Remove here take effect after Apply or OK.")
        _set_panel_description(self, _("Custom Labels"), help_text)
        layout = wx.BoxSizer(wx.VERTICAL)
        self.enabledBox = wx.CheckBox(self, label=_("&Enable custom labels"))
        layout.Add(self.enabledBox, 0, wx.ALL | wx.EXPAND, 8)
        self.searchBox, _search_caption = self._labeled(layout, _("Search labels"), wx.TextCtrl)
        self.appList, _app_caption = self._labeled(
            layout, _("Applications"), wx.ListBox, style=wx.LB_SINGLE, size=(-1, 82),
        )
        self.labelsList, self._labelsCaption = self._labeled(
            layout, _("Saved labels"), wx.ListBox, style=wx.LB_SINGLE, size=(-1, 126),
        )
        buttons = wx.BoxSizer(wx.HORIZONTAL)
        self.editBtn = wx.Button(self, label=_("Edit"))
        self.removeBtn = wx.Button(self, label=_("Remove"))
        for button in (self.editBtn, self.removeBtn):
            buttons.Add(button, 0, wx.RIGHT, 8)
        layout.Add(buttons, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
        self._writeStatus = wx.StaticText(self)
        layout.Add(self._writeStatus, 0, wx.LEFT | wx.RIGHT, 8)
        help_label = wx.StaticText(self, label=help_text)
        help_label.Wrap(475)
        layout.Add(help_label, 0, wx.ALL | wx.EXPAND, 8)
        self.SetSizer(layout)
        self._rebase()

        self.enabledBox.Bind(wx.EVT_CHECKBOX, lambda event: self._mark_dirty())
        self.searchBox.Bind(wx.EVT_TEXT, self._on_search)
        self.appList.Bind(wx.EVT_LISTBOX, lambda event: self._rebuild_labels())
        self.labelsList.Bind(wx.EVT_LISTBOX, lambda event: self._update_actions())
        self.editBtn.Bind(wx.EVT_BUTTON, self._edit_selected)
        self.removeBtn.Bind(wx.EVT_BUTTON, self._remove_selected)
        for control in (self.appList, self.labelsList):
            control.Bind(wx.EVT_CHAR_HOOK, on_list_enter)

    def _labeled(self, layout, label, control_class, **kwargs):
        # Native Windows accessible label: create the caption immediately before
        # its control, as NVDA's LabeledControlHelper does.
        caption = wx.StaticText(self, label=label)
        layout.Add(caption, 0, wx.LEFT | wx.RIGHT, 8)
        control = control_class(self, name=label, **kwargs)
        layout.Add(control, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
        return control, caption

    def _context_available(self):
        runtime = self._runtime
        return runtime is not None and runtime.alive and runtime.safe()

    def _write_block_reason(self):
        runtime = self._runtime
        if not self._context_available():
            return _("Custom Labels is unavailable in this context.")
        if not runtime.can_write():
            return _("Custom Labels cannot be saved while NVDA disk writes are disabled.")
        if runtime.library.readonly:
            return _("The Custom Labels library is read-only.")
        return None

    def _require_writable(self):
        reason = self._write_block_reason()
        if reason:
            speak_message(reason)
            raise ValueError(reason)

    @staticmethod
    def _selected(control, keys):
        index = control.GetSelection()
        return keys[index] if 0 <= index < len(keys) else None

    def _rebase(self):
        app = self._selected(self.appList, self._app_keys)
        library = self._runtime.library if self._context_available() else None
        self._original = bool(library and library.enabled)
        self.enabledBox.SetValue(self._original)
        self._records = {canonical(r["selector"]): r for r in library.data["records"]} if library else {}
        self._edits = {}
        self._app_display = _app_names({r["selector"]["app"] for r in self._records.values()})
        self._app_keys = [None, *sorted(self._app_display, key=lambda key: (self._app_display[key].casefold(), key))]
        app_items = [_("All applications"), *(self._app_display[key] for key in self._app_keys[1:])]
        if app_items != self._app_items:
            self.appList.SetItems(app_items)
            self._app_items = app_items
        self.appList.SetSelection(self._app_keys.index(app) if app in self._app_display else 0)
        self._rebuild_labels()

    def _on_search(self, event):
        self._search = self.searchBox.GetValue().strip().casefold()
        self._rebuild_labels()

    def _rebuild_labels(self):
        selected = self._selected(self.labelsList, self._row_keys)
        old_index = self.labelsList.GetSelection()
        app = self._selected(self.appList, self._app_keys)
        rows = []
        if self._context_available():
            for key, record in self._records.items():
                label = self._edits.get(key, record["label"])
                selector = record["selector"]
                if label is None or (app is not None and selector["app"] != app) or self._search not in label.casefold():
                    continue
                title = _("{name} — {app}, {role}").format(
                    name=label, app=self._app_display[selector["app"]], role=_role_name(selector["role"]),
                )
                rows.append((label.casefold(), title, key))
        rows.sort(key=lambda row: (row[0], row[1].casefold(), row[2]))
        duplicates = Counter(title.casefold() for _folded, title, _key in rows)
        detailed = [(
            _("{entry} — {detail}").format(entry=title, detail=_control_details(self._records[key]["selector"]))
            if duplicates[title.casefold()] > 1 else title, key
        ) for _folded, title, key in rows]
        counts = Counter(title.casefold() for title, _key in detailed)
        numbered = Counter()
        titles = []
        keys = []
        for title, key in detailed:
            folded = title.casefold()
            if counts[folded] > 1:
                numbered[folded] += 1
                title = _("{entry} (control {number} of {total})").format(
                    entry=title, number=numbered[folded], total=counts[folded],
                )
            keys.append(key)
            titles.append(title)
        self._row_keys = keys
        if titles != self._row_items:
            self.labelsList.SetItems(titles)
            self._row_items = titles
        if keys:
            index = keys.index(selected) if selected in keys else min(max(old_index, 0), len(keys) - 1)
            self.labelsList.SetSelection(index)
            caption = _("Saved labels")
        elif self._search or app is not None:
            caption = _("Saved labels: No matching labels")
        else:
            caption = _("Saved labels: No saved labels")
        self._labelsCaption.SetLabel(caption)
        self.labelsList.SetName(caption)
        self._update_actions()

    def _update_actions(self):
        reason = self._write_block_reason()
        can_edit = not reason and self._selected(self.labelsList, self._row_keys) is not None
        if not can_edit and (self.editBtn.HasFocus() or self.removeBtn.HasFocus()):
            self.labelsList.SetFocus()
        self._writeStatus.SetLabel(reason or "")
        self.enabledBox.Enable(not reason)
        self.editBtn.Enable(can_edit)
        self.removeBtn.Enable(can_edit)

    def _prompt_name(self, row, name):
        class LabelPrompt(wx.TextEntryDialog):
            shouldSuspendConfigProfileTriggers = True

        # Native modal, invoked by a settings button (already on the GUI loop).
        message = _("{label}\n\nCustom name (leave blank to remove):").format(label=row)
        dialog = LabelPrompt(self, message, _("Edit custom label"), name)
        try:
            return dialog.GetValue() if dialog.ShowModal() == wx.ID_OK else None
        finally:
            if dialog:
                dialog.Destroy()

    def _edit_selected(self, event):
        key = self._selected(self.labelsList, self._row_keys)
        if key is None or self._write_block_reason():
            return
        label = self._edits.get(key, self._records[key]["label"])
        row = self._row_items[self.labelsList.GetSelection()]
        name = self._prompt_name(row, label)
        if name is not None and self and key in self._row_keys and not self._write_block_reason():
            self._stage(key, name if name.strip() else None)

    def _remove_selected(self, event):
        key = self._selected(self.labelsList, self._row_keys)
        if key is not None and not self._write_block_reason():
            # Put focus on the successor, rather than leave a focused Remove
            # button silently pointing to a different record.
            refocus = self.removeBtn.HasFocus()
            self._stage(key, None)
            if refocus and not self.labelsList.HasFocus():
                self.labelsList.SetFocus()

    def _stage(self, key, name):
        if name is not None:
            try:
                validate_label(name)
            except ValueError:
                speak_message(_("Enter a custom name of up to 256 characters without control characters."))
                return
        original = self._records[key]["label"]
        if name == self._edits.get(key, original):
            return
        if name == original:
            self._edits.pop(key, None)
        else:
            self._edits[key] = name
        self._rebuild_labels()
        self._mark_dirty()

    def pending_change(self):
        enabled = self.enabledBox.GetValue()
        if enabled == self._original:
            enabled = None
        if enabled is None and not self._edits:
            return None
        self._require_writable()
        return enabled, {key: (self._records[key]["label"], name) for key, name in self._edits.items()}

    def save(self, requested):
        if requested is not None:
            self._require_writable()
            try:
                self._runtime.library.commit_batch(*requested)
            except LabelConflict:
                speak_message(_("A saved custom label changed outside Settings. No label changes were saved. "
                                "Close and reopen General Settings to use the current library."))
                raise
            except Exception:
                speak_message(_("Custom Labels could not be saved. The previous library is unchanged."))
                raise
        self._rebase()
