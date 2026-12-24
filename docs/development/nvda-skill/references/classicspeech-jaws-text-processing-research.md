# ClassicSpeech JAWS text-processing research notes

Use when mapping JAWS text-processing behavior to ClassicSpeech v2/v3 settings.

## Local JAWS help source

Tim placed the JAWS help archive at the ClassicSpeech add-on root:

`<USER_HOME>\Documents\development\nvda development\nvda verbosity addon\JAWS-Help.zip`

It contains CHM files including `SettingsCenter.chm` and `JFW.chm`. To inspect them read-only:

```sh
rm -rf "$TEMP/jaws-help-inspect" "$TEMP/jaws-chm-decompiled"
mkdir -p "$TEMP/jaws-help-inspect" "$TEMP/jaws-chm-decompiled"
unzip -q 'JAWS-Help.zip' -d "$TEMP/jaws-help-inspect"
/c/Windows/hh.exe -decompile "$TEMP/jaws-chm-decompiled" "$TEMP/jaws-help-inspect/JAWS-Help/SettingsCenter.chm"
/c/Windows/hh.exe -decompile "$TEMP/jaws-chm-decompiled/JFW" "$TEMP/jaws-help-inspect/JAWS-Help/JFW.chm"
```

Then search the decompiled `.htm` files.

## Relevant JAWS settings found

### Customize Punctuation

Source: `SettingsCenter.chm` decompiled path `Punctuation/customize_punctuation.htm`.

JAWS path:

`Settings Center > Punctuation > Customize Punctuation`

Purpose: controls when and how JAWS speaks individual punctuation marks. The list has Symbol, Description, and Level When Spoken. Levels are `None`, `Some`, `Most`, and `All`. This is symbol-level behavior; it does not by itself solve context-aware word-internal dash speech.

### Smart Word Reading

Source: `SettingsCenter.chm` decompiled path `TextProcessing/text_processing_dialog.htm`.

JAWS path:

`Settings Center > Text Processing > Smart Word Reading`

Manual examples:

- In `She is my sister-in-law`, old Say Word behavior could speak only `sister` when the cursor was on that component. With Smart Word Reading, JAWS speaks the entire compound word `sister-in-law`.
- In `2:00 P.M.`, cursor on the colon previously said `colon`; Smart Word Reading treats the text unit as `two o'clock`.
- In `1-800-444-4443`, cursor between dash and `444` previously said `444`; Smart Word Reading reads the whole telephone number.

## ClassicSpeech interpretation

For Tim's preference "speak dashes generally, but not in the middle of words", do **not** treat this as just a punctuation-level setting. JAWS separates:

- `Customize Punctuation`: global symbol/level behavior.
- `Smart Word Reading`: context-aware text-unit behavior, including compound words and phone-like strings.

For ClassicSpeech v2, avoid implementing full Smart Word Reading because it changes navigation/text-unit semantics and may be app-dependent. Prefer a narrow text-processor option first:

`wordInternalDashMode: native / suppress in words`

Suggested first-pass behavior:

- Suppress or space out dashes only when surrounded by letters on both sides:
  - `sister-in-law` -> `sister in law`
  - `read-only` -> `read only`
  - `well-known` -> `well known`
- Leave number/date/phone/ID-like strings for future number/date processing:
  - `1-800-444-4443` unchanged
  - `03-16-00` unchanged
  - `A-123` unchanged
  - `123-ABC` unchanged

This lets NVDA punctuation/symbol settings still speak standalone dashes while ClassicSpeech suppresses only normal word-internal dashes.
