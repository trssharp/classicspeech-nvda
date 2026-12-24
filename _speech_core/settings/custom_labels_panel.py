"""Staged Custom Labels library in ClassicSpeech General Settings."""
from collections import Counter

import wx

from ..custom_labels import transfer
from ..custom_labels.automatic import Options
from ..custom_labels.store import MAX_RECORDS, LabelConflict, canonical, validate_label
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
    names = {}
    for app in sorted(identities):
        executable, product = app.split("|", 1)
        if product.startswith("@path:"):
            names[app] = _("{app} (installation {key})").format(app=executable, key=product[6:12])
        else:
            names[app] = product.title()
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
                      "in Input Gestures. Edit, Remove and Import take effect after Apply or OK. "
                      "Export uses saved labels in the Applications selection, not Search labels. "
                      "Labels may contain personal information.")
        _set_panel_description(self, _("Custom Labels"), help_text)
        layout = wx.BoxSizer(wx.VERTICAL)
        self.enabledBox = wx.CheckBox(self, label=_("&Enable custom labels"))
        layout.Add(self.enabledBox, 0, wx.ALL | wx.EXPAND, 8)
        self.focusBox = wx.CheckBox(self, label=_("Automatically label unnamed controls on &focus"))
        self.reviewBox = wx.CheckBox(self, label=_("Automatically label unnamed controls during &review"))
        self.notifyBox = wx.CheckBox(self, label=_("Announce when a label is &inferred"))
        self.descriptionBox = wx.CheckBox(self, label=_("Use control &descriptions when no label is available"))
        self.positionBox = wx.CheckBox(self, label=_("Allow &positional control identification"))
        self.numberBox = wx.CheckBox(self, label=_("&Number unidentified controls"))
        self._options = (self.focusBox, self.reviewBox, self.notifyBox, self.descriptionBox,
                         self.positionBox, self.numberBox)
        for box in self._options:
            layout.Add(box, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM | wx.EXPAND, 8)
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
        transfer_buttons = wx.BoxSizer(wx.HORIZONTAL)
        self.importBtn = wx.Button(self, label=_("Import labels..."))
        self.exportBtn = wx.Button(self, label=_("Export labels..."))
        for button in (self.importBtn, self.exportBtn):
            transfer_buttons.Add(button, 0, wx.RIGHT, 8)
        layout.Add(transfer_buttons, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
        self._writeStatus = wx.StaticText(self)
        layout.Add(self._writeStatus, 0, wx.LEFT | wx.RIGHT, 8)
        help_label = wx.StaticText(self, label=help_text)
        help_label.Wrap(475)
        layout.Add(help_label, 0, wx.ALL | wx.EXPAND, 8)
        self.SetSizer(layout)
        self._rebase()

        for box in (self.enabledBox, *self._options):
            box.Bind(wx.EVT_CHECKBOX, self._on_option)
        self.searchBox.Bind(wx.EVT_TEXT, self._on_search)
        self.appList.Bind(wx.EVT_LISTBOX, lambda event: self._rebuild_labels())
        self.labelsList.Bind(wx.EVT_LISTBOX, lambda event: self._update_actions())
        self.editBtn.Bind(wx.EVT_BUTTON, self._edit_selected)
        self.removeBtn.Bind(wx.EVT_BUTTON, self._remove_selected)
        self.importBtn.Bind(wx.EVT_BUTTON, self._import_labels)
        self.exportBtn.Bind(wx.EVT_BUTTON, self._export_labels)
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
        library = self._runtime.library if self._context_available() else None
        self._original = bool(library and library.enabled)
        self.enabledBox.SetValue(self._original)
        self._automatic = library.automatic if library else Options()
        self.focusBox.SetValue(self._automatic.focus)
        self.reviewBox.SetValue(self._automatic.review)
        self.notifyBox.SetValue(self._automatic.notify)
        self.descriptionBox.SetValue(self._automatic.descriptions)
        self.positionBox.SetValue(self._automatic.positional)
        self.numberBox.SetValue(self._automatic.numbers)
        self._records = {canonical(r["selector"]): r for r in library.data["records"]} if library else {}
        self._edits = {}
        self._imports = {}
        self._rebuild_apps()

    def _rebuild_apps(self):
        app = self._selected(self.appList, self._app_keys)
        self._app_display = _app_names({r["selector"]["app"] for r in (self._records | self._imports).values()})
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
        records = self._records | self._imports
        if self._context_available():
            for key, record in records.items():
                label = self._edits.get(key, record["label"])
                selector = record["selector"]
                if label is None or (app is not None and selector["app"] != app) or self._search not in label.casefold():
                    continue
                title = _("{name} — {app}, {role}").format(
                    name=label, app=self._app_display[selector["app"]], role=_role_name(selector["role"]),
                )
                if selector.get("version") == 3:
                    title += _(", position {slot}").format(slot=selector["slot"])
                rows.append((label.casefold(), title, key))
        rows.sort(key=lambda row: (row[0], row[1].casefold(), row[2]))
        duplicates = Counter(title.casefold() for _folded, title, _key in rows)
        detailed = [(
            _("{entry} — {detail}").format(entry=title, detail=_control_details(records[key]["selector"]))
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

    def _on_option(self, event):
        self._update_actions()
        self._mark_dirty()

    def _update_actions(self):
        reason = self._write_block_reason()
        can_edit = not reason and self._selected(self.labelsList, self._row_keys) is not None
        if not can_edit and (self.editBtn.HasFocus() or self.removeBtn.HasFocus()):
            self.labelsList.SetFocus()
        self._writeStatus.SetLabel(reason or "")
        self.enabledBox.Enable(not reason)
        active = not reason and self.enabledBox.GetValue()
        self.focusBox.Enable(active)
        self.reviewBox.Enable(active)
        self.positionBox.Enable(active)
        for box in (self.notifyBox, self.descriptionBox, self.numberBox):
            box.Enable(active and (self.focusBox.GetValue() or self.reviewBox.GetValue()))
        self.editBtn.Enable(can_edit)
        self.removeBtn.Enable(can_edit)
        self.importBtn.Enable(not reason)
        self.exportBtn.Enable(not reason)

    def _transfer_path(self, title, *, exporting=False):
        # Button events run on the GUI loop. Overwrite confirmation is separate
        # so it can be tied to the actual destination checked by transfer code.
        style = wx.FD_SAVE if exporting else wx.FD_OPEN | wx.FD_FILE_MUST_EXIST
        with wx.FileDialog(self, title, defaultFile="custom-labels.json" if exporting else "",
                           wildcard=_("JSON files (*.json)|*.json"), style=style) as dialog:
            return dialog.GetPath() if dialog.ShowModal() == wx.ID_OK else None

    def _confirm_transfer(self, title, message):
        with wx.MessageDialog(self, message, title, wx.OK | wx.CANCEL | wx.CANCEL_DEFAULT) as dialog:
            return dialog.ShowModal() == wx.ID_OK

    def _export_labels(self, event):
        if self._write_block_reason():
            return
        app = self._selected(self.appList, self._app_keys)
        scope = self._app_display[app] if app is not None else _("All applications")
        title = _("Export saved labels: {scope}. Labels may contain personal information.").format(scope=scope)
        path = self._transfer_path(title, exporting=True)
        if path is None or not self or self._write_block_reason():
            return
        library = self._runtime.library
        try:
            target = transfer.Destination(path, library.path)
            if target.exists and not self._confirm_transfer(
                _("Replace existing file?"),
                _("Replace the existing file with saved labels for {scope}? Labels may contain personal information.")
                .format(scope=scope),
            ):
                return
            if not self or self._write_block_reason() or self._runtime.library is not library:
                return
            target.write(transfer.export_data(library, app), overwrite=target.exists)
        except ValueError:
            speak_message(_("Could not export labels. The destination is unsafe or changed; choose a different file."))
            return
        except OSError:
            speak_message(_("Could not write the label export. Check the destination and try again."))
            return
        speak_message(_("Saved labels exported: {scope}.").format(scope=scope))

    def _import_plan(self, records):
        latest = self._runtime.library.index
        additions = {}
        identical = conflicts = 0
        for record in records:
            key = canonical(record["selector"])
            label = record["label"]
            if key in self._imports:
                current = self._edits.get(key, self._imports[key]["label"])
                same = current == label and key not in latest
            elif key in self._edits:
                same = (self._edits[key] == label and key in latest
                        and latest[key] == self._records[key]["label"])
            elif key in latest or key in self._records:
                # Keep even a late removal: do not re-create a label that was
                # visible when Settings opened and was since removed elsewhere.
                same = latest.get(key) == label
            else:
                additions[key] = record
                continue
            identical += same
            conflicts += not same
        return additions, identical, conflicts

    def _import_labels(self, event):
        if self._write_block_reason():
            return
        path = self._transfer_path(_("Import custom labels"))
        if path is None or not self or self._write_block_reason():
            return
        try:
            records = transfer.read(path)
        except (OSError, ValueError):
            speak_message(_("Could not import labels. The JSON file is unreadable, invalid, too large, "
                            "or uses an unsupported format. No changes were staged."))
            return
        library = self._runtime.library
        plan = self._import_plan(records)
        additions, identical, conflicts = plan
        message = _("New labels: {new}\nIdentical labels: {identical}\nConflicts skipped: {conflicts}\n\n"
                    "Only new labels are staged. Existing labels and pending changes are kept. "
                    "Choose Apply or OK in General Settings to save them.").format(
            new=len(additions), identical=identical, conflicts=conflicts,
        )
        if not self._confirm_transfer(_("Custom Labels import preview"), message):
            return
        if not self or self._write_block_reason() or self._runtime.library is not library:
            return
        if self._import_plan(records) != plan:
            speak_message(_("Custom Labels changed during the preview. Nothing was staged. Import the file again."))
            return
        if len(self._imports) + len(additions) > MAX_RECORDS:
            speak_message(_("Too many pending imported labels. Nothing from this file was staged."))
            return
        if additions:
            self._imports.update(additions)
            self._rebuild_apps()
            self._mark_dirty()
            speak_message(_("New labels staged. Choose Apply or OK to save them."))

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
        label = self._edits.get(key, self._record(key)["label"])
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

    def _record(self, key):
        return self._imports[key] if key in self._imports else self._records[key]

    def _stage(self, key, name):
        if name is not None:
            try:
                validate_label(name)
            except ValueError:
                speak_message(_("Enter a custom name of up to 256 characters without control characters."))
                return
        original = self._record(key)["label"]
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
        edits = {key: (self._records[key]["label"], name) for key, name in self._edits.items()
                 if key not in self._imports}
        additions = [dict(record, label=self._edits.get(key, record["label"]))
                     for key, record in self._imports.items() if self._edits.get(key, record["label"]) is not None]
        automatic = Options(*(box.GetValue() for box in self._options))
        if automatic == self._automatic:
            automatic = None
        if enabled is None and not edits and not additions and automatic is None:
            return None
        self._require_writable()
        return enabled, edits, additions, automatic

    def save(self, requested):
        if requested is not None:
            self._require_writable()
            try:
                self._runtime.library.commit_batch(*requested)
            except LabelConflict:
                speak_message(_("A saved custom label changed outside Settings. No label changes were saved. "
                                "Reopen General Settings, or reload ClassicSpeech if the library file changed."))
                raise
            except Exception:
                speak_message(_("Custom Labels could not be saved. The previous library is unchanged."))
                raise
        self._rebase()