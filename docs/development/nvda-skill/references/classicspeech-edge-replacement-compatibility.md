# ClassicSpeech Edge replacement compatibility

Use this when absorbing the behavior of a discontinued NVDA Edge app module into ClassicSpeech.

## Split the source by mechanism before porting

Do not flatten every old setting into an Activity-ID notification checklist.

| Source mechanism | ClassicSpeech placement |
|---|---|
| `event_UIA_notification(..., activityId=...)` | Permanent **Microsoft Edge Notifications** checklist in Web / Browse Mode Settings |
| Omnibox suggestion object handling (`event_NVDAObject_init`, `OmniboxResultView`) | Separate normal checkbox, e.g. **Show address-bar suggestions while typing**; no F2 custom-message behavior |
| Narrow UIA editable-text `COMError` recovery | Internal Edge compatibility safeguard, guarded by exact role/class checks; do not expose it as a notification option |

The panel must be permanent even while Edge is closed; the runtime app module remains Edge-only.

## Notification-list interaction contract

Use the established `RenameListPanel` interaction semantics without token-specific language:

```text
Space: announce or suppress.
F2: set a custom announcement.
Delete: restore the native Edge announcement.
Shift+F10: menu.
```

- **Checked** means native Edge/NVDA handling is allowed.
- **Unchecked** means suppress that exact recognized Activity ID.
- **Checked + custom text** means consume the native notification and emit `ui.message(customText)` once.
- F2 does not implicitly check an unchecked row; custom message storage and mute state are independent, matching Token Editor behavior.
- Use concise item-only captions because native checkbox state already reports on/off. Do not copy legacy `Announce ...` strings, grammar defects, or duplicated state into row text. Include `custom message: ...` only when a replacement exists.

## Fixed Activity-ID registry and effective defaults

Keep a canonical ordered registry; persist Activity IDs, never display labels. The Edge add-on inventory contained 29 rows, a duplicate `UpdateNotification`, and a non-notification `ShowSuggestions`. The ordinary UIA registry has 27 unique IDs. Preserve the old add-on's effective defaults unless the user explicitly requests a new preset:

```text
Enabled/native defaults (7):
HubDownloadsNewDownload
HubDownloadsCompleteState
PageZoom
RemoveSuggestion
ContentSettingNotification
ExcelAutofillSuggestionTriggered
UpdateNotification

All other recognized ordinary Activity IDs default suppressed.
```

`UpdateNotification` must appear once. The legacy add-on declared it twice; its later dictionary entry won, making the effective default enabled.

## Persistence and transaction safety

- Declare `classicSpeech.edgeNotificationData` in the ConfigObj spec and retain ClassicSpeech base-only semantics.
- Store `enabledActivityIds` as a `string_list` and custom replacements as an open string mapping.
- Treat only a literal persisted list as valid `enabledActivityIds`. Missing or malformed containers (string, dict, tuple, set, bytes, iterator) revert to the effective defaults. A deliberately stored empty list remains empty.
- Within a valid list, filter unknown/non-string IDs and duplicates, then return the canonical registry order.
- Trim replacement messages; blank text removes only that mapping.
- Capture/restore both the enabled list and custom message mapping for Apply/Cancel/Close transactions. Malformed snapshot values must restore safe defaults, not accidentally suppress all items.

## Runtime and packaging gates

For a recognized event, read configuration per event rather than caching it at app focus:

1. Unknown or `None` Activity ID: `nextHandler()` exactly once.
2. Suppressed recognized ID: return without native handling.
3. Enabled recognized ID with a custom message: `ui.message()` once, no native handling.
4. Enabled recognized ID without custom text: `nextHandler()` exactly once.

Guard every optional UIA/object property access. Treat the `HubDownloads*` foreground/background flood rule as a separately tested narrow policy; never use unsafe string containment against a possibly null activity ID.

Package `appModules/msedge.py` at archive-root `appModules/msedge.py`, not beneath `globalPlugins/`. Add a ZIP-member assertion to the package builder. An installed legacy Edge add-on already owns an `appModules.msedge` import name: disable it temporarily (do not delete it) for a clean ClassicSpeech scratchpad/live trial, because only one app module wins package-path resolution.

## Evidence gate for unproven legacy workarounds

Porting an old workaround is not proof current Edge still needs it. Add isolated harness coverage first, then live-test with the old add-on disabled:

- verify address-bar suggestions when the dedicated checkbox changes;
- exercise normal caret/text behavior and the historical COM-error path if reproducible;
- remove or defer any compatibility shim that is no longer needed or harms current Edge.

Keep shared Page Ready separate: it represents current NVDA Browse Mode buffer readiness and should not be reclassified as an Edge UIA notification.
