# Restoring ClassicSpeech Page Summary title inclusion

Use when reintroducing the opt-in Page Summary document-title option after a count-only release.

## Source recovery

- Find the prior implementation in the active repository history with `git log -S'includeDocumentTitle' -- <relevant files>`.
- Restore the established boundaries, rather than inventing a new quick-navigation type:
  - `includeDocumentTitle` is a fail-closed boolean in `pageSummaryData`, default `False`.
  - The Web / Browse Mode dialog exposes a `Title` checkbox immediately above `Page Summary choices`.
  - Apply snapshots the choice; Cancel and close restore it.
  - Manual, deferred, and Page Orientation summary output must use one shared reporting helper.
- When restoring into a newer Page-load summary UI, retain its mutually exclusive mode list; do not revive the retired automatic-summary checkbox.

## Presentation contract

- Speak the title naturally before counts: `Example page. 1 heading, 2 links.`
- Never prepend the literal label `Title:`.
- Normalize title whitespace, preserve existing terminal `.`, `!`, `?`, or `…`, and leave the count-only result unchanged for blank/non-string/unavailable titles.
- Read `rootNVDAObject.name` best-effort only. Missing/raising title properties must log at debug level and retain the summary; they must not move focus or affect quick-navigation counting.

## Firefox coexistence

A Gecko title sequence may arrive separately from Page Orientation’s summary. Including a title in ClassicSpeech can therefore temporarily duplicate Firefox output. Treat that as an event-provenance investigation; never suppress it with a global speech-text filter. Chromium/Edge may not emit the separate title path.

## Verification

Add or retain regressions for the default-off config, explicit true/false string normalization, Apply/Cancel, natural no-prefix punctuation, missing/raising root-name fallback, manual output, deferred output, and Orientation output. Run focused Page Summary, Web Settings, Page Orientation, and NVDA-master harnesses, then the full gate before scratchpad deployment.
