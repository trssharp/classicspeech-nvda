# Late-registered ClassicSpeech Boolean persistence

## Trigger

Use this when a ClassicSpeech checkbox or toggle changes state after an NVDA restart despite the expected `True`/`False` value being present in `nvda.ini`.

## Root cause

ClassicSpeech registers a base-only section after NVDA has loaded configuration. ConfigObj may therefore expose schema leaves as strings (for example, `"False"`). Python's `bool("False")` is `True`, which can make a checkbox reopen checked even though the disk configuration correctly says `False`.

## Required fix

1. Inspect the active `nvda.log` **and** `nvda-old.log` chronologically around opening the panel, changing the control, closing/saving, and restart. Confirm the actual value under `[classicSpeech]` in `nvda.ini`.
2. Do not make per-panel ad-hoc parsers. Normalize at the shared `_ensure_classic_speech_section()` boundary.
3. Use the ClassicSpeech config spec to convert only `boolean(...)` leaves, recursively. Preserve custom messages, labels, renames, and unrelated strings exactly.
4. If `config.conf.spec["classicSpeech"]` is not yet populated, fall back to `_CLASSIC_SPEECH_SPEC`; startup ordering must not disable normalization.
5. Runtime consumers must read ClassicSpeech values through the same base-aware helpers, never through a potentially divergent layered `config.conf["classicSpeech"]` view.

## Regression gates

- Seed persisted string `"False"` for a top-level Boolean, nested Boolean, and the reported control; prove each is false after a fresh module/config reload.
- Explicitly make base and layered config views disagree; prove runtime behavior follows the base value.
- Run the panel's real apply path, the NVDA configuration-save command route, then a fresh config/add-on reload and reopened-control assertion.
- Compile changed modules, run the focused NVDA-master and panel harnesses, then deploy the shared runtime module to scratchpad with a source/deployed comparison. Never restart NVDA automatically.

## Related requirement

For a settings reliability request, audit the entire schema/control family for the same read/write/coercion pattern. A test for just the originally reported checkbox is insufficient.
