# ClassicSpeech live NVDA restart and startup-harness lessons

Session-derived notes for `<USER_HOME>\Documents\development\nvda development\nvda verbosity addon\v2\v01`.

## Why this exists

A settings package split compiled cleanly but crashed NVDA at add-on startup because a moved constant was missing from the module imported by a panel. Static `py_compile` alone did not catch the runtime import path used by NVDA's scratchpad loader.

## Startup crash pattern to guard against

Example class of failure:

- `misc_panel.py` imports a name from `_speech_core/settings/constants.py`.
- The name exists elsewhere or existed before the split, but not in the imported module.
- `python -m py_compile ...` passes.
- NVDA crashes during add-on import from `globalPlugins.classicSpeech`.

Guard with both:

1. A relative import/export consistency check for `_speech_core/settings/*.py`.
2. A harness startup smoke test that imports `globalPlugins.classicSpeech`, instantiates `GlobalPlugin`, asserts a core attribute such as `processor`, then calls `terminate()`.

The current harness contains this startup test as `PluginStartupTests.test_global_plugin_imports_like_nvda_startup`.

## Clean scratchpad deployment before live restart

When source changes replace a module file with a package, deploy scratchpad cleanly:

- Before diagnosing a live-load failure, compare active source to NVDA scratchpad with `diff -qr -x '__pycache__'`; a stale scratchpad copy can make source-level tests pass while the live plugin still lacks the fix.
- Back up the existing scratchpad `globalPlugins` tree with a timestamp, for example under `<USER_HOME>\AppData\Roaming\nvda\scratchpad\backups\classicSpeech-before-<reason>-<timestamp>`.
- Replace `classicSpeech.py`.
- Replace the whole `_speech_core/` directory; avoid copying only changed files when import/package state matters.
- Explicitly ensure stale deployed files such as `_speech_core/settings.py` are absent when source now uses `_speech_core/settings/`.
- Verify deployed scratchpad compile and settings import/export consistency before restarting NVDA.
- After deployment, re-run `diff -qr -x '__pycache__' <source> <scratchpad>` and require a clean diff before declaring scratchpad current.

## Composed runtime delta deployment

- For an explicitly approved fix on a composed runtime, freshly compare all non-cache runtime hashes and app-module hashes with the prior deployment manifest. Stop on unclassified drift; do not replace live feature files with baseline branch copies.
- Derive exact baseline-to-fix changed blocks and apply only unique old-byte matches to current deployed bytes, preserving each file's existing line endings. Git worktrees can materialize CRLF while previously deployed files retain LF; whole-file copies would introduce unrelated byte changes. Record this distinction rather than claiming raw fix-source parity.
- Independently apply the baseline Git diff to isolated copies of PRIMARY files, then restore those copies' original line endings before requiring exact composed hash parity. Git apply itself may materialize CRLF through repository configuration; normalize only isolated expected copies, never live/source files indiscriminately.
- Back up full globalPlugins/appModules trees and raw configuration outside Git before writes; save before/after hashes, exact scoped diffs and a rollback script. Remove only changed modules' stale bytecode. Compile every runtime/app-module Python file with the native NVDA venv into the backup, not the live tree.
- The proven local `deploy-presets-transfer.py --smoke <backup>` helper imports the deployed plugin, constructs and terminates it with harness stubs, and redirects APPDATA/LOCALAPPDATA plus settings/scheme overrides into an isolated backup bench. Inspect the helper before reuse; verify imported module paths belong to the target and real config/app modules/unrelated runtime remain byte-identical. This is not live GUI or audible validation, and must not restart/reload NVDA.

## Installed NVDA restart notes

For Tim's installed NVDA live tests, prefer the installed copy and verify process state. A useful sequence is:

1. List NVDA processes before restart.
2. Politely quit NVDA.
3. Wait until no main NVDA process remains.
4. Start installed NVDA again.
5. Re-check process count and the log.
6. Confirm the log contains both `ClassicSpeech loaded ...` and `NVDA initialized`.

If direct process creation cannot launch installed `nvda.exe` because of its UIAccess requirements, use Windows shell activation of the same executable before changing executable variants. After explicit start authorization, the verified Python pattern is `ctypes.windll.shell32.ShellExecuteW(None, 'open', executable_path, None, None, 1)`. A result greater than 32 confirms shell acceptance, not successful NVDA startup: check process enumeration and the newly written log afterward. Do not substitute the `runas` verb or request elevation automatically. An existing `nvda_noUIAccess.exe` is a separate fallback when appropriate, but explicitly disclose that it changes UIAccess behavior.

For a no-speech report, enumerate processes before assuming synth failure. If NVDA is absent and the log ends in termination, report that absence as established while leaving the exit cause unresolved. Ask before starting it; deployment authorization alone is not restart authorization. Never change synth, speech mode, or configuration merely to compensate for a stopped process.

Do not assume `--check-running` alone proves a clean restart. Also inspect process count and the current NVDA log. In this session, clean proof came from:

- before restart: one main NVDA process;
- after polite quit: zero main NVDA processes;
- after start: one main NVDA process plus helper loader;
- log lines: `Developer Scratchpad mode enabled`, `ClassicSpeech loaded ...`, and `NVDA initialized`.

## Accessibility/safety reminder

After restarting NVDA, ask Tim whether speech is audible. Tool-side process/log success is not enough for a screen-reader user's live environment; audible recovery is the user-visible success condition.
