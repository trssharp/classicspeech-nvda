# ClassicSpeech number-group boundaries

## Trigger

Use when a live NVDA log shows ClassicSpeech rewriting digits that are embedded in a non-number token, particularly height notation such as `5'5`.

## Evidence-first workflow

1. Inspect the active `nvda.log` around the interaction, not merely a keyword hit.
2. Confirm the three stages: `filter input`, ClassicSpeech `text processed`, and `Speaking`.
3. Trace the matcher and its adjacent-character guard in `_speech_core/processors/numbers.py` before changing the grammar.
4. Add a red regression to `tests/classic_speech_number_processor_harness.py` for every affected number-processing mode, then patch narrowly.

## Safe standalone whole-number rule

Only convert a run of digits with optional commas *between digit runs*. Do not partially convert malformed comma strings such as `1,,2`.

Keep a digit run literal when it touches a character showing it belongs to a larger non-number token. At minimum protect:

- apostrophe, curly apostrophe, and prime: `5'5`, `5’5`, `5′5`
- date/time/fraction syntax: `03-16`, `12:30`, `3/4`
- currency and decimal syntax
- identifier/operator contexts such as `item_5`, `#5`, `+5`, and `50%`

Do not broaden the processor to change native text behavior. Preserve existing valid standalone groups with or without commas, position/count protection, and character-navigation scoping.

## Implementation pattern

Use a number matcher with digit/comma boundary assertions, e.g. `(?<![\d,])\d+(?:,\d+)*(?![\d,])`, and retain a conservative adjacent-character protection set. This prevents a match from starting or ending inside malformed comma material while allowing complete comma-containing groups.

## Verification

Run:

```sh
python tests/classic_speech_number_processor_harness.py
python tests/classic_speech_text_processor_harness.py
python tests/classic_speech_nvda_master_harness.py
python -m py_compile _speech_core/processors/numbers.py tests/classic_speech_number_processor_harness.py
git diff --check
```

Static tests establish the routing rule only. Scratchpad deployment, NVDA reload, and audible validation remain explicit, separate actions.
