# ClassicSpeech settings refactor and NVDA settings-dialog lessons

Session-derived notes for `<USER_HOME>\Documents\development\nvda development\nvda verbosity addon\v2\v01`.

## Settings package structure

The former monolithic `_speech_core/settings.py` was split into an `_speech_core/settings/` package:

- `__init__.py` preserves public compatibility exports for existing imports.
- `constants.py` owns shared constants and choice lists.
- `config_core.py` owns shared primitives: base ClassicSpeech section access, plain-data copying, live plugin/verbosity-manager lookup, section replacement, and shared NVDA setting wrappers.
- `config.py` is now a compatibility shim/barrel that re-exports helpers for older imports and shared orchestration code such as `dialog.py`.
- Panel-specific config modules own their own settings helpers: `advanced_config.py`, `hotkeys_config.py`, `key_labels_config.py`, `menus_config.py`, `misc_config.py`, `profile_config.py`, `shape_config.py`, and `text_processing_config.py`.
- `accessibility.py` owns panel accessible-description helpers.
- `dialog.py` owns `ClassicSpeechDialog` and may continue importing from the `config.py` shim while panel files import their direct `*_config.py` modules.
- panel/model files: `verbosity_panel.py`, `token_editor_panel.py`, `speech_timing_panel.py`, `menus_panel.py`, `key_labels_panel.py`, `hotkeys_panel.py`, `misc_panel.py`, `rename_list_panel.py`.

Keep all new settings files under Tim's 1000-line rule. In the v2/v02 panel-config split, `config.py` shrank to about 163 lines and the largest settings file was `dialog.py` at about 397 lines.

## NVDA master dialog lessons

NVDA master’s `source/gui/settingsDialogs.py` uses a different architecture from the original ClassicSpeech dialog:

- `MultiCategorySettingsDialog` + `SettingsPanel` classes.
- category control: `nvdaControls.AutoWidthColumnListCtrl`, not a plain `wx.ListBox`.
- panel host: `wx.lib.scrolledpanel.ScrolledPanel`.
- panel lifecycle hooks: `onPanelActivated`, `onPanelDeactivated`, `onSave`, `onDiscard`, `isValid`, `postSave`.
- panel accessibility: `SettingsPanelAccessible` exposes role `ROLE_SYSTEM_PROPERTYPAGE` and the panel description.

ClassicSpeech should continue moving toward this model rather than hand-managing every panel inside one dialog object.

## Position-info finding

Tim reported that ClassicSpeech settings needed NVDA’s “Guess object position information when unavailable” enabled for position info to speak, while NVDA’s own settings dialog did not.

Source-backed reason:

- In NVDA master, `guessObjectPositionInformationWhenUnavailable` only controls a legacy IAccessible fallback in `NVDAObjects/IAccessible/__init__.py`: child ID + parent child count.
- Normal position info can come from real accessibility data, including UIA `PositionInSet` / `SizeOfSet`, IA2 `groupPosition`, encoded descriptions, or list-view/table implementations.
- A plain `wx.ListBox` may force NVDA into fallback/guess territory. NVDA’s settings categories use `AutoWidthColumnListCtrl`, which exposes more list-view-like data.

ClassicSpeech’s first refactor pass therefore changed the category list to prefer `gui.nvdaControls.AutoWidthColumnListCtrl`, used a `ScrolledPanel` host, and changed rename/checklist panels to prefer `nvdaControls.CustomCheckListBox` when available.

## Refactor pitfalls discovered

1. `python -m py_compile` is not enough for a package split. It catches syntax errors but not all runtime import/export mistakes.
   - Example crash: `misc_panel.py` imported `_FALLBACK_SPEECH_DELAY_CHOICES` from `settings.constants`, but the constant had accidentally remained only in `settings.config`.
   - Add an import-resolution check that parses relative imports or actually imports modules under stubs where possible.
2. When replacing a module file with a package of the same name, deployment must remove the old deployed file.
   - Example: scratchpad still had `_speech_core/settings.py` while source had `_speech_core/settings/`; deploy the whole `_speech_core` directory cleanly, or explicitly delete stale `settings.py`.
3. Keep backward-compatible aliases for constants moved during a split when panel code already imports the old/private name.
   - Example: define both `FALLBACK_SPEECH_DELAY_CHOICES` and `_FALLBACK_SPEECH_DELAY_CHOICES` in `constants.py`.
4. Patch carefully after using fuzzy/manual replacement. Re-read the changed section and rerun syntax checks; accidental deletions of nearby constants or handler bodies can pass unnoticed until import/runtime checks.

## Named presentation libraries and coordinated working panels

- Store reusable presentation snapshots as explicit-version, named-domain payloads with a deliberate capture/apply allowlist. Preserve unknown future domains opaquely, but never apply them. Keep current native/personal settings when a record or version is invalid; do not silently substitute a factory snapshot. Audit menu, hotkey, verbosity and selected Misc ownership and native-setting side effects independently before extending the allowlist.
- Stage a library independently of runtime preview and persist only its dedicated base-only field through the existing settings-file boundary. Do not call broad `save_profile_data` or `config.save` from library CRUD. Verify unrelated verbosity profiles remain byte/content-equivalent after actual dialog Apply, not only after model methods.
- Merge only each working panel's owned fields into the latest live state before preview. Separate Token Editor and Timing copies can otherwise revert each other's changes. Explicit preset Load must reload both working controls before preview; test alternating edits and repeated Load with mutable constructor-level control doubles.
- Restore raw transaction data after runtime setters that materialize absent defaults, and reload the manager's shape from restored configuration. A verbosity-only `set_profile` can leave a cancelled timing/token preview live. Restore captured native preferences after runtime reconstruction so it cannot overwrite their rollback baseline.
- JSON held in a ConfigObj string must escape percent signs (for example as JSON `\\u0025`) so user-provided `%(name)s` text is not interpreted as interpolation. Exercise the actual settings.ini/ConfigObj write/read, not only `json.loads`.
- Native timing choices must represent valid nonstandard persisted/preset values rather than displaying a fallback index that silently overwrites them on Apply. Keep unsupported existing current values live even when the preset format deliberately bounds new snapshots.

## Verification recipe for future settings refactors

After any settings-package change, run at least:

```sh
python v2/v01/tests/classic_speech_core_harness.py && \
python -m py_compile \
  v2/v01/classicSpeech.py \
  v2/v01/_speech_core/*.py \
  v2/v01/_speech_core/processors/*.py \
  v2/v01/_speech_core/settings/*.py \
  v2/v01/tests/classic_speech_core_harness.py
```

Then run the core harness. It now includes `PluginStartupTests.test_global_plugin_imports_like_nvda_startup`, which stubs enough NVDA modules to import `globalPlugins.classicSpeech`, instantiate `GlobalPlugin`, and terminate it. This catches startup/import crashes that `py_compile` misses.

Also run an import/export consistency check over `_speech_core/settings/*.py`: parse `from .<module> import <name>` statements and confirm each imported name exists in the target module. This catches the `_FALLBACK_SPEECH_DELAY_CHOICES` class of startup crash that `py_compile` misses.

If testing via NVDA scratchpad, deploy by replacing `classicSpeech.py` and the entire `_speech_core/` directory after making a timestamped backup. Verify the deployed scratchpad has `_speech_core/settings/constants.py` and no stale `_speech_core/settings.py` when the source uses a settings package.
