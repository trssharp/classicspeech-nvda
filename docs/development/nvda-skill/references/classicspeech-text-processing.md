# ClassicSpeech v2 text processor notes

Use this reference when adding ClassicSpeech v2 text-processing features under `<USER_HOME>\Documents\development\nvda development\nvda verbosity addon\v2\v01`.

## Scope

The text processor is intentionally narrow: literal text in, literal text out. Do not put numeric/date/currency parsing, document/web semantics, proofing roles, or voice/language behavior here.

Current intended split:

- Text processor: mixed-case splitting, repeated-character filtering, alphanumeric spelling, tightly scoped literal newline customization.
- Numbers/dates processor: numeric/date/currency parsing and locale-like number handling.
- Document/proofing processor: spelling/grammar/proofing, comments, revisions, indentation, pages, line numbers where applicable.
- Web semantics processor: suggested/inserted/deleted/marked/highlighted/strikethrough/live-region/web roles.
- Voice/language: defer for v3 voice-profile work; do not add to v2 text processing.

## Testing rule for mixed case

Do not verify mixed-case behavior by listening to speech audio. Many synths already pronounce `SayAll` as “say all”, which masks whether ClassicSpeech performed the transformation.

Verify the internal speech sequence before the synth sees it:

- pure `TextProcessor.process_literal_sequence(...)` tests,
- `BaseSpeechProcessor.process(...)` tests for literal text bypass integration,
- real `GlobalPlugin._filterSpeechSequence(...)` tests in the NVDA-master-aware harness.

Spec examples for conservative first pass:

```text
SayAll -> Say All
helloWorld -> hello World
readOnly -> read Only
NVDAHTTP -> NVDAHTTP
URLParser -> URLParser
item2Value -> item2 Value
```

The conservative rule is lower/digit followed by uppercase. Do not split acronym-to-word boundaries such as `URLParser` until Tim explicitly chooses a broader policy.

## Plugin-level literal bypass pitfall

ClassicSpeech has both BaseSpeechProcessor-level literal bypass and plugin-level `_filterSpeechSequence` bypass logic. If a text feature passes direct processor tests but fails plugin-path tests, check whether `classicSpeech.py` returns before `self.processor.process(speechSequence)` runs.

Current safe pattern: run text processors at the `GlobalPlugin._filterSpeechSequence` speech-hook boundary before bypass decisions that protect semantic role demotion / formatter logic. This keeps editor, Say All, and command-wrapped text sequences on the same literal text transformation path while still allowing later bypasses to protect role/object rewriting.

For literal caret/review text after hook-boundary text processing:

1. clear hotkey carryover,
2. record history,
3. bypass semantic classification / role demotion / formatter rewriting.

Regression coverage should include command-wrapped editor text, not only bare strings, because real NVDA editor text may arrive with commands around the string.

## NVDA speech-pipeline interaction

For live bugs where ClassicSpeech transforms text internally but the spoken result still sounds native, also consult `references/classicspeech-nvda-speech-pipeline-text-processing.md`. NVDA applies `filter_speechSequence` before its final `speech.processText()` symbol expansion, and blank/whitespace lines may already arrive at the filter as `"blank"`.

## Settings UI pattern

Backend text-processing config belongs under the base ClassicSpeech config section:

```python
config.conf.profiles[0]["classicSpeech"]["textProcessingData"]
```

ClassicSpeech registers `classicSpeech` as base-only, so runtime processors and settings helpers should prefer `profiles[0]` with a fallback to `config.conf` for harnesses/older shapes. Do not read text-processing settings only through the layered `config.conf["classicSpeech"]` view; that caused live mode mismatches such as stored `count` but runtime `3`.

The Text Processing panel is the user-facing home for these options:

```text
v2/v01/_speech_core/settings/text_processing_panel.py
```

When adding a backend text option, either add the UI control in the same pass or keep the option off by default until UI exists. Add harness coverage for:

- config spec default,
- settings helper getter/setter,
- panel import and category registration,
- pure text behavior,
- BaseSpeechProcessor literal path when relevant,
- GlobalPlugin filter path for integration-sensitive behavior.

## NVDA document-formatting indentation finding

NVDA's line indentation reporting is a promising earlier path for spaces/tabs because it operates at `TextInfo` level before blank lines become `"blank"` in the speech hook. See `v2/v01/docs/document-formatting-indentation-investigation.md`.

Key points:

- `speech.splitTextIndentation()` is whitespace-only (`[^\S\r\n\f\v]`) and does not directly count repeated non-space punctuation.
- `speech.getIndentationSpeech()` can report counts like `4 spaces` from raw line indentation.
- `reportParagraphIndentation` reports provider format attributes (`left-indent`, `first-line-indent`, etc.), not raw repeated text.
- Prefer a future document/indentation processor that probes `TextInfo` and respects/wraps native `documentFormatting.reportLineIndentation` rather than monkey-patching NVDA core functions.

## Current v2 option status

- `splitMixedCaseWords`: UI-backed in Text Processing panel, default false, harness-covered.
- `repeatedCharacterMode`: UI-backed combo in Text Processing panel, default `3`, harness-covered. Choices: `native` (NVDA native / ClassicSpeech off), `3`, `4`, `5`, `6`, `all`, `count`.
  - Numeric modes `3`/`4`/`5`/`6` shorten repeated punctuation/symbol runs to that length and intentionally do not report spaces.
  - `all` keeps all repeated punctuation/symbol characters and intentionally does not report spaces.
  - `count` reports repeated punctuation/symbol runs as count labels, including spaces (for indentation/programming use), e.g. four leading spaces becomes `4 spaces`.
  - Repeated letters and numbers must be ignored in every repeated-character mode; classic screen readers used this feature for common punctuation, not words like `letter` or numbers like `1000`.
- Legacy `filterRepeatedCharacters` and `repeatedCharacterLimit` may remain in config spec temporarily for compatibility with the brief checkbox/text-field experiment, but new UI/code should use `repeatedCharacterMode`.
- `announceNewLinesDuringSayAll`: backend/test-backed, default false. Do not surface broadly until Say All/newline behavior is intentionally scoped and testable.
