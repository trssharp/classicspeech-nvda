# ClassicSpeech number/date/currency NVDA research

Use before adding a ClassicSpeech number/date/currency processor or harness.

## Trigger

Tim wanted to start a ClassicSpeech number processor but corrected the workflow: first update NVDA master and verify what NVDA already does with numbers/currency so ClassicSpeech does not duplicate native or synthesizer behavior.

## NVDA master check pattern

Before relying on local NVDA source:

```sh
cd '<USER_HOME>/Documents/development/nvda development/nvda master'
git status --short
git branch --show-current
git fetch origin master
git rev-list --left-right --count HEAD...origin/master
git pull --ff-only
git rev-parse HEAD
```

In the source-backed check from 2026-07-02, NVDA updated cleanly to:

```text
975da7c5c25c1186a2240516348308f11da28629
```

That update only touched dotPad braille-display files/tests, not number/currency speech logic.

## Source files to inspect

Relevant NVDA files:

- `source/speech/speech.py`
- `source/characterProcessing.py`
- `source/speechDictHandler/__init__.py`
- `source/speechDictHandler/definitions.py`
- `source/builtin.dic`
- `source/locale/en/symbols.dic`
- `source/config/configSpec.py`

## Pipeline facts

In `speech.speak`, NVDA first applies speech sequence filters:

```py
speechSequence = filter_speechSequence.apply(speechSequence)
```

ClassicSpeech hooks `speech.extensions.filter_speechSequence`, so ClassicSpeech runs before NVDA's later dictionary/symbol processing.

Later, text chunks go through `speech.processText(...)`:

```py
text = speechDictHandler.processText(text)
text = characterProcessing.processSpeechSymbols(locale, text, symbolLevel)
text = RE_CONVERT_WHITESPACE.sub(" ", text)
```

So after ClassicSpeech the order is:

1. NVDA speech dictionaries,
2. NVDA symbol pronunciation,
3. whitespace conversion,
4. optional Unicode normalization,
5. synthesizer driver.

## NVDA dictionary facts

`source/builtin.dic` only has small splitting rules:

```text
#break up words that use a capital letter to denote another word
([a-z])([A-Z])	\1 \2	1	1
#Break away a word starting with a capital from a fully uppercase word
([A-Z])([A-Z][a-z])	\1 \2	1	1
#Break words that have numbers at the end
((?:(?=\D)\w)+)(\d+)	\1 \2	1	1
```

This is not a general JAWS-style number/date/currency processor.

## NVDA config facts

`source/config/configSpec.py` has speech settings such as:

- `symbolLevel`
- `unicodeNormalization`
- `reportNormalizedForCharacterNavigation`
- `symbolDictionaries`
- `speechDictionaries`
- per-synth voice settings such as `useSpellingFunctionality`, `sayCapForCapitals`, and `beepForCapitals`

It does not have JAWS/JFW equivalents for:

- Number Processing
- Numeric Date Processing
- Enable Currency Recognition
- Speak Dollars
- Speak Single Digits if Number Contains
- If Number Contains Dashes

## NVDA symbol behavior for numeric/currency strings

`source/locale/en/symbols.dic` defines relevant rules such as:

```text
decimal point	(?<![^\d -])\.(?=\d)
negative number	(?<!\w)[-−]{1}(?=[$£€¥.]?\d)
$	dollar	all	norep
£	pound	all	norep
€	euro	all	norep
¢	cents	all	norep
¥	yen	all	norep
₹	rupee	some	norep
```

A source-level probe through `characterProcessing.processSpeechSymbols('en', text, level)` showed:

- `$1.23`, `$10`, `$10.00`, `$0.99`, `€10`, `£10`, and `¥10` are preserved at low symbol levels.
- At symbol level `all`, `$1.23` becomes `dollar 1.23`, not `one dollar and twenty-three cents`.
- `-5` and `−5` become `minus 5` even at symbol level `none` because of the `negative number` complex symbol.
- `12:30`, `03-16-00`, and `1-800-444-4443` are preserved at lower levels, but higher symbol levels insert `colon`/`dash` words.
- `123RON`, `item42`, `A-123`, and `123-A` are not parsed as special number formats by symbol processing.

Therefore, when NVDA seems to speak `$9.95` as dollars/cents, that is probably synth-side number/currency handling rather than NVDA core.

## JAWS/JFW distinction from ClassicSpeech `text.txt`

From `v2/v03/text.txt`:

- `Enable Currency Recognition` is available when Number Processing is `Controlled by JAWS`, selected by default, recognizes currency strings such as `$100`, and converts them to text like `one hundred U.S. dollars`.
- `Speak Dollars` is separate, cleared by default, and formats `$` amounts as dollars/cents, e.g. `$9.95` -> `nine dollars and ninety five cents`; `$0.02` -> `two cents`.

Working interpretation:

- `Enable Currency Recognition` = broad currency-string recognition under JAWS-controlled number processing.
- `Speak Dollars` = narrower dollar/cents formatting for `$` amounts.
- They overlap on simple dollar examples, so they can sound the same in casual testing.

## ClassicSpeech recommendation

Do not implement number/date/currency transformations just because JAWS has a category.

Established safe pattern for v2/v03:

1. Add or extend `v2/v03/tests/classic_speech_number_processor_harness.py` first.
2. Keep the default mode synthesizer-controlled/pass-through.
3. Assert pass-through for representative strings:
   - `$1.23`
   - `$10.00`
   - `03-16-00`
   - `03-16`
   - `12:30`
   - `1-800-444-4443`
   - `123RON`
   - `item42`
   - `54321`
4. Put implementation in a separate processor such as `v2/v03/_speech_core/processors/numbers.py`; do not fold number/date/currency behavior into `processors/text.py`.
5. Real transformations must be opt-in and only after Tim identifies a concrete NVDA/synth gap.

Implemented safe opt-in integer modes in the 2026-07-02 v2/v03 slice:

- Config section: `numberProcessingData` with `numberProcessingMode`, default `synthesizer`, and `singleDigitsIfNumberContains`, default `synthesizer`.
- Settings UI: separate `Number Processing` category/panel with choices `NVDA native`, `Single digits`, `Pairs`, and `Full numbers`, plus `Speak single digits if number contains` choices `NVDA native`, `5`, `6`, `7`, and `8` digits. Stored config values remain `synthesizer` for backward compatibility; only the user-facing label changed.
- Processor scope: standalone unsigned integer strings only.
- Protected strings remain unchanged in every opt-in mode: currency (`$9.99`), dates (`03-16-00`), times (`12:30`), phone-like values (`1-800-444-4443`), fractions (`3/4`), and alphanumerics/IDs (`123RON`, `item42`, `A-123`, `123-A`).
- Harnessed examples:
  - `singleDigits`: `123 1050 0` -> `one two three one zero five zero zero`
  - `pairs`: `1050 123 1005` -> `ten fifty one twenty three ten oh five`
  - `fullNumbers`: `0 5 42 123 1005` -> `zero five forty two one hundred twenty three one thousand five`
  - full-number wordification supports chunks through quadrillions: `100000000000000000` -> `one hundred quadrillion`; max covered value `999999999999999999` -> `nine hundred ninety nine quadrillion ... nine hundred ninety nine`.
  - commas inside standalone whole-number tokens are ignored as visual grouping/noise before applying the selected number mode: `1,23,456` -> `one hundred twenty three thousand four hundred fifty six` in full-number mode.
  - leading-zero whole numbers such as `00123` and `007` remain protected because they are likely codes/IDs.
  - decimals remain protected for now, including comma decimals such as `1,234.56`.
  - NVDA position/count strings must remain numeric in every number mode so position filtering can still recognize them: `1 of 10`, `Verbosity 1 of 10`, and `1,234 of 5,678` stay unchanged.
  - threshold: with `singleDigitsIfNumberContains=5`, `1234567890000\r` -> `one two three four five six seven eight nine zero zero zero zero\r`, while shorter standalone numbers can remain synth-controlled or follow the selected number mode.
- Live-log lesson: if ClassicSpeech receives a long raw integer and leaves it unchanged, the spoken result is synth-dependent; implement the threshold option before broader full-word processing, and keep full-number wordification centralized in ClassicSpeech rather than relying on per-synth behavior.
- Character-navigation scoping lesson: broad `numberProcessingMode` values (`singleDigits`, `pairs`, `fullNumbers`) should affect line/literal review such as `1234567890\r`, but must not rewrite character-navigation speech where NVDA wraps a single digit in `CharacterModeCommand(True)`. Tim confirmed the bad side effect was spelling when the cursor lands on a number during character navigation, not line review. `singleDigitsIfNumberContains` remains allowed for line/literal review because that control handled the long-number gap without breaking character navigation.
- NVDA-master harness should assert the config spec, settings helper get/set behavior, `Number Processing` category import/registration, and plugin-path cursor-review behavior, not just pure processor output.

Verification set for this slice:

```sh
python -m py_compile v2/v03/classicSpeech.py v2/v03/_speech_core/*.py v2/v03/_speech_core/processors/*.py v2/v03/_speech_core/settings/*.py v2/v03/_speech_core/base_processor/*.py v2/v03/tests/*.py
python v2/v03/tests/classic_speech_core_harness.py
python v2/v03/tests/classic_speech_text_processor_harness.py
python v2/v03/tests/classic_speech_number_processor_harness.py
python v2/v03/tests/classic_speech_nvda_master_harness.py
```

Latest known expected counts after the full-number/quadrillion/comma support, position-count protection, `NVDA native` label/order pass, settings accessible-name sweep, v2/v04 Numeric Date Processing with explicit/Windows-locale date format fallback, strict ISO/YMD support, an explicit `Year month day` UI option, separate `Recognize ISO year-first dates` control, opt-in common U.S. phone grouped-digits processing, friendly toll-free prefixes, and opt-in dollar/cents processing with grouped-comma dollar amounts: core 11, text 31, number 33, NVDA-master-aware 33. Also run the line-count check and keep active files below Tim's threshold.

## Position-token presentation boundary

- Keep `_is_position_count_token` protection in general number processing: classification and each/first/off filtering require numeric `N of M` text. Never wordify all position-looking strings globally.
- Apply the existing Number Processing main choice only at `SpeechFormatter._build_sequence`, immediately where an already recognized `TOKEN_POSITION` string is appended. Both focus/System groups and object-navigation routes use this rendering seam; query output also reaches it after position filtering. Do not mutate token raw/source/spoken or run `process_number_text` again.
- Keep integer conversion in `processors/numbers.py`: `format_position_numbers` full-matches the supported layout, checks both integers, and reuses `_convert_integer` with the threshold disabled. Native means unchanged even with a long-number threshold or phone/date/currency options enabled. Existing Pairs renders `1900` as `nineteen oh zero`, not `nineteen hundred`.
- Preserve classifier recognition boundaries. Commas can be rendered in an already semantic Position token, but the current free-text classifier does not recognize comma-grouped `N of M`; those sequences must remain unchanged. Leading zeros, malformed separators, unsupported-size integers and unfamiliar layouts fail closed as a whole phrase.
- Test command-bearing engine output as well as formatter output: original commands are interleaved by text boundary count, so number rendering must retain exactly one string per token. Assert raw cache/source preservation, each/first/off filtering, native identity, role renames containing position-like text, scheme marker identity, route wrappers, pauses and order. Use `tests/classic_speech_position_numbers_harness.py` plus the full harness suite.

## Pitfalls

- Do not confuse JAWS/JFW settings with NVDA settings. Tim explicitly corrected that `Enable Currency Recognition` is a JFW setting, not an NVDA one.
- Do not infer NVDA core behavior from audible currency output alone; the synthesizer may be doing the conversion.
- v2/v04 adds opt-in Numeric Date Processing under `numberProcessingData.numericDateProcessing`: `native`, `some`, `full`. `some` rewrites full numeric dates; `full` also rewrites month/day or day/month fragments. Default `native` passes dates through.
- v2/v04 date format controls: `numericDateFormat` supports `mdy`, `dmy`, and `ymd`, `recognizeIsoDates` controls strict four-digit year-first dates independently, and `useWindowsDateFormat` can try Windows `GetLocaleInfoEx(..., LOCALE_SSHORTDATE)` first. Windows MDY/DMY/YMD patterns use the matching behavior. With `recognizeIsoDates=True`, strict forms such as `yyyy-mm-dd`, `yyyy/m/d`, and equivalent slash/dash forms can be recognized without changing the selected ambiguous-date format. Unsupported Windows orders still fall back to the explicit `numericDateFormat` choice.
- v2/v04 adds opt-in common U.S. phone number processing via `phoneNumberProcessing`: `native` or `groupedDigits`. Grouped-digits mode rewrites `555-123-4567`, `(555) 123-4567`, `5551234567`, and leading-one forms such as `1-800-444-4443`, but must still protect dates, times, SSN-like `123-45-6789`, alphanumeric IDs, and other non-phone codes. `friendlyTollFreePrefixes` defaults true and says common toll-free prefixes (`800`, `888`, `877`, `866`, `855`, `844`, `833`) as friendly chunks such as `one eight hundred` / `eight hundred` before spelling the remaining groups as digits; disabling it returns to pure grouped digits.
- v2/v04 adds opt-in simple dollar/cents processing via `currencyProcessing`: `native` or `dollarsAndCents`. Keep it off by default because many synths already handle currency; use it as a ClassicSpeech fallback for raw synth/NVDA paths such as eSpeak. Scope includes plain `$` amounts and properly grouped comma amounts, e.g. `$1.00`, `$1.99`, `$0.95`, `$0.02`, `$10`, `$100.00`, `$1,234.56`, and `$1,000,000.00`. Preserve non-dollar currencies, signed amounts, malformed grouped amounts, malformed decimals, alphabetic amounts, and written forms such as `10 dollars`.
- Synth-side correction: BestSpeech has a `Number Processing` driver option (`BooleanDriverSetting("numberProcessing", "&Number Processing", defaultVal=False)`) and WinTalker has both `Number Processing` and `Expand Currency` settings, with source-side `$`/`£`/`€` expansion. Do not summarize the synth landscape as only eSpeak being raw; say ClassicSpeech's setting is an opt-in fallback that complements synth-level number/currency controls.
- Numeric date handling must continue to protect invalid dates, unsafe year-first strings such as `26-09-05`, `20260905`, `2026.09.05`, `A-2026-09-05`, and `2026-09-05-B`, phones, codes, negative numbers, currency, times, and alphanumerics. ClassicSpeech runs before NVDA symbol processing, so punctuation/dash/colon changes can interact with NVDA symbol level and synth behavior.
