# ClassicSpeech v4/v01 Review and Object Navigation Voice Routing

## Scope and routing precedence

The Voice Profiles dialog contains `reviewObjectNavigation` (**Review and object navigation**). This profile is not a generic text/caret profile.

1. **Recognized navigator-object scripts** use the Review profile only when ClassicSpeech **Object navigation processing** is enabled.
2. For that origin, Review owns the complete semantic object announcement: Name, Role, Value, State, Position, Description, Tooltip, and Hotkey. Do not let the System profile take Position/Hotkey mid-announcement.
3. When Object navigation processing is disabled, return the original navigator-object sequence at the speech-hook boundary: no tokenization, pauses, filtering, or profile prosody.
4. **Explicit Review Cursor reading scripts** use the Review profile independently of the Object navigation master gate. Preserve literal text and NVDA command order; do not send it through tokenization or text processing.
5. Ordinary caret text, typing, browse mode, and unrelated review actions remain native.

## NVDA source markers

Source: `nvda master/source/globalCommands.py`.

### Navigator-object scripts

Use the existing ClassicSpeech object-navigation detector for:

- `script_navigatorObject_current`
- `script_navigatorObject_currentDimensions`
- `script_navigatorObject_toFocus`
- parent/next/previous/first-child/in-flow object-navigation scripts
- `script_navigatorObject_moveFocus`
- `script_navigatorObject_devInfo`

### Explicit literal Review Cursor scripts

These call `speech.speakTextInfo(..., reason=CARET)` and should receive Review prosody without reshaping the sequence:

- `script_review_top`, `script_review_bottom`
- previous/current/next line, page, word, and character scripts
- `script_review_startOfLine`, `script_review_endOfLine`
- `script_review_startOfSelection`, `script_review_endOfSelection`

Keep Review Say All separate until its asynchronous multi-sequence lifecycle has a dedicated design and harness. Do not broadly match every `script_review_*`: copy, activation, dialogs, and other non-reading actions are not this route. **Exception:** NVDA+Shift+F (`script_reportFormatting`) delegates to `script_reportFormattingAtReview`, both of which call `api.getReviewPosition()`; route their spoken formatting result through the Review profile, while caret-formatting scripts (`script_reportFormattingAtCaret` and `script_reportOrShowFormattingAtCaret`) stay native.

## Sequence-only implementation

- `classicSpeech.py` detects the script origin before bypass/processing.
- `CoreUISpeechProcessor.process(..., speech_origin="objectNavigation")` passes the origin to `SpeechFormatter.format`.
- `SpeechFormatter` uses `review_object_navigation_prosody_commands()` for every semantic token only for that origin.
- `wrap_review_literal_sequence(sequence)` must insert Rate/Pitch/Volume begin commands immediately before the first non-empty string and default resets immediately after the last non-empty string. Preserve all existing non-text commands and their relative order, including trailing index/completion commands.
- All automatic profile routes remain sequence-only. Never set live driver attributes for normal routed speech.

## Mouse feedback sharing the Review/Object profile

When the requested Classic Reader model treats mouse feedback as Review-style speech, reuse `reviewObjectNavigation`; do not create a Mouse profile merely because its NVDA origin differs.

- NVDA master dispatches pointer tracking with `eventHandler.executeEvent("mouseMove", mouseObject, x=x, y=y)` from `mouseHandler`.
- Scope a `ContextVar` only for that synchronous `mouseMove` lifecycle, then apply `wrap_review_literal_sequence()` before text processing, tokenization, or hotkey extraction. This captures object-under-pointer and tracked-text speech while preserving native content and commands.
- Keep the scope out of click-caused focus changes, coordinate tones, touch/browse navigation, ordinary focus events, and non-mouse messages.
- Install dispatcher wrappers owner-safely and restore the exact prior callable on plugin termination/reload; never leave stacked or orphaned wrappers.

## Keyboard-entry boundary

A Keyboard Voice Profile is typed entry only. Wrap only `speech.speakTypedCharacters`, which covers typed characters and completed typed words. NVDA master routes braille character commits through `brailleInput -> focusObj.event_typedCharacter -> NVDAObject.event_typedCharacter -> speech.speakTypedCharacters`; keep a source-backed regression for that bridge. Do not route spoken command keys, hotkeys, input help, command feedback, or mode announcements through this profile unless separately designed and tested.

## Required regression coverage

- Review profile wraps all semantic object-navigation tokens with resets.
- Object navigation master checkbox off is a strict original-sequence bypass.
- Enabled recognized navigator-object script passes `objectNavigation` origin exactly once.
- Object-navigation-origin literal text remains native.
- Explicit Review Cursor literal command gets Review wrapping even with Object navigation processing off.
- Literal wrapper preserves leading/trailing command order and leaves no profile command leakage.
- Run `classic_speech_system_prosody_harness.py`, `classic_speech_feedback_cleanup_harness.py`, compile changed modules, then the full harness suite.

## Deployment

For a requested working ClassicSpeech build, make a timestamped scratchpad backup, copy only verified runtime files, and SHA-256 compare source/runtime copies. Restart installed NVDA for live testing; do not claim live behavior until Tim verifies it.
