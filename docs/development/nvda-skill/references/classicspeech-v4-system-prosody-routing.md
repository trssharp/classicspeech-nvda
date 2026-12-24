# ClassicSpeech v4/v01 System profile prosody routing

## Scope proven in v4/v01

Route **only existing semantic `POSITION` and `HOTKEY` tokens** through the active synthesizer's persisted `systemNotifications` voice-profile snapshot. Do not infer an origin from raw `ui.message` traffic and do not expand the feature to names, roles, values, states, document text, or other tokens without separate approval.

## Safe implementation shape

1. Keep routing in a small sequence-only helper (`_speech_core/prosody_routing.py`), called by the final formatter after semantic tokenization and ordering.
2. Read the base ClassicSpeech section: `config.conf.profiles[0]["classicSpeech"]["voiceProfileData"][synth.name]["systemNotifications"]`.
3. Obtain the active driver with `synthDriverHandler.getSynth()`; only consider IDs advertised in `driver.supportedSettings`.
4. Limit candidates to numeric, non-boolean `rate`, `pitch`, and `volume` snapshot values. Read the current corresponding driver attribute and compute an integer offset (`target - current`). Omit unknown, unsupported, nonnumeric, or unchanged settings.
5. Before each qualifying POSITION/HOTKEY string, append `RateCommand` / `PitchCommand` / `VolumeCommand` offsets. Immediately after that exact string, append the matching no-argument command instances to reset to the NVDA-configured defaults.
6. Place normal `BreakCommand`s outside the command pair. The reset must occur before a following pause or token so temporary prosody cannot leak.
7. The helper must **never** call `setattr`, assign a synth property, write NVDA speech config, or reuse preview logic. Preview is the only approved live-synth mutation path.

NVDA master `speech.commands.BaseProsodyCommand` supports this: `offset` is relative to the configured setting and constructing a prosody command with neither an offset nor a multiplier resets it to the configured default.

## Harness-first coverage

Add a focused outside-NVDA harness before implementation. Stub `RateCommand`, `PitchCommand`, and `VolumeCommand` with the same offset/default semantics expected by the formatter. Cover:

- a System snapshot wraps POSITION and HOTKEY only, with all requested command offsets and default resets;
- pauses remain outside each command scope, and reset precedes the next pause/token;
- no profile, unsupported IDs, nonnumeric/boolean values, or equal values yields the exact normal formatter shape;
- a fake synth records no assignments throughout the test.

Then compile the complete v4/v01 source/harness set, run the focused harness, and sweep every `tests/*_harness.py`. This verifies the behavior without live NVDA or synthesizer mutation.
