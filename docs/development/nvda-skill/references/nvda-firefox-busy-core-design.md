# NVDA-core Firefox Busy page-load speech: narrow design boundary

Use this for a source-backed proposal or implementation of Firefox page-load Busy-speech reduction in NVDA core. This is **not** a ClassicSpeech/add-on speech-filter task.

## Verified source path (NVDA master examined at `0e9ea2c2c`)

- Firefox readonly documents use `virtualBuffers.gecko_ia2.Gecko_ia2`: `source/NVDAObjects/IAccessible/mozilla.py`, `Document._get_treeInterceptorClass`.
- `EVENT_OBJECT_STATECHANGE` becomes NVDA `stateChange`, but the event mapping has no changed-state payload: `source/IAccessibleHandler/internalWinEventHandler.py`.
- Ordinary state-change speech is terminally produced by `NVDAObject.event_stateChange()` through `speech.speakObjectProperties(..., states=True, reason=CHANGE)` and also updates braille and vision: `source/NVDAObjects/__init__.py`.
- While `VirtualBuffer.isLoading` is true, `VirtualBuffer.isReady` is false. `eventHandler._EventExecuter` does not dispatch tree-interceptor handlers until ready unless they declare `ignoreIsReady`: `source/virtualBuffers/__init__.py`, `source/eventHandler.py`.
- Thus, changing only `Gecko_ia2.event_stateChange` does not reach the initial loading-period state events. The applicable Firefox-specific terminal seam is `NVDAObjects.IAccessible.mozilla.Document.event_stateChange`.
- Initial Browse Mode focus/title, initial caret, and optional Say All are handled separately by `BrowseModeDocumentTreeInterceptor.event_treeInterceptor_gainFocus`; do not alter this flow.

## Safe scope

Use a new disabled-by-default `BoolFlag` in `[virtualBuffers]`, exposed in Advanced Settings > Virtual Buffers using `nvdaControls.FeatureFlagCombo`, not a stable Browse Mode setting. Feature flags provide Default / Enabled / Disabled choices and are appropriate for early, backend-specific behavior. Follow `projectDocs/dev/featureFlags.md` and `projectDocs/dev/userGuideStandards.md`.

Suggested configuration key:

```ini
suppressGeckoBusyStateChangesDuringLoad = featureFlag(optionsEnum="BoolFlag", behaviorOfDefault="disabled")
```

## Fail-closed suppression predicate

The Gecko buffer should expose a narrowly named predicate callable from the Mozilla Document override. It may return true only if all conditions hold:

1. The feature flag is enabled.
2. The tree interceptor is a Gecko buffer, is loading, and is in Browse Mode (`not passThrough`).
3. The event object equals both the buffer root document and NVDA's current focus object.
4. The object has a prior `_speakObjectPropertiesCache["states"]` value.
5. The symmetric difference between cached and current states is exactly `{controlTypes.State.BUSY}`.

Missing cache, changed states beyond Busy, non-root/focus objects, buffer-ready events, focus mode, Chromium, and all other backends must delegate to native behavior.

When suppressing, do not bypass event dispatch or withhold `nextHandler`. At the terminal Mozilla document event implementation, update the state cache with `speech.speakObjectProperties(..., states=True, reason=OutputReason.ONLYCACHE)`, preserve the base braille and vision updates, and omit only the Busy-state speech. This is a private-core implementation detail, not a public add-on API.

The approach intentionally leaves Busy information contained in the initial focus report intact; removing that would change title/document focus reporting rather than only redundant state-change chatter.

## Mandatory diagnostics and tests

Before enabling behavior, collect debug-only evidence for Firefox new tab, reload, and navigation while loading. For each relevant event record timestamp, root/focus identity, Gecko buffer identity, `isLoading`, `isReady`, `passThrough`, cached/current states, and the state-set difference. Test the same actions in Chromium/Edge and Auto Say All on/off.

Do not proceed if the repeated output is focus speech rather than a Busy-only state-change event, if state deltas include meaningful additional states, or if cache identity is unstable.

TDD coverage should include: default delegation; Busy-only focused Gecko-root suppression while loading; cache/braille/vision preservation; cache-missing fallback; Busy-plus-other-state fallback; non-Busy fallback; ready/focus-mode/nonfocused fallback; Chromium unaffected; and untouched initial focus/caret/Say All behavior.
