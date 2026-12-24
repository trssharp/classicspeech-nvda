# ClassicSpeech Automatic Page Summary Readiness

Use before adding an automatic page-summary feature to ClassicSpeech.

## Core rule

Do not treat a browser document-load notification as proof that NVDA has a usable Browse Mode document. Trigger from NVDA's `documentLoadComplete` event, but speak only after the same focused virtual buffer reports `isReady`.

## Source-backed NVDA behavior

In NVDA master:

- `eventHandler.EventExecuter.gen` sends `event_documentLoadComplete` through GlobalPlugins before app and tree-interceptor handlers.
- `virtualBuffers.VirtualBuffer.isReady` is true only when the buffer has a valid handle and `isLoading` is false.
- `_loadBufferDone` can find a zero-length initial buffer. NVDA explicitly logs that it is waiting for a later `documentLoadComplete` event, including a Chromium early-focus case.
- When an initial document-load event arrives, `VirtualBuffer.event_documentLoadComplete` runs NVDA's native initial reporting only if the focused object's `treeInterceptor` is that buffer.

## Safe integration pattern

1. Keep automatic reporting **off by default** and expose one native checkbox in the existing Page Summary category.
2. In the GlobalPlugin's `event_documentLoadComplete`, call `nextHandler()` first. This preserves NVDA's ordinary page-load behavior.
3. Exit unless auto reporting is enabled and the event's focused tree interceptor supports `_iterNodesByType`.
4. Defer the optional report to the event loop. At callback time, require all of:
   - the automatic setting remains enabled;
   - the focused object's `treeInterceptor` is the exact original document object;
   - `document.isReady` is true.
5. If readiness is false, use a bounded deferred retry. The delay is only a wake-up mechanism; it must never be the condition that authorizes speech.
6. Suppress duplicate pending/reported work for the same document-load cycle. Drop pending work on focus/document change, disablement, failure, or plugin termination.
7. Reuse the pure `build_summary` model and one native `ui.message`; never call `QuickNavItem.report()` / `moveTo()`, change focus/caret/browse cursor, attach a speech-filter hook, or branch on Gecko versus UIA.

## Browser semantics

Firefox's Gecko/IA2 and Chromium/Edge's UIA virtual-buffer paths can legitimately expose slightly different countable structures. Report the ready buffer for the current browser; do not normalize or compare counts across browser backends.

## Optional document title

A document title is metadata, not a Quick Navigation element.

- Store it as a separate `pageSummaryData.includeDocumentTitle` boolean with default false.
- Expose a distinct native checkbox labeled `Title` before the `Page Summary choices:` checklist; do not add it to `SUMMARY_ITEM_TYPES` or change the annotations-first element registry.
- Extract title only from `document.rootNVDAObject.name` at the integration boundary, then pass it to a pure formatter.
- For a nonblank string title, use: `Title: <document title>. <existing summary>`.
- Missing, blank, or non-string title must preserve the count-only output exactly.
- Include config, dialog Apply/Cancel, formatter, and manual-command title tests before sharing the automatic path.

## Required tests

Use fake documents with `_iterNodesByType`, `isReady`, and identity stability. Stub deferred callbacks and prove:

- off means no automatic report;
- a ready current document produces exactly one native message;
- a loading document does not speak early;
- changing documents cancels the old pending report;
- repeated load events do not duplicate speech;
- no QuickNav movement/reporting, focus mutation, or normal speech-filter mutation;
- plugin termination clears/cancels pending callbacks.
