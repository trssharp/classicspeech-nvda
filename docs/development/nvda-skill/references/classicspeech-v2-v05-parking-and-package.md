# ClassicSpeech v2/v05 parking and package notes

Use when Tim asks whether ClassicSpeech v2 should be parked, asks for the version/feature breakdown after `spec0707`, or asks to package a v2/v05 release candidate.

## v2/v05 release stance

After the v2/v05 pass, treat v2 as parkable unless Tim reports a live install regression:

- v2/v04 completed the spec0707 list/item state and edit-combo targets.
- v2/v05 added the missed ordinal-number support and fixed Insert+Tab / hook-boundary cleanup.
- Do not start document/proofing, web semantics, voice/language profiles, native object-token replacement, or international number/date/currency expansion inside v2.
- If a bug appears after parking, either fix narrowly in `v2/v05` or make a tiny `v2/v06` patch folder; do not use a bugfix as permission for new v2 feature expansion.

## Spec version breakdown

The source-backed working breakdown is:

- v2.x: ClassicSpeech core — speech shaping, text processor, number/date/currency/ordinal processor, list/item state, edit combo, hook-boundary cleanup, docs, changelog, package.
- v3.x: voice/language research and prototype work — start from `v2/v03`, establish NVDA-native language behavior and synth support before any intervention; synth/voice switching is high risk because it can introduce lag, queue weirdness, or driver instability.
- v3/v01–v3/v02: separate, parked native NVDA settings-wrapper experiments; preserve them as RC history, not as the v3 voice/language baseline.
- v5.x: web/browse-mode processor — virtual buffer summaries, loading messages, browse cleanup, web semantics; likely touches deep NVDA browse-mode behavior.
- v6.x: native object-token pipeline exploration — research-first because replacing the speech-sequence pipeline risks broad regressions.

## v05 feature delta to include in docs/changelog

When producing v05 docs or packages, make sure the packaged changelog/status mentions:

- `Ordinal processing` in Number Processing.
  - default: `NVDA native`.
  - opt-in mode: `Ordinals as words`.
  - handles standalone valid forms such as `1st`, `22nd`, `101st`.
  - preserves embedded, invalid, leading-zero, hyphen-adjacent, slash-adjacent, and suffix-mismatched forms.
- Insert+Tab query output synthesizes `not checked` for unchecked checkboxes when NVDA exposes no checked/halfchecked state.
- With the ClassicSpeech speech hook disabled, Insert+Tab/NVDA+Tab delegates to NVDA native report-current-focus instead of ClassicSpeech query formatting.
- Native shortcut-speaker bypass arms only while the ClassicSpeech speech hook is registered.

## v05 package workflow

The v04 helper script can be adapted, but do not blindly package v05 with v04-only docs/checks.

Required v05 archive entries:

- `manifest.ini` at archive root.
- `globalPlugins/classicSpeech.py`.
- `globalPlugins/_speech_core/__init__.py`.
- `globalPlugins/_speech_core/processors/numbers.py`.
- `globalPlugins/_speech_core/settings/number_processing_panel.py`.
- `globalPlugins/_speech_core/settings/advanced_panel.py`.
- `globalPlugins/_speech_core/base_processor/object_tokens.py`.
- `docs/CHANGELOG-v2.md`.
- `docs/v2-v05-start.md`.

Before the final archive, verify `docs/CHANGELOG-v2.md` has a `v2/v05 preview` section. In the v05 packaging pass, this was the quality catch found after the first archive build: the archive was valid, but the changelog still said it covered only v2/v01 to v2/v04. Patch docs first, then rebuild and regenerate the sidecar SHA.

Forbidden package content remains:

- `__pycache__`, `.pyc`, `.pyo`.
- `tests/`.
- `backups/`.
- `log.txt`.
- `feedback.docx`.

Keep SHA-256 in a sidecar `.sha256`; do not embed the exact hash inside packaged docs because that creates a circular hash.

## v05 verification gate

Expected full v05 static gate after the ordinal and hook-boundary pass:

- 35 text processor tests OK.
- 36 number/date/currency/ordinal tests OK.
- 27 core tests OK.
- 33 NVDA-master/startup/config/filter tests OK.
- 9 feedback cleanup/hook-boundary tests OK.

Line-count watch from the session: adding hook-boundary regressions pushed `classic_speech_nvda_master_harness.py` over Tim's 1000-line preference. Move focused feedback/hook-boundary tests into `classic_speech_feedback_cleanup_harness.py` instead of letting the master harness grow indefinitely.

## Parking step

If Tim says v2 feels solid, recommend a small parking step:

1. Write or update a v2 parked/final status note.
2. Mark `v2/v05` as the current completed v2 RC.
3. Keep the generated `ClassicSpeech-2.0-preview-v05.nvda-addon` and sidecar SHA under `release-candidate/`.
4. Start the next feature in a new v3 folder, not inside v2.
