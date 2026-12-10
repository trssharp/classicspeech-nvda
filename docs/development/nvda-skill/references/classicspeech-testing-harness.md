# ClassicSpeech testing workflow

## 1. Discover the active test contract

Read the active repository's AGENTS.md, `scripts/verify.py`, and relevant harnesses before choosing commands. Historical version-folder paths are not an active workspace. Discover the NVDA-compatible interpreter and set `CLASSICSPEECH_NVDA_MASTER` to the intended reference checkout explicitly.

Run commands from the repository root with `PYTHONPATH` cleared. Set `TEMP` and `TMP` explicitly to the Hermes scratch directory when tests allocate files; a shell's advertised temporary directory is not evidence of where native Python will write. Inject the test configuration/data root before constructing settings or storage objects.

Before implementation, run the unchanged full source gate against a refreshed NVDA reference. Retain its terminal success marker and actual harness/test/skip counts. A refreshed checkout is not an installed runtime update.

## 2. Write the smallest failing behavioral regression

Exercise the real changed boundary rather than only a helper or source-text marker. For runtime toggles, cover default state, startup, live change and unload. For persistence, cover Save/Apply, subsequent edits, Cancel/Close, reload and failure rollback.

Use enough NVDA host doubles to import the component, but load real native enums, AutoPropertyType, configuration objects or provider getter bodies when their semantics determine correctness. Directly raising from a fake property does not reproduce a native getter that catches the error and returns a default.

Inject synthesizer modules explicitly when testing routing. A workstation's NVDA interpreter can accidentally import installed modules that CI does not have; fix that test boundary rather than adding portability workarounds to Windows runtime code. Verify isolated CI-style execution separately where applicable.

## 3. Choose and name the evidence layer

- Pure/core harness: deterministic selectors, parsing, matching, policies and formatting with small host doubles.
- NVDA-aware integration harness: real plugin entry points plus selected native property, enum, configuration or lifecycle semantics, without starting or changing the user's NVDA.
- Native fixture: real Windows controls queried externally through the specified MSAA/UIA backend. Assert actual provider names, roles and states; internal control assignments alone are not independent evidence.
- Connected provider replay: feed provider-derived snapshots through production matching/storage/runtime using temporary data. Distinguish this from a live NVDA process consuming the provider.
- Audible live test: a separately authorized Scratchpad/runtime trial under Tim's control. Automated checks do not prove speech, braille refresh or keyboard accessibility.

For deliberately inaccessible controls, use a controlled native fixture instead of requiring Tim to find problematic third-party apps. Keep normal containers/statics and negative cases; do not tailor the fixture to conceal production selector limitations. See `custom-control-labeling-design.md` for fixture and identity qualification details.

## 4. Run cross-cutting tests before the full gate

After adding or moving a dialog, menu or lifecycle hook, inspect the existing inventories and AST-based tests for those symbols.

1. Extend exact menu-item order, separator and handler-binding assertions for the new entry.
2. Identify standalone non-Apply dialogs by source path and class, not a generic class-name exemption. Assert their actual Save/Remove/Cancel controls while preserving all existing Apply mnemonic checks.
3. Preserve semantic teardown ordering. A voice-restoration test may deliberately execute the first two statements of `terminate`; inserting unrelated cleanup ahead of that prefix changes the contract. Restore the intended production order rather than arbitrarily widening the extracted AST slice.
4. Guard new cleanup boundaries so a failure cannot prevent unrelated teardown. Add a regression that injects that cleanup failure.
5. Run relevant help/gesture, packaging, runtime-import, latency, settings-safety and removal harnesses; add new runtime commands to user-guide coverage.

Do not equate an inventory failure with a native runtime defect, but do not dismiss a lifecycle failure as stale testing without tracing what its assertion protects.

## 5. Preserve precise text and speech evidence

### Returned speech

Trace every return in the actual filter before interpreting absent output logs: keyboard, mouse, system, review, scheme and literal paths may bypass a formatter's final log. Place debug-gated diagnostics at the real consumed boundary. Capture logger output with debug enabled and disabled; use an object whose string conversion fails to prove debug-off code does not eagerly format it. Assert exact sequence identity and speech-command ordering.

### Native role/state identity

Load actual NVDA display-string and Role/State modules before importing maps or classifier code. Synthetic enums cached by a general harness can conceal native label collisions. Test raw IDs separately from spoken labels, positive/negative state distinctions, translated collisions, rename/mute independence and literal review preservation. Representative translated fixtures are not a live catalog test.

### ConfigObj literals

Copy owned ConfigObj sections through `dict.keys(section)` and `dict.__getitem__(section, key)` recursively when literal user text must survive. Interpolating section reads can expand, fail on or cycle through percent references. Do not disable interpolation globally. Exercise actual editor events and dialog transactions, then reload the written settings with a fresh owner. Include missing, matching, parent and cyclic references, percent text and Unicode; assert unrelated native settings still interpolate normally. A wrapped disk writer is not full live ConfigManager.save evidence.

## 6. Run and aggregate the final gate

Use the selected compatible interpreter:

```text
python tests/<focused_harness>.py
python scripts/verify.py
git diff --check
```

Use the existing packaging/archive-member checks when packaging is requested. Assert new runtime package members are included and user libraries, plans, logs and temporary fixtures are excluded.

A fail-fast suite reports only its executed prefix. For diagnosis, a continue-on-failure sweep may identify all failing harnesses, but it is not a successful final gate. Re-run the authoritative gate after all fixes and after concurrent writers stop changing source. Aggregate counts programmatically from complete output, distinguish skips from executed tests, and retain the terminal success marker.

State the accepted boundary and remaining exclusions in the handoff. Keep source compatibility, native-provider behavior, connected replay and audible NVDA results separate. Never restart installed NVDA merely to finish an automated gate; live restart/deployment remains a separately authorized action.
