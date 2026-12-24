# ClassicSpeech dynamic page-summary settling

Use when an automatic Page Summary is materially smaller than a manual summary shortly after a browser page loads.

## Confirmed live-log pattern

NVDA `VirtualBuffer.isReady` is a usable-buffer condition, **not** a page-content quiescence guarantee. JavaScript/hydrated pages can add accessible content after the first ready buffer.

A live Firefox session showed:

- Microsoft: automatic summary at 15:24:34.932 reported `2 landmarks, 1 heading, 7 links`; manual summary at 15:24:39.117 reported `8 landmarks, 23 headings, 62 links`.
- IBM: automatic summary at 15:24:51.632 reported `1 landmark, 1 link`; manual summary at 15:24:56.130 reported `30 landmarks, 65 headings, 152 links`.

The automatic output used no current script; the later output was explicitly `script_pageSummary`, so this distinguishes automatic from manual reporting in the diagnostic log.

## Implication

Do not treat the current readiness-only gate as a “fully loaded page” guarantee. The current retry loop should remain for an initially unready buffer, but it does not address a buffer that becomes ready and then receives late content.

## Safe next design

Preserve all existing safety boundaries:

1. Keep automatic reporting opt-in and manual summary immediate/authoritative.
2. Require the same focused document, Browse Mode capability, and `isReady is True` at every callback.
3. After first readiness, introduce a bounded *settling window* before auto speech.
4. Reset/restart that window only for evidence of the same document’s content generation changing (e.g., virtual-buffer handle replacement or a fresh load cycle); cancel on focus/document change, disablement, or termination.
5. Never use a blind timer as authorization. At the final callback, revalidate document identity, readiness, setting state, and load generation.
6. Do not announce multiple automatic summaries for a single stable page by default. Manual NVDA+Shift+U remains the way to request a later snapshot.

## Test and live-validation gate

Add deterministic harness coverage for: a ready buffer whose summary counts change during the settle interval; generation replacement; focus loss; disabled setting; retry exhaustion; one stable final auto report; and no focus/caret/QuickNav mutation. Then live-validate Firefox and Edge separately on a static page and at least one hydrated page such as Microsoft or IBM, comparing automatic output with a manual summary after the page has visibly settled.
