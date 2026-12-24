# ClassicSpeech: native Keyboard interruption wrappers

Use this note when changing ClassicSpeech interruption controls or diagnosing keyboard cancellation.

## Product decision

ClassicSpeech must not implement an “all keyboard gestures interrupt speech” feature by monkey-patching `speech.cancelSpeech()` and inferring keyboard origin from Python stack frames. That approach is brittle across real NVDA input paths.

Expose the two released NVDA Keyboard settings as direct wrappers with NVDA’s exact labels:

- **Speech interrupt for typed characters** → `keyboard.speechInterruptForCharacters`
- **Speech interrupt for Enter key** → `keyboard.speechInterruptForEnter`

Keep two checkboxes. A combined switch would overwrite a valid mixed native configuration.

## Why this is the correct layer

`keyboardHandler.KeyboardInputGesture._get_speechEffectWhenExecuted` reads these values before it assigns a gesture a speech-cancel effect:

- disabling typed-character interruption prevents ordinary typed characters, Space, and Shift from requesting cancellation;
- disabling Enter interruption prevents Enter from requesting cancellation;
- command keys retain NVDA’s native behavior.

Do not attempt to suppress cancellation after it reaches `speech.cancelSpeech()`.

## Automatic interruption is independent

`classicSpeech.preventAutomaticSpeechInterrupt` remains responsible for automatic focus, foreground, menu, API, priority, queueing, and expired-focus behavior. It must remain independent of the native `keyboard` values.

When migrating the legacy custom control, remove only the keyboard-origin mechanism. Retain automatic-cancellation policy and expired-focus handling.

## Migration checklist

1. Add native `keyboard` get/set helpers in `settings/misc_config.py`.
2. Replace the custom control in `settings/misc_panel.py`; bind and live-apply both values.
3. Update `settings/config.py` re-export imports; this is easy to miss and can crash startup despite compiling edited files.
4. Remove `allowKeyboardSpeechInterrupt` from `plugin_config.py`, settings files, and `interrupt_control.py`.
5. Remove `allow_keyboard_speech_interrupt_enabled`, `_is_keyboard_cancel_request`, and the keyboard cancel-wrapper branch.
6. Search active runtime source for both removed identifiers before packaging.

An old `allowKeyboardSpeechInterrupt` line in `nvda.ini` is inert legacy data. Do not make the migration depend on deleting it.

## Verification

Harness coverage must prove each wrapper changes only its own native key, the two exact labels appear, legacy identifiers are absent from active runtime files, and automatic cancellation remains allowed when protection is off but suppressed when it is on.

For live validation, identify the real NVDA config/add-on path from the log first. If the old control is announced as unchecked and typed-character speech still occurs without a suppression log entry, the stack detector did not recognize that real input path. Test typed characters/Space/Shift and Enter separately after installing the rebuilt add-on.

## Separate spelling option

`keyboard.alertForSpellingErrors` is **Play sound for spelling errors while typing**. It is separate from interruption settings and stays in NVDA Keyboard settings.
