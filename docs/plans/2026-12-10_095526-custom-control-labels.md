# Custom Control Labels Implementation Plan

> **For Hermes:** Use subagent-driven-development skill to implement this plan task-by-task after Tim approves scope.

**Goal:** Let ClassicSpeech users name otherwise unlabeled application controls, retain labels across restarts, and safely share selected labels through import/export.

**Architecture:** An app-scoped, versioned data library and backend-specific selector adapters feed a narrowly scoped NVDA object-name overlay. Keep selectors, persistence, UI, and runtime integration separate; never implement labels as speech-text replacement. Native controls and transactional dialogs provide editing and transfer.

**Tech Stack:** Python available inside supported NVDA releases, NVDA global-plugin overlays, wx/NVDA GUI helpers, UTF-8 JSON, isolated ClassicSpeech harnesses.

## Status and boundaries

Research/design proposal, not approved implementation. Local checkout was on `dev`, clean before this plan. Do not switch branches, commit, push, deploy, restart NVDA, update NVDA source, or change installed files for planning. Before implementation, confirm feature baseline against current main/dev and Scratchpad provenance; obtain branch-action authorization if needed. All new modules should stay below 1000 lines; keep entry-point additions small.

No feature tests were run during research because no runtime implementation was changed. Proposed commands below are acceptance procedures, not reported results.

## Implementation authorization and first increment

Tim authorized updating official NVDA master, creating a local branch and starting implementation. NVDA master was fast-forwarded from 84756356cd19a57cfeb4ef265619e54850e06568 to 161905d38f5cc622bf7d9da1b9759824180e4d93; recursive submodules match. Existing untracked `nul` was preserved. Installed NVDA is unchanged.

The existing active ClassicSpeech integration baseline is dev at 1b41c4b. It diverges from origin/main (26 dev-only and 11 main-only commits); the feature branch `feat/custom-control-labels` is explicitly stacked on current dev to retain its voice/token fixes, not silently merged/rebased onto another baseline. No commit/push/deployment is authorized. Full pre-change source suite against updated master: 58 harnesses, 1061 tests, zero skips, exit 0. Evidence: C:/Users/trssh/AppData/Local/hermes/cache/scratch/custom-labels-baseline-20261210.log.

Implement the first connected increment now: generic identity snapshots with conservative UIA/Win32 support, versioned atomic JSON persistence in an injectable personal library root, name-only global-plugin runtime, rebindable unbound focused/navigator labeling and inspect commands, native accessible standalone editor with edit/remove/Cancel and feature enable control. Test real code with fake provider fixtures and no live config writes. Import/export and richer management remain follow-up work. If real unnamed-control samples are not available, do not claim actual provider restart stability from synthetic fixtures; implement the conservative contract and clearly retain that live gate.

For this first increment a single library JSON file under ClassicSpeech/Labels is permitted instead of per-app documents plus manifest: records remain app-scoped, but one atomic replacement eliminates a premature multi-file transaction. No importing, preset capture, reset/uninstall deletion, browser buffers, arbitrary names/roles/actions or new app modules. Save-time provider access may use bounded container ancestry; the name getter must not walk parents, scan trees or perform disk I/O. Inspect supported-baseline native object getter/cache semantics and ensure edits/removal/disable/unload affect existing objects without permanently copying a label onto them.

## Primary research

1. Custom Labels: https://github.com/kefaslungu/CustomLabels
   - README documents focus-based label editing, management by app, per-app JSON under NVDA config, and Electron/WebView2 Browse Mode support with limitations. Regular browsers are explicitly unsupported in that project's current README.
   - Source: `addon/globalPlugins/CustomLabels/fingerPrintReader.py`, `labeler.py`, `dialogs.py`, `__init__.py`.
   - Fingerprints combine app/role/original name/description/parent name with backend fields. UIA includes automationId/class; weak identities may add parent fields/index. Chromium paths exclude a volatile renderer identifier.
   - Name overlays show the object-level integration approach. Do not copy the per-label constant overlay design without testing immediate edit/removal of existing objects.
   - README refers to sharing per-app files; inspected dialogs/storage do not expose a dedicated import/export UI. Treat managed conflict-aware transfer as a ClassicSpeech design, not a verified upstream capability.
   - Changelog: https://github.com/kefaslungu/CustomLabels/blob/main/changelog.md
   - Documents collision, restart-stability and no-label-app COM/performance regressions. README still warns that indistinguishable controls can share labels; do not interpret the fix notes as universal identity guarantees.
   - Current main README requires NVDA 2026.1+, while some store metadata differs. Do not infer ClassicSpeech's compatibility requirements from this.
2. Object Enhancer: https://github.com/BabbageCom/objEnhancer
   - README and `addon/globalPlugins/objEnhancer/__init__.py` demonstrate navigator-object labeling, per-app definitions, matching criteria and object-property overlays.
   - Supports much broader property changes/inheritance and location matching. Borrow the separation of criteria from replacement, not its entire rule engine. Current-release compatibility was not tested.

Both were read directly over HTTPS because web_extract was unavailable. Search was served by the fallback backend. No add-on was installed or executed. Upstream licenses/attribution must be checked before any code reuse; prefer an original scoped implementation.

## Confirmed initial target

Tim clarified that the first target is reliable, persistent names for unlabeled controls only: supply a name so NVDA can announce something meaningful alongside the native role, without changing navigation, actions, role/state/value reporting, or replacing existing names. Do not require hand-written per-application app modules. ClassicSpeech's existing global plugin can own the generic runtime; app-aware selector records and labels live in JSON, with feature settings in ClassicSpeech's settings owner. NVDA source explicitly dispatches `chooseNVDAObjectOverlayClasses` to global plugins as well as app modules (`source/NVDAObjects/__init__.py`). Backend adapters are shared implementation helpers, not separate app modules. JSON is data, not executable behavior; the global plugin still needs a small runtime implementation to resolve records and supply missing names. App identity is read from NVDA's existing object/app association; no new app module is needed to obtain it.

Treat the following broader first-release design as staged proposals: persistent label capture/save/reload/match is the first milestone; import/export and a richer manager follow that proven foundation. The goal applies generically to unnamed accessible controls, not a hard-coded app allowlist. Qualifying representative apps is test coverage, not an app-specific implementation requirement. Weak provider identity can still limit reliable persistent labeling and must fail safely.

## Proposed first release

- Feature off by default; settings independent of speech/presentation presets and voice profiles.
- Separate rebindable, initially unbound Input Gestures commands for label focused control, label navigator object, inspect current label, and open manager. No gesture changes without approval.
- Editor shows application, native role, original name, current custom label, and concise identity status. Save commits this standalone editor; Cancel writes nothing. Capture the target before opening GUI; never accidentally label the editor itself.
- Only fill genuinely empty/whitespace native names initially. Do not auto-detect 'poor' names or replace existing native names. If an app later supplies a name, prefer it and keep the old user record available for review.
- Buttons, checkboxes, radios, combo boxes, sliders, tabs, menu items and edit-field names are candidates; values, editable text content, roles, actions and states remain untouched. Exclude passwords/protected controls and secure/lock-screen contexts initially.
- Native desktop UIA and Win32/IAccessible first, qualified separately. Java and Electron/WebView2 are separate follow-up validation slices. Browser webpage labels, OCR, AI guesses, coordinates, cloud/community synchronization and arbitrary property overrides are excluded.
- Nonfocusable accessible controls can be targeted through navigator-object labeling. Controls absent from the accessibility tree cannot be repaired by this feature.

## Save-time identity snapshot

Tim proposed using the same object information exposed by NVDA+F1. Capture selected structured properties directly from the chosen live object before opening the label editor; do not invoke NVDA+F1, open/read the log viewer, or parse the human-readable devInfo dump. NVDA+F1 targets the navigator object, which may differ from focus. Match the snapshot to the explicitly selected labeling target.

Read-only source inspection confirms `globalCommands.script_navigatorObject_devInfo` logs `api.getNavigatorObject().devInfo`. Base/window/UIA/IAccessible devInfo includes useful candidate identity fields but also volatile IDs, object representations, values, text, coordinates and state. Window devInfo even calls redraw and reads displayText; UIA devInfo enumerates pattern availability. Do not collect the entire dump routinely. Allowlist app identity, backend, role, class, candidate stable AutomationId/control ID and bounded container context; inspect native name only for empty-name eligibility. Validate candidate ID stability/scope before durable use. Exclude current values, window/display text and the debug dump from persisted records by default. Save-time capture is useful evidence, not proof of uniqueness or restart stability. Test fresh objects after restarts, moved windows and changed state.

## Identification contract

1. Determine the control's owning application, not merely the foreground executable. App identity must be explicit, machine-portable and separate from filenames. Use executable/app identity with optional package/product discriminator; never key on shared host process alone. Unknown or ambiguous hosted-app identity fails closed.
2. Include backend, role, stable control identifier and bounded stable dialog/container context. UIA AutomationId is not globally unique; Win32 control IDs are not sufficient without context. Validate their scope in fixtures and actual target apps.
3. Never persist process IDs, HWNDs, UIA RuntimeIds, screen coordinates or renderer handles as durable keys. Window/document titles, names/descriptions and sibling order may be dynamic or sensitive; do not silently add them as universal identity.
4. Backend adapters return a structured supported/unsupported identity result. Version selector semantics independently of file format. No fuzzy 'closest match'.
5. Weak/known ambiguous identities cannot be saved as reliable persistent labels in the first slice. Explain: 'This control cannot yet be identified reliably.' Do not promise that all provider collisions can be detected without querying the tree. Document residual provider-ID risks.
6. No full accessibility-tree scan in focus or speech callbacks. No parent traversal from the speech path; reuse cached focus ancestry where relevant. Bound construction-time metadata access, catch provider failures, and cache selectors by object generation/library revision.
7. A no-label application exits before expensive provider reads. Avoid disk/network access from speech callbacks and repeatedly enumerating children. Runtime exceptions return native behavior.

## Persistence and transfer contract

Proposed runtime folder: `<NVDA configuration>/ClassicSpeech/Labels/` outside installed add-on and Scratchpad code. Main settings remain in `ClassicSpeech/settings.ini`; label data is not dumped into nvda.ini or presentation presets.

Use a schema-versioned library manifest and app documents. Record stable record ID, app identity, selector version/backend/role/identifiers/context, label, enabled flag, and minimal provenance. Generate local filenames internally; imported app IDs never become paths. Do not store field values, passwords, document text, full installation paths or entire accessibility dumps. Debug diagnostics must be opt-in and redacted.

Save to a same-directory temporary file and atomically replace. Propagate write failure; never announce Saved or publish new runtime state before persistence succeeds. Preserve corrupted/unsupported files, expose read-only recovery rather than treating failure as an empty writable library. Design coordinated multi-app commits explicitly: stage a generation and switch one manifest pointer, or use an equivalent journaled approach. Independent os.replace calls are not an all-or-nothing multi-file transaction.

Export selected labels, current app, or all apps as a single JSON bundle. Export committed state; if the manager has unsaved edits, offer Apply before export, not silent saving. User chooses file; exported metadata is minimal and previewable.

Import validates file size, record count, nesting/field limits, types, versions and known selector fields before any changes. Data only: no pickle/eval, scripts, regex execution, external URLs, paths or archive extraction. Unknown future versions are rejected without modifying existing data. Preview exact added/unchanged/conflicting counts; existing wins by default. Explicitly replace individual conflicts or skip them. Conflicts are determined by app+canonical selector as well as record ID. Imported UUID differences must not duplicate an existing target. Unsupported-app records may be retained disabled with a clear reason. Commit the approved import transaction only on manager Apply/OK; Cancel is a no-op for disk. Failure leaves the previous library usable.

## Accessible management UI

Menu: NVDA > Preferences > ClassicSpeech > Custom Labels.

Application selector defaults to the captured originating app, with All applications available. Use a native accessible report list with label, control type and context; app column when viewing all. Offer filter/search, Edit, Remove, Enable/Disable, Import and Export. Native state should convey enabled status if checklist form is chosen; avoid verbose on/off suffixes. Show a read-only details area for identity/status rather than forcing users to understand raw properties.

Use Apply/OK/Cancel/Close transaction behavior. Enter/numpad Enter on the manager list accepts the dialog; it must not unexpectedly edit/activate a label. F2 edits and Delete requests removal, with equivalent buttons. Preserve selection and keyboard focus after edits. Bulk removal/replacement requires explicit confirmation and an accessible count. Use `_outside_nvda_core`/wx.CallAfter for modal presentation and `message_priority.speak_message` for outcomes. Reject stale editor callbacks after app target disappearance, dialog destruction or plugin reload. Clarify that a stored label is a user-supplied name, not a verified control action.

## Implementation sequence and files

For each step: add one failing focused test, run it, implement the minimum, rerun. Do not commit without authorization. Paths below are proposed new files unless marked existing.

### 1. Qualify representative controls before choosing selectors
- Inspect supported released NVDA baseline plus local reference source; no core modifications.
- Capture privacy-minimized identity fixtures from Tim-selected UIA and Win32/IAccessible apps, including two similar unlabeled controls in distinct dialogs.
- Create `tests/classic_speech_custom_labels_identity_harness.py` and `_speech_core/custom_labels/identity.py` with pure fixtures first.
- Negative tests: repeated AutomationId in two containers; duplicate control ID; shared host; missing app; restart with changed PID/HWND; reordered siblings; conflicting record.
- Gate: supported fixtures remain stable across app restarts and window movement, while weak fixtures are explicitly unsupported. Actual supported apps are not yet selected.

### 2. Define records and selector matching
- Create `_speech_core/custom_labels/__init__.py`, `model.py`, `matcher.py`.
- Add `tests/classic_speech_custom_labels_matching_harness.py`.
- Test exact app/backend/context matching, native-name precedence, whitespace-empty names, unsupported role, duplicate/conflicting matches, and selector-version rejection.
- Suggested public interface: `resolve_label(snapshot, app_records)` returns an explicit matched/unmatched/unsupported result, never a fabricated label.

### 3. Build isolated storage
- Create `_speech_core/custom_labels/store.py` and `tests/classic_speech_custom_labels_store_harness.py`.
- Add injectable config root and enforce temporary test storage; never touch Tim's NVDA configuration.
- Test Unicode round trip, restart reload, failed replace, permission failure, corrupt file, unknown schema, concurrent revision mismatch, rollback/recovery and multi-app commit failure.
- Include reset/uninstall retention policy only after Tim decides whether label libraries are personal data to preserve by default.

### 4. Add safe transfer
- Create `_speech_core/custom_labels/transfer.py` and `tests/classic_speech_custom_labels_transfer_harness.py`.
- Test selected/app/all export; byte-preserving user label text; reimport idempotency; selector conflict despite different record IDs; skip/replace; malformed/oversized/deep input; unsafe paths/identifiers; unsupported versions; Cancel; write failure.
- Preview counts must be computed from the same immutable candidate generation that will be committed.

### 5. Add runtime overlay adapter
- Create `_speech_core/custom_labels/runtime.py` and `tests/classic_speech_custom_labels_runtime_harness.py`.
- Modify existing `classicSpeech.py` only for lifecycle, overlay dispatch and script entry points.
- Source-backed seam: NVDAObject dynamic overlay selection in `source/NVDAObjects/__init__.py`, and analogous global-plugin overlay usage in inspected add-ons. Verify exact supported-baseline semantics before coding.
- Overlay changes name only; resolve through current library revision and underlying native name, avoiding recursive fingerprinting or saved-label-as-original-name feedback.
- Test edit/remove/disable on an already-existing object; stale cache invalidation; underlying name appears later; unload; native overlay precedence; provider failure; no-label-app zero expensive-query fast path. Do not claim Browse Mode buffer replacement from an object overlay alone.
- Qualify speech and braille separately; changing a name property alone does not prove both refresh immediately.

### 6. Add editor and manager
- Create `_speech_core/custom_labels/editor.py`, `manager.py`, and `tests/classic_speech_custom_labels_ui_harness.py`.
- Reuse existing `_speech_core/settings/dialog_transactions.py` where compatible; inspect rather than assuming it owns new file transactions.
- Modify menu/script lifecycle in existing `classicSpeech.py`; add global opt-in setting through the existing settings owner.
- Test captured target, stale callback, Save/Cancel, import preview, Apply-edit-Cancel, Close, failed Apply, list Enter/numpad Enter, focused Cancel, search, F2/Delete and focus retention.
- Exclude feature data from presentation-preset capture and test that ordinary settings changes never rewrite the library.

### 7. Documentation and qualification
- Update existing `doc/en/readme.html`; add `docs/CUSTOM_LABELS.md` and relevant help/gesture coverage.
- Ensure existing packaging automatically includes new `_speech_core` subpackage; extend `tests/classic_speech_packaging_harness.py` to prove inclusion and exclusion of user libraries/plans.
- Document unsupported controls, user-label trust, support boundaries and portable-label limitations.

## Commands for implementation verification

From repository root using the NVDA-compatible test interpreter selected for the current supported baseline:

- `python tests/classic_speech_custom_labels_identity_harness.py`
- `python tests/classic_speech_custom_labels_matching_harness.py`
- `python tests/classic_speech_custom_labels_store_harness.py`
- `python tests/classic_speech_custom_labels_transfer_harness.py`
- `python tests/classic_speech_custom_labels_runtime_harness.py`
- `python tests/classic_speech_custom_labels_ui_harness.py`
- `python scripts/verify.py`
- `git diff --check`

New harnesses must follow the existing `*harness.py` discovery convention. Set `CLASSICSPEECH_NVDA_MASTER` explicitly for reference checks; do not use the host's mismatched pip/python by assumption. The exact interpreter path must be discovered before execution. Success means the focused assertions and full source suite pass with actual totals/skips reported; it does not mean live accessibility is proved.

## Connected native-group increment

After first-slice spec review and UIA error-provenance quality approval, qualify real native GroupBox/Panel ancestry generically. Permit top-level native form/dialog ID0 only with bounded stable class/application anchoring; intermediate container identities still must distinguish targets. Do not special-case the fixture or serialize HWND/PID/title/coordinates. Preserve verified UIA raw failure provenance and global-plugin name-only behavior. Native provider-backed tests must invoke production capture/store/runtime against real owned-window identifiers and external MSAA names/roles, save two same-ID controls in different groups, then reopen the library and reconstruct objects after a fresh hidden fixture launch. Explicitly call this provider-backed replay, not live NVDA speech. Duplicate/missing identities must be rejected by production code, not just the fixture's independent oracle. Native runs opt-in; pure bridge contracts included in source gate.

## Automated native fixture and future smart-label tests

Tim does not have specific inaccessible apps in mind. Add a real controlled Windows fixture with genuinely empty accessibility names rather than renaming native named controls (which current scope intentionally preserves). Parallel fixture work owns scripts/custom_labels_test_app/, tests/classic_speech_custom_labels_fixture_harness.py and docs/CUSTOM_LABELS_TEST_APP.md only. Production and fixture authors must not edit one another's files.

Use installed .NET Framework csc to build a small independent executable without downloads. Include unnamed buttons/checkbox, named negative, distinct parent containers with reused control IDs, weak/duplicate identities, changed native-name/state/layout variants, visible nearby text and a painted-text-only future OCR case. Verify actual accessibility names/roles/IDs externally through Windows MSAA/UIA; don't infer emptiness from the app's Text or AccessibleName assignment. Native smoke runner should avoid focus activation and clean up only its own processes. Explicit visible launch supports Tim's later audible test; automated hidden fixture checks do not prove spoken NVDA output.

Testing layers: pure selector/store regression fixtures; external real-provider native fixture tests; connected production-runtime replay against provider-derived snapshots and isolated storage; separately authorized live NVDA/Scratchpad trial. Include negative controls and restart comparisons rather than counting a mocked helper pass as end-to-end speech/persistence evidence. Fixture source and manifest should be reusable for smart-label evaluation without adding smart-label runtime now.

Future suggestion order: explicit native label relationship first (`obj.labeledBy`, backed by UIA LabeledBy and IA2/MSAA labeled-by relation in current source), then bounded same-container visible accessible text with geometry, then opt-in local Windows OCR if text is not exposed. Current NVDA source exposes built-in Windows OCR through contentRecog/uwpOcr.py and UwpOcr; private helper binding details may change. Geometry can help propose text but must never become durable control identity. Keep user label, inferred candidate and provenance separate. Manual saved label wins; uncertain/contradictory candidates abstain or ask; no persistent automatic guesses without policy approval. Test left/right/above/below, multiple candidates, wrong groups, RTL/locale, scaling, moved windows, cropped/occluded content and stale async results. Screen Curtain/secure/protected/privacy rules need explicit policy before OCR capture; OCR reads text, it does not establish an icon's meaning.

## Live acceptance gate, only after authorized Scratchpad deployment

1. Label two distinct unlabeled controls in app A; confirm app B is unchanged.
2. Revisit with Tab and object navigation. Verify label, native role/state/value and existing ClassicSpeech voice routing; test braille if available without claiming unobserved results.
3. Edit, remove and disable while the object remains alive. Verify native fallback without requiring an app restart.
4. Restart app, then separately reload NVDA plugins under Tim's control; labels persist and attach to the intended controls. Move/resize window and test changed process/window identifiers.
5. Confirm native labels win after an app update supplies one; test changed layout and indistinguishable controls.
6. Export one app, import into a separate test config, review conflicts, Cancel, then repeat and Apply. Confirm Unicode and no unrelated changes.
7. Compare response latency in apps with no labels. No full-tree COM work or background scans.
8. Exercise manager entirely by keyboard with audible NVDA feedback, both Return keys, Cancel and Close. Tim's audible result is final authority.

A persistent label cannot guarantee reliability when the app exposes no durable identity. Prefer an honest unsupported result over silently assigning the wrong action name.

## Follow-up stages, not bundled into first approval

- Java adapter after stable identity evidence.
- Electron/WebView2 focus/object path, then independent Browse Mode design covering arrow/character reading, quick navigation, Elements List, Say All and no-label performance. Avoid global virtual-buffer monkey patches without a separately approved compatibility/rollback plan.
- Deliberate replacement of poor existing names, advanced match repair/rebind, or format interoperability with other add-ons only if requested.

## Decisions for Tim

- Confirm desktop-first scope and nominate two or three actual unlabeled controls/apps for the identity spike.
- Confirm initially unbound focused/navigator label commands and native-name-wins policy.
- Decide whether Reset All Settings/uninstall should preserve labels by default (recommended: preserve personal label data, with separate explicit deletion).

## Resume checkpoint

Implementation underway on feat/custom-control-labels (stacked on dev). First connected increment exists with identity/store/runtime/editor and unbound commands/menu. Independent spec review reproduced four defects (full executable paths, ID-less sibling rejection, pre-final-overlay identity capture, mutation before failed persistence); repair worker added four red regressions and reports 25 focused passes after fixes. Independent re-review is pending; no completion claim yet. Native C# fixture externally verified by parent: 3 tests pass, six real MSAA cases, 21 descendants in two hidden no-focus launches. Fixture-only identity oracle is NOT production matching; current direct stable-ID DIALOG model rejects realistic group/panel parents, so the connected native-provider labeling gate remains open. Next step after spec/quality acceptance: bounded container identity support and provider-derived production persistence replay. No commit/push/deployment/restart/live NVDA speech test.
