# Practical NVDA add-on localization workflow

NVDA supplies language selection, gettext catalog loading, locale fallback, and localized manifest support. It does not generate translations for wording introduced by an add-on.

The add-on bundles static translation catalogs, which may originate from human contributions or reviewed AI-generated drafts. Translators edit `locale/<language>/LC_MESSAGES/nvda.po`; the build compiles it to `nvda.mo`. A localized `locale/<language>/manifest.ini` may translate `summary` and `description`. Nothing needs to be fetched or machine-translated at runtime.

For example:

```python
ui.message(_("Page summary is not available here."))
```

pairs with:

```po
msgid "Page summary is not available here."
msgstr "El resumen de la página no está disponible aquí."
```

When NVDA uses Spanish, it loads the Spanish add-on catalog automatically. Missing entries fall back to source English without disabling completed translations.

## NVDA core catalog boundary

The NVDA core and each add-on have separate gettext catalogs. Reuse native controls and native labels where practical. An exact shared core string may be reused only through an explicit, tested fallback; do not assume `addonHandler.initTranslation()` automatically inherits NVDA core translations, and do not apply a core translation merely because an English `msgid` happens to match under a different context. Add-on-specific labels, messages, script descriptions, confirmations, and help text require add-on catalog entries.

## Development sequence

1. Inventory every user-visible runtime, UI, script-description, manifest, and documentation string.
2. Add a tested localization boundary before bulk-wrapping strings.
3. Mark strings with `_`, `pgettext`, `ngettext`, or `npgettext` and add translator context comments.
4. Generate a deterministic POT template.
5. Accept translation contributions as PO files and review meaning, accessibility terminology, and accelerator keys; record whether review was AI-assisted or performed by a fluent human.
6. Compile MO files and assert package membership.
7. When live-language validation is in scope, test the installed package under the target NVDA UI language. For catalog-only maintenance, report live validation as outstanding rather than imposing it as an unrequested merge gate; static extraction and compilation do not prove runtime loading.

## Review and repair an existing translation contribution

1. Compare parsed PO entries against the contribution's base revision. Separate newly filled entries from changed existing translations; check source-message coverage, nonempty translations, placeholders, and contextual/plural keys. Use the repository's existing parser rather than installing a new dependency unnecessarily. Save a compact source/translation list for linguistic review instead of dumping the whole catalog into tool output.
2. Validate the submitted MO independently with Python `gettext.GNUTranslations`: compare every translated PO entry through `gettext`, `pgettext`, or the plural equivalent as appropriate. A nonempty PO and successful CI do not prove that compilation preserved context; a contextual entry compiled as a plain msgid silently falls back to English. Rebuild to scratch with the repository compiler to distinguish a bad submitted binary from a compiler defect.
3. Inventory all simultaneously available accelerator-bearing labels in the affected dialog, including its containing dialog and reusable panels. Resolve the complete collision set together, not one failed assertion at a time. An AST scan of literal `_()` calls can supply the inventory; exclude mutually exclusive panel variants deliberately. Extract unescaped ampersands and compare mnemonic characters case-insensitively. Preserve natural meaning while reallocating keys, and account separately for dynamically supplied native synthesizer controls. Merely retaining an ampersand in every translation does not establish unique keyboard access.
4. Add focused regressions before fixing the catalog and demonstrate the expected failures: PO-to-MO semantic equality, dialog-level mnemonic uniqueness, and narrowly reviewed wording where meaning was wrong. Keep whole-catalog equality generic; reserve exact translation assertions for intentionally reviewed contracts.
5. Edit only the intended PO entries, then rebuild the MO with the repository compiler. For a catalog-only repair, call `scripts.update_translations.compile_mo(po_path, mo_path)` directly rather than running extraction, which can rewrite unrelated POT content and source references. Run the focused localization harness, the broad project gate, and `git diff --check` before publishing.
6. Verify the exact CI-produced add-on, not just the local build: download its artifact, validate the SHA-256 sidecar, open the inner `.nvda-addon` ZIP, and compare the packaged MO against the corrected catalog through real gettext lookups. Filter recursive package searches with `Path.is_file()` because artifact directories may themselves end in `.nvda-addon`.
7. Report automated validation and live-language validation separately. Catalog and static mnemonic tests do not prove wx keyboard behavior or audible Spanish output. Keep a translation PR open when the authorization was to repair it rather than merge it.

## Whole-catalog linguistic audit

1. Freeze the audited commit and parse every entry using `(context, singular, plural)` as its identity. Save an inventory with source text, translation, PO location, and source-code references. Compare against the contribution's base to classify new translations separately from pre-existing ones; later repairs must not erase that provenance.
2. Run technical checks separately: source coverage, blanks, placeholder names and formatting contracts, contexts, plural forms, fuzzy flags, accelerator retention, and PO-to-MO lookup equality. Describe a clean technical result as catalog integrity, not proof of linguistic accuracy.
3. Read every source/translation pair. For larger catalogs, divide the saved inventory into disjoint bounded batches and require a per-entry verdict: acceptable, meaning error, terminology issue, optional polish, or uncertain. Do not claim a whole-catalog audit from sampled entries or from a truncated tool dump.
4. Inspect source-code behavior for ambiguous labels, negation, scope, and destructive-action confirmations. Compare established terminology against NVDA's same-language catalog, but do not treat every difference from NVDA, capitalization choice, or regional synonym as a mistranslation.
5. Reconcile the returned review records by identity in code: reject duplicates, assert exact coverage against the inventory, and inspect substantive findings yourself. Count verdicts separately for newly added and older entries. Describe percentages, if useful, as this review's classifications rather than objective language-accuracy scores.
6. Deliver an English-language assessment for Tim with representative English/current-translation/proposed-translation examples and their effect on meaning. Distinguish automated checks, AI linguistic review, fluent-human review, and live NVDA testing explicitly. An audit request alone does not authorize silently rewriting the catalog.
7. When evaluating additional languages, recommend the same staged workflow: context-aware draft, terminology comparison, technical gates, full review, and optional fluent-user feedback. Validate the target language's actual plural rules instead of copying Spanish's two-form rule. Do not generalize one language's review quality into a guarantee for every language.

## Whole-catalog audit and provisional translations

For a whole-catalog audit, enumerate every entry with stable IDs, English text, translation, context, source location, and provenance against the pre-PR catalog. Review disjoint batches into per-entry verdict files, then aggregate and assert exact ID coverage with no duplicates. Separate meaning errors, terminology consistency, and optional polish; do not turn subjective review counts into certified accuracy percentages. Validate suspected terminology against NVDA's own target-language catalog and the actual feature implementation before recommending replacements.

Tim accepts AI-assisted catalogs as provisional updates and does not speak Spanish. Do not make his personal live Spanish speech validation a mandatory gate for an explicitly approved catalog merge. Distinguish technical validation, AI linguistic review, and native-user review honestly; invite the latter without blocking the requested provisional update. Audit requests alone do not authorize automatically rewriting every stylistic suggestion.

## Translator documentation and additional-language readiness

1. Inspect the extractor, PO parser, renderer and MO compiler before writing translator instructions; accepting a language argument does not establish support for its grammar. Check both generated PO headers and compiled MO metadata, plus how many numbered plural forms survive refresh.
2. Document placeholders, contexts, dialog-wide access-key uniqueness, refresh versus compile-only commands, installed-add-on testing, and fork-and-PR submission. Distinguish interface catalogs from localized HTML manuals and verify documentation fallback. Do not equate filled entries with fluent-human certification.
3. Check fuzzy flags and translator-comment/header preservation explicitly. A custom parser that ignores comments may compile fuzzy entries as ordinary translations; do not promise standard gettext-editor behavior without testing it.
4. Re-check additional-language support before giving commands. The renderer/compiler inspected here hardcodes Spanish-compatible two-form headers and the renderer emits only two numbered forms. Merely editing a PO header cannot fix a compiler that replaces it; changing the locale code alone is insufficient.
5. Generalize in a separate test-first change before accepting languages needing other rules: preserve plural metadata and all indexed forms, reject missing or unsupported rules rather than silently substituting another language's, and test compiled gettext lookups across representative plural systems while retaining existing-language regressions. Treat this as proposed work until implemented and exercised.
6. Keep a verified release using the existing supported catalog separate from future-language enablement. Document the limitation now, but do not silently replace tested release assets with a last-minute compiler rewrite when no defect in the shipped catalog has been demonstrated.

## Scratchpad boundary

`addonHandler.initTranslation()` cannot initialize an ordinary Scratchpad module as though it were an installed add-on. Projects that use Scratchpad must keep initialization behind a narrow helper and test both installed-add-on-shaped and Scratchpad-shaped imports. Scratchpad should fail safely to English unless a deliberate, tested native-core fallback applies.
