# ClassicSpeech raw speech-history capture

## Contract

ClassicSpeech speech history and F12 clipboard copy must retain the raw string content received at the `filter_speechSequence` hook boundary, before ClassicSpeech text, number, token, or verbosity transformations. Processing may change what the synthesizer receives, but it must not change what history copies.

Example:

- Raw hook input: `2026`
- Processed/spoken output: `two thousand twenty six`
- History/F12 clipboard text: `2026`

Use **raw input text** for this contract. Avoid the ambiguous phrase “preprocessed text.”

## Pipeline lesson

The diagnostic `filter input` log is emitted before `_apply_text_processing`, so it already observes the correct source. The history recorder can nevertheless be wrong if it receives `output` later: text processing mutates the incoming list in place, and the original strings are then unrecoverable.

Reuse the same boundary as the input diagnostic, not the serialized log message and not the debug-logging subsystem:

1. After excluding history-generated native passthrough, make a shallow snapshot such as `rawSequence = list(speechSequence)`. Strings are immutable; history flattening already ignores speech commands.
2. Continue processing a separate/current sequence for synthesis.
3. Commit the raw snapshot to history only on a path that actually emits corresponding speech.
4. Do not append eagerly at function entry: held containers, deferred fragments, suppressed structural announcements, and command-only sequences may produce no utterance.
5. If several hook inputs are intentionally merged into one emitted utterance, retain and combine their raw snapshots in the same lifecycle as the pending speech fragments.
6. Clear any pending raw snapshot whenever the associated pending speech is discarded, superseded, flushed, or canceled.
7. History replay and copy-confirmation speech must remain excluded so F12 cannot record its own `<entry> copied` announcement.

This is a two-phase model: **capture raw provenance on entry; commit it when speech is emitted**.

## Keep separate regressions separate

A history-native-passthrough marker and a generic “suppress next append” flag solve different problems. When replay/copy speech already bypasses history at the hook, a surviving suppression flag can incorrectly drop the next real announcement. That issue is independent of raw-versus-processed capture and needs its own regression.

Likewise, an existing branch named for retaining the latest history item after copy does not prove raw capture. Inspect branch tests and behavior rather than inferring scope from its name.

## Minimum regression matrix

Use the NVDA-shaped filter harness, not only `SpeechHistoryBuffer` unit tests:

1. Enable full-number processing and filter `["2026"]`.
2. Assert returned/synth output is `["two thousand twenty six"]`.
3. Assert newest history text is `2026`.
4. Invoke `copy_current()` and assert clipboard text is `2026`.
5. Assert replay/copy confirmation does not become a history item.
6. After copy, emit a different real announcement and assert it becomes newest.
7. Cover another mutating processor such as a numeric date or alphanumeric spelling mode.
8. Cover a suppressed/held input and assert it is not committed as a spoken history entry.
9. Cover a merged multi-fragment utterance and assert its raw history text preserves the corresponding raw fragments in order.

Static harness success proves sequence/history behavior outside NVDA. Final confidence about “last spoken utterance” ordering still requires a live NVDA trial with audible output and clipboard inspection.

## Verified diagnosis pattern

A deterministic probe should print all four stages separately:

- original raw value before filter invocation;
- returned or mutated synthesis sequence;
- `history.items()`;
- clipboard value after `copy_current()`.

If synthesis, history, and clipboard all show expanded words, inspect whether the filter mutated the input list before `_record_history`. Moving the existing history call without first preserving a raw snapshot will not restore the original text.
