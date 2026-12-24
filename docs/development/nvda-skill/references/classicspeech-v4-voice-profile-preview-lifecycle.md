# ClassicSpeech v4 same-synth Voice Profile Preview lifecycle

Use this for explicit Voice Profile preview work in the active v4 workspace. It supersedes the earlier synchronous `ui.message` preview shape when a full spoken sample must retain the selected synth settings until the preview truly ends.

## Design boundary

- Keep the lifecycle controller free of wx and NVDA imports. Inject the four notification actions, scheduler, token factory, active-synth getter, index-command factory, and speech callback so a fake-driver harness can test it outside NVDA.
- The dialog owns NVDA imports and passes `speech.speak`, `IndexCommand`, `synthDriverHandler.synthIndexReached`, `synthDoneSpeaking`, `synthChanged`, and `speech.extensions.speechCanceled` into the controller.
- Same-synth safety: reject Preview if `getSynth()` is no longer the dialog/store driver. Do not apply a snapshot associated with a prior synth to a newly selected one.

## Required state machine

1. At `start`, capture the active driver and every public named setting from `supportedSettings` before any write. Generate a unique token.
2. Register handlers for synth-index reached, synth-done-speaking, synth-changed, and speech-canceled **before** applying the snapshot or queueing speech.
3. Apply only saved snapshot values, then queue `speech.speak([previewText, IndexCommand(token)])`.
4. Ignore all index notifications except the captured driver plus the exact token. On that event, transition to `waitingDone`.
5. Restore only after matching `synthDoneSpeaking` for that captured driver. Ignore early done and other-synth done events.
6. Immediately finish/restore on global speech cancellation or synth change. On timeout, cancel only when the captured driver is still active, then restore.
7. Make `finish(reason)` idempotent: mark terminal first, stop timeout, unregister every handler, try all restores even after one fails, then release UI busy state.

## Race and UI pitfalls

- A driver can synchronously emit cancel/synth-change during a setting assignment or `speech.speak`. After each write and after queuing, check terminal state; do not perform further writes or arm a timeout after a synchronous finish.
- Preview must be explicit. While active, disable profile selection, editor controls, preview text, and the Preview button; show a short busy label. Re-enable them only from the controller completion callback.
- `OK`, `Cancel`, and close must call controller cancel/restore before disposing the dialog.
- Keep a bounded timeout: 15 seconds plus bounded text-length allowance, capped at 30 seconds.

## Selector restoration and persistent audition coexistence

- Restore Voice, Variant, and every other advertised choice selector before numeric/Boolean values, using captured setting metadata rather than driver advertisement order. Variant or a third-party selector can reset values restored earlier; voice-first alone is insufficient. Cover both completion and cancellation with an entire non-default nested-audition snapshot, overlay consistency, and inert late timeout/events.
- Leave the real profile stack exposed after the audition pre-save handler returns. A native-valued shield left there diverts later pre-configSave handlers away from the current disk payload. Exercise the actual extracted ConfigManager.save with `_profileCache = {None: base}` and a later handler writing an unrelated native setting.
- If repeated saves need an isolation shield while deferred resumption is pending, scope the shield to save entry through the audition pre-save handler, not the remaining pre-save/serialization phase. A dialog-owned config-manager instance save wrapper can provide this boundary without replacing driver.saveSettings or changing callback order; restore it by identity and cover failure, repeated saves, close, and later-wrapper ownership. Keep this private seam documented and retain the full source gate.
- Seed pre-existing unnamed and unrelated dirty-profile markers in actual-save-method tests. Remove only dirty state created by the audition; never clear `_dirtyProfiles` wholesale, because doing so can silently discard another profile's pending persistence. Assert the exact serialized base payload contains a later pre-save handler's unrelated write and native, not audition, speech settings.
- Close the dialog before queued post-save resumption runs, then execute the callback: it must be inert, and the original save callable must remain restored. Separately test repeated saves before resumption and save exceptions, because a single successful save does not exercise the shield's lifetime.

## Harness minimum

Use fake actions (`register`/`unregister`/`emit`), fake timer, fake active-synth getter, and a fake driver. Cover: success; wrong synth/index; early done; global cancel race; cancellation during `speak`; explicit cancel; timeout; snapshot-apply and speech errors; continued restore after one restore error; duplicate start; synth change; and late event no-ops.
