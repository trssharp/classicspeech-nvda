# ClassicSpeech v4 Category Routing and Voice Profiles Dialog Contract

Use this when extending v4 Voice Profiles beyond an already live-validated route.

## Version and deployment discipline

- Preserve a validated v01 RC as immutable. Start follow-up routing work in the next version folder (`v02`) and verify code equality before feature edits.
- Work harness-first. Do not deploy a new route merely because the pre-existing full harness passes; add a route-specific positive and neighboring-origin negative regression first.
- For a requested live build, back up scratchpad runtime files, deploy only changed runtime modules, and SHA-256 compare source and runtime. Live behavior remains unverified until Tim tests it.

## Category boundaries established in v4

- **Keyboard entry:** only `speech.speakTypedCharacters`: typed characters, completed words, and braille input that demonstrably reaches `NVDAObject.event_typedCharacter -> speech.speakTypedCharacters`. Exclude command keys, shortcuts, hotkeys, input help, and command feedback.
- **Review/Object:** navigator-object semantics, explicit Review Cursor literal sequences, and `mouseMove` feedback. Mouse routing must exclude coordinate tones, clicks, click-caused Focus speech, and touch/browse navigation.
- **System:** begin from explicit source origins, never raw message wording or a blanket `ui.message` wrapper. `ui.message` is speech plus braille; `speech.speakMessage` is speech-only; `ui.reviewMessage` is explicitly Review-oriented.

## System notification implementation method

1. Source-check exact NVDA functions and scripts in the local master checkout. Do not infer script names from descriptions. Example: speech-mode is `script_speechMode`; battery status is `script_say_battery_status`.
2. Scope OS-origin feedback with an exception-safe ContextVar around only the concrete originating function, e.g. virtual desktop, secure desktop, display orientation, or power-status reporters.
3. For selected Global Commands, detect or wrap the exact named command and route **before** generic literal/caret bypasses. A route after that bypass will silently remain native even when the correct script is active.
4. At the speech filter boundary, preserve native content/order and apply only sequence-safe System Rate/Pitch/Volume commands plus immediate defaults. Never mutate driver attributes for automatic routes.
5. Add positive regressions for every selected source/script and negative regressions for Browse Mode, Review, mouse, app-module, and unscoped messages.

## Voice Profiles dialog transaction contract

For each active synth, profile data is keyed as `voiceProfileData[synthId][profileId]` and every editable row owns an independent snapshot:

- Focus/navigation
- Review/object navigation
- Keyboard entry
- System/notifications

Required behavior:

- Selection changes only the editor view; it never changes the live synth and never discards another row's in-memory edits.
- Every control change writes to that row's working snapshot.
- Apply commits the entire working registry for the synth. OK performs Apply then closes.
- Cancel restores the state at dialog opening or the most recent Apply, discarding only later un-applied changes.
- The NVDA default row is the only read-only row and must never receive an override.
- Test all editable rows with different values, Apply, reopen/read back each independent value, then change one row and Cancel; confirm all previously committed rows remain unchanged.

## Pitfalls

- `ui.message` callers include Browse Mode, document feedback, app modules, clipboard, OCR, mouse-shape feedback, and many command results. It is not a System category by itself.
- Keep profile wrappers public and category-specific (for example `wrap_system_notification_sequence`) rather than importing private helpers inside the speech filter.
- Preserve native command ordering and capitalization pitch behavior when wrapping literal sequences.
