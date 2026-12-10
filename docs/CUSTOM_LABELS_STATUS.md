# Custom Labels — local implementation checkpoint

## Library management in General Settings (source only)

- Visual/Tab order: **Enable custom labels**, **Search labels**, **Applications**, **Saved labels**, **Edit**, **Remove**. Search is case-insensitive and constrained to the selected application. Both native lists retain main OK on Enter or numpad Enter; edits do not require a live target.
- Apply/OK commits enable, edits and removals as one validated replacement. A changed or missing edited row rejects the whole label batch, and unrelated quick-editor updates are preserved. Cancel/Close discards unapplied work. Name-overlay fallback does not change.
- NVDA master `161905d38`, its venv, unset `PYTHONPATH` and isolated Hermes scratch storage: 62 harnesses, 1,127 passing tests, one opt-in provider test skipped in the full gate. Separate opt-in results: hidden wx Settings 1 passed, production provider bridge 9 passed, external MSAA fixture 6 passed. Logs are `custom-label-library-full-gate.log`, `custom-label-library-settings.log`, and `custom-label-library-native-{wx,provider,fixture}.log` under Hermes scratch.
- Hidden wx tests exercised native widget bindings and window close, but not physical key input, live screen-reader speech or braille. No deployment, NVDA restart, commit or push for this checkpoint.

## Earlier settings consolidation and Scratchpad trial

- **Enable custom labels** is now under **ClassicSpeech → General Settings... → Custom Labels**. Only General Settings' Apply or OK commits the global preference. The separate menu item and preference dialog are gone. Per-control shortcuts still open the Save/Remove/Cancel editor; saving an empty or whitespace-only name removes the override and restores the current native name.
- `scripts/verify.py`: 62 harnesses, 1,120 passed and one opt-in native test skipped. The separate `--native` bridge and fixture suites passed 9 and 6 tests, respectively. `git diff --check` passed.
- The authorized deployment replaced `globalPlugins/classicSpeech.py`, `_speech_core/custom_labels/editor.py`, and `_speech_core/settings/dialog.py` and added `_speech_core/settings/custom_labels_panel.py` under `globalPlugins`. The other 7,540 non-cache Scratchpad files, 22 NVDA configuration files and 134 installed ClassicSpeech files were verified unchanged. The installed copy remains disabled.
- Rollback backup and hash manifest: `../classicspeech-runtime-backups/custom-label-settings-20261210-132751-761562/`. Full gate and deployment logs are `cs-custom-label-settings-full-gate.log` and `cs-custom-label-settings-deploy.log` under the Hermes scratch directory.
- The isolated startup smoke verified 123 deployed module origins and exercised the new category, actual wx checkbox and Apply/OK/Cancel/Close bindings against a disposable library, with other NVDA services stubbed. No automatic restart, live keyboard/audible verification, or commit. Tim can reload NVDA under his control.

## Earlier source checkpoint

- Local feature branch: `feat/custom-control-labels`, based on active `dev` integration commit `1b41c4b` (not rebased onto divergent main).
- Official NVDA reference source refreshed from `84756356cd19a57cfeb4ef265619e54850e06568` to `161905d38f5cc622bf7d9da1b9759824180e4d93`; recursive submodules match. Existing untracked `nul` preserved.
- At this source checkpoint, no commit, push, package, Scratchpad deployment or NVDA restart. Installed/running NVDA and personal configuration unchanged.

## Implemented boundary

Global-plugin labeling for named and unnamed desktop controls, portable app-scoped versioned JSON, safe persistence, and unbound focused and navigator editor commands that explain eligibility refusals. The standalone editor changes only the selected name; the default-off enable setting is in ClassicSpeech preferences. An enabled custom name wins; disable, remove or unload restores the control's current native name. Role/state/value/actions/navigation are not replaced. No separate app modules or NVDA core changes.

Desktop UIA uses the documented source-qualified stable immediate-dialog identity and raw error-preserving provider reads. Native Win32/MSAA uses bounded stable root/container paths, permitting zero-ID root forms while rejecting unproven virtual objects, missing intermediate IDs, duplicates and query failures. See `CUSTOM_LABELS.md` for actual restrictions, including indistinguishable application/root identities, mutation bounds and reconstruction requirements for already-live objects.

## Verification of the named-override and editor update

The full source gate ran 61 harnesses: 1112 passed and one opt-in native test skipped (1113 total). The separate hidden-mode MSAA bridge then passed all 9 tests, including a named override that persists across fixture launches and restores the native name on disable, removal, or unload. The hidden fixture smoke passed all 6 tests. The focused suite ran 36 tests and used wx stand-ins to check the editor's focus, prefill and button set; real NVDA speech and keyboard interaction were not tested. This update was not deployed.

## Verification of the earlier missing-name-only checkpoint

- Pre-change baseline against refreshed NVDA: 58 harnesses, 1061 reported test cases, zero skips, exit 0.
- Final source gate: `scripts/verify.py` printed `Passed all 61 harnesses`, 1106 reported test cases, one explicit opt-in native skip, exit 0.
- Parent separately ran `tests/classic_speech_custom_labels_native_harness.py --native`: 9 tests passed.
- Parent separately ran `tests/classic_speech_custom_labels_fixture_harness.py --native`: 6 tests passed.
- Production native replay exercised actual capture/Library/Runtime/NameOverlay with external MSAA observations and live native window queries, distinct Unicode names for same-ID buttons in separate groups, checkbox label/state, two fresh hidden launches, native-name precedence and edit/remove/disable.
- Independent specification and code-quality reviews approved the scoped native connection. Earlier lifecycle, atomic-save, UIA failure-provenance and menu/unload findings were reproduced, fixed and re-reviewed.
- `git diff --check` passed. No Python source/test/script was newer than the final source-gate log at the final check.
- New runtime modules are 1–225 lines each.

Local evidence in the Hermes scratch directory: `custom-labels-connected-full-gate.log`; parent provider evidence under `native-connection-ht4bmuw3/`; final quality-review provider evidence under `native-connection-llu0f0xb/`.

## Evidence limitations and remaining work

Provider-backed replay uses observed MSAA properties and object doubles with real NVDA AutoPropertyType; it is not a running NVDA speech/navigation test. Native UIA, visible keyboard interaction, audible output and braille were not qualified live. No automatic OCR/spatial suggestions, import/export or rich label manager is implemented in this increment.

Next permitted step after Tim requests a runtime trial: verify source/Scratchpad provenance, back up and deploy only the intended changes, let Tim reload/restart NVDA under his control, then run the visible mock app and audible acceptance procedure. Deployment/restart are not implied by source completion. Import/export follows the proven library; smart-label suggestions remain a separate later design.

## Authorized Scratchpad deployment

Tim authorized Scratchpad deployment after source verification. Copied exactly eight labeling-owned runtime files (entry point, settings-backup helper and six custom-label modules), preserving unrelated runtime bytes and existing app module. Timestamped rollback backup and deployment manifest: `../classicspeech-runtime-backups/custom-labels-20261210-111605-520848/`.

Readback verified all eight source/deployed SHA-256 pairs, complete Scratchpad non-cache inventory, 14 unchanged configuration files, and the installed ClassicSpeech copy still disabled with no state edits. Only two affected bytecode files were removed; compilation outputs were kept outside Scratchpad.

An isolated startup smoke loaded the deployed tree, initialized the default-off labeling runtime with an isolated library path, and passed one startup test. All 122 loaded global-plugin module origins were under deployed Scratchpad. Live configuration and runtime inventory were rechecked afterward. This was not a live NVDA reload, audible speech test or visible app launch. Tim must reload plugins/restart NVDA under his control before the new runtime is active. No commit, push or automatic restart.

## Documentation ownership

ClassicSpeech-specific documents, plans and implementation lessons live under this repository's `docs/`. The default-profile NVDA skill was audited and cleaned: 141 originals hash-preserved in `docs/development/nvda-skill/`, 130 project/mixed supporting files removed, ten reusable references retained, and 133 index links independently verified. See the migration README and manifest. Historical originals are provenance, not current architecture or permission to execute old deployment instructions.
