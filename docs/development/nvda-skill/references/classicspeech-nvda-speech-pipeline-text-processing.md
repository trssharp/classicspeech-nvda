# ClassicSpeech text processing and NVDA speech pipeline notes

Use this when ClassicSpeech text processor settings appear to apply in the UI but live NVDA speech still sounds native or unchanged.

## Key NVDA master ordering

In `nvda master/source/speech/speech.py`, `speak()` applies extension filters before NVDA's final text processing:

```python
speechSequence = filter_speechSequence.apply(speechSequence)
...
if isinstance(item, str):
    speechSequence[index] = processText(...)
```

`processText()` then performs speech dictionary and symbol processing:

```python
text = speechDictHandler.processText(text)
text = characterProcessing.processSpeechSymbols(locale, text, symbolLevel)
text = RE_CONVERT_WHITESPACE.sub(" ", text)
return text.strip()
```

Consequence: ClassicSpeech's `filter_speechSequence` hook can transform raw text such as `----------` into `---`, but NVDA may still convert `---` into spoken text such as `3 dashes` after ClassicSpeech returns.

## Original versus filtered sequence observation

On upstream versions that expose it, `speech.extensions.pre_speech` receives both filtered `speechSequence` and `originalSpeechSequence`, copied before `filter_speechSequence` runs. Inspect the supported source version before using the additional argument. Use this seam for observation or diagnostics, not as a replacement for the transformation filter, and retain compatibility with supported releases that lack the original-sequence argument.

## Status-bar command diagnosis

When a user hears a redundant "status bar" before the contents:

1. Identify the exact gesture description and application; distinguish the combined read/spell/copy command from dedicated read, spell, copy, and navigator-to-status commands.
2. Trace `GlobalCommands.script_reportStatusLine`, its delegated commands, and `_getStatusBarText` before attributing the words to role speech. The combined command delegates to the dedicated read command on its first invocation; choosing the read-only command does not inherently remove a prefix.
3. Inspect `api.getStatusBarText` and any application-module override. The generic collector concatenates the status object's **name** with child names/values. A status object named "status bar" can therefore put those words directly into the returned text even though the command only calls `ui.message(text)`.
4. Match a real speech capture to that source path before proposing a change. No universal contents-only variant follows merely from multiple entries in Input Gestures.
5. If modifying behavior is authorized, scope removal to a verified status-bar name boundary; never globally strip the phrase from arbitrary messages, child contents, history, or clipboard data. Preserve missing/empty-status feedback, application-specific collectors, lock-screen checks, navigator behavior, and repeat-count actions.

## Blank / whitespace lines

Blank and whitespace-only lines may already be converted before the speech filter sees them. NVDA master has:

```python
BLANK_CHUNK_CHARS = frozenset((" ", "\n", "\r", "\0", "\xa0"))

def isBlank(text):
    return not text or set(text) <= BLANK_CHUNK_CHARS
```

and speech helpers yield / return `"blank"` for empty lines. If the ClassicSpeech log input is already `[..., "blank"]`, the original spaces are gone at the speech-sequence hook. Recovering indentation/space counts for those cases requires an earlier TextInfo/native-object strategy, not only `filter_speechSequence`.

## Diagnostic log pattern

When diagnostic logging is enabled, inspect `v2/v01/log.txt` for these patterns:

```text
ClassicSpeech debug: filter input: [..., '----------\r', ...]
ClassicSpeech debug: text processed (repeated mode count): [...]
ClassicSpeech debug: bypass: literal review/caret text after text processing: [...]
```

Interpretation:

- `text processed (...)` proves ClassicSpeech's text processor ran before semantic/literal bypass.
- If the mode is `count` but the output is still dash glyphs, fix `TextProcessor` mode behavior.
- If the mode is `3` while UI/config appears to say `count`, inspect active profile/layering and the config helper path.
- If the input is already `blank`, do not try to recover the original spaces in the speech filter; add an earlier TextInfo hook/test strategy.

## NVDA symbol level trap

NVDA master `characterProcessing.SymbolLevel` values:

```python
NONE = 0
SOME = 100
MOST = 200
ALL = 300
CHAR = 1000
```

So `symbolLevel = 100` in `nvda.ini` means `some`, not `most`. When testing punctuation, explicitly set NVDA punctuation/symbol level to `most` or `all` and verify the numeric config if needed.

## Stable workflow for this class of bug

1. Read `v2/v01/log.txt` first; do not infer from audio alone.
2. Determine whether ClassicSpeech saw raw data or already-normalized NVDA words such as `blank`, `space`, or `3 dashes`.
3. Check NVDA master speech pipeline before moving the ClassicSpeech hook.
4. Add a harness regression that matches the real log shape, including command-wrapped strings such as `LangChangeCommand` / `CharacterModeCommand` around text.
5. Keep semantic role demotion bypasses, but run pure text processors at the hook boundary before those bypasses.
6. For space/indentation features, plan an earlier TextInfo/native-object path if the log proves the speech hook only receives `blank`.
