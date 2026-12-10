# ClassicSpeech Edge UIA runtime and package gate

Use this after the permanent Edge notification configuration/panel already exists and the task is to add the **runtime** policy.

## Scope and source contract

- Implement the add-on app module as root-level `appModules/msedge.py` — **not** under `globalPlugins/`.
- Import the existing `globalPlugins._speech_core.settings.edge_notifications_config` registry; do not duplicate its Activity-ID list or defaults.
- Match NVDA's notification contract defensively:

  ```python
  def event_UIA_notification(
      self, obj, nextHandler,
      notificationKind=None, notificationProcessing=None,
      displayString=None, activityId=None, **kwargs,
  ):
  ```

- Only registry-owned, string `activityId` values are policy-controlled. For `None`, non-string, and unknown IDs, call `nextHandler()` once and return.
- Read enabled IDs and custom messages **for each event** so settings take effect without an NVDA restart.
- For a recognized ID:
  - disabled → return without native delivery;
  - enabled + nonblank custom text → `ui.message(custom)` once, then return;
  - enabled + no custom text → `nextHandler()` once.
- If config access is malformed or throws, fail open with one `nextHandler()` call for recognized events. Do not let a broken preference block native NVDA announcements.

## Deliberate exclusions

Keep this a narrow Activity-ID policy. Do not import/copy unrelated external add-on behavior such as `ShowSuggestions`, UIA text/COM-error overlays, address-bar manipulation, or heuristic download foreground suppression. A foreground/download heuristic requires a real, separately tested NVDA UIA focus/tree predicate; source-string checks are not behavioral proof.

## Harness-first regression gate

Extend `tests/classic_speech_edge_notifications_harness.py` before implementing. Stub only `appModuleHandler`, `ui`, the `appModules` namespace, and the existing ClassicSpeech config harness. Prove:

1. current/future UIA arguments are accepted;
2. unknown, `None`, and non-string IDs delegate once without `ui.message`;
3. recognized suppressed IDs swallow delivery;
4. enabled custom IDs speak the normalized custom message and skip native delivery;
5. enabled native IDs delegate once;
6. changing config between calls changes routing immediately;
7. a thrown config helper fails open;
8. a narrow source guard excludes unrelated mechanisms.

## Package gate

The add-on builder must add the full root `appModules/` directory to the archive, preserving paths such as `appModules/msedge.py`. Require that exact ZIP member alongside `manifest.ini` and root `globalPlugins` runtime modules. The focused harness should build with a fixed date and inspect the real produced archive, not only assert a source string.

Run at minimum:

```sh
python tests/classic_speech_edge_notifications_harness.py
python tests/classic_speech_web_settings_harness.py
python tests/classic_speech_web_summary_harness.py
python tests/classic_speech_core_harness.py
python tests/classic_speech_nvda_master_harness.py
python -m compileall -q classicSpeech.py page_orientation_runtime.py _speech_core appModules scripts/package_addon.py
python scripts/package_addon.py --date 2001-02-05
```

Inspect the ZIP and assert `appModules/msedge.py` exists. Passing source/harness/package checks do not replace a later live NVDA/Edge audible test; do not restart NVDA automatically.
