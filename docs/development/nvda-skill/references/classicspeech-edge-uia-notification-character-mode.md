# Diagnose unexpected spelling in application notifications

## Evidence-first procedure

1. Capture the exact offending filter input, text-processor result, and filter output with the setting change and reading action in chronological order. Do not infer a sequence's commands from a preceding button or shortcut announcement.
2. If plain mixed alphanumeric input such as `45volume` becomes `4 5 v o l u m e` during text processing, inspect **Spell alphanumeric data** first. Compare Off against the spelling modes using the same input. This transformation can occur without any CharacterModeCommand in the offending sequence.
3. Investigate CharacterMode handling only when the actual offending sequence contains those commands or a reproducible driver-state leak. Preserve explicit spelling and keyboard-shortcut command boundaries.
4. Separate repetition from spelling: compare repeated notifications with the add-on disabled and NVDA restarted before assigning ownership. A solved spelling setting does not establish the cause of repeated UIA events.
5. For a number complaint, compare standalone text with the exact application sequence. A copied list-row label can omit a separate position count. Inspect semantic Position handling before attributing the pronunciation to a browser, website, or synth.

## Scope safeguards

- Never identify notifications solely by missing script context: ordinary focus and asynchronous speech can also lack a current script. A blanket scriptless bypass disables unrelated processing and is not an acceptable fix.
- Use a dedicated source event or explicit provenance when a notification-only transformation is needed. Do not globally exempt all `ui.message` output or replace its routing to solve an unverified spelling hypothesis.
- Interpret `repeated mode` diagnostics as repeated-character settings, not the selected number mode. A literal bypass logged **after text processing** does not imply number conversion was skipped.
- Preserve command positions, raw history and existing voice routing while diagnosing. Distinguish filter output from downstream synthesizer pronunciation and actual audio.

See `references/classicspeech-number-processing-nvda-research.md` for standalone versus Position number processing, and `references/classicspeech-notification-formatting-design.md` for source-scoped notification formatting.
