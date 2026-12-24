# ClassicSpeech Firefox page-load chatter boundary

Use this after live testing shows Firefox speaks repeated `busy` / `document busy` output before an automatic Page Summary.

## Provenance

This chatter is native NVDA Gecko/IA2 focus, state-change, and Browse Mode reporting — not the ClassicSpeech automatic Page Summary.

- Firefox readonly documents select `virtualBuffers.gecko_ia2.Gecko_ia2` without Chromium's Busy-state eligibility gate: `source/NVDAObjects/IAccessible/mozilla.py`, `Document._get_treeInterceptorClass`.
- Firefox IA2 `IA2_EVENT_DOCUMENT_LOAD_COMPLETE` maps to NVDA `documentLoadComplete`: `source/IAccessibleHandler/internalWinEventHandler.py`.
- `State.BUSY` maps to ordinary spoken `busy`.
- Focus output flows through `NVDAObject.event_gainFocus()` → `reportFocus()` → `speech.speakObject(...)`; state transitions for the focus or a focus ancestor speak their changed state.
- Even with `virtualBuffers.autoSayAllOnPageLoad=False`, Browse Mode's `event_treeInterceptor_gainFocus()` speaks the root document object (name/title, role, states) and initial caret line. Disabling Auto Say All does **not** turn off title/document/busy reporting.

Chromium may be quieter because it has a separate Busy-buffer gate in `source/NVDAObjects/IAccessible/chromium.py`; do not generalize a Firefox observation to every Chromium/UIA configuration.

## Hard safety boundary

Do **not** suppress this from a ClassicSpeech global-plugin handler by withholding `nextHandler()`. Downstream native handlers establish the virtual buffer, Browse Mode focus/caret, native reporting, and Say All behavior.

Do **not** filter literal final speech text such as `busy`, `document`, or a title in `filter_speechSequence`. The filter receives no event/object/reason/backend provenance and could remove legitimate focus, review, Say All, or real Busy feedback. ClassicSpeech deliberately leaves Browse Mode speech outside this filter's scope.

## Correct next step: diagnostics first

If Tim wants this tamed, first add an opt-in, debug-gated observation pass only. It must call `nextHandler()` exactly once and must not speak, filter, or change focus/caret/selection.

Capture per event (`gainFocus`, `stateChange`, `documentLoadComplete`):

- monotonic timestamp and event name;
- app module/object class, role, name, Busy state;
- whether object is focus or a focus ancestor;
- tree-interceptor class/identity and `isReady`/`isLoading`/`VBufHandle` identity;
- backend identity (Gecko/Chromium/no buffer).

Run Firefox new-tab, reload, and navigate-while-loading, then equivalent Edge actions, with Auto Say All off and on. Confirm one automatic summary per ready current document and no changes to manual summary, focus/caret, or Say All. Consider suppression only if diagnostics identify one stable, Firefox-specific, truly redundant native source with a provenance-aware NVDA seam.

## Implemented-probe lessons

For a ClassicSpeech Phase-1 probe, use the existing `debugLogging` preference only; add no setting, config key, or UI. Gate **before** building a record so diagnostics-off performs no inspection-sensitive work.

- Add a private, synchronous snapshot helper and a separate logger. The helper returns a JSON-serializable record; it must never retain the event object, focus, root, or virtual-buffer reference.
- Emit exactly one compact, stable JSON record per observed event, with `time.monotonic()` (not wall-clock time), sorted state names, opaque `id(...)` identities, qualified class names, backend classification, focus/root relation, `VBufHandle` identity, `isLoading`/`isReady`/`passThrough`, and cached/current state symmetric difference.
- Treat `strict_candidate` as a **log label only**. It may be true only for `stateChange`, Gecko, current focus identical to root, loading and not ready, Browse Mode, a present state cache, and exactly the `BUSY` delta. Never branch speech or dispatch behavior on it.
- Redact `name` unconditionally as `"<redacted>"`; do not log titles, URLs, document text, credentials, or page content. App name, class names, enum names, booleans, and opaque identities are sufficient provenance.
- Catch lookup/logging failures inside the diagnostic path and return a partial fail-closed record (`strict_candidate=False`). Diagnostics must never interrupt the native event path.
- In every GlobalPlugin observer, call `nextHandler()` exactly once and first. Then, only when debug logging is enabled, call the logger. Retain the pre-existing automatic-summary work and ordering otherwise.
- When a per-feature debug gate is enabled but NVDA commonly runs at INFO level, emit the gated diagnostic via `log.info`, not `log.debug`; otherwise its records are absent despite the preference being checked.

Harness coverage should prove: the full record shape; root-focused Gecko Busy-only candidate classification; focus-ancestor and compound-state non-candidates; debug-off silence; one structured redacted **info** record when enabled; stale/dead lookup fail-closed behavior; post-`nextHandler` ordering for all three events; and no mutation of focus, virtual-buffer handle, speech-filter callbacks, speech cache, UI messages, or automatic-summary scheduling/deduplication.

## Live result: do not implement the Busy-only suppression yet

The 2026-07-21 Firefox/Edge diagnostic run recorded native Firefox Busy chatter but **no** strict candidates. In the Firefox records:

- the focused Gecko root was Busy while loading, but had no usable prior speech-state cache;
- later Busy-only deltas occurred after the buffer was ready and the root was a focus ancestor, not the focus;
- Edge/Chromium records remained non-candidates and quieter.

Therefore a root-focused, load-time, cached Busy-only `Document.event_stateChange` suppression is not justified by this evidence. Preserve all Busy speech behavior. The next research target is duplicate native Firefox focus/document reporting, which may explain the repeated `document busy` sequences; keep that distinct from any generic Busy-state filtering.

## Gecko root disconnection and duplicate-report result

A second Firefox title/document report is not necessarily an NVDA duplicate. Correlate the focused log timeline before considering any deduplication:

1. `virtualBuffers.gecko_ia2.Gecko_ia2.__contains__` can receive `CO_E_OBJNOTCONNECTED` from the Firefox root IA2 COM proxy.
2. The old root is then defunct; `isAlive` fails and NVDA terminates the old tree interceptor.
3. NVDA creates a different Gecko root/buffer and reports it normally, including a new title/document/state sequence.

Do **not** retry a disconnected root, keep a dead Gecko buffer alive briefly, or deduplicate based on elapsed time, title, URL, or final speech text. Firefox may reuse document IDs after teardown; NVDA's fail-closed liveness checks protect against malformed virtual-buffer trees, hangs, and crashes.

The upstream lifecycle limitation is Firefox not reliably exposing document destruction before the root becomes unusable (Mozilla bug 1817349). A future Gecko-only report gate is only defensible with authoritative root destruction or document-generation provenance. Until then, classify repeated reports by root identity, VBuf-handle identity, load generation, and caller path; preserve all native reporting when roots/buffers differ.

## Limited initial-focus Busy presentation experiment

If Tim accepts a deliberately partial option, an NVDA-core **default-disabled** Firefox/Gecko feature may omit only `State.BUSY` from the *presentation copy* of a strict direct native `mozilla.Document.reportFocus` call. The true state set and speech-property cache must remain complete; title/name, document role, every non-Busy state, braille, vision, caret setup, and event propagation remain native.

This cannot cover the normal post-ready Browse Mode root report, duplicate root recreation, later state-change Busy speech, or the outer-frame `Mozilla Firefox, busy` report. Do not promise full Firefox chatter suppression. The experiment needs an explicit Gecko-root/focused-object/loading/unready/Browse-Mode predicate, an Advanced experimental feature flag defaulting to disabled, and focused cache-integrity plus Firefox live tests.
