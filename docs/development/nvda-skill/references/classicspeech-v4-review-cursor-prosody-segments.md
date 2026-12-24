# ClassicSpeech v4 Review Cursor prosody segments

Use this reference when extending or debugging the **Review and object navigation** Voice Profile route in `v4/v01`.

## Source boundaries

Do not infer Review origin from text shape alone. Preserve these distinct paths:

- **Navigator-object scripts** are gated by the General Settings **Object navigation processing** checkbox.
- **Review Cursor reading scripts** use the Review profile independently of that object-navigation gate.
- **System-caret commands** are not Review Cursor. For example, NVDA `script_reportCurrentLine` reports the application cursor line and should retain native/caret behavior.
- Ordinary caret, typing, Say All, and virtual-buffer/Discord-like speech must not receive Review prosody merely because they are literal-looking sequences.

Inspect NVDA master `source/globalCommands.py` to classify scripts. Typical Review Cursor readers are named `script_review_*` (line, word, character, page, top/bottom, selection). Test the installed NVDA behavior with ClassicSpeech diagnostics; the active script can differ from a gesture the user believes they invoked.

## Native-sequence rule

For a recognized Review Cursor script, keep the native NVDA sequence intact:

- no tokenization;
- no text filtering, ordering, or rewriting;
- preserve `LangChangeCommand`, `CharacterModeCommand`, native temporary capital-letter pitch commands, and terminal/index commands;
- inject only sequence-safe Review `RateCommand` / `PitchCommand` / `VolumeCommand` plus default resets.

Route it at the speech-hook boundary **before** literal-shape classification. Review spelling and character output often contains command-bearing sequences and will not match a simple literal-text guard.

## Critical `EndUtteranceCommand` rule

NVDA splits spelling/review speech at every `EndUtteranceCommand`. A single profile begin command before the first character only affects the first synth utterance.

Wrap each segment separately:

```text
prefix commands → profile begin → spoken text → profile reset → EndUtteranceCommand
```

Repeat for every segment with spoken text. Place the reset before the end-utterance boundary. This keeps every spelled character in the Review profile while preserving native command ordering.

## Regression and live-test checklist

1. Add a red harness case before changing routing.
2. Test a simple literal sequence with leading/trailing commands.
3. Test multiple text segments separated by `EndUtteranceCommand`; assert a begin/reset pair per segment.
4. Assert no synth attribute assignments: routing is sequence-only.
5. Keep separate tests for:
   - object-navigation master-gate bypass;
   - Review Cursor routing when that gate is off;
   - system-caret `script_reportCurrentLine` remaining native;
   - native literal text produced during an object-navigation script remaining native.
6. Compile and run all ClassicSpeech harnesses.
7. Back up/deploy only verified scratchpad runtime files; reload plugins or restart installed NVDA before interpreting live logs.
8. When diagnosing live behavior, record the active script name at literal/Review boundaries rather than enabling broad NVDA debug logging first.

Relevant harnesses: `tests/classic_speech_system_prosody_harness.py` and `tests/classic_speech_feedback_cleanup_harness.py`.
