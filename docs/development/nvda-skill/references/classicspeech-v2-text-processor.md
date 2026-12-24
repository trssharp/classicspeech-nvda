# ClassicSpeech v2 text processor notes

Use when planning or implementing ClassicSpeech v2 text-processing features from `v2/v01/text.txt` / JAWS Text Processing comparisons.

## Scope decisions from v2 planning

- Keep v2 text processing small and low blast-radius: literal spoken text transformations only.
- Do not fold number/date/currency handling into the text processor. Put that in a future `processors/numbers.py` / number-date processor.
- Do not fold web annotations into text processing. Suggested, inserted, deleted, marked/highlighted, strikethrough, comments, and live-region behavior belong to future document/web processors.
- Do not touch voice/language behavior in v2. Language detection, dialect switching, RTL/language behavior, and voice-profile language options are v3 voice-profile territory.
- Current ClassicSpeech core UI/object processing is already the add-on’s heart; avoid changing it unless a specific bug requires it. User-facing UI can say “speech parts” even if internal code still says tokens.
- For native NVDA duplicates, prefer wrapping NVDA config/behavior rather than reimplementing it.

## Option map artifact

A persistent project-local mapping table exists in each v2 snapshot. For current work, use the active v2/v04 copy:

`<USER_HOME>\Documents\development\nvda development\nvda verbosity addon\v2\v04\docs\text-processing-option-map.md`

Consult it before adding text/document/web/number processing features. The v2/v04 map reflects that literal text processing and number/date/currency processing are implemented, while NVDA-native wrappers and browse/document/web specifics remain deferred.

## First text processor pattern

Initial implementation path:

- `v2/v01/_speech_core/processors/text.py`
- Integrated from `v2/v01/_speech_core/base_processor/engine.py` before literal text bypass returns.
- Config spec in `v2/v01/classicSpeech.py` under `classicSpeech.textProcessingData`.
- Tests in `v2/v01/tests/classic_speech_core_harness.py`.

Implemented features so far:

- Literal newline announcement during Say All only, guarded by `announceNewLinesDuringSayAll` and `newLineMessage`, off by default, with visible Text Processing controls: a checkbox for Say All newline announcements and an edit field for the spoken message.
- Conservative mixed-case splitting, guarded by `splitMixedCaseWords` and off by default. It currently splits lower/digit → uppercase boundaries (`SayAll` → `Say All`, `helloWorld` → `hello World`) while leaving acronym runs such as `NVDAHTTP` unchanged.
- Word-internal dash suppression, guarded by `suppressWordInternalDashes` and off by default. It only replaces dashes between letters (`sister-in-law` → `sister in law`, `read-only` → `read only`) and intentionally leaves phone/date/serial-like patterns unchanged (`1-800-444-4443`, `03-16-00`, `A-123`, `123-A`). This is the narrow ClassicSpeech equivalent of the useful part of JAWS Smart Word Reading, not full text-unit navigation.
- Alphanumeric data spelling, guarded by `spellAlphanumericData` (`off` / `spell` / `phonetic`) and off by default. In `spell` mode, plain contiguous tokens containing both letters and digits are spelled character-by-character (`123RON` → `1 2 3 R O N`, `item42` → `i t e m 4 2`). In `phonetic` mode, letters in those same mixed tokens use NATO-style names while digits remain digits (`123RON` → `1 2 3 Romeo Oscar November`). Plain numbers and punctuated number/date/time/phone-like strings remain unchanged (`123`, `03-16-00`, `2:00`, `1-800-444-4443`).
- JFW-style repeated-character handling, guarded by `repeatedCharacterMode`:
  - `native` leaves literal text unchanged.
  - `3` shortens long punctuation runs to three raw characters; this matches Tim's observed synth behavior where `---` is spoken as three dashes.
  - `4`, `5`, and `6` must not pass raw runs such as `----` / `-----` / `------` through to the synth. Some synths collapse those into counted phrases like `4 dash`, `5 dash`, or `6 dash`. Emit explicit symbol labels instead, e.g. `dash dash dash dash`, preserving non-symbol text and ignoring spaces/alphanumeric runs.
  - `all` speaks each repeated punctuation/symbol character by name for the full run, e.g. `dash dash dash dash dash dash dash dash dash dash`. It ignores spaces so it does not duplicate count mode's indentation reporting.
  - `count` reports repeated punctuation and indentation spaces as counted phrases, e.g. `6 exclamation marks`, `4 spaces`.

Guardrails:

- Only transform literal text sequences, not semantic object speech.
- For newline handling, only insert the configured message when `speech.sayAll.SayAllHandler.isRunning()` is true.
- Preserve normal caret/review line navigation unchanged unless the user has explicitly enabled a text processor option.
- For repeated-character modes above `3`, prefer explicit spoken symbol labels over raw repeated punctuation to avoid synth-side count collapsing.
- Automatic wrap notification while typing is a later hook point; do not fake it from plain speech text.
- Keep text processor features conservative, configurable, and off by default until the settings UI exists.
- Keep the text processor independently testable and well under the 1000-line file limit.

## Plugin-level literal bypass pitfall

Do not test `BaseSpeechProcessor` only. ClassicSpeech has a plugin-level `_filterSpeechSequence` guard that can return on literal review/caret text before the base processor path is reached. This caused the first mixed-case behavior to pass the core harness but fail the real `GlobalPlugin._filterSpeechSequence` harness.

When adding text-processor behavior:

1. Add direct `TextProcessor` and `BaseSpeechProcessor` tests in the small core harness.
2. Add an NVDA-master-aware behavior test that instantiates real `GlobalPlugin`, fakes an editable/document focus object, calls `plugin._filterSpeechSequence(sequence)`, and asserts the mutated sequence.
3. If the behavior should apply to literal review text, ensure the plugin literal-review bypass calls the narrow text processor before returning, while still bypassing semantic classification.

## ClassicSpeech list-item state placement pitfall

When implementing or reviewing **List item state reporting** in ClassicSpeech v2, do not treat the before/after setting as relative to the whole merged announcement or as a generic token-editor replacement. Windows Explorer/list-view speech commonly arrives in two chunks:

```text
['Items View', 'list']
['DSpeech', 'not selected', '1 of 14']
```

After ClassicSpeech merges container and item speech, selected/not-selected should stay adjacent to the actual item text/value, while preserving the container name/role prefix:

- `Before item` -> `Items View list view not selected DSpeech 1 of 14`
- `After item` -> `Items View list view DSpeech not selected 1 of 14`

Do not move `not selected` before the container/role (`not selected Items View list view ...`), and do not leave After item as container/role/state/value (`Items View list view not selected DSpeech ...`). This is a narrow list-view semantic exception to token-editor ordering. Implement it in the semantic cleanup/list-item state path with targeted harness coverage for both before and after modes.

Implementation pitfalls learned from the v2/v04 iteration:

- If a state token uses the same formatter `orderIndex` as the value token, Python's stable sort preserves the native input order. Since NVDA may supply `not selected` before the value, **After item** needs an order index after value, not tied with value.
- Verify with the live `v2/v04/log.txt` examples when Tim says he changed both settings; settings UI announcements alone do not prove runtime state placement.
- Combo-box live apply can miss keyboard/screen-reader selection changes if only `wx.EVT_COMBOBOX` is bound. For live settings where Tim tests changes immediately, bind `wx.EVT_TEXT` as well as `wx.EVT_COMBOBOX`.

## Verification commands

From project root `<USER_HOME>\Documents\development\nvda development\nvda verbosity addon`:

```sh
python -m py_compile v2/v04/classicSpeech.py v2/v04/_speech_core/*.py v2/v04/_speech_core/processors/*.py v2/v04/_speech_core/settings/*.py v2/v04/_speech_core/base_processor/*.py v2/v04/tests/*.py
python v2/v04/tests/classic_speech_core_harness.py
python v2/v04/tests/classic_speech_nvda_master_harness.py
```

Also check line counts for touched files; Tim wants code files under 1000 lines.
