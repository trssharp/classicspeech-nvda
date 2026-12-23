# Custom Labels — desktop controls

Custom Labels supplies an accessible name for a reliably identified desktop
control, whether originally named or unnamed. It does not change roles, states,
values, text, actions, navigation or Browse Mode content. No app modules, NVDA
core changes, global monkeypatches or default gestures are introduced.

## Using it

NVDA menu → Preferences → ClassicSpeech → **General Settings...** →
**Custom Labels** starts with **Enable custom labels**, initially off. This enables
**Automatically label unnamed controls on focus** and **Automatically label unnamed
controls during review**. Either makes **Announce when a label is inferred** available.
All three default off. Apply or OK commits these preferences with the library; export
excludes them. Object navigation, not line/character review, triggers review inference.
Names are transient: “Submit, button” or, with notifications, “button, Submit detected”.
Three additional options start off. **Use control descriptions when no label is available**
tries short button-family help. On WPF push buttons with a blank or private-use-only
name, a short description already spoken after the role can move before it without
a second provider lookup. This requires a matching, uninterrupted native speech
sequence. Numbers, sentence punctuation and long messages are not promoted by
this rule. It does not create an application identity or a saved label. **Number unidentified controls**
uses the visible eligible control position within the immediate parent, from top
then left, not tab order. Both follow the automatic focus/review switches.
**Allow positional control identification** independently allows speech-only saved
names for unnamed native push buttons with missing or duplicate IDs in stable
button groups. The editor warns that a name follows a position, not the action.
A changed group layout stops matching; swapped actions with identical geometry
and IDs cannot be detected. Turn the option off to ignore these names.

The next Tab stop is **Search labels**, then **Applications** (All applications first, then
by product name), **Saved labels**, **Edit**, and **Remove**. Search matches saved
names case-insensitively within the selected application scope. The list names
the application and role, with container/control details for otherwise identical
entries. Edit with a blank or whitespace-only name is equivalent to Remove. The
application being labeled need not be open. Enter or numpad Enter on either list
runs the main OK transaction; use the explicit buttons to stage changes.

**Apply** or **OK** commits the staged preference and edits together. **Cancel**
or closing the window discards unapplied changes. Search, navigation, and a
same-name edit do not create a pending library change. To add a new label, assign the unbound
ClassicSpeech commands **Label focused control** and **Label navigator object**
in NVDA Input Gestures. Each checks its target without writing and speaks a
reason rather than opening an editor if the target isn't eligible.

The editor retains the original target across dialog focus changes. Focus starts
in **Control information**, a read-only multiline field. Tab once to **Custom name**.
The saved or native name is selected for editing, even when labels are disabled.
Save and **Remove custom label** recheck the target and preserve the global setting.
Removing a label or saving a blank or whitespace-only field deletes the record and restores
the current native name; Cancel changes nothing. When focus returns during
editor dismissal, the normal focus lookup runs again. No inferred name is
retained for the lifetime of a window. If the visible record changes
while the dialog is open, reopen the editor rather than overwriting it. Failures
speak through ClassicSpeech message priority and leave the library unchanged.
Deferred callbacks become inert after plugin unload.

### Suggest a name in the quick editor

For reliably identified desktop buttons, check boxes, radio buttons,
plain single-line or multiline edit fields, combo boxes, lists, trees, sliders,
spin buttons, progress bars and tab controls,
**Suggest name** can help. Open the usual **Label focused control** or **Label
navigator object** editor and activate **Suggest name** while **Custom name** is
empty. For an existing native or saved name, clear the field first, then press
Alt+G. Clearing the field alone does not remove a saved label. Cancel keeps the
original; saving a blank field removes a saved label. If ClassicSpeech
finds a reliable candidate, it speaks it and returns focus to **Custom name**
with the suggestion selected, ready to edit. Otherwise it leaves the field
unchanged. Choose **Save** to keep the result or **Cancel** to discard it.

If automatic labeling is enabled for the invoked command, a fresh suggestion may
already be selected. Alt+X returns to **Control information** without changing
what you typed. The editor uses one bounded lookup for context and prefill. On
eligible unnamed controls it includes available group, position, neighbors,
nearby captions and short descriptions. Ambiguous captions are clues, not names.

ClassicSpeech tries an explicit provider `LabeledBy`/labeled-by relationship
first, but only accepts safe static text in the control's immediate container
and process. A link to a different container is not used. Without an explicit
link, it looks only at eligible, closely aligned accessible static text in
that same container and process. The caption and
control must prefer each other over their nearest alternatives (even already
named controls count). An intervening item, ambiguity, observed provider changes,
or broken access leads to no suggestion, not a second guess. There is no OCR,
screen capture, background scan, or network use. It does not read values or
document fields or log candidates. A caption becomes a custom name only if you
save it. Captions never become matching criteria.

See [implementation and evidence](CUSTOM_LABELS_RESEARCH.md#suggestion-implementation-and-evidence)
for provider bounds and qualification limits.

### Transfer labels between installations

**Import labels...** and **Export labels...** follow **Remove** in the Tab order.
For export, choose **All applications** or a specific application first. Export
uses only committed labels in that **Applications** selection. It ignores
**Search labels** and unapplied imports, edits, and removals. Export immediately
writes a separate JSON file; confirm before replacing an existing file. The
live library is not an export destination, including through path aliases.
The file contains the stable selectors and custom names, not the enable
setting. **Custom names may contain personal information**; check what you
intend to share before sharing the file.

Import reads every application in the file. The preview counts new labels,
identical labels, and skipped conflicts. Only new labels are staged: existing
labels, pending edits, and pending removals are kept. Canceling the preview or
choosing an invalid file does not alter anything already pending. Use **Apply**
or **OK** to commit accepted additions together with the checkbox and any other
label edits. **Cancel** or closing Settings discards unapplied changes. If an
imported selector is claimed after staging, Apply/OK refuses the whole label
batch rather than overwriting it. An import also refuses to overwrite a library
file changed externally since it was loaded or last saved by ClassicSpeech.
After a quick-editor conflict, reopen General Settings; after an external file
change, reload ClassicSpeech first. Imported labels use the same exact-selector
checks as locally created labels and may not match on another installation.

The transfer envelope is UTF-8 JSON with `format` set to
`ClassicSpeech Custom Labels`, integer `version` set to `1`, and `records`
containing only validated `selector` and `label` pairs. It is not a dump or
replacement of `library.json`. The parser accepts up to 1 MiB and 1,000 records;
unsupported versions, extra fields, invalid or duplicate keys, and duplicate
selectors reject the entire file before staging. The final combined library
must still fit its existing limits. Import reads data only; it never executes
file contents or loosens the identity rules below.

## Conservative supported scope

* Desktop UIA: native provider type, framework WPF/WinForm/Win32/XAML, stable
  AutomationId on both control and its immediate dialog parent (version 1).
* Version 4 also accepts WPF push buttons under a Window through up to three
  GroupBox, ToolBar or Pane containers. Require an ID for every segment, raw
  same-process WPF ownership, matching window root and unique sibling IDs for
  each selected child. No caption, window title, HWND or generated HWND class
  participates. Reused ID paths with changed meanings cannot be distinguished.
* Native Win32/IAccessible: OBJID_CLIENT / CHILDID_SELF for the exact native
  event HWND, with a positive 16-bit target control ID. Native container paths
  (GroupBox, Panel and other child windows) are supported generically, not by
  app/class allowlists. Every intermediate child window needs its own stable
  positive ID and class. An unowned top-level native class anchors the path and
  may have ID zero. Owned popups, top-level targets and virtual MSAA children
  are unsupported. No native names or inferred IDs establish identity.
* Portable application identity is `executable-name|product-name`, case folded.
  NVDA's appName must agree with the executable basename; the absolute path is
  inspected transiently for that check, never saved or displayed. Product name
  must be nonempty, non-generic executable/package metadata supplied by NVDA's
  AppModule (`productName`), not a caption or installation directory. Missing
  metadata rejects portable matching. Common shared hosts are always rejected.
* Only version 4 permits an absent product name with a verified executable
  basename and SHA-256 of the normalized absolute installation path. Exports
  include this fingerprint; it can match another machine with the same path.
  It is not authentication or a secret. Moving the program breaks the match.
  Prior builds may treat a library containing these records as read-only.
* Relocating an executable with the same product identity keeps its labels.
  Same executable names with different product metadata remain distinct. This
  is a provider metadata contract, **not proof of globally unique or authentic
  application identity**: unrelated executables reusing both names cannot be
  distinguished by this increment and must not be qualified as safe targets.
  Product renaming changes identity; product versions are deliberately excluded.
* UIA selector version 1 retains app/backend/role/control ID/class and immediate
  dialog ID/class/role unchanged. Native MSAA selector version 2 instead stores
  app/backend/role/control ID/class and root-to-container native class/ID path.
  Unreleased v1 MSAA records remain readable and preserved but are not matched
  by v2 capture; recreate those labels. No silent migration or weaker fallback.
  The unreleased path-based app-identity draft is not migrated; loading it is read-only.
* Native MSAA capture uses private typed Win32 queries, not NVDA normalized
  parent/firstChild/next getters. It checks IsWindow, same-process ownership,
  native target ID/class agreement with NVDA window properties, WS_CHILD/parent
  consistency, and at most 8 windows including target/root. Each level enumerates
  at most 64 direct native siblings and requires exact target HWND membership
  and exactly one matching numeric ID, regardless of role/class. Intermediate
  IDs are checked for sibling uniqueness too. Other siblings may have ID 0/-1.
  Every selected native row is re-read afterward; any observed mutation or query
  error rejects capture. HWND/PID are transient checks only, never selectors.
  No full accessibility/native tree scan or normalized relation fallback.
* UIA's bounded sibling chain must terminate and contain exactly one matching
  AutomationId. Successfully returned empty sibling IDs do not match a stable
  target ID. Target and dialog still require stable IDs. Cycles, duplicates,
  malformed IDs or provider errors reject capture. No whole-tree traversal,
  devInfo generation or log parsing.
  UIA uniqueness uses current raw COM AutomationId reads and the raw base walker,
  not NVDA's error-normalizing AutomationId/next/firstChild properties. Only a
  successfully returned empty string is an unidentified sibling; COM errors are
  never chain-end evidence. Raw element comparison verifies target membership,
  each sibling's immediate parent, and target/dialog ID stability after the scan.
  The internal base-walker seam is source-qualified against NVDA `161905d38`
  (`source/NVDAObjects/UIA/__init__.py`); a structural getter-contract guard rejects
  missing or changed walker/cache-request operations. This is not a general
  compatibility guarantee for future NVDA versions. Provider calls are bounded
  by 64 sibling iterations, not by a wall-clock COM timeout; concurrent provider
  tree mutations cannot be made atomic by this check.
* Zero-ID top-level Win32 forms are supported only through their native class;
  missing/unstable intermediate IDs still reject the entire path. Root class and
  container path must actually distinguish the app's logical windows. Identical
  twin windows intentionally share identity: this increment cannot tell them
  apart without a stronger portable provider contract, and does not scan other
  top-level windows to claim uniqueness.
* Chromium/web/unknown frameworks, document/password targets, protected
  states and secure/locked contexts are unsupported. No secure-desktop writes.

The stable-ID contract is provider-dependent; a bounded sibling check does not
prove global uniqueness across every window an application could create. Native
root class/container paths (and UIA dialog ID/class) must genuinely distinguish
that application's logical windows. Re-reading selected native rows detects
observed churn, not ABA handle reuse or changes after capture. Existing overlays
retain their capture-time selectors until reconstruction/editor save; the name
getter intentionally performs no native queries. Live app qualification remains
necessary before release.

### Why the native query seam bypasses normalized MSAA navigation

At reference NVDA `161905d38`, `IAccessibleHandler.accParent` catches all errors
and returns None; `accNavigate` turns COMError into None; `accessibleChildren`
normalizes OSError/COMError to an empty result. `IAccessible._get_parent` can
then fall back to the native Window parent, `_get_firstChild` can switch from
accNavigate to accessibleChildren, and `_get_next` treats no result as chain end.
The old normalized traversal therefore cannot distinguish provider failure from
absence. `Window._get_windowClassName` and `_get_windowControlID` also cache
native fields. The v2 adapter instead queries current native rows, compares the
target's cached/provider window fields, and proves direct native membership.
It does not claim raw MSAA relation calls were made, or qualify virtual objects.
The UIA raw COM/walker adapter and its source-contract checks are unchanged.

## Runtime and persistence

One UTF-8 JSON library: `<NVDA config>/ClassicSpeech/Labels/library.json`.
Schema 1 holds an enabled boolean and app-scoped selector/name records. This
scoped preference is stored with the library rather than materializing unrelated
ClassicSpeech defaults. General Settings holds a working snapshot and keys each
edit by the canonical selector, not the list index or visible name. Apply/OK
compare the expected label for each staged selector to the current in-process
library shared with the quick editor. A changed or missing edited row aborts the
whole label batch, leaving pending changes and the saved library intact; reopen
Settings to start from the latest library. Untouched rows and an untouched enable
value come from the latest library. The full candidate is validated and written
at most once, then the editing baseline refreshes after a successful save. No
write occurs for an unchanged candidate. A failed replacement changes neither
runtime nor the file, and Apply can be retried.

No PIDs,
HWNDs, runtime IDs, absolute screen coordinates, values or text dumps are serialized.
Version 3 positional records and their exports include group dimensions, relative
rectangles, sibling order and IDs. Older builds may reject the extended library;
back up before switching versions. Native name
is not an identity field and is editable prefill only; the text is stored only
if explicitly saved as the custom name.

Library validation is bounded to 1 MiB, 1000 records and 256-character fields.
Unknown schema, invalid records or canonical duplicate selectors leave the file
untouched/read-only. Writes use same-directory temporary files, flush/fsync and
atomic replacement; memory updates only after replacement succeeds. The edited
object is attached only after that successful save, so a failed first save does
not change its class or cache. If attachment then fails, the save remains valid
and the editor explicitly requests control reconstruction rather than reporting
an unchanged library. Tests inject
roots; they must never access the user's NVDA configuration.

The global plugin owns the runtime. The plugin's class-selection hook only checks
app identity and inserts the name overlay. Capture occurs in `initOverlayClass`,
after NVDA assigns the final dynamic class and initializes native/app overlays
in reversed MRO order (`source/NVDAObjects/__init__.py`, DynamicNVDAObjectType).
Thus final role, class and provider fields, not raw API fields, select labels.
Subsequent `event_NVDAObject_init` app tweaks are outside this boundary; apps
changing stable identity there are not qualified. Capture is guarded against
reentrant provider object construction. Apps with no records take a fast path
before identity traversal. The name-only overlay uses NVDA AutoPropertyType with
`_cache_name = False`. An enabled matching record wins, even if the native name
changes. With no applicable override, the next native getter is called directly
so remove, disable and unload restore the current native name. No disk or parent
traversal occurs in the getter. Changes take effect for existing overlay objects.
Except for speech-only positional names, the first saved target receives an instance-only overlay composition, matching
NVDA's dynamic class approach; `obj.name` is never assigned. Other already-existing
objects that took the no-label-app fast path acquire overlays when reconstructed.

The personal Labels directory is exempted from ordinary reset/uninstall cleanup.
There is no label deletion added to removal scope. Migration UI and additional
live app qualification are deferred. No deployment/restart is part of the
implementation tests.