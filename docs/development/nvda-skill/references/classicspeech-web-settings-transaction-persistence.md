# ClassicSpeech Web / Browse Mode transaction persistence hardening

Use this reference when changing the Web / Browse Mode dialog’s native-section or Page Summary persistence.

## Persistence boundary

A dialog opening must be observational: default-reading getters and transaction capture must not create `virtualBuffers`, `documentFormatting`, `annotations`, `braille`, `classicSpeech`, or `pageSummaryData`.

Only a confirmed edit/save path may create a missing target section. Native controls that write directly to a ConfigObj key (for example feature-flag combos) need their target mapping ensured immediately before their save method runs.

## Snapshot contract

For native Web/Browse config, snapshot each owned top-level section as:

- whether the section existed;
- a deep copy of the **entire raw section value**, including malformed values, unknown sibling keys, and forward-compatible data.

Restore exact original section presence and raw data. Do not restore only exposed keys: that loses malformed legacy values and unrelated native siblings.

For `classicSpeech.pageSummaryData`, snapshot:

- whether `classicSpeech` existed;
- whether `pageSummaryData` existed;
- the complete raw `pageSummaryData` value.

Restore only the Page Summary subsection so unrelated ClassicSpeech values remain intact. If an originally absent ClassicSpeech section was created solely by a cancelled edit and is empty after restoration, remove it.

## Dialog lifecycle ordering

Web dialog baseline capture must include Web/Browse, Edge notification, and raw Page Summary snapshots. During restore, restore Edge before the Page Summary snapshot so a final empty-section cleanup can remove a ClassicSpeech container that temporary Edge/Page Summary edits created. Keep compatibility only for deliberately minimal historical test fakes; production must exercise the raw snapshot route.

### Shaped-or-legacy Page Summary restore

Do **not** branch restore on bare `hasattr(self, "_originalPageSummary")`. Lightweight harness fakes often create that attribute as missing-shape/`None` while still setting legacy scalars (`_originalNotifyWhenPageReady`, message, mode, types). Prefer:

```python
page_summary = getattr(self, "_originalPageSummary", None)
if hasattr(page_summary, "get") and "hasPageSummaryData" in page_summary:
    restore_page_summary_state(page_summary)
else:
    # legacy fakes / partial baselines
    set_included_element_types(...)
    set_include_document_title(...)
    set_page_load_summary_mode(...)
    set_notify_when_page_ready(...)
    set_page_ready_message(...)
```

Bare hasattr plus empty attributes skips restore and leaves live Apply edits sticky across Close.

### Combined-save host section ensuring

If `_saveTransaction` writes braille/native host keys and those sections are absent in the stub/config mix, ensure the section before assignment (for example `if not hasattr(config.conf.get("braille"), "get"): config.conf["braille"] = {}`). An early host-section `KeyError` aborts before later ClassicSpeech Page Ready keys are saved and looks like a page-summary transaction bug.

When merging a feature branch that introduces `SettingsDialogTransactionMixin`, keep the mixin/API from the feature and re-inject the presence/raw page-summary helpers from main. Preserve any destroy-after-OK guard (`_closeAfterOK` or equivalent) so OK acceptance is not rolled back by the subsequent `EVT_CLOSE`.

## TDD regression matrix

Add RED tests before implementation for:

1. getters/capture against absent sections (no materialization);
2. legacy/malformed/unknown raw section values restored exactly;
3. deliberately empty persisted lists preserved as intentional values;
4. absent Page Summary data removed again on Cancel/Close while unrelated ClassicSpeech values survive;
5. Apply rebases the raw baseline; later live edits roll back to it on Cancel/Close;
6. a modeled persistence reload: serialize the config state, reconstruct a fresh config object/plugin import, then read every persisted Web/Browse, Page Summary, and Edge value through public getters.
7. Close restore through both shaped raw page-summary snapshots and legacy scalar-only fakes.
8. Apply/live-preview when the native `braille` section is initially absent.

Test fixtures that directly mutate persisted data must explicitly build a writable fixture with setters or direct fixture construction. Never rely on a getter to materialize config data; doing so masks the regression under test. After getters stop materializing sections, seed `profiles[0]["classicSpeech"] = {"pageSummaryData": {}}` (or equivalent) before in-place raw mutations.

## Focused gates

```sh
python tests/classic_speech_web_settings_harness.py
python tests/classic_speech_web_summary_harness.py
python tests/classic_speech_edge_notifications_harness.py
python tests/classic_speech_settings_transactions_harness.py
python -m py_compile _speech_core/settings/web_formatting_config.py _speech_core/settings/web_summary_config.py _speech_core/settings/web_settings_dialog.py
git diff --check
```

Then run all `tests/*harness.py` before committing. Live NVDA validation remains separate from harness proof.
