# ClassicSpeech v4 Review status and navigator Voice boundaries

## User-facing contract

**Review and object navigation** Voice owns all explicit Review Cursor and navigator-object speech, including short status/results—not only literal cursor text.

Examples:

- Review mode changes and limits.
- Review cursor location and navigator-object location.
- Review current-symbol results.
- Review copy marker/select/copy feedback.
- Review Cursor to Status Line feedback.
- Navigator-object movement and status: move to focus, move focus, parent/child/next/previous/in-flow, current/dimensions, and messages such as no focus/no caret.

## Object Navigation processing checkbox

`objectNavigationProcessing` controls **ClassicSpeech semantic token formatting**, not whether the Review Voice profile applies.

- Enabled: use existing semantic object-navigation formatting and Review profile behavior.
- Disabled: preserve the native NVDA sequence, content, ordering, and commands, but wrap it with sequence-only Review prosody via `wrap_review_literal_sequence()`.

This prevents explicit navigator commands from falling back to the native voice merely because semantic object processing is off.

## Source boundaries

Source: `nvda master/source/globalCommands.py`.

- Retain existing `_OBJECT_NAVIGATION_SCRIPTS` for object movement/reporting.
- Add only explicit non-reading Review status scripts to a separate named set; do not broadly match `script_review_*`.
- Keep ordinary system-caret commands, generic focus status-line commands, Browse Mode, and dialogs native.
- Keep Review Say All separate: it has an asynchronous multi-sequence lifecycle and requires dedicated design/tests.

## Regression minimum

Add a harness case proving `script_navigatorObject_moveFocus` receives Review prosody while `objectNavigationProcessing=False`. Verify Review status-script wrapping and preserve command boundaries/reset placement.

## Operational lesson

For lengthy harness gates, report a short progress status before and after the run. Do not leave a screen-reader user watching a silent long iteration or unbounded tool output; suppress routine test detail and report the concise result plus any blocker.
