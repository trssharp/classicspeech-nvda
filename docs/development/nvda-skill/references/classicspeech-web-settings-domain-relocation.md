# ClassicSpeech Web Settings domain relocation

Use when relocating the native Web / Browse Mode settings helpers and dialog into `_speech_core/settings/web/`.

## Destination contract

Create the package:

- `web/__init__.py` re-exports `WebBrowseSettingsDialog` and `WebSettingsDialog`.
- `web/formatting_config.py`
- `web/summary_config.py`
- `web/dialog.py`

Update the package barrel (`_speech_core/settings/__init__.py`) to import the dialog names from `.web`, preserving existing public exports.

## Import-depth map

After moving `web_settings_dialog.py` from `settings/` to `settings/web/`:

- settings-local modules become parent imports: `..edge_notifications_config`, `..edge_notifications_panel`, `..dialog_transactions`.
- web-local modules use `.summary_config` and `.formatting_config`.
- `_speech_core/processors/web/summary` becomes `...processors.web.summary`.

After moving `web_summary_config.py`, its summary processor import also becomes `...processors.web.summary`.

Update external callers in `classicSpeech.py`, `appModules/msedge.py`, `processors/web/page_entry.py`, and all focused harnesses. Keep Page Orientation behavior unchanged; it needs only the relocated config import.

## TDD and verification

1. Change focused test imports and source-path expectations first. Include Web Settings, Web Summary, Edge Notifications, shared settings transactions, Page Orientation, Document Settings, and packaging.
2. Run focused harnesses before creating the package. Expected RED evidence is `ModuleNotFoundError` for `settings.web` and package-member absence.
3. Move with `git mv`, then add the minimal `web/__init__.py` compatibility export.
4. Run the focused Web, Summary, Edge, transaction, Page Orientation, Document, and packaging harnesses plus `py_compile` for production modules.
5. Make packaging assert all nested members exist and the three obsolete root settings members are absent.
6. Run `git grep -nE 'settings\.(web_summary_config|web_formatting_config|web_settings_dialog)' -- '*.py'` and `git diff --check`.

## Baseline-test caution

A broad Document Settings source scan may already conflict with the approved Page Orientation implementation (for example, its native-fidelity fallback uses `speech.speakTextInfo`). Before modifying that unrelated test or runtime, prove the behavior existed at `HEAD` with `git show HEAD:<path>`. Report the pre-existing failure separately; do not expand a settings-layout relocation into a Page Orientation change.
