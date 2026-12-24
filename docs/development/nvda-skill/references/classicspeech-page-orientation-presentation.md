# Browse Mode Page Orientation Presentation Boundary

Use before attempting to replace NVDA's initial Browse Mode title/root-document and first-line speech with a concise ClassicSpeech-owned orientation summary.

## Tim's delivery constraint

Keep this a normal, opt-in ClassicSpeech add-on feature. NVDA source may be updated and inspected as a read-only reference, but do **not** create, build, install, or recommend a forked/custom NVDA build unless Tim explicitly changes this decision.

## Verified NVDA source map

Both browser families eventually use the shared:

`browseMode.BrowseModeDocumentTreeInterceptor.event_treeInterceptor_gainFocus`.

- Firefox: `NVDAObjects.IAccessible.mozilla.Document` selects `virtualBuffers.gecko_ia2.Gecko_ia2` for non-editable documents.
- Current Chromium source: `NVDAObjects.IAccessible.chromium.Document` selects `ChromeVBuf`, subject to its Busy-state virtual-buffer eligibility flag. Do not assume a generic UIA-only path; verify the released runtime NVDA/browser backend.
- `VirtualBuffer.event_documentLoadComplete` may call the same shared initial-focus method when early focus arrived before the buffer was ready.
- At first entry in Browse Mode, the nested `event_gainFocus` call returns for the root document without independently emitting root-document speech. The explicit later presentation block owns the title/root and initial-line output.

## Shared handler boundary

Preserve these native operations exactly:

1. focus-event handling;
2. initial Browse Mode selection/caret placement;
3. document-identifier bookkeeping;
4. the native `virtualBuffers.autoSayAllOnPageLoad` decision;
5. final pass-through reporting and braille focus handling.

Replace only the explicit root-document/title + first-line / preselected-text presentation block. A final `filter_speechSequence` text filter is unsafe because it has no event/document provenance and can suppress unrelated title, focus, document, or line speech.

## Established product contract

ClassicSpeech already exposes NVDA's native **Automatic Say All on page load** checkbox in Web / Browse Mode Settings. Do not add or synchronize a duplicate ClassicSpeech setting.

| Page Orientation | Native Auto Say All | Required result |
| --- | --- | --- |
| Off | Off | Native title/root + first line. |
| Off | On | Native title/root + Say All. |
| On | Off | ClassicSpeech ready-page summary only. |
| On | On | ClassicSpeech ready-page summary, then native Say All from the already-initialized caret. |

When Page Orientation is enabled, it is the only automatic-summary path for that load cycle; suppress the older deferred automatic-summary callback to prevent duplicate counts. The manual `NVDA+Shift+U` summary remains available.

## Page-load policy UI and migration

Do not expose the legacy delayed summary and Orientation as independent checkboxes: that permits redundant or ambiguous combinations. Use one accessible **Page-load summary** choice:

1. `NVDA native, no summary`;
2. `Summary after page is ready` (the existing released delayed behavior);
3. `Replace initial page speech with summary` (Orientation).

Persist one mode value, rather than two booleans. On first read, migrate an old enabled `automaticReportOnPageLoad` value to `afterReady`; retain the old boolean only as a coherent compatibility value for older readers/downgrades. Apply/Cancel must snapshot and restore the one selected mode. Manual `NVDA+Shift+U` remains independent.

## Runtime-wrapper safety contract

A private runtime wrapper is permitted only after explicit feature approval and must:

1. target the shared `BrowseModeDocumentTreeInterceptor.event_treeInterceptor_gainFocus` **after** source evidence proves backend-specific virtual-buffer selection has converged there. Do not impose a browser-name allowlist merely because Firefox and Chromium use different backends; scope the wrapper by current focused tree interceptor, ready buffer, first entry, and Browse Mode instead;
2. keep the runtime integration outside `_speech_core` when that package is protected by the no-document-processor guard. It is a page-entry integration, not a generic document text processor;
3. version-guard the target method signature and fail closed to the untouched native method on uncertainty;
4. preserve all native setup before replacing presentation, and preserve final pass-through/braille handling afterward;
5. calculate/queue the summary before invoking Say All, proving Say All cannot cancel it;
6. revalidate current focused document identity and `isReady`; reject focus mode, stale, non-current, or non-ready buffers;
7. restore each original method by wrapper identity during `terminate`, including add-on reload;
8. retain native behavior byte-for-byte when the selected mode is native.

## Required tests and live evidence

- Harness: native-mode pass-through; shared ready-buffer summary-only; summary then Say All ordering; summary failure fallback; duplicate-summary prevention; stale/non-ready/focus-mode fallback; configuration migration and Apply/Cancel restoration; plugin unload/reload restoration.
- Ensure the new `*harness.py` is included by the repository's actual CI discovery rule (prefer the existing `tests/*harness.py` glob over a duplicate manual list).
- Live, after automated gates and explicit deployment approval: Firefox and Chromium address-bar navigation, links, reloads, and interrupted loads; native Auto Say All on/off; verify focus identity, virtual-buffer state, Browse Mode caret/selection, speech order, and no duplicate summary.
