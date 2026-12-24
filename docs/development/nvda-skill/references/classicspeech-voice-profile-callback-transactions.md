# ClassicSpeech queue-callback Voice Profile transactions

> **Historical rejected experiment — not the current runtime design.** This approach passed its static harnesses but did not produce reliable audible profile switching on IBM TTS and DoubleTalk. It was superseded during investigation and ultimately rolled back. Use this note only to avoid repeating the same design without new evidence.

## Use when

Use this as forensic background when investigating why a `CallbackCommand` cannot safely substitute for the current `ConfigProfileTriggerCommand` route. Do not restore or recommend this implementation merely to reduce same-synth profile-switch latency.

## Source-backed distinction

Normal NVDA Voice Settings and Settings Ring changes assign live driver properties directly. The Settings Ring also updates the in-memory `config.conf`; Voice uses `changeVoice(...)` and saves affected settings. They do not perform a profile switch.

`SpeechManager._switchProfile()` unconditionally calls `handlePostConfigProfileSwitch(resetSpeechIfNeeded=False)` after a `ConfigProfileTriggerCommand`. For the same synth, that calls `driver.loadSettings(onlyChanged=True)`. This is not a disk reload, but proxied drivers can still perform many bridge getter/setter calls.

NVDA `CallbackCommand` is a queue-native alternative. SpeechManager converts it to an index, splits the sequence at that index, runs the callback on NVDA's main thread when reached, and only then submits following speech.

## Experimental transaction that was tested and rejected live

The experiment wrapped owned category speech as:

```text
CallbackCommand(transaction.enter)
owned category speech
CallbackCommand(transaction.exit)
```

Entry:
1. Verify the captured driver is still the active synth.
2. Apply only supported snapshot fields in `voice`, `variant`, then advertised-setting order.
3. Reject Boolean/non-numeric Rate, Pitch, and Volume values.
4. Do not call `loadSettings()` or create an NVDA config overlay before speech.

Exit:
1. Clear active transaction ownership first.
2. If the same driver is still active, call `driver.loadSettings(onlyChanged=True)` once.
3. Treat the current effective in-memory NVDA config as the restoration authority.

This intentionally gives omitted settings active-config fallback semantics after the owned utterance while retaining Voice/Variant-native behavior during it.

## Lifecycle requirements

A coordinator owns at most one active transaction. It must restore on:

- normal exit callback;
- `speech.extensions.speechCanceled`;
- `synthDriverHandler.synthChanged`;
- replacement by a newer transaction;
- partial entry failure;
- plugin termination.

Make finish idempotent. A stale exit callback must never restore over a newer transaction. If a setter synchronously emits cancellation, defer restoration until that setter returns, stop all later profile assignments, then restore exactly once. Clearing/draining callbacks is not sufficient without identity checks.

## Remote boundary

Callback objects are local operations and must not reach NVDA Remote JSON transport. Mark only ClassicSpeech's transaction callbacks, copy the outbound sequence, remove marked callbacks (and legacy local profile triggers), and leave the local sequence unchanged. Do not remove unrelated NVDA callback commands.

## Harness contract

Cover:

- no mutation while formatting the sequence;
- direct entry ordering and no pre-speech reload;
- exactly one active-config restore on normal exit;
- cancellation, synth change, replacement, entry failure, and termination;
- synchronous cancellation during a setter;
- stale exit harmlessness;
- invalid numeric values;
- marked Remote copy stripping;
- NVDA-master source assertions for callback index splitting and main-thread execution;
- complete ClassicSpeech harness suite.

The implementation passed the full 19-harness suite and was deployed as a composed Scratchpad trial with unrelated runtime files preserved. Live NVDA testing then showed that IBM TTS and DoubleTalk did not audibly change profiles: NVDA could submit the combined text to the synth before the entry callback applied settings. This experiment is not present in the repository baseline and must not be described as a working performance fix.
