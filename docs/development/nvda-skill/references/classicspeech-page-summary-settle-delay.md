# ClassicSpeech configurable page-entry summary settling delay

## Purpose

Dynamic pages can continue to populate their accessible virtual buffer after `document.isReady` becomes true. A bounded, user-selected settling delay improves automatic Page Summary counts without pretending to detect browser network idle.

## Contract

- Persist `pageEntrySummaryDelaySeconds` as an integer choice from `0` through `5`; default invalid, absent, out-of-range, and Boolean values to `2`.
- Use the native Page Summary dialog with an accessible `wx.Choice` labelled **Automatic page-entry summary delay:**. Choices are `No additional delay`, then `1`–`5` seconds.
- Disable the control only for the NVDA-native/no-summary mode. Both ClassicSpeech automatic modes own a summary and retain the delay.
- Manual Page Summary remains immediate. The optional Page Ready notification still fires when the buffer becomes ready; only the ClassicSpeech count report settles.
- Do not enumerate/count virtual-buffer contents during the wait. Build the summary exactly once after the delay.

## Runtime pattern

1. Treat `documentLoadComplete` as a wake-up, not proof that hydrated content is complete.
2. Retry only until the *current focused* virtual buffer is ready, bounded by the existing readiness retry policy.
3. Once ready, capture the virtual-buffer generation marker and schedule exactly one settling callback when the configured value is nonzero.
4. In the delayed callback, revalidate: add-on has not terminated, automatic mode remains enabled, focused document identity still matches, `isReady` is true, and the virtual-buffer generation marker has not changed.
5. Cancel pending callbacks on focus/document changes and plugin termination. A stale callback must neither speak nor start Say All.

## Replacement/Page Orientation mode

Preserve NVDA Browse Mode setup, selection/caret positioning, pass-through reporting, and braille focus immediately. Delay only the ClassicSpeech-owned summary presentation.

If Auto Say All is enabled, pass a continuation to the delayed summary callback so Say All begins only after the summary speaks. If the delayed callback is invalid but the same document remains focused, invoke the captured native initial-presentation fallback; do not silently suppress that document's initial presentation. If focus moved, cancel silently rather than presenting the old document.

## Regression gate

Extend deterministic `wx.CallLater` fakes to assert the readiness retry delay followed by the configured settling delay, no early `ui.message`, and exactly one final summary. Cover `0`, default/invalid normalization, `5`, cancellation/focus change, generation replacement, both automatic modes, Page Ready ordering, and delayed Say All. Run focused Web Summary, Web Settings, and Page Orientation harnesses; then every `tests/*harness.py` individually, `py_compile`, `git diff --check`, package build, and archive-member inspection. Static gates do not substitute for an explicitly requested audible NVDA validation.
