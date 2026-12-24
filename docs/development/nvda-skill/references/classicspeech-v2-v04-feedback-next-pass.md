# ClassicSpeech v2/v04 feedback next-pass verification

Use when planning or executing cleanup after Tim shares external review feedback for ClassicSpeech v2/v04.

## Source document

Project feedback was in:

`<USER_HOME>\Documents\development\nvda development\nvda verbosity addon\v2\v04\feedback.docx`

A detailed project-local plan was saved at:

`<USER_HOME>\Documents\development\nvda development\nvda verbosity addon\.hermes\plans\2026-07-05_213125-classicspeech-feedback-next-pass.md`

## Verified high-priority issues

1. **Global pause defaults are inconsistent and can disable global pause.**
   - `v2/v04/_speech_core/formatter.py` and `v2/v04/_speech_core/verbosity.py` default token pauses to `0`.
   - `v2/v04/_speech_core/plugin_config.py` defaults token pauses to `80`.
   - `v2/v04/_speech_core/settings/shape_config.py` fallback already uses `TOKEN_PAUSE_USE_GLOBAL` (`-1`).
   - Formatter only uses global pause when per-token pause is `< 0`.
   - Verified behavior: `pauses={}` or `{name: 0, role: 0}` emits no `BreakCommand`; `{name: -1, role: -1}` emits global `BreakCommand(time=80)`.

2. **Settings Cancel restore is incomplete.**
   - `dialog.py::_captureOriginalState()` captures several presentation settings but misses `guessObjectPositionInformationWhenUnavailable`.
   - `_restoreOriginalState()` restores raw config and some runtime state, but should explicitly reapply speech-hook runtime state, key labels, active profile/profile behavior, `announceDefaultButton`, NVDA presentation settings, and object-position guessing.

3. **Text/number preprocessing can damage hotkey-like strings before hotkey extraction.**
   - `classicSpeech.py::_filterSpeechSequence()` calls `_apply_text_processing(speechSequence)` before classification/hotkey extraction.
   - `TextProcessor.process_literal_sequence()` currently processes every string token uniformly.
   - Verified examples:
     - number mode `singleDigits`: `Alt+1` -> `Alt+one`; `parse_shortcut_list("Alt+one")` returns `[]`.
     - alphanumeric spelling: `Ctrl+F12` -> `Ctrl+F 1 2`, which changes shortcut text before classification.
   - Fix with a shortcut guard in `processors/text.py` using existing hotkey parser helpers: `parse_shortcut_list()` and `parse_trailing_label_shortcut()`.

## Verified medium/cleanup issues

- Active `v2/v04` can accumulate generated `__pycache__`/`.pyc` from test runs; release/source packaging must exclude them plus backups/temp logs.
- `DEBUG = True` remains in seven base-processor modules: `context.py`, `engine.py`, `hotkeys.py`, `literal_review.py`, `object_tokens.py`, `position_mode.py`, `semantic_cleanup.py`. Gate through ClassicSpeech debug config or set false before parking v1.
- `classicSpeech.py` still contains unused `_install_navigator_object_bypass()` / `_restore_navigator_object_bypass()` wrapper code. Active object-nav bypass uses `_is_object_navigation_script_active()` at hook boundary.
- `processors/text.py::_pluralize()` naïvely appends `s`, producing forms like `dashs`; add plural overrides (`dash`→`dashes`, `slash`→`slashes`, `backslash`→`backslashes`, `equals`→`equals signs`).
- `_speech_core/base_processor/hotkeys.py::_get_hotkey_format()` accidentally accepts hotkey type constants in the format allowed set; remove them.
- `verbosity.py` imports position constants from the whole `.settings` package; prefer `.settings.constants` to avoid UI/settings package loading during core startup.
- Reset buttons recapture original state after reset actions, so Cancel does not undo a confirmed reset. Either make resets pending Apply/OK changes or describe them clearly as immediate irreversible-by-Cancel actions.

## Implemented execution notes

### Items 1 and 2 completed in v2/v04

The first feedback pass implemented:

1. **Global pause defaults**
   - `formatter.DEFAULT_PAUSES` and `verbosity.DEFAULT_PAUSES` now use `-1` for token pauses, meaning “use global pause.”
   - `plugin_config.py` shape pause config spec defaults now use `integer(default=-1)`.
   - Regression coverage lives in `tests/classic_speech_core_harness.py` and `tests/classic_speech_feedback_cleanup_harness.py`.
   - Important expectation change: the default filter path can now append a `BreakCommand(time=80)` after literal text when final pause is enabled. Tests should verify text content separately from command objects when asserting literal text remains unchanged.
   - Explicit per-token `0` remains the opt-out for “no pause for this token.”

2. **Settings Cancel runtime restore**
   - `settings/dialog.py` now captures/restores `presentation.guessObjectPositionInformationWhenUnavailable` in addition to the earlier presentation keys.
   - `ClassicSpeechDialog._applyRuntimeFromCurrentConfig()` reapplies live runtime state after restoring the saved config snapshot: speech hook enabled state, key labels, active profile/profile behavior, and `announceDefaultButton` runtime state.
   - Regression coverage lives in `tests/classic_speech_feedback_cleanup_harness.py`, which uses an object-created dialog instance (`object.__new__(ClassicSpeechDialog)`) to exercise capture/restore without constructing the full wx dialog.

Verification evidence from the completed pass:

```text
classic_speech_core_harness: 13 tests OK
classic_speech_text_processor_harness: 31 tests OK
classic_speech_number_processor_harness: 33 tests OK
classic_speech_nvda_master_harness: 33 tests OK
classic_speech_feedback_cleanup_harness: 2 tests OK
active_line_count_at_or_over_1000: none
```

Scratchpad deployment after the pass verified `deployed_matches_source=yes`, and a live NVDA restart log showed `ClassicSpeech loaded (profile: Intermediate, hook: True)` and `NVDA initialized` with no ClassicSpeech traceback.

### Items 3 and 4 completed in v2/v04

The second feedback pass implemented:

3. **Hotkey-safe early text/number processing**
   - `processors/text.py` now uses a read-only shortcut guard before dangerous early transforms.
   - The guard reuses existing parser helpers: `parse_shortcut_list()` and `parse_trailing_label_shortcut()`.
   - Shortcut-like strings stay raw for later hotkey extraction, e.g. `Alt+1`, `Ctrl+F12`, `Alt, N  Ctrl+N`, and `New Window Ctrl+Shift+N`.
   - Normal non-hotkey text still receives number/alphanumeric processing.

4. **Repeated-character plural labels and hotkey-format validator**
   - Count-mode pluralization now uses overrides for awkward labels: `dash`→`dashes`, `slash`→`slashes`, `backslash`→`backslashes`, and `equals`→`equals signs`.
   - `_speech_core/base_processor/hotkeys.py::_get_hotkey_format()` now accepts only hotkey format constants and rejects hotkey type values (`access`, `command`, `both`) by falling back to `native`.
   - Regression coverage lives in `tests/classic_speech_text_processor_harness.py`.

Verification evidence from the completed pass:

```text
classic_speech_core_harness: 13 tests OK
classic_speech_text_processor_harness: 35 tests OK
classic_speech_number_processor_harness: 33 tests OK
classic_speech_nvda_master_harness: 33 tests OK
classic_speech_feedback_cleanup_harness: 2 tests OK
active_line_count_at_or_over_1000: none
```

Scratchpad deployment after the pass verified `deployed_matches_source=yes`, and a live NVDA restart log showed `ClassicSpeech loaded (profile: Intermediate, hook: True)` and `NVDA initialized` with no ClassicSpeech traceback.

### Item 5 completed in v2/v04

The third feedback pass implemented:

5. **Gate base-processor debug logging**
   - Added `_speech_core/base_processor/debug.py` with `should_debug_log()`.
   - Base-processor diagnostic logging now emits only when either ClassicSpeech Advanced `debugLogging` is enabled or NVDA/logHandler is running at debug level.
   - Replaced unconditional `DEBUG = True` gates in active base-processor modules: `context.py`, `engine.py`, `hotkeys.py`, `literal_review.py`, `object_tokens.py`, `position_mode.py`, and `semantic_cleanup.py`.
   - Regression coverage lives in `tests/classic_speech_core_harness.py`, including quiet-by-default, ClassicSpeech advanced setting, and NVDA debug-mode cases.

Verification evidence from the completed pass:

```text
classic_speech_core_harness: 16 tests OK
classic_speech_text_processor_harness: 35 tests OK
classic_speech_number_processor_harness: 33 tests OK
classic_speech_nvda_master_harness: 33 tests OK
classic_speech_feedback_cleanup_harness: 2 tests OK
active_line_count_at_or_over_1000: none
```

Scratchpad deployment after the pass verified `deployed_matches_source=yes`, and a live NVDA restart log showed `ClassicSpeech loaded (profile: Intermediate, hook: True)` and `NVDA initialized` with no ClassicSpeech traceback.

### Item 6 completed in v2/v04

The fourth feedback pass removed the dead navigator command-wrapper implementation:

6. **Remove dead navigator bypass wrapper**
   - Removed unused `classicSpeech.py::_install_navigator_object_bypass()` and `_restore_navigator_object_bypass()`.
   - Removed the stale `_navigatorObjectBypassDepth` / `_classicSpeechNavBypassInstalled` wrapper path from active code.
   - Kept the current supported behavior: object-navigation speech bypasses at the speech-hook boundary via `_is_object_navigation_script_active()` when object-navigation processing is disabled.
   - Regression coverage lives in `tests/classic_speech_feedback_cleanup_harness.py`:
     - plugin startup no longer mutates/wraps `globalCommands.commands` for navigator bypass;
     - object-navigation speech still bypasses token/formatter processing at the hook boundary.

Verification evidence from the completed pass:

```text
classic_speech_core_harness: 16 tests OK
classic_speech_text_processor_harness: 35 tests OK
classic_speech_number_processor_harness: 33 tests OK
classic_speech_nvda_master_harness: 33 tests OK
classic_speech_feedback_cleanup_harness: 4 tests OK
dead_navigator_wrapper_markers: none
active_line_count_at_or_over_1000: none
```

Scratchpad deployment after the pass verified `deployed_matches_source=yes`, and a live NVDA restart log showed `ClassicSpeech loaded (profile: Intermediate, hook: True)` and `NVDA initialized` with no ClassicSpeech traceback.

### Item 7 completed in v2/v04

The fifth feedback pass formalized reset buttons as immediate confirmed actions and removed redundant custom spoken mute-toggle messages:

7. **Immediate reset wording and checkbox announcement cleanup**
   - Reset buttons now say `Reset Profile Now`, `Reset Tokens to Defaults Now`, and `Reset Key Labels to Defaults Now`.
   - Each reset confirmation says the reset happens immediately, that Cancel will not undo it, and that Yes resets now while No keeps current settings.
   - `settings/rename_list_panel.py` no longer imports `ui`, calls `ui.message`, or carries the old `announceToggle` / `_announceMuteState` path.
   - Token Editor and Key Labels now rely on native checkbox/list announcements from the refactored settings UI instead of custom `muted`/`unmuted` speech.
   - Regression coverage lives in `tests/classic_speech_feedback_cleanup_harness.py`.

Verification evidence from the completed pass:

```text
classic_speech_core_harness: 16 tests OK
classic_speech_text_processor_harness: 35 tests OK
classic_speech_number_processor_harness: 33 tests OK
classic_speech_nvda_master_harness: 33 tests OK
classic_speech_feedback_cleanup_harness: 6 tests OK
rename_list_custom_message_markers: none
active_line_count_at_or_over_1000: none
```

Scratchpad deployment after the pass verified `deployed_matches_source=yes`, and a live NVDA restart log showed `ClassicSpeech loaded (profile: Intermediate, hook: True)` and `NVDA initialized` with no ClassicSpeech traceback.

## Recommended execution order

1. ~~Fix global pause/per-token defaults and harness coverage.~~ Done in v2/v04.
2. ~~Fix settings Cancel runtime restore.~~ Done in v2/v04.
3. Prevent text/number processors from rewriting hotkey-like strings.
4. Fix repeated-character pluralization and hotkey-format validator.
5. Gate/disable base-processor debug logging and clean settings import hygiene.
6. Remove/formalize dead navigator bypass wrapper.
7. Decide/reset wording for immediate reset buttons.
8. Clean package/source artifacts.

## Verification commands

```sh
python -m py_compile v2/v04/classicSpeech.py v2/v04/_speech_core/*.py v2/v04/_speech_core/processors/*.py v2/v04/_speech_core/settings/*.py v2/v04/_speech_core/base_processor/*.py v2/v04/tests/*.py
python v2/v04/tests/classic_speech_core_harness.py
python v2/v04/tests/classic_speech_text_processor_harness.py
python v2/v04/tests/classic_speech_number_processor_harness.py
python v2/v04/tests/classic_speech_nvda_master_harness.py
```

Also run the active line-count guard and keep active files below Tim's threshold. After deploying to scratchpad, restart installed NVDA and verify the fresh log contains `ClassicSpeech loaded ... hook: True` and `NVDA initialized` with no ClassicSpeech traceback.
