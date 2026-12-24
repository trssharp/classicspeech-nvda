# ClassicSpeech Voice Profiles: pre-synth direct transactions

> **Historical rejected experiment — fully rolled back.** The implementation passed the complete static harness/compile gate and produced clean transaction logs, but Tim's audible NVDA test found that the message voice fired incorrectly across synthesizers. The source branch was restored/deleted and the Scratchpad was hash-restored to its exact pre-experiment runtime. Do not present this as a proven or current architecture.

## Trigger

Use only as forensic background when researching native-style temporary same-synth routing. Any renewed design must begin from clean `main`, preserve the current `ConfigProfileTriggerCommand` baseline, and establish new live audible acceptance criteria before implementation.

## Experimental architecture that failed live validation

A `CallbackCommand` is not a pre-dispatch hook. NVDA converts it to an index, but `_buildNextUtterance()` concatenates callback-split sequences until `EndUtteranceCommand`; the complete text can therefore reach `driver.speak()` before the callback index is handled. Adding empty callback utterances fixes ordering but creates costly native transaction boundaries on engines such as Old Eloquence Wrapper Preview 7.

Use `synthDriverHandler.pre_synthSpeak` instead:

1. The formatter prepends one local `VoiceProfileTransactionCommand` marker to the owned text and ensures the text ends with `EndUtteranceCommand`.
2. A registered `pre_synthSpeak` handler receives the final utterance immediately before `driver.speak()`.
3. It removes the local marker in place so no synth sees an unsupported command.
4. It directly applies profile settings in deterministic order: Voice, Variant, then other explicit supported settings. Invalid numeric Rate/Pitch/Volume values are ignored.
5. The transaction remains active until the captured driver emits `synthDoneSpeaking`; then call `driver.loadSettings(onlyChanged=True)` once to restore NVDA's current active in-memory configuration.
6. Speech cancellation, synth change, replacement, entry failure, and plugin termination restore immediately and idempotently. A stale DONE or marker cannot restore over a newer transaction.
7. NVDA Remote receives a copied sequence with local transaction markers removed; the local sequence remains unchanged.

## Why this is generic

The marker carries a driver object and a profile snapshot, not an engine name. It iterates advertised setting IDs and uses NVDA's standard live property setters. Drivers with Voice only, Variant only, many custom settings, or no selectors use the same path.

## Critical races

- A setter may synchronously emit cancellation. Defer restoration until the in-flight setter returns, stop subsequent writes, then restore once.
- DONE must be scoped by captured driver identity and ignored before the transaction is waiting for completion.
- Clear active ownership before restoration so restoration-side events and late callbacks are harmless.
- If a queued marker belongs to an inactive synth, remove it and leave speech native.

## Regression matrix

Cover outside NVDA:

- pre-synth marker removed before the driver sequence;
- no setting mutation while formatting/queueing;
- Voice -> Variant -> other explicit setting order;
- no `loadSettings()` before owned text;
- captured-synth DONE restores exactly once;
- early/wrong-synth DONE ignored;
- cancellation during a setter stops later writes;
- cancellation while waiting DONE restores immediately;
- replacement and stale completion safety;
- entry failure and synth-change safety;
- lifecycle action register/unregister;
- Remote copy strips markers without mutating local speech.

Anchor against NVDA master source:

- `speech/manager.py`: `pre_synthSpeak.notify(speechSequence=seq)` must occur before `getSynth().speak(seq)`.
- `synthDriverHandler.py`: `pre_synthSpeak` and `synthDoneSpeaking` are the authoritative boundaries.

## Live evidence pattern is necessary but not sufficient

The rejected trial produced the expected clean trace:

```text
pre-synth profile=systemNotifications
callback enter profile=systemNotifications
callback apply ... setting=voice
callback apply ... setting=variant
pre-synth waiting done ...
callback finish ... reason=synthDoneSpeaking
callback restore ... activeConfig
```

Interpret `reason=speechCanceled` as an intentional immediate rollback, not completion failure. More importantly, this trace proves setter invocation and restoration timing only; it does **not** prove correct audible ownership. A design that passes every harness and emits this trace still fails if Focus, Review, Keyboard, or System speech sounds wrong in Tim's live NVDA test.

## Verified rollback boundary

After the live cross-synth regression, the experiment was completely removed:

- repository restored to clean `main` with no commit or push;
- experimental local branch deleted;
- Scratchpad restored from the exact pre-callback backup;
- 86 runtime files hash-checked with zero mismatches and zero extras;
- deployed Python compiled and caches were removed.

The durable lesson is the validation and rollback rule, not the failed mechanism: native Voice dialog/ring behavior is global and persistent, while ClassicSpeech needs per-utterance isolation. Similar setter calls do not imply equivalent queue semantics.
