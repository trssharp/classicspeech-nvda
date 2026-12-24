# ClassicSpeech settings-dialog Input Gestures

## Trigger

Use when adding, removing, or changing keyboard access to ClassicSpeech settings dialogs that are also available under NVDA menu > Preferences > ClassicSpeech.

## Established implementation

1. Keep each dialog's menu item as the discoverable default access route.
2. Add a `@scriptHandler.script(description=..., category="ClassicSpeech")` method on the global plugin for each dialog. Its body should queue the existing dialog opener on `queueHandler.eventQueue`; do not duplicate popup, single-instance, or transaction code.
3. Do **not** put settings-dialog scripts in `GlobalPlugin.__gestures` when the desired default is no binding. NVDA then exposes them in Input Gestures under the ClassicSpeech category for user assignment without introducing add-on shortcut conflicts.
4. If removing an old default binding, remove only that settings-dialog mapping. Preserve unrelated operational gestures such as Page Summary and Speech History.

## Regression coverage

Use the NVDA-master harness to prove all three settings commands:

- General Settings
- Web / Browse Mode Settings
- Voice Profiles

are present as scripts, enqueue their corresponding existing openers, and have no values in the default `__gestures` mapping. Also run the Web Settings and Voice Profiles harnesses, compile the global plugin, and run the full harness set before merging to `main`.

## Accessibility

Use stable, descriptive script names and descriptions. Leaving the commands unbound by default prevents conflicts while retaining a complete keyboard workflow through NVDA Input Gestures.
