# Voice Profile Prosody Routing

Use this reference when adding per-category Rate, Pitch, or Volume behavior to an NVDA add-on without permanently mutating the active synth.

## NVDA command-base rule

`RateCommand`, `PitchCommand`, and `VolumeCommand` offsets are interpreted relative to NVDA's saved synth configuration:

```python
config.conf["speech"][driver.name][setting_id]
```

Do **not** calculate an offset from `getattr(driver, setting_id)`. A preview transaction may temporarily change the live driver while leaving the saved NVDA setting unchanged, producing reversed or incorrect offsets.

Safe pattern:

```python
target = profile_value
base = config.conf["speech"][driver.name][setting_id]
command = CommandType(offset=target - base)
```

If the configured base is unavailable or nonnumeric, emit no command rather than guessing.

## Preview isolation rule

A profile preview that directly applies a temporary snapshot to the synth must not also receive sequence commands from an already-persisted profile. Suppress profile routing only for the synchronous preview `speech.speak()` call, preferably with a `ContextVar` context manager. Restore normal routing immediately after queuing that utterance.

Regression coverage:

- persisted profile commands are absent from the explicit preview utterance;
- normal routing resumes outside the context;
- preview still restores captured synth settings on completion/cancel/error.

## Category-routing precedence

Carry speech origin explicitly from the hook to the processor and formatter. Do not infer origin from token text.

For a master-gated object-navigation route:

1. Detect only known NVDA navigator-object scripts at the speech-hook boundary.
2. If the master setting is disabled, return the native sequence before tokenization or formatting.
3. If enabled, pass `speech_origin="objectNavigation"` through the processor to the formatter.
4. Give that origin exclusive ownership of the complete semantic object announcement, including Name, Role, Value, State, Position, Description, Tooltip, and Hotkey.
5. Preserve literal review/caret text as a native bypass before origin-specific formatting.

Required regressions:

- disabled master gate returns the original sequence unchanged;
- enabled recognized navigation passes the explicit origin;
- the category profile wraps all intended semantic tokens and resets after each;
- literal review/caret speech remains unchanged even when object navigation is enabled;
- no synth driver attributes are assigned by routing.

## Native settings suspension

Reuse the uncached `voice_profile_trigger.settings_gui_open()` predicate at both automatic command generation and queued trigger entry. It delegates to NVDA's `gui.shouldConfigProfileTriggersBeSuspended()`: NVDA menus and shown `shouldSuspendConfigProfileTriggers` windows suspend routing even after Alt+Tab. Do not add foreground detection or reset native configuration profiles.

Gate `_profile_prosody_commands`, `wrap_profile_sequence`, and scheme `_voice_plan` before generating either inline prosody or same/cross-synth trigger pairs. Entry guards alone cannot prevent inline Pitch/Rate/Volume commands from leaking into settings speech. Keep existing entry guards for commands queued before settings opened, explicit Preview exemptions, and per-utterance restore timing. Do not strip native input commands, skip the speech filter, suppress scheme sounds, or discard marker cleanup/history.

Test all five category IDs plus formatter Position/Hotkey and scheme label/format/element routes with suspension true then false. Force the inline fallback separately from the full-profile path; test native command identity, sounds and raw history, queued-before-open entry, native profile preservation, Preview, and no premature restore of an already-active utterance. Run the full isolated harness suite with NVDA's compatible venv and an explicit `CLASSICSPEECH_NVDA_MASTER`, counting actual results rather than assuming the number of harnesses.

## Live acceptance

After automated tests and scratchpad deployment, restart installed NVDA. Give Focus, Review/Object, and System profiles noticeably distinct Rate/Pitch values. Verify normal focus, recognized object navigation, disabled master-gate behavior, and literal review separately across at least two synthesizers.
