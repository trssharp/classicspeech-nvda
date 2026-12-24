# ClassicSpeech v4 full-profile overlay runtime tracing

## When to use

Use after all of these are true:

- `voiceProfileData` is present in the *active* NVDA config;
- the desired category record contains the expected IBM ECI Variant ID;
- Preview works but ordinary Review/Keyboard/System speech does not audibly switch;
- source-level sequence harnesses already prove the expected `ConfigProfileTriggerCommand` pair.

## Grounded NVDA queue contract

`source/speech/manager.py` handles `ConfigProfileTriggerCommand` at utterance boundaries. After `trigger.enter()` or `trigger.exit()`, `_switchProfile()` explicitly calls:

```python
synthDriverHandler.handlePostConfigProfileSwitch(resetSpeechIfNeeded=False)
```

Therefore, a speech-only overlay may call `config.conf._handleProfileSwitch(shouldNotify=False)`: suppressing generic profile notifications does **not** suppress the speech manager's synth settings reload. Do not change this flag merely to force Variant behavior without proving the trigger path first.

## Safe diagnostic pattern

1. Create a new versioned scratchpad build; do not overwrite the last verified build.
2. Add debug-gated trace points only. They must no-op when `classicSpeech.debugLogging` is false and must lazily import NVDA-only modules so outside-NVDA harnesses continue to import.
3. Trace, in order:
   - trigger enter/exit with the category profile ID;
   - overlay requested Variant and effective config Variant before entry;
   - effective config Variant after aggregate refresh;
   - effective config Variant immediately before exit and after restoration.
4. Run the standalone overlay harness. It deliberately imports outside NVDA, so top-level `logHandler` imports are forbidden in overlay modules. Import `config`/`logHandler` inside the trace helper and fail closed.
5. Run full harnesses, deploy with a timestamped backup and source/runtime comparison, reload installed NVDA, then perform one simple Review Cursor movement.
6. Read the live NVDA log and classify the result before changing runtime behavior:
   - no trigger trace: route did not reach the wrapper;
   - trigger trace but effective Variant unchanged: overlay/config shape failure;
   - effective Variant changes and restores: config overlay works; investigate synth reload or utterance ownership;
   - entry/exit order mismatch or exception: queue/cancellation/lifecycle failure.

## Persistence/UI prerequisite

The profile list must not contain a selectable “NVDA default voice” row. Moving focus must never clear stored data. Use only editable category rows plus an explicit bottom **Reset all Voice Profile overrides** button, confirmed with Yes/No (default No). Reset only the active synth registry and save immediately.

## Evidence from v4/v08

With IBM ECI, desktop config persisted Review `variant="4"` (Rocko), Keyboard `variant="5"` (Glen), and System `variant="2"`; a prior empty registry was caused by the old selectable native-default action, not config-save failure. This distinction must be established before changing full-setting routing.

## Final driver-reload proof (v4/v09)

When effective-config tracing shows the desired Variant, add one more **debug-only, queued** observation in `VoiceProfileOverlayTrigger.enter()`:

1. Call `overlay.enter()` first.
2. Use `wx.CallAfter(...)` to read `synthDriverHandler.getSynth().variant`.
3. Keep this probe optional/no-op when wx/NVDA modules are unavailable.

NVDA SpeechManager calls `handlePostConfigProfileSwitch(...)` synchronously after `trigger.enter()` returns, so the queued callback observes the driver after NVDA's reload. Add a harness assertion that the callback is scheduled after `overlay.enter()`, and retain the outside-NVDA import test.

Live v09 evidence established the complete chain for IBM ECI:

- Review trigger entered with requested/effective `variant='4'` and the queued live driver value was `'4'`.
- System trigger entered with requested/effective/live `variant='2'`.
- Each route restored native `'1'` only on trigger exit.

Once this evidence exists, do **not** keep changing profile storage, overlay construction, trigger placement, or the synth reload mechanism because of a subjective audio report alone. The routing pipeline is proven. Investigate the synthesizer's audible distinction for the numeric variant IDs, the exact utterance heard, or compare a controlled direct-preview sample instead.
