# ClassicSpeech Web / Browse Mode touch option on non-touch machines

## Trigger
Use this note when Tim reports that the Touch option next to **Trap all non-command gestures from reaching the document** is missing, skipped, or different between two machines.

## Observed investigation pattern
In ClassicSpeech v3/v02, the relevant dialog is:

`v3/v02/_speech_core/settings/web_settings_dialog.py`

The control is created immediately after the trap checkbox:

- `&Trap all non-command gestures from reaching the document`
- `T&ouch navigation elements:`

The installed scratchpad copy can be compared against source at:

`<USER_HOME>\AppData\Roaming\nvda\scratchpad\globalPlugins`

A clean runtime-file diff may show only source-only extras such as `docs`, `tests`, `manifest.ini`, and notes. If `web_settings_dialog.py` and `web_formatting_config.py` match by SHA/source, the issue is not stale deployment.

## Root-cause hypothesis to check
ClassicSpeech mirrors NVDA master and calls:

```python
import touchHandler
self.browseModeTouchNavigationList.Enable(touchHandler.touchSupported())
```

NVDA master does the same thing in `source/gui/settingsDialogs.py` for the Browse Mode panel.

On a computer without detected touch support, `touchHandler.touchSupported()` may return `False`. A disabled `nvdaControls.CustomCheckListBox` may then be skipped or feel absent to a screen-reader user, while the same control is reachable on a machine where touch support is detected.

## Expected behavior and bug separation

Keep the native hardware gate:

```python
self.browseModeTouchNavigationList.Enable(touchHandler.touchSupported())
```

On a desktop without touch hardware, or when a laptop's touch device is disabled, the list is expected to remain present but disabled/greyed out. Do not force-enable it solely to make it reachable. If two machines differ, first compare hardware/Device Manager state and the return value of `touchSupported()`.

Treat these as separate issues:

1. **Hardware gating:** expected disabled state when touch is unsupported.
2. **Checklist speech:** `CustomCheckListBox` item/state announcements may sound verbose or confusing and should be tested independently.
3. **Apply dirty state:** bind item changes to `wx.EVT_CHECKLISTBOX`, call `evt.Skip()` for the native accessibility notification, and behaviorally verify that a toggle reveals/enables Apply.

Only diverge from NVDA's native hardware gate after an explicit user decision and a documented accessibility rationale.

## Verification
After any patch:

1. Compile the active ClassicSpeech tree:
   `python -m py_compile classicSpeech.py _speech_core/*.py _speech_core/processors/*.py _speech_core/settings/*.py _speech_core/base_processor/*.py tests/*.py`
2. Run the v3/v02 harness sweep, including `classic_speech_web_settings_harness.py`.
3. Compare source vs scratchpad runtime files if diagnosing installed behavior.
4. State whether live NVDA dialog navigation was actually tested; static harness success is not the same as screen-reader reachability.
