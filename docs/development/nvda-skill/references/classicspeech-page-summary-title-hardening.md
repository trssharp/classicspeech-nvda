# ClassicSpeech Page Summary title-option hardening

Use this note when changing the opt-in **Include document title** option for Browse Mode Page Summary.

## TDD sequence

1. Extend `tests/classic_speech_web_summary_harness.py` before production code.
2. Run the harness and confirm the targeted tests fail for the expected old behavior.
3. Implement the smallest model/config/integration boundary change.
4. Re-run the focused Page Summary, Web Settings, and NVDA-master harnesses separately; the harnesses may share fake NVDA state.
5. Compile every changed runtime and harness module, then run `git diff --check` before committing only the scoped files.

## Durable behavior contract

- Persisted title inclusion must be fail-closed. Accept booleans and explicitly normalized `"true"` / `"false"` strings (trimmed, case-insensitive); invalid values must resolve and persist as `False`. Never use plain `bool(saved_value)`, because `"False"` is truthy.
- Keep title presentation in the pure `web_summary` formatter. Normalize whitespace with `" ".join(title.split())`; non-strings and blank strings must leave the existing count result byte-for-byte unchanged.
- Do not prepend a literal `Title:` label. Speak the normalized page title naturally, then the ordinary summary. Do not double-add sentence punctuation: use one space after terminal `.`, `!`, `?`, or `…`; otherwise append `. ` before the ordinary summary.
- Read `document.rootNVDAObject.name` only through a narrow, best-effort integration helper. A missing root object or exception while reading its name must be debug-logged and fall back to the count-only summary rather than emitting the unavailable-context message.
- The command harness must demonstrate that fallback output remains exact and that it neither moves focus nor invokes `QuickNavItem.report()` / `moveTo()`.

## Regression cases

Cover at least:

- saved `"False"`, `"True"`, whitespace/case variants, and invalid persisted values;
- setter input that is an arbitrary nonempty string;
- titles ending in `!`, `?`, and `…`, plus embedded whitespace;
- missing `rootNVDAObject` and a `.name` property that raises;
- unchanged non-title summary behavior and Quick Navigation item/focus non-mutation.
