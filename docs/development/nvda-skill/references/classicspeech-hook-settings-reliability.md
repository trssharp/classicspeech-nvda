# ClassicSpeech hook and settings reliability audit

Use when a ClassicSpeech settings value appears to disable only part of the add-on, fails to survive NVDA+Control+C, or lacks panel-level regression coverage.

## Scope and delivery boundary

- Treat the Edge/browser feature branch and a cross-cutting settings audit as separate Git work. Keep settings commits on a dedicated `fix/` branch; do not deploy, restart NVDA, or push as part of source diagnosis.
- The setting named **Enable ClassicSpeech speech processing hook** must disable passive speech modifications while preserving settings access and explicit ClassicSpeech commands.

## Hook-off contract

Do not equate hook-off with unregistering only `speech.extensions.filter_speechSequence`.

1. Inventory all runtime interception points at plugin startup.
2. Categorize each as:
   - passive speech modification — must stop or restore native state when hook is off;
   - routing context that is inert without the filter — document and test its boundary;
   - explicit command/UI — remains available.
3. For independent mutable runtimes, make `GlobalPlugin.set_speech_hook_enabled()` own both directions:
   - off: unregister filter, uninstall/restore passive wrappers, clear pending state;
   - on: install passive wrappers, then register the filter.
4. Avoid startup side effects while configuration starts with hook disabled. Obtain shared runtime objects without applying their modifications, then apply them from the master setter.

Verified direct passive cases:

- `SpeechInterruptController`: restore `speech.speak`, `speech.cancelSpeech`, and focus-cancel wrappers when off.
- `KeyLabelRuntime`: restore NVDA `keyLabels.localizedKeyLabels` and input/gesture wrappers when off; reinstall and reapply configured labels when on.

## Persistence checks

- Every key written by a setter must appear in `_CLASSIC_SPEECH_SPEC` with a type and default. Missing entries found by audit included top-level `hotkeyTypes` and `shapeData.pausePlacement`.
- Do not infer NVDA+Control+C behavior from a config stub. Build a harness route that models NVDA's `onSaveConfigurationCommand`:
  1. `config.conf.save()` is invoked synchronously exactly once;
  2. the queued `ui.message("Configuration saved")` remains intact;
  3. ClassicSpeech's temporary System-routing wrapper restores the original message function after the call.
- A passing save-route test proves the wrapper does not swallow the global save command. It does **not** prove every dialog control has copied its working value into config. Test each panel separately.

### Base-only ownership audit

ClassicSpeech's top-level config is base-only. Audit direct writers outside `_speech_core/settings/config_core.py`, especially runtime modules that still use `config.conf["classicSpeech"]`.

- Resolve the persistent target as `config.conf.profiles[0]` when available, with `config.conf` only as a compatibility fallback.
- Writing through the layered `config.conf` view can make a live edit appear successful while it is omitted from the base configuration that NVDA saves/reloads.
- Confirm both write and reload paths for nested data. In particular, Key Labels (`keyLabelData`) and the verbosity manager's shape data must use the base section.
- For a structured setting, test every field in all three paths: reader → normalized runtime state → writer. A schema declaration alone is insufficient. The Shape Timing `pausePlacement` incident required adding it to the verbosity manager's read default, override reader, override writer, and merge/reload route.

## Required regression matrix

For every persisted control group, cover:

```text
control edit
→ live config/runtime state
→ Apply establishes baseline
→ further edit + Cancel restores baseline
→ OK commits
→ window Close restores baseline
→ NVDA+Control+C save
→ fresh config/plugin reload reads the same value
```

Use real panel/control doubles where possible. Generic transaction-mixin tests are not sufficient evidence that every panel serializes its specific state.

## Focused source gates

```sh
python tests/classic_speech_nvda_master_harness.py -v
python tests/classic_speech_feedback_cleanup_harness.py -v
python -m py_compile classicSpeech.py _speech_core/plugin_config.py _speech_core/key_labels.py
```

Then run the complete `tests/*_harness.py` set and `git diff --check`. Reserve final behavioral confidence for an explicit live NVDA validation after an approved scratchpad deployment/restart.
