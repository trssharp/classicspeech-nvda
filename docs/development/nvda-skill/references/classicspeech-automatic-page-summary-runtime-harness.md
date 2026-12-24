# ClassicSpeech Automatic Page Summary Runtime Harness

Use when implementing or changing opt-in automatic Browse Mode Page Summary behavior after the configuration/UI plumbing exists.

## Implementation contract

- `GlobalPlugin.event_documentLoadComplete(obj, nextHandler)` must call `nextHandler()` before any ClassicSpeech decision.
- Resolve the focused object's `treeInterceptor`; require it to be the exact same virtual-buffer document associated with the event target before scheduling.
- A deferred callback must re-check: automatic preference remains enabled, focus still owns the same document identity, the document still supports `_iterNodesByType`, and `document.isReady is True`.
- A timer is only a wake-up. If not ready, use a small bounded retry count; do not report merely because a delay passed.
- Maintain exactly one pending callback globally: it must belong to the current focused document only. For a new focused document or a new load-cycle marker, call the old callback's `Stop()` and clear it before scheduling the replacement; never retain a multi-document queue or state-limit eviction machinery. Keep one reported `(document, load-cycle marker)` record for dedupe, and clear it when its document/cycle is superseded. `terminate()` must stop the one retained callback and clear both slots.
- Do **not** use the Python `VirtualBuffer` / tree-interceptor object identity alone as the reported key: NVDA can retain that object through a refresh. In current NVDA master, `VirtualBuffer.loadBuffer()` replaces `VBufHandle` and sets `isLoading=True`; `_loadBufferDone()` clears `isLoading`. Use the ready buffer-handle identity as the load-cycle marker. If a `documentLoadComplete` arrives while `isLoading` is true, allow one deferred check even if the prior ready handle was reported; re-evaluate the marker after `isReady` becomes true. This reports a same-interceptor refresh once while still deduplicating repeated events for the same ready handle.
- Reuse a common helper for manual and automatic summary formatting so selected counts and optional title output remain identical. Automatic failures should be debug-logged and silent; manual command failure may retain its explicit unavailable message.
- Never call QuickNav `report()`/`moveTo()`, change focus/caret/browse cursor, or register/alter speech-filter hooks.

## Focused outside-NVDA harness pattern

Extend `tests/classic_speech_web_summary_harness.py` with:

1. A fake Browse Mode document implementing `_iterNodesByType`, `isReady`, root title, and stable focus/cursor markers.
2. A controllable `wx.CallLater` replacement that records callbacks, exposes `Stop()`, and only executes when the test explicitly invokes `run()`.
3. A fake focus object and event target that share the same `treeInterceptor` identity.
4. Tests for: default-off/no callback; `nextHandler` preservation; once-only ready report; loading no-early-speech then ready retry; focus/document change discard; repeated load dedupe; optional title parity; no QuickNav/focus/filter mutation; and terminate cancellation.
5. Test the plugin through `object.__new__(GlobalPlugin)` when only event behavior is needed. Runtime state helpers should tolerate absent fields, while normal `__init__` initializes the state for NVDA.

## Required verification

Run the focused Page Summary harness first, then the Web Settings and NVDA-master harnesses, compile the changed files, and run `git diff --check`. Do not deploy or restart NVDA unless explicitly requested.
