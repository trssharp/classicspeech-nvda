# Permanent ClassicSpeech Edge-notification panel

Use this when bringing the practical, browser-native notification controls of `MSEdgeDiscardAnnouncements` into ClassicSpeech.

## Evidence baseline

The installed add-on `MSEdgeDiscardAnnouncements` v0.10.3 is an Edge app module. Its relevant handler is:

```python
def event_UIA_notification(self, obj, nextHandler, activityId=None, **kwargs):
    if activityId in self.activityIDs:
        return
    nextHandler()
```

It receives a structured Edge UIA `activityId`; it is not a virtual-buffer lifecycle mechanism. Its settings are dynamically registered only while Edge's app module is active. A permanent ClassicSpeech setting surface must therefore live in ClassicSpeech's existing Web / Browse Mode dialog, while the actual event handler lives in `appModules/msedge.py` and activates only for Edge.

The known add-on catalog includes `PageLoading`, `RefreshingPage`, tabs/windows, downloads, back/forward, search mode, autofill, content settings, updates, zoom, and suggestions. Treat it as a discovery catalog, not as a blanket compatibility promise: validate every ID that ClassicSpeech exposes on the current Edge/NVDA build.

## Architecture

Keep three scopes distinct:

```text
Shared Page Ready
  Current focused virtual buffer became ready.
  Browser-neutral; keep it independent of Edge native notices.

Edge native notification policy
  Exact Edge UIA Activity IDs only.
  Does not claim that a virtual buffer is ready or loaded.

Firefox policy
  A separate Gecko/IA2 investigation; never reuse Edge UIA assumptions.
```

If Page Ready is regrouped later, move it to a shared **Page lifecycle** group, not an Edge or Firefox panel.

## Implementation rules

1. Create a focused feature branch. Read the current external add-on source and the active NVDA source before writing an app module.
2. Store Edge preferences in their own ClassicSpeech configuration subtree and declare every key in `_speech_core/plugin_config.py`. Do not reuse `pageSummaryData`.
3. Make the Web / Browse Mode dialog permanently expose a **Microsoft Edge Notifications** category, whether or not Edge is open.
4. Use the established Token Editor interaction for the complete known-Activity-ID checklist. Its semantics are deliberately the same, not inverted:
   - checked = announce / let the event be handled;
   - unchecked = suppress that exact Edge activity;
   - `F2` = save a trimmed custom replacement message;
   - `Delete` = clear that custom message and restore native Edge wording;
   - `Shift+F10` = expose equivalent menu actions.
   A custom message applies only while the item is checked. F2 does not silently re-enable an unchecked item, matching Token Editor's independent rename and mute state. Use a clear category description rather than repeating checked/unchecked status in every checklist row; native checkbox state already conveys it.
5. Tim explicitly chose to replicate the installed add-on's effective defaults for this compatibility migration: seven enabled/native IDs (`HubDownloadsNewDownload`, `HubDownloadsCompleteState`, `PageZoom`, `RemoveSuggestion`, `ContentSettingNotification`, `ExcelAutofillSuggestionTriggered`, and the one `UpdateNotification`) and the remaining ordinary IDs suppressed. Do not carry forward duplicated config rows: `UpdateNotification` is one setting, and the upstream add-on's later `default=true` definition is its effective default.
6. Store only canonical activity IDs, not display labels. Normalize unknown/duplicate/non-string IDs in stable registry order. A missing/malformed config value falls back to the effective defaults, while an explicitly saved empty enabled list remains empty. Keep custom messages independently persisted, even if the activity is currently suppressed.
7. In the Edge app module, handle only an explicit, tested allowlist of activity IDs. Guard absent/non-string `activityId` values. For an unowned or enabled-native event call `nextHandler()` exactly once; for a suppressed event return without it; for an enabled customized event call `ui.message(custom)` exactly once and return without native delivery. Do not add a global-plugin UIA handler.
8. Do not copy unrelated external-add-on behavior just because it lives in the same repository: its UIA text COM-error overlays and address-bar suggestion manipulation are separate behavior changes requiring their own evidence and tests.
9. Reimplement the behavior from the public event contract rather than copying source. Preserve appropriate attribution/licensing if any code is actually derived.

## Test and rollout sequence

1. Harness-first: config normalization/spec coverage; canonical 27-ID registry coverage; permanent panel placement and Apply/Cancel/Close restoration; app-module allowlist and exact `nextHandler`/custom-message behavior.
2. Implement the full ordinary known-ID registry as one list, excluding the duplicate `UpdateNotification` row and non-notification `ShowSuggestions` behavior. Treat special download foreground-flood heuristics, if later desired, as their own named and tested policy rather than generic ID matching.
3. For live tests, temporarily disable (do not delete) `MSEdgeDiscardAnnouncements`. Both add-ons provide an `appModules.msedge` implementation; package-path ordering makes one inert rather than safely composing them.
4. Test native, suppressed, and replacement modes separately. Confirm that unrelated/unknown Edge notices still pass through.
5. Package `appModules/msedge.py` at archive-root `appModules/msedge.py`, rather than beneath `globalPlugins`, and assert that exact archive member in packaging tests.
6. Deploy with the normal timestamped Scratchpad backup/source-runtime comparison. Do not restart NVDA automatically; audible validation is a separate explicit step.

## Completion boundary

This work gives ClassicSpeech **Edge native-notification compatibility**, not full web-browser parity. It cannot solve Firefox Gecko chatter, Chrome behavior, new/unrecognized Edge IDs, or virtual-buffer readiness. Keep it separate from the shared Page Ready feature.
