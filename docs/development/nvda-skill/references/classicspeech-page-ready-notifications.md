# ClassicSpeech Page-Ready Notifications

Use when extending ClassicSpeech Browse Mode page-entry feedback beyond Page Summary.

## Product boundary

Implement only a **Page ready** notification through the shared Browse Mode/virtual-buffer lifecycle unless a separate, source-backed loading-start seam has been approved.

- Default off.
- Custom text defaults to `Page ready`.
- Store setting and text under `classicSpeech.pageSummaryData`.
- Register both leaves in `_speech_core/plugin_config.py`'s `pageSummaryData` config spec: `notifyWhenPageReady = boolean(default=False)` and `pageReadyMessage = string(default='Page ready')`. Getter defaults alone are insufficient: NVDA ConfigObj validation can discard undeclared persisted settings.
- The Page Summary dialog may expose `Notify when page is ready` before the page-load summary mode.
- Its `Page ready message:` label and edit control must share one row/panel. Hide the complete row when the checkbox is off; do not merely disable the edit field. A hidden row is excluded from keyboard tab order and avoids NVDA reporting an unavailable control.
- Preserve live Apply, Apply-baseline, Cancel, and Close transactions for both the boolean and text value.

## Why Loading is deferred

Do not implement a general “Loading page” message from `event_gainFocus`, `event_documentLoadComplete`, retry callbacks, or arbitrary timers.

NVDA source evidence:

- `BrowseModeDocumentTreeInterceptor.event_gainFocus` fires during ordinary focus activity within an existing interceptor, not just new document loads. `document.isLoading` there does not prove a new load cycle.
- Global-plugin `event_documentLoadComplete` runs before application/tree-interceptor/object handlers. Call `nextHandler()` first.
- NVDA dispatches a tree interceptor’s `event_documentLoadComplete` only when the interceptor is ready unless explicitly marked otherwise. This is a ready wake-up, not a loading-start event.
- Shared `VirtualBuffer.loadBuffer()` toggles private `isLoading`; NVDA’s own progress announcement is timer-based. Do not repurpose it for ClassicSpeech normal behavior.

A private `VirtualBuffer.loadBuffer` wrapper would be an experimental, version-sensitive design requiring explicit approval and Firefox plus Chromium live evidence. It is not the default add-on approach.

## Safe ready lifecycle

1. In `event_documentLoadComplete`, call `nextHandler()` first.
2. Require that the event document is exactly the focused object’s tree interceptor and that it supports `_iterNodesByType`.
3. Defer only as a wake-up; at callback time require the same document identity and `document.isReady is True`.
4. Use `VBufHandle` replacement as the load-cycle marker. Report Ready once per current ready handle. A callback captured with an actual handle must fail closed if the handle changes before it becomes ready: that work belongs to the stale cycle, and a later `documentLoadComplete` event owns the replacement. Conversely, `documentLoadComplete` may arrive before NVDA has created any handle; an event-fallback marker in that early-load case must be allowed to acquire its first handle and report once ready. Do not treat that initial handle acquisition as a replacement.
5. Cancel pending callbacks when focus or document changes, the option is disabled, retry budget expires, or the plugin terminates.
6. When automatic Page Summary is also configured, emit Page ready before the summary and test that both messages survive.
7. When Page Orientation is enabled, it exclusively owns the initial ready-page presentation. `event_documentLoadComplete` must not queue the deferred summary path even when Ready is enabled; the Orientation route emits Page ready first, then its orientation output. Test both event orders: Orientation first and document-load-complete first.
8. Do not move Quick Navigation, focus, browse cursor, caret, selection, or braille state; do not modify DOM, ARIA semantics, or virtual-buffer content; do not branch on Gecko/UIA backend.

## Required harness coverage

- Default-off and blank/non-string custom-text fallback.
- Hidden message row is absent while unchecked, appears after checking, and is removed again after unchecking.
- Live write-through, Apply baseline, Cancel, and Close restore behavior.
- Native `nextHandler()` is called first.
- Ready emits once for a current ready document/`VBufHandle` cycle.
- Repeated events dedupe; stale documents/focus changes/option disablement/termination suppress pending speech.
- Ready plus a configured automatic summary preserves their intentional order.
- Page Orientation with Ready preserves ownership and ordering in both callback orders: no deferred ordinary summary when `documentLoadComplete` arrives first; exactly Ready then orientation output.
- Config-spec regression proves both persisted Ready leaves remain declared under `pageSummaryData`.
- No QuickNav report/move, focus/caret mutation, speech-filter change, or browser-backend branch.
