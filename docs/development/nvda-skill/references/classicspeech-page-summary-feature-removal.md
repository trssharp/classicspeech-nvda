# ClassicSpeech Page Summary feature removal

Use this note when removing a Page Summary option while retaining manual and automatic count reporting.

## Required retained behavior

- Keep manual `NVDA+Shift+U` output count-only through `build_summary(document, get_included_element_types())`.
- Keep opt-in automatic reporting, its ready/current-document checks, deduplication, retry bound, and cancellation behavior unchanged.
- Preserve the Page Summary checklist and automatic-report checkbox; remove only the redundant title feature.

## Remove all title surfaces together

1. Delete `includeDocumentTitle` from `pageSummaryData` schema.
2. Delete title constants, getters/setters, and title-specific boolean-normalizer naming; retain a generic strict explicit-boolean normalizer for automatic reporting.
3. Delete title formatter and title/root-object integration. The plugin must not read `rootNVDAObject.name` for Page Summary.
4. Remove the Title checkbox, imports, dialog snapshot fields, live apply wiring, Apply baseline refresh, Cancel, and close restoration.
5. Update plans/docs so they explicitly describe count-only manual and automatic output and leave native Browse Mode title/page-load speech untouched.

## Harness-first regression coverage

Before production edits, add focused assertions that:

- `includeDocumentTitle` is absent from config schema;
- title helper/formatter/plugin integration symbols are absent;
- the settings-dialog source has no title checkbox or title transaction plumbing;
- manual and automatic summaries remain count-only even if a fake document exposes a root name;
- automatic-report config/UI behavior and selected category counts still work.

Then delete—not merely skip or rename—old title tests and fixtures. Dormant `obsolete` tests leave stale imports and expectations behind and undermine the removal proof.

## Gates

Run the focused Web Summary and Web Settings harnesses after removal, then compile changed runtime and harness files, run the repository harness suite, `git diff --check`, and inspect a title-symbol search that excludes intentional negative assertions in tests.
