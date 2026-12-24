# ClassicSpeech v4 Input, Pointer, and System Voice Routing Boundaries

Use this reference when extending v4 Voice Profiles beyond Focus, Review, or semantic System tokens.

## User-approved category boundaries

- **Keyboard entry** owns only typed character echo and completed typed-word echo. It may include braille entry only when NVDA source and a regression prove the same shared typed-entry path. Do not include spoken command keys, shortcuts, hotkeys, input help, command feedback, or mode announcements.
- **Mouse pointer feedback** shares the existing **Review and object navigation** profile; do not create a separate Mouse profile unless the user later asks. Include speech emitted while handling NVDA `mouseMove`: object-under-pointer and tracked text. Exclude coordinate audio, clicks and click-caused focus, touch/browse navigation, hotkeys, and text processing.
- **System and notifications** begins with existing semantic Position/Hotkey routing. Do not globally reroute all `ui.message` traffic: it also carries Browse Mode, document, app-module, mouse, and command-result speech.

## Proven NVDA source boundaries

### Typed entry

`NVDAObjects.__init__.py:event_typedCharacter` calls `speech.speakTypedCharacters`. The same function emits typed characters and completed typed words. Braille input reaches `focusObj.event_typedCharacter(ch=ch)`, which reaches the same function. Scope this public entry point with a context-local wrapper and preserve literal native sequence content.

### Mouse

`mouseHandler` dispatches `eventHandler.executeEvent("mouseMove", mouseObject, x=x, y=y)`. Scope only the synchronous `mouseMove` event; it covers both `NVDAObject.event_mouseMove` object speech and tracked text while excluding click/focus events and coordinate tones.

### UI message layers

- `speech.speakMessage(text)` is speech-only.
- `ui.message(text)` calls `speech.speakMessage` and sends braille output.
- `ui.delayedMessage` schedules `ui.message` after a tiny UI-stability delay.
- `ui.reviewMessage` is Review/Object-specific: speech plus review-tethered braille, so it is not System.

## System Voice first-slice discipline

Treat source module/function or active named NVDA script as the origin; never infer origin by localized text. The first concrete System set is virtual desktop (`eventHandler.handlePossibleDesktopNameChange`), secure desktop (`winAPI.secureDesktop._handleSecureDesktopChange`), display orientation (`winAPI._displayTracking.reportScreenOrientationChange`), power status (`winAPI._powerTracking._reportPowerStatus`), and the dedicated transient Windows-toast UIA overlays (`NVDAObjects.UIA.Toast_win8.event_UIA_toolTipOpened`, `Toast_win10.event_UIA_window_windowOpen`, and its legacy tooltip fallback), plus active `script_toggleScreenCurtain` and `script_cycleSpeechMode`. Toast routing must scope only those toast classes/events: leave generic `event_UIA_notification` native because applications use it for app-specific results and status, and leave Notification Center navigation as ordinary Focus/Navigation speech. Keep Browse Mode, app modules, document/formatting feedback, clipboard, OCR, generic command output, and app UI messages out until individually researched and regression-tested.

## Verification / deployment

- Add an origin-specific regression plus a neighboring exclusion regression before each new route.
- All automatic routes remain sequence-only Rate/Pitch/Volume with immediate resets; never mutate live synth properties.
- Compile, run the full harness suite, deploy with timestamped scratchpad backup and source/runtime hashes, then ask for a live NVDA result.
- When parking a version: update Voice Profile ownership/exclusion docs; package a clean add-on only after gates. Create the next version as a behavior-identical source copy without `__pycache__`, `release-candidate`, or agent-plan directories.
