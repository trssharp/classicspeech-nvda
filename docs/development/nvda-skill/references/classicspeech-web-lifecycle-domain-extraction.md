# ClassicSpeech Web Domain Extraction

Use this reference when reorganizing ClassicSpeech web/page behavior before adding more browser-verbosity features.

## Domain layout

Keep ownership split by responsibility:

```text
_speech_core/processors/web/
  summary.py       # pure element normalization/counts/title formatting
  page_entry.py    # opt-in Browse Mode Page Orientation wrapper
  lifecycle.py     # automatic summary and Page Ready load-cycle state
_speech_core/settings/web/
  summary_config.py
  formatting_config.py
  dialog.py
```

Do not ship a root-level `page_orientation_runtime.py`. NVDA can discover a root file in `globalPlugins` as a separate plug-in. Package `page_entry.py` only inside `_speech_core/processors/web/`, and assert both:

```text
required: globalPlugins/_speech_core/processors/web/page_entry.py
forbidden: globalPlugins/page_orientation_runtime.py
```

## Lifecycle extraction boundary

`WebPageLifecycle` must not import `classicSpeech.GlobalPlugin`. Construct it with narrow callbacks:

- `report_summary(document)` for existing manual/automatic formatting output;
- `debug_log(message)` for non-essential diagnostics.

It owns:

- current focused virtual-buffer identity checks;
- `VBufHandle`/event fallback generation markers;
- one pending callback for automatic summary plus one for Page Orientation;
- clear-before-stop cancellation;
- bounded readiness retries and configured settling delay;
- Page Ready-before-summary ordering;
- focus-change and termination cancellation;
- Page Orientation’s exclusive delayed-summary path.

`GlobalPlugin` remains the NVDA event entry point. Its event facades call `nextHandler()` exactly once **before** delegation. It retains the manual `NVDA+Shift+U` script and a thin `_report_page_orientation_for_document` facade required by `page_entry.py`.

## Regression gates

Characterize before relocation, then run after each small move:

```text
classic_speech_web_summary_harness.py
classic_speech_web_settings_harness.py
classic_speech_page_orientation_harness.py
classic_speech_edge_notifications_harness.py
classic_speech_document_settings_harness.py
classic_speech_settings_transactions_harness.py
classic_speech_packaging_harness.py
```

Add explicit coverage for collaborator ownership and native event order. Existing lifecycle cases must continue proving current-document identity, buffer replacement silence, same-document pending preservation, focus/termination cancellation, Page Ready order, Page Orientation exclusivity, and immediate manual summaries.

## Document-processor test boundary

A document-processing guard that recursively scans `_speech_core` must exclude `_speech_core/processors/web/` explicitly. `page_entry.py` legitimately mirrors NVDA’s native initial Browse Mode line presentation as a fail-closed fallback; it is an opt-in web processor, not a generic document processor. Keep the guard active for every non-web core module and keep the exclusion path-specific.
