# ClassicSpeech v4/v01 voice-routing research notes

## Scope discipline

When Tim asks for a "research" or "brainstorming" pass, do not modify ClassicSpeech source, deploy to scratchpad, or create routing hooks. Source inspection and a concise proposed map are appropriate. Keep uncertain categories native until their speech origin is established.

## Profile model under consideration

- **NVDA default voice:** no ClassicSpeech override; safe fallback for unmapped output.
- **Focus and navigation:** focused-object / PC-cursor-style control navigation.
- **Review and object navigation:** review cursor commands and their boundary/mode feedback; navigator-object movement and object query when configured.
- **Keyboard echo:** typed character/word echo only. Do not combine it with keyboard speech-interrupt settings, input help, command feedback, shortcuts, or mode announcements.
- **Mouse and pointer feedback:** mouse tracking/object feedback; defer browse-mode touch navigation initially.
- **System and notifications:** broad message voice, including tokenized position and hotkey output.

## System-message policy

The preferred initial policy is to route direct `ui.message` output to **System and notifications**. This supports JFW-like message-voice behavior such as page/buffer loading, summaries, time/date, status, and command feedback.

Do not make exceptions by matching spoken strings: localization and add-ons make that brittle. Add only source/context-scoped overrides after a real mismatch, for example a known browse-mode, review, or mouse operation. Browse mode, Say All, and continuous reading remain native until separately mapped.

## Token integration

ClassicSpeech already owns semantic `position` and `hotkey` tokens. Future routing should assign a profile to individual token output rather than wrapping/reclassifying the whole originating sequence. The main focus/review content can retain its origin profile while embedded position/hotkey content uses System and notifications.

## Keyboard implementation boundary

Keyboard interruption is cancellation policy and is not evidence that an utterance is keyboard echo. Research the narrow typed-character/typed-word speech path instead of reviving cancellation interception or broadly wrapping keyboard handling.

## Voice-dialog accessibility pitfalls

- Numeric driver settings must mirror NVDA `AutoSettingsMixin`: `EnhancedInputSlider`, driver min/max, line (`minStep`) and page (`largeStep`) sizes, and `EVT_SLIDER`.
- Choice metadata is not universal. Follow NVDA's `available{setting.id.capitalize()}s` convention and support equivalent public setting-owned metadata; do not hard-code IBM TTS settings.
- A `ScrolledPanel` that contains only static text can remain in the wx tab chain despite focus/style flags. For a read-only profile row, hide the scroll panel completely and show a plain static message outside it; restore the panel only for editable rows.
- Source-string harness assertions protect architecture but do not prove live wx tab traversal. Treat Tim's live keyboard test as the final accessibility proof and turn each discovered mismatch into a stronger structural regression.

## Versioning

Active voice-profile work lives in `v4/v01`, branched from parked `v3/v02`. Do not use a flat `v4` working root for new changes. Preserve prior version roots until the nested version's full gate passes.
