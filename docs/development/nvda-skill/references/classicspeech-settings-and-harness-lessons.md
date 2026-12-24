# ClassicSpeech v2 Settings and Harness Lessons

Session-derived guidance for future ClassicSpeech v2 work.

## User workflow correction

Tim corrected the workflow: **extend the harness first** before adding more behavior. Treat this as a standing workflow preference for ClassicSpeech/NVDA add-on changes, especially anything that affects speech filtering, settings, config, startup, or runtime toggles.

## Settings/config rule

Do not add backend-only settings and then tell Tim to look for them in NVDA. If a user-visible option is intended:

1. Add the config spec key.
2. Add the settings-panel UI in the same pass.
3. Add harness coverage for defaults and live apply behavior.
4. Keep risky behavior off by default until a visible UI exists.
5. When a combo box has an NVDA/native/pass-through/off option, label it `NVDA native` where appropriate and put it first in the list; feature-specific options come below it. Preserve stored config values when possible for compatibility.
6. Give every assigned `wx.Choice`, `wx.ComboBox`, `wx.TextCtrl`, `wx.ListBox`, or `wx.CheckListBox` in settings panels an explicit `SetName(...)` using the user-facing label. Do not rely only on nearby static text for screen-reader naming.

This came up when newline Say All handling had backend config but no visible option; the safer pattern was to default it off until UI is present.

## Text Processing list-item state controls

ClassicSpeech v2 now has original-spec list-item state controls in Text Processing:

- `List item state reporting`: `Say not selected` (default), `Say none`, `Say selected`, `Say both`.
- `List item state position`: `After item` (default), `Before item`.

Implementation is intentionally narrow: it only filters/reorders `selected` and `not selected` state tokens for item-like focus roles (`listitem`, `treeviewitem`, menu/table item variants). It does not affect unrelated states such as checked, expanded, collapsed, default, or pressed. Keep this behavior in `_speech_core/base_processor/semantic_cleanup.py` near `_restore_native_item_state_order`, with config in `settings/text_processing_config.py` and UI in `settings/text_processing_panel.py`.

Latest expected verification counts after this slice: core 11, text 31, number 14, NVDA-master-aware 31.

## Native Apply mnemonic audits

- Inventory every owned dialog and nested/category panel from actual constructors, not menu counts; separate existing Apply buttons from history/update/common prompts with no Apply. Persist the inventory and aggregate counts programmatically.
- Trace the real base class: ClassicSpeech's wx.Dialog subclasses do not inherit NVDA SettingsDialog's stock-button sizer or Ctrl+S hook. wx.ID_APPLY alone does not restore an accelerator when an explicit plain Apply label overrides the stock &Apply label. Prefer the native &Apply label and existing EVT_BUTTON transaction; do not add a broad key hook.
- Check active-panel Alt+A competitors as well as dialog buttons, including preset Save as, layout tables, proofing alignment and synth-provided displayNameWithAccelerator labels. Preserve escaped ampersands/Unicode and visible text when reserving A in arbitrary driver labels; do not guess a collision-free replacement for unknown drivers.
- Verify native accessible name/keyboard shortcut through MSAA on isolated hidden wx buttons without injecting keys or changing foreground focus. This proves metadata, not end-to-end NVDA keyboard activation; report that boundary explicitly. Keep dirty visibility, last-tab order, Apply/Cancel baselines and configuration disk-save boundaries covered separately.

## Category-list Enter routing investigation and test gate

1. Compare dialog inheritance, not only category-control classes. Reusing NVDA's `AutoWidthColumnListCtrl` in a plain `wx.Dialog` does not inherit `SettingsDialog`'s `EVT_CHAR_HOOK` behavior. A list may consume Enter as item activation while no application activation handler is installed.
2. Trace focused-control dispatch before interpreting `_enterActivatesOk_ctrlSActivatesApply`. wx's Windows button `OnCharHook` handles ordinary Return without propagating to the parent, so an unconditional OK branch in the dialog does not prove Enter overrides focused Cancel. Inspect the matching wx version's `src/msw/button.cpp`, `window.cpp`, and `listctrl.cpp`; live-test numpad Enter independently.
3. For the approved category-list-only change, scope Return/numpad Enter handling to that list and route it through the existing `onOK` transaction. Skip unrelated keys and leave panel controls, Cancel and Apply untouched. This is an implementation contract, not proof that the pending change has passed live tests.
4. Do not copy NVDA's private method verbatim: verify event target, button IDs and bindings. A command sent to a dialog does not travel down to handlers bound only on button instances; generated Apply IDs also need not equal `wx.ID_APPLY`. Do not use list-item activation as an Enter-only proxy because Space can activate items too.
5. Test both concrete General and Web dialogs through their bindings: one OK/save call for list Enter, no close on save failure, unchanged Space/arrows/panel input, focused Cancel rollback, Apply without close, and Apply then edit then Cancel restoration. Direct transaction-method tests alone do not establish native keyboard dispatch. Finish with an authorized harmless live keyboard pass before claiming parity.

## Narrow native-command presentation changes

1. Trace the native script and its shared collector before adding speech filtering. Separate gesture descriptions from runtime output: multiple commands can delegate to the same collector, so rebinding a read-only variant may not remove unwanted wording.
2. For status-bar readouts, inspect `GlobalCommands._getStatusBarText`, `api.getStatusBarText`, and any app-module override. The generic collector includes the container's name plus child names/values; a spoken “status bar” can be application-provided content rather than an NVDA-added role prefix. Compare another application before attributing the phrase to ClassicSpeech. Do not strip matching words globally or add Outlook-specific cleanup for a generic prefix request; defer changes until captures establish the semantic boundary.
3. For an optional title-state suffix, keep the requested Misc checkbox default-off and use the same foreground window whose title the native command reports. Query native window placement/state, not window dimensions: a manually screen-sized window can still be normal. Treat query failure as title-only; do not introduce toolkit heuristics, ancestry scans, pixel detection, retries, or application exceptions for information Windows exposes directly.
4. Scope title decoration to the requested readout. Preserve automatic focus announcements, native lock-screen checks, repeat-to-spell/copy semantics, and title-only clipboard content. Retain existing voice routing and configuration-save boundaries; a presentation option is not permission to alter those contracts.
5. Test off-path identity, each native state, missing/invalid handles, query failures, repeated-command actions, and settings Apply/Cancel restoration. Query only isolated test windows when exercising native state APIs; never resize, minimize, or otherwise probe the user's working windows. Distinguish verified isolated behavior from pending live speech/UI acceptance.

## Advanced category pattern

ClassicSpeech v2 now has an **Advanced** category intended for diagnostics and runtime controls. Initial controls:

- `debugLogging`: ClassicSpeech diagnostic logging through normal NVDA log info messages, independent of NVDA global debug mode.
- `speechHookEnabled`: live toggle for registering/unregistering `speech.extensions.filter_speechSequence`; ClassicSpeech commands/settings remain available while speech passes through natively.

When adding future Advanced controls, keep them operationally focused and screen-reader clear. Avoid burying everyday verbosity options here.

## Harness coverage for runtime toggles

For a runtime toggle like `speechHookEnabled`, the NVDA-master-aware harness should verify:

- config spec default,
- startup enabled path,
- startup disabled path,
- live toggle off unregisters the hook,
- live toggle on re-registers the hook,
- terminate unregisters cleanly.

For diagnostic logging toggles, verify the config spec/default and that log pathways are gated by the setting where practical.

## Behavior harness pattern

The NVDA-master-aware harness should now cover not just startup/config shape, but also real plugin filter behavior. For speech-filter features, use this pattern before calling the feature done:

- import the add-on as `globalPlugins.classicSpeech`,
- instantiate real `GlobalPlugin`,
- fake `api.getFocusObject()` with the relevant role/context,
- call `plugin._filterSpeechSequence(sequence)` directly,
- assert the sequence mutation or pass-through,
- cleanly call `plugin.terminate()` and clear callbacks/running plugins.

This caught a real bug: direct `BaseSpeechProcessor` tests showed mixed-case splitting worked, but the plugin-level literal-review bypass returned before the base processor could run. The fix was to let the narrow text processor run before returning from the literal-review/caret bypass, while still bypassing semantic classification.

## Source-versus-Scratchpad comparison

- Classify raw hash mismatches before calling them uncommitted runtime features. Windows source checkouts can use CRLF while deployed files use LF; compare decoded content or newline-normalized bytes and inspect actual diff hunks. Report byte differences separately from code differences, and never propose recovering, promoting or reviewing supposedly runtime-only behavior based solely on a hash inventory. Preserve deployed bytes during scoped deployment even when content is equivalent.

## Token-editor forensic regressions

- Reproduce rename failures through the real plugin filter with the user's enabled text-processing options and a passively loaded preset-shaped payload, not only the classifier/formatter. Mixed-case splitting can transform native `subMenu` to `sub Menu` before classification while the stored `submenu` rename remains correct. Preserve semantic identity at the processing boundary; do not globally alias literal document text or disable the user's transformation setting.
- Protect recognized role/state source positions before literal transformations, not every occurrence of matching text: a control name and a native state can contain equal strings but require different treatment. Respect existing literal/review/caret/browse/spelling bypasses; leave names, values and descriptions transformable, and keep configured replacement labels exact. Test duplicate name/state strings, translated multiword labels, rename-plus-mute, and speech-command identity through the actual hook.
- Exercise separately advertised positive/negative state rows together. Native negatives share the positive canonical raw ID, so fallback lookup can leak a positive rename/mute onto its negative; include translated-table fixtures and negative labels without an English `not` prefix. Inventory the native state-label generator as well as its explicit negative table: SORTED's generated negative can be emitted without a table entry. Use one native-negative discovery helper in both editor maps and formatter isolation; do not manufacture negatives for every enum merely because the display property supports a generic fallback.
- Retain every native role identity sharing a spoken label instead of overwriting the label map during enum iteration. Resolve ambiguous labels against the actual focused enum during validation; missing or unrelated focus must not borrow identity from an ancestor or sibling. Test each colliding enum through the complete processor, including rename, mute, restoration and unchanged structural-menu policies.
- Test declined reset as a strictly inert operation, then Cancel/Close. For confirmed immediate scoped resets, mix unrelated token, timing, profile and key-label previews in both edit orders; verify only the reset domain becomes accepted, raw absence/unknown fields survive, and disk reload agrees. A blanket baseline recapture can accept previews even when a confirmation was declined.
- Copy ClassicSpeech-owned ConfigObj values through raw dict access recursively before snapshotting or loading user text. `Section.dict()`, `.items()` and indexed reads can interpolate strings such as `%(missing)s` or cyclic references, breaking Apply/reload; do not disable NVDA's global interpolation. Test real ConfigObj disk roundtrips, nested Section subclasses, literal defaults and preservation of native interpolation.
- Model native wx MSW checklist delivery correctly: Check/Toggle updates state before EVT_CHECKLISTBOX, and NVDA CustomCheckListBox does not invert that contract. Capture the delivered row's current check synchronously; avoid redundant Check calls because unchanged checks still emit native state-change notifications. Update any pre-flip test doubles rather than preserving an invented deferred contract; cover event index versus selection, immediate getters/rename/Delete refresh, reload and late destroyed-control events.
- Assert live derived tables as well as controls and raw snapshots when testing temporary baseline restoration. Key Labels previews live outside saved configuration: restoring raw settings can silently restore the accepted mute while controls still show a pending rename. Reapply unrelated working previews without saving them on both success and exception exits; verify the actual key-label table immediately after reset, then Apply/OK acceptance and Cancel/Close rollback. Exercise repeated scoped resets in one dialog and inactive-profile resets with distinct native values.

## Live settings acceptance and log confirmation

1. Give a short, keyboard-complete checklist with expected speech and a cleanup step for each temporary edit. Warn before a confirmed reset that intentionally clears customization; distinguish reloading a passive preset from overwriting it. Leave hard-to-find native controls for targeted follow-up rather than making Tim hunt for them.
2. After Tim tests, snapshot the current log before analysis and retain its hash. Confirm startup, then correlate raw input, preprocessing and output for the test sequence; do not infer button activation merely from its focus announcement.
3. Confirm negative-label isolation from actual state changes, not only the editor's row caption. Confirm rollback with observable before/after evidence: a temporary role rename disappears after Cancel/reopen, and a pending timing value returns to its accepted value after an unrelated confirmed reset. Existing BreakCommand durations and reopened combo speech can corroborate timing without new instrumentation.
4. Check Space/Delete behavior through the full row transition: renamed-and-muted, unrenamed-and-still-muted, then spoken. Treat this as evidence for that interaction, not proof of all notification timing or every native input route.
5. Attribute errors by logger and traceback, not by add-on names embedded in catalog data. Separate Add-on Store/network failures from ClassicSpeech runtime exceptions. Report observed live cases, user-reported audible results and automated-only edge cases separately; absence of exceptions does not prove an unexercised edge case.
6. Inspect saved values read-only when helpful, but distinguish them from active preview/runtime values. A final test may clear a live rename while the saved file still contains it; offer preset reload as cleanup without silently changing configuration.

## Synth-harness comparison

The synth harnesses mostly used **real add-on code plus fake NVDA modules** and, when needed, real helper subprocesses/audio protocol. They generally did not require booting a full NVDA master `ConfigManager` for every loop.

ClassicSpeech’s equivalent strong test layer should be:

- real `GlobalPlugin` import as `globalPlugins.classicSpeech`,
- fake NVDA config/speech/api/controlTypes modules,
- fake focus/context objects,
- real `_filterSpeechSequence` calls,
- assertions on output sequences and hook registration.

Use staged/live NVDA smoke tests later for settings dialog loading, scratchpad import, real browse/document/edit contexts, and final handoff confidence.
