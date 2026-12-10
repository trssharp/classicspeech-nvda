# ClassicSpeech Voice Profile: Live Persistence and Routing Diagnostics

Use when Preview accepts a synth setting (for example IBM ECI Variant) but the corresponding ClassicSpeech category does not retain or use it.

## Evidence order

1. Read the **actual active NVDA log** and `nvda.ini`, not a copied project log. Confirm the log header’s `Config dir` and `Loading config` path match the file being inspected.
2. Locate the actual current settings owner before reading `voiceProfileData`: current repository builds use `<NVDA config>/ClassicSpeech/settings.ini` at the root; older builds used `[classicSpeech]` in `nvda.ini`. Read native synth values separately from `nvda.ini` → `[speech]` → the synth section.
   - `voiceProfileData = {}` is a valid persisted empty registry: no category has an active ClassicSpeech override.
   - Do not infer a driver-routing fault until a non-empty selected category record exists on disk.
3. Correlate each `Base configuration saved` line with nearby dialog narration. In legacy builds, selecting **NVDA default voice** removed all category overrides for the active synth and can explain an empty registry after a successful save. In the v4/v07+ safe UI, that row must not exist: only an explicit, confirmed **Reset all Voice Profile overrides** button may call the reset action.
4. Treat `voiceProfileData = {}` as a persistence result, not proof that config saving is broken. If debug logs show a non-empty `VoiceProfileStore.apply` payload and the same JSON appears in the actual owning settings file, persistence is proven; diagnose the subsequent runtime handoff instead.
5. Keep Preview separate from runtime evidence. Preview directly applies the dialog’s temporary working snapshot; normal speech consumes the persisted registry.

## Empty-profile live-audition fallback regression

1. Define the fallback as NVDA's current Voice Settings for the active synth, not the driver's factory defaults. Exercise every category when that synth has no saved ClassicSpeech profile.
2. Trace record creation → audition payload → selector assignments → actual driver values → editor snapshot. Do not stop after proving the stored baseline is correct: a reduced Voice/Variant-only payload can reset dependent rate, pitch and other settings, and the editor may then read that reset live state.
3. Reproduce with the existing `AuditionFixture` and `VoiceProfileStore(..., section={"voiceProfileData": "{}"})`. Set deliberately non-factory opening values, capture the full baseline and payload, call audition selection, and compare the resulting public driver values. Retain a selector-dependent fake driver: assigning an unchanged Voice/Variant ID may still reset dependent settings.
4. Add the failing regression before implementation. Cover all missing categories, repeated category switching, a first non-selector edit, and native-state restoration on close. Separately cover existing baseline-only records, legacy-flat snapshots, and explicit Voice/Variant edits so inheritance does not erase intentional settings or defeat native selector-change behavior.
5. Keep a fake-driver reproduction, a passing fix, deployed files, and live audible validation as separate evidence levels. Do not describe an in-progress correction as verified or claim the running NVDA has loaded it merely because files were copied.

## Dialog inheritance boundary

Persist explicit inheritance provenance for edited missing categories; transaction-local tracking alone fails after Apply and reopen. Keep untouched inherited categories absent from the saved registry. Use an explicit structured-record mode such as `inheritNVDA: true` for non-selector edits, resolve unedited dialog controls from the current opening NVDA snapshot, and emit only overrides for inherited runtime/Preview payloads so selector assignments cannot reset dependents. Preserve this metadata through Voice Profile package validation; do not modify scheme records or guess inheritance from ambiguous old baseline-only records. Clear inheritance only on deliberate Voice/Variant selection, retaining explicit overrides. Test actual save and reopened dialogs for untouched and rate-only categories, changed native settings on later opens, import/export roundtrip, selector clearing, Reset, and Apply followed by edits/Cancel. Verify runtime payloads as well as editor snapshots. Retain every existing test when splitting an oversized harness; compare test identifiers and AST bodies against HEAD.

## One-category exception after inheritance deployment

Compare saved records before blaming the synth. An old baseline-only record without `inheritNVDA` still requests its Voice selector, while absent sibling categories inherit the complete opening NVDA snapshot. BestSpeech's `_set_voice` reapplies the selected preset even for an unchanged ID, so a category may display preset pitch instead of NVDA's configured pitch. Confirm the actual store payload and chronological dialog narration; no setter exception is required. Treat this as legacy-record compatibility interacting with selector behavior, not proof of a broken synth. Do not infer inheritance from empty overrides or silently migrate ambiguous records.

Prefer the existing confirmed Reset UI when the user wants to discard those profiles; do not propose new category-reset code before explaining the available control. State its scope before use: **Reset all Voice Profile overrides** clears the five category profiles for the active synth only, not NVDA's native settings, other synthesizers, or Document and web formatting voices. If other category edits must be retained, propose a separately authorized narrow conversion instead. Never edit active settings on disk while NVDA may overwrite them.

## Programmatic slider refresh versus deliberate edits

Check `EnhancedInputSlider.SetValue` before assuming display refresh is silent: NVDA's implementation synchronously calls `ProcessEvent` with a slider-update event. `VoiceProfileControls.refresh_snapshot_values` calls `SetValue` on already-bound controls; without a refresh guard it invokes `_numeric_changed` and writes inherited/preset rate, pitch and all other numeric fields as explicit overrides. Native AutoSettingsMixin also receives these events, but writes values directly, not provenance-bearing override records. OpenEVV exposes the difference because selecting a preset reloads all voice parameters: later presets can be overwritten by numeric values accidentally pinned during the prior refresh, and each refresh callback repeatedly pauses/restores/reapplies the audition. Correlate a voice-setting log event followed within milliseconds by numeric-setting events before the next spoken combo item. Reproduce using controls whose SetValue emits the native event contract; silent fake setters miss this bug. A correction must suppress only programmatic editor writes, retain native accessibility value-change notifications and genuine user changes, and restore the guard on failures/reentrant updates. Gate the shared adapter `set_value` boundary with an instance-local refresh depth, increment only around programmatic setters, and decrement in `finally`; a boolean reset by an inner refresh releases an outer refresh too early. Keep native setters and bindings intact. Test both native-style emitting sliders with silent choice setters in a real dialog transaction and deliberately emitting checkbox/choice doubles at the shared boundary. Assert one store write and one audition selection per deliberate selector edit, no new numeric overrides, retained explicit edits, unchanged control identity/no focus-restoration scheduling, nested refresh suppression, and a genuine edit immediately after setter failure. Do not blame the driver solely because it loads complete presets.

## Correct test layers

- **Unit/fake-driver harness:** verify that each category emits one matching native `ConfigProfileTriggerCommand` enter/exit pair for a supported non-prosody delta; assert no direct synth assignment.
- **NVDA source-contract harness:** verify the private same-synth speech-manager profile-switch contract remains valid.
- **Live NVDA test:** prove dialog change → Apply → JSON registry in the actual owning settings file → reload → category speech. Static harnesses cannot prove an external synth’s audible Variant change. After a refresh-event fix, inspect existing saved overrides before the audible trial: previously accidental writes remain indistinguishable from deliberate edits. Preserve them during deployment and explain the active-synth Reset option for a clean test rather than promising that new code repairs saved profiles automatically.

## Diagnostic instrumentation

When the disk registry is empty or a setting apparently vanishes, add debug-gated logging at only these boundaries:

- `VoiceProfileStore.set_value`: synth ID, profile ID, setting ID, and selected value.
- `VoiceProfileStore.reset_all_overrides`: synth ID and profile IDs being removed. This method must be reachable only from the confirmed Reset button, never from list-focus navigation.
- `VoiceProfileStore.apply`: exact serialized registry payload before `config.conf.save()`.

Regression requirements for the safe reset redesign:

- The profile list contains only editable category rows.
- Moving focus across rows cannot change `_working_registry`.
- Reset requires `wx.YES_NO | wx.NO_DEFAULT | wx.ICON_WARNING`, clears only the active synth, saves immediately after confirmation, and other synth registry branches remain intact.
- After deployment, compare the owning ClassicSpeech settings file and native `nvda.ini` against their pre-deployment hashes to prove saved category overrides and native preferences were not changed by replacing the UI.

Use the existing ClassicSpeech debug setting. Do not log speech content or secrets. Deploy authorized diagnostics from the working branch, preserve the last verified Scratchpad copy, and ask for one focused setting change followed by Apply. Inspect the active log, the owning ClassicSpeech settings file, and native synth settings immediately after that single action.

## Routing scope reminder

For full active-synth settings, the owner must be resolved before wrapping the final sequence:

1. explicit System notification scope → `systemNotifications`;
2. semantic object navigation → `reviewObjectNavigation`;
3. formatter default → `focusNavigation`.

Literal Review, Keyboard entry, and direct System routes already own whole native sequences. Formatter-owned Focus and tokenized System/Object speech must use a trigger-only wrapper (no extra whole-sequence rate/pitch/volume fallback), because the formatter already emits token-level prosody commands.
