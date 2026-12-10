# ClassicSpeech v4 Voice Profiles: Routing and Native-Default Preview

Use this reference before extending ClassicSpeech v4/v01 Voice Profiles, speech-category routing, or preview.

## User-approved profile taxonomy

- **NVDA default voice**: native fallback/no override.
- **Focus and navigation**: PC-cursor focus and normal control navigation.
- **Review and object navigation**: review cursor, navigator object, and their own command/boundary feedback.
- **Keyboard echo**: typed characters and typed words only. Do not include spoken command keys, shortcuts, hotkeys, input help, or command feedback.
- **Mouse and pointer feedback**: speech-bearing mouse/pointer feedback; do not touch coordinate audio.
- **System and notifications**: default `ui.message`, plus ClassicSpeech Position and Hotkey tokens.

Keep Browse Mode, Say All, and continuous reading native until separately researched.

## Source-backed boundaries

- `speech.speakTypedCharacters` owns both typed character echo and typed word echo. `NVDAObjects.__init__.py:event_typedCharacter` calls it. Do **not** reuse keyboard-interrupt handling for keyboard echo.
- `inputCore` emits command-key echo with `speech.speakMessage(gesture.displayName)` when `keyboard.speakCommandKeys` and `gesture.shouldReportAsCommand` are true. The setting-toggle announcement is `ui.message` and therefore System, not Keyboard echo.
- Review commands use `speech.speakTextInfo`; object navigation uses `speech.speakObject`; related command feedback often uses `ui.message`. A later Review/Object implementation needs an explicit scoped override around known commands.
- `ui.message` is broad and is appropriate as the System default, but it is also used by Browse Mode, review/object code, mouse code, app modules, and document objects. Future exceptions must identify source/activity context, never match localized message text.
- Existing ClassicSpeech `TOKEN_POSITION` and `TOKEN_HOTKEY` flow through semantic tokens to `SpeechFormatter`. They are the lowest-risk first System-profile routing target.

## Safe per-token routing

NVDA speech sequences support temporary `RateCommand`, `PitchCommand`, and `VolumeCommand`, then no-argument commands to reset to the configured default. These are safe for temporary same-synth prosody.

They do **not** provide generic per-sequence commands for voice, variant, pauses, sample rate, breathiness, or other driver settings. Keep initial automatic routing limited to Rate/Pitch/Volume. Never change the live synth driver during routine token/category routing.

When adding commands around a token, reset immediately after its text and before any following pause or token. Preserve exact sequence output when no profile exists, values are equal/unsupported/non-numeric, or the token is not explicitly routed.

## Full same-synth Preview transaction

The old pattern `set snapshot -> ui.message -> restore` is invalid because `ui.message` queues asynchronously.

A full explicit Preview may temporarily mutate the active same synth only through a transaction controller:

1. Capture every advertised setting.
2. Register retained handlers before queueing: `synthDriverHandler.synthIndexReached`, `synthDoneSpeaking`, `synthChanged`, and `speech.extensions.speechCanceled`.
3. Apply the selected snapshot and speak the editable preview text with a unique terminal `IndexCommand`.
4. Accept the terminal index only for the captured synth and matching token.
5. Restore on matching synth-done after that index, or immediately on cancellation, timeout, synth change, error, or dialog close.
6. Finalization must be idempotent: cancel timeout, unregister the same retained handlers, restore every setting even after an individual restore error, and release UI busy state.

`doneSpeaking` and `speechCanceled` are global/non-utterance-specific. Do not restore on the first done event. Use a terminal unique index; favor early restoration on cancellation/timeout rather than holding alternate live voice settings.

## Native voice defaults versus stored profile overrides

The native Voice Settings panel writes to the active driver. Selecting a voice can cause the synth to load that voice's native defaults; it then refreshes controls from the live driver.

A flat snapshot is insufficient when a user selects a new voice: applying `voice=Shelly` and then stale `pitch`/`breath` values from a prior voice overwrites Shelly's native defaults. IBM TTS is a concrete example: voice selection uses `_set_voice -> _ibmeci.setVoice`, while breathiness/pitch are separate live parameters.

Future profile storage must distinguish:

- selected voice;
- voice-derived inherited baseline captured after native voice selection;
- explicit user overrides made after selecting that voice.

Preview should apply voice first, allow native defaults, then apply only explicit overrides. Do not special-case a driver or match a voice name. Add IBM-style fake-driver tests for voice-default loading, explicit override precedence, and full restoration.

## UI/accessibility lessons

- Use native `EnhancedInputSlider` for numeric synth settings, not spin/edit controls.
- Read-only Native/default row must hide the editor ScrolledPanel entirely; focus flags/styles alone did not reliably remove it from the tab order.
- Preview requires an explicit mnemonic. Prefer `Pre&view selected profile` (Alt+V); avoid collision by using `Preview &text:` (Alt+T).
- Apply commits the profile snapshot and becomes the Cancel baseline. Escape/Cancel discards only un-applied edits; it does not undo an earlier Apply.
- After feature work, independently run focused and full gates, then deploy with backup and source/runtime comparison before declaring the user-facing runtime ready.
