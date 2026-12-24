# ClassicSpeech v4 full active-synth Voice Profile runtime

Use before implementing automatic full-setting Voice Profile routing after v4/v03.

## User intent

- Keep one active synthesizer; do **not** switch synth drivers.
- A Voice Profile should use the active synth’s full NVDA-supported setting set where safe: voice, variant, numeric, boolean, and driver-specific public settings.
- The initial Windows toast/System routing work is separate; leave its narrow source boundaries intact.

## Correct ownership split

ClassicSpeech owns only:

1. Which explicitly owned category route receives a Voice Profile.
2. The lifetime of a temporary, non-persistent same-synth config overlay.
3. Fail-closed fallback to existing sequence-safe Rate/Pitch/Volume commands.

NVDA owns:

1. The active driver’s `supportedSettings` contract.
2. Driver validation, setting order, dependent setting behavior, and application.
3. Queue-safe utterance-boundary handling during `ConfigProfileTriggerCommand` enter/exit.

Do not reimplement a per-setting runtime setter/restore engine in the speech filter.

## Source-backed path

In NVDA master:

- `SynthDriver.supportedSettings` is the driver’s public setting contract; `AutoSettingsMixin`/`AutoSettings.loadSettings` iterates it and assigns matching attributes.
- `speech.manager.SpeechManager` processes `ConfigProfileTriggerCommand` at queue boundaries and invokes `synthDriverHandler.handlePostConfigProfileSwitch(resetSpeechIfNeeded=False)` after trigger enter/exit.
- With an unchanged configured synth name, `handlePostConfigProfileSwitch` calls the current synth’s `loadSettings(onlyChanged=True)` rather than creating a new synth.

The manager/config-trigger APIs are private NVDA internals. Pin the exact behavior in a source-aware harness before depending on them.

## Overlay composition rule

For automatic config-overlay routing, use the **full resolved ClassicSpeech profile snapshot**:

```text
selected voice’s captured native baseline + explicit overrides
```

Do not use Preview’s direct-mutation rule of `voice + explicit overrides only` here. NVDA’s config loader iterates configured values in `supportedSettings` order; the complete captured baseline makes automatic application deterministic for voice-dependent settings.

The temporary overlay must override only the active synth’s speech config section and keep `speech.synth` unchanged.

## Required v04 proof before feature work

1. Create v04 cleanly from v03; keep v03 immutable.
2. Add master-source assertions for the manager trigger and `loadSettings(onlyChanged=True)` path.
3. With fake config, manager, and driver, prove an in-memory overlay:
   - applies all driver-known settings through NVDA’s loader;
   - creates no saved profile/file/trigger mapping;
   - does not replace the synth;
   - restores native config and values on exit, cancellation, priority pre-emption, resume, error, and synth change.
4. Stop if a transient overlay cannot use the native path without persistent config side effects or speech leakage.

## v04 implementation status (2026-07-16)

Implemented and scratchpad-deployed in `v4/v04`:

- `voice_profile_overlay.py`: temporary `config.conf.profiles` overlay with LIFO-only removal and aggregate refresh using `_handleProfileSwitch(shouldNotify=False)`; it omits `speech.synth` and never directly assigns driver settings.
- `voice_profile_trigger.py`: minimal speech-only trigger contract (`hasProfile`, `spec`, `enter`, `exit`, `_shouldNotifyProfileSwitch=False`).
- `voice_profile_runtime.py`: enables the overlay only when a public supported **non-prosody** setting differs from NVDA's native active-synth config; Rate/Pitch/Volume-only profiles retain the established command route.
- Initial route scope is whole literal Review/Object, Keyboard entry, and System/notification sequences. Focus/navigation remains command-only because it is token-level and has no equivalent whole-utterance boundary yet.
- `NVDA default voice` is an explicit dialog action: moving from an editable row to it removes all stored ClassicSpeech category records for the active synth on Apply/OK; Cancel restores them.

Harness coverage: full-snapshot loader behavior, LIFO safety, unchanged synth identity, native trigger command bracketing, native-default persistence, and NVDA-master source contract. Live NVDA testing remains required for a non-prosody setting and interruption/pre-emption behavior.

## v05 persistence pitfall (2026-07-16)

A live v04 trial exposed a prerequisite failure that fake-driver/full-suite tests had missed: Preview used its in-memory profile, but normal routed speech had no saved `voiceProfileData` in `nvda.ini`. The NVDA log showed ClassicSpeech startup config initialization failing at:

```text
baseConf.validate(config.conf.validator, section=sect)
AttributeError: 'str' object has no attribute 'configspec'
```

Do **not** manually assign a late add-on section's `configspec` and call `ConfigObj.validate` during plugin startup. Register the add-on schema in `config.conf.spec`, make the section base-only, and let NVDA's normal config manager save/write its base profile. Validate this live prerequisite before evaluating routing:

1. Apply one non-prosody Voice Profile edit.
2. Inspect the active config file for a `voiceProfileData` value under `[classicSpeech]`.
3. Only then test the category utterance and native restoration.

The v05 regression must reject the manual `baseConf.validate(config.conf.validator, section=sect)` call. Keep the v04/v05 version folders immutable; create a new version for any further repair.

## Exclusions and live acceptance

Do not broaden Browse Mode, Say All, document/caret, generic UIA, Notification Center focus, or unscoped app speech.

For live testing, begin with a low-risk non-prosody setting such as variant/rate boost; test voice selection only after queue cancellation and pre-emption are proven. After every routed utterance, immediately verify a native utterance uses the user’s ordinary active-synth settings.
