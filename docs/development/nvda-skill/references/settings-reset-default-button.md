# Settings Reset Wording and Default Button Cleanup

## What was changed
- **Reset button labels** were updated to "Reset Profile Now", "Reset Tokens to Defaults Now", and "Reset Key Labels to Defaults Now".
- Each reset confirmation now explicitly states that the reset is immediate, that **Cancel will not undo** the reset, and offers a clear Yes/No prompt.
- The `RenameListPanel` no longer imports `ui` nor calls `ui.message`; the mute/unmute feedback is now provided by the native checkbox/state announcement.

## Rationale
- The original phrasing was ambiguous; users could think Cancel would revert a reset.
- Custom `ui.message` announcements duplicated native accessibility feedback, causing double announcements for screen‑reader users.
- Keeping the real dialog default button (`OK`) untouched preserves expected keyboard navigation.

## Verification
- Added tests in `tests/classic_speech_feedback_cleanup_harness.py` covering:
  - Presence of the new button labels.
  - Confirmation dialogs contain the "Cancel will not undo this reset" line.
  - `RenameListPanel` source contains no `import ui` or `ui.message` calls.
- Full verification suite passes (16+ tests) and deployment to scratchpad succeeds.

## How to extend / maintain
- When adding new reset actions, follow the same pattern: update the label in `dialog.py` and add the confirmation text in the corresponding panel file.
- Ensure any new UI component that manipulates mute state does **not** import `ui` – rely on native checkbox announcements.
- Run the feedback‑cleanup harness after UI changes to catch regressions.
