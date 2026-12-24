# ClassicSpeech composed Scratchpad deployment

## Use when

Use this when Scratchpad contains files from more than one unmerged ClassicSpeech branch and the user asks to deploy one newly verified feature.

## Proven procedure

1. Compare source and Scratchpad by relative path and hash, excluding `__pycache__`, `.pyc`, and `.pyo`. Classify the current target before selecting a copy strategy: empty targets require the complete verified plugin runtime and required app modules; matching baselines permit a feature delta; composed trials require preservation of unrelated changes. Never install just changed modules into an empty target. Check installed add-on state and pending disable state independently; disabling the installed copy is not implied by deployment permission.
2. Report exact differing, runtime-only, and source-only files.
3. If unrelated runtime files differ, treat Scratchpad as a composed trial. Do not make the whole tree match the active checkout.
4. Create a timestamped backup containing `classicSpeech.py` and the complete `_speech_core` tree.
5. Copy only feature-owned modules that can match source exactly.
6. If `classicSpeech.py` also contains unrelated composed changes, patch only the verified feature hunks into the runtime entry point instead of overwriting it.
   When moving from an installed add-on to Scratchpad, inventory root-level `appModules/` as well as the global plugin. Deploy and hash-verify required `appModules/msedge.py` separately under Scratchpad `appModules/`; the Edge settings UI can load normally while every notification checkbox is ineffective if this runtime module is omitted. Disabling the installed add-on also disables its app module. Do not treat a successful global-plugin startup or source harness run as deployment completeness.
7. Compile the deployed entry point and runtime package with native `C:/...` Python paths.
8. Remove generated caches after compilation. For a feature-delta deployment, delete only bytecode for affected modules, not unrelated runtime caches. Place full global-plugin and app-module backups outside Scratchpad discovery paths. Derive the complete runtime scope from tracked diffs plus untracked runtime files; compare each existing target with the requested Git base using explicit newline normalization before copying. Stop on unrelated target hunks rather than overwriting them. Record raw source/deployed SHA-256 for every changed/new file, and prove every unrelated runtime/app-module file still matches the backup. Preserve and re-read installed add-on disabled/pending state and hash-check configuration files without editing them.
9. Verify:
   - feature-owned module hashes equal source;
   - required entry-point fragments occur with the same counts as source;
   - unrelated composed files still hash-match the backup;
   - no Python caches remain.
10. Do not restart NVDA automatically.

## Provenance and interpreter pitfalls

- Compare Git blob content with explicit newline handling when proving a CRLF Windows Scratchpad matches an LF Git baseline; record both raw hashes and the CRLF-rendered baseline hash. After copying, require raw source/deployed hash equality, not normalized equality.
- Preserve the actual live-validated title runtime against its timestamped backup, even when one module differs from the cited title commit. Record that precise diff rather than replacing it to force branch parity.
- Reclassify entrypoint composition independently from helper-module composition on each deployment. An active branch may already contain the title entrypoint wiring while `title_window_state.py` remains a live-only variant. Apply only the authorized lifecycle insertion to backed-up live bytes; if the result now exactly matches source, report exact parity rather than inventing an expected entrypoint divergence.
- For a subsequent feature increment, certify overlapping target files against the earlier deployment report's explicit `deployed_sha256` or `runtime_after` inventory, not the backup payload: backup files represent the pre-deployment runtime. Read the actual manifest schema and compare raw hashes before declaring the baseline missing. If an unchanged-source full-suite log is already available, verify its hash, terminal success, harness count and summed test count rather than rerunning the suite solely for deployment.
- Run ClassicSpeech harnesses with the existing NVDA-master `.venv/Scripts/python.exe` and `CLASSICSPEECH_NVDA_MASTER` set explicitly. The Hermes native Python can compile deployed paths but may lack `configobj`; a dependency error there is not evidence of a feature regression.
- Use an explicit Hermes scratch-directory path for deployment manifests on Windows if the process's `TMPDIR` unexpectedly resolves to system Temp.
- For a strict no-config-change deployment, snapshot exact configuration/preset file bytes into the external backup as well as recording hashes. Enumerate the configuration file set again after isolated startup, so newly created or removed files cannot escape a fixed-path hash check. Keep any rollback script scoped to changed runtime files and their affected caches; never restore configuration as part of an ordinary runtime rollback.
- For deployed startup verification without touching live NVDA, run the existing core harness startup test in a separate native-Python process, repoint its `ROOT` and import search path to deployed `globalPlugins`, and disable bytecode writes. Isolate APPDATA/LOCALAPPDATA plus `nvda_settings_backup._CONFIG_FOLDER_OVERRIDE` and `schemes.store._ROOT_OVERRIDE` under the backup/bench before plugin construction. Assert every loaded `globalPlugins.*` module originates under the deployed tree, then recheck runtime, config, installed-state, and unchanged-source hashes after the smoke. This tests the composed runtime rather than accidentally importing the checkout.

### Startup-smoke isolation ordering

The core startup test deletes and reimports `globalPlugins._speech_core*` before constructing the plugin. Setting file-store overrides on those modules before invoking the test is therefore insufficient. In the isolated smoke process, intercept the test's `importlib.import_module('globalPlugins.classicSpeech')` return, apply `_CONFIG_FOLDER_OVERRIDE` and `_ROOT_OVERRIDE` to the freshly imported modules before returning control to plugin construction, and retain isolated APPDATA/LOCALAPPDATA. Assert deployed-module origins and rehash live configuration afterward. For a feature-delta deployment, snapshot unrelated bytecode as well as source and remove only caches belonging to the changed module stems.

## Voice Profile callback deployment example

Feature-owned exact-copy modules:

```text
_speech_core/prosody_routing.py
_speech_core/voice_profile_runtime.py
```

Entry-point hunks:

- import callback lifecycle install/uninstall and Remote-copy helper;
- install coordinator during plugin initialization;
- uninstall/restore during termination;
- use the Remote-safe sequence copier in both class-level and already-registered follower paths.

Unrelated Mode Indication runtime files were preserved byte-for-byte from the pre-deployment backup. The deployed result was explicitly reported as a composed trial, not exact branch parity.
