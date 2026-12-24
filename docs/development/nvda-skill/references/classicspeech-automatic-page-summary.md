# ClassicSpeech Automatic Page Summary

Use this reference when extending ClassicSpeech’s on-demand Page Summary into automatic Browse Mode reporting.

## Product boundary

- Keep automatic reporting opt-in and disabled by default.
- Retain the manual `NVDA+Shift+U` command unchanged.
- Count the active NVDA Browse Mode virtual buffer, not HTML/DOM nodes or browser accessibility trees directly.
- Browser-specific Firefox/Gecko and Chromium/UIA count differences are valid virtual-buffer semantics; do not normalize them across browsers.
- Automatic summary should speak once for the same focused document after readiness, never move Quick Navigation, focus, browse cursor, caret, selection, or document mode.

## Persistence contract for the opt-in setting

Use `classicSpeech.pageSummaryData.automaticReportOnPageLoad` as the default-off persisted preference. Keep this configuration helper independent of the eventual `documentLoadComplete` behavior so enabling the preference alone does not change manual reporting or event handling.

- Register the key as `boolean(default=False)` in the ClassicSpeech config spec.
- Define a named key constant and `get_automatic_reporting_enabled()` / `set_automatic_reporting_enabled(value)` helpers alongside the other Page Summary preferences.
- Reuse the strict explicit-boolean normalizer used by the title option: accept only Python `bool` values or trimmed, case-insensitive `"true"` and `"false"` strings. Missing, integers, `None`, arbitrary objects, and unrecognized strings are `False`.
- The setter must always persist the normalized Python `bool`, including persisting `False` for malformed caller input. This prevents raw ConfigObj leaves or arbitrary truthy values from silently turning on automatic speech.
- Extend the focused Web Summary config harness before implementation. Verify schema registration/default-off, accepted stored values, invalid stored values failing closed, and setter round trips to an actual stored `bool`. Run the Web Summary harness RED before adding the schema/helper, then GREEN afterward; run the Web Settings harness too when it shares the page-summary config transaction.

## Settings-dialog integration (configuration only)

When exposing the persisted preference in `WebBrowseSettingsDialog`, use a native `wx.CheckBox` named `pageSummaryAutomaticReportingCheckBox`, placed after the Title checkbox and before the Page Summary choices checklist. Its exact label is:

`Automatically report summary when a Browse Mode page is ready`

Initialize it with `get_automatic_reporting_enabled()` and bind `wx.EVT_CHECKBOX` to the dialog's existing `onChanged` live-apply handler. Extend the transaction independently of the title and selected item types:

1. Capture the initial automatic-reporting value at dialog creation.
2. Persist the checkbox value in `_apply_to_config()` using `set_automatic_reporting_enabled()`.
3. Refresh its Cancel baseline on Apply only after the current value is persisted.
4. Restore it on both Cancel and close.

Extend the Web Settings harness with fake control state to prove default/initial false behavior, live write-through and dirty/Apply visibility, Apply establishing the new baseline, and a later toggle followed by Cancel restoring that applied true value. Add source-shape assertions only for native control type, exact label, initialization, binding, and placement. Run this harness RED before dialog wiring, then run it alongside the Web Summary harness and `py_compile`.

This checkbox is persistence/UI plumbing only. Do not register `documentLoadComplete`, timers, retries, speech calls, or any other runtime automatic behavior in the same change.

## Ready-state design

`documentLoadComplete` is only a wake-up signal. NVDA virtual-buffer source establishes that a document can receive early focus or a load-complete event before its useful buffer content is ready, especially in Chromium.

Use this sequence:

1. Global-plugin `event_documentLoadComplete(obj, nextHandler)` calls `nextHandler()` first, preserving NVDA native page-load behavior.
2. Confirm automatic reporting is enabled and the current focused tree interceptor is the document tied to this event.
3. Defer work to the event loop and require the same document identity plus `document.isReady` before speaking.
4. Use bounded retries only as a readiness bridge; never speak from elapsed time alone.
5. Drop pending work when focus changes, the option is disabled, the document is no longer ready/current, the retry limit is reached, or the plugin terminates.
6. Suppress duplicate reports within one document-load cycle, but allow a genuine reload of the same tree interceptor. Use NVDA virtual-buffer generation evidence (for example, `VBufHandle` replacement together with `isLoading`) rather than an arbitrary time window.
7. Keep **at most one pending callback globally**, only for the current focused Browse Mode document. A newer current document/load must stop and replace the old callback; never retain a multi-document or background-tab queue.
8. Cancel and clear the single pending callback during plugin termination.
9. Reuse the same manual-summary formatter/message boundary so automatic reports retain optional best-effort Title behavior and all-zero wording.

Harness the automatic path with controllable deferred callbacks: disabled no-op, native `nextHandler` call before state observation, ready once-only message, loading retry/exhaustion, focus/document-change cancellation (old callback stopped and only current document reports), same-interceptor genuine reload, same-cycle duplicate dedupe, setting disabled after scheduling, title inclusion, no movement/filter mutation, and termination cancellation.

Do not add Gecko/UIA backend branches, DOM inspection, arbitrary fixed sleeps, normal speech-filter hooks, or QuickNav item `report()` / `moveTo()` calls.

## Native page-load speech is a later, separate decision

NVDA Browse Mode normally speaks the root document object and initial caret line; with `autoSayAllOnPageLoad`, it speaks root properties and starts Say All. An automatic `ui.message` scheduled after native handling is additive at first.

Prove once-only ready-buffer reporting in Firefox and Edge before changing this native speech. If users want a shorter page-load experience, design a separate explicit policy with live regression testing:

- native page-load speech plus summary;
- replace only duplicate root-title/document reporting; or
- concise Page Summary-first behavior while retaining explicit Auto Say All semantics.

Never suppress or reorder the native page-load path without source-backed tests.

## Optional Title metadata

Title is document metadata, not a Quick Navigation category:

- Keep it as a separate native `Title` checkbox above the existing Page Summary element checklist.
- Do not add it to `SUMMARY_ITEM_TYPES` or alter canonical Quick Navigation order.
- Persist it as a default-off Boolean under `pageSummaryData`.
- ConfigObj can expose a newly added Boolean schema leaf as raw text before normal validation. Parse only booleans and trimmed, case-insensitive `"true"` / `"false"`; fail closed for missing, invalid, or arbitrary truthy values.
- Extract only `document.rootNVDAObject.name` at the integration boundary. That access is best-effort: stale root/name failures must log at debug level and preserve the count-only result.
- Keep the formatter pure. Normalize title whitespace, and avoid duplicate terminal punctuation before appending the count summary.
- Test a missing root, root-property exception, name-property exception, raw `"False"` / `"True"`, invalid values, and titles ending `.`, `!`, `?`, and `…`.

## Practical element policy

Keep the default orientation summary short: title, landmarks, headings, links, form fields, buttons, and tables. Leave `U` / unvisited links and `V` / visited links out: they are subsets of the overall Links count and add little to a first-page overview. Do not add a distinct Regions count until NVDA source and live buffer evidence proves it is not redundant with the existing landmark count. Treat lists, graphics, annotations/errors, and embedded objects as future opt-in candidates only after ordinary browsing demonstrates a real need.

## Validation

Before scratchpad deployment, run focused Page Summary and settings harnesses, NVDA-master compatibility harness, isolated repository harnesses, Python compilation, and `git diff --check`. Live testing must verify default-off behavior, once-only summary, stale-document discard, reload behavior, manual command coexistence, and unchanged focus/browse cursor in Firefox and Edge.
