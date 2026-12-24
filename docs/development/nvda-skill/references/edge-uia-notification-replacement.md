# Replacing an NVDA Edge UIA-notification add-on inside an add-on

## Scope boundary
Treat this as two distinct feature classes:

1. **Ordinary Edge UIA notifications** — handle in `appModules/msedge.py` by exact `activityId` only. A per-activity list can safely offer: checked = announce natively, unchecked = suppress, F2 = custom replacement, Delete = restore native text.
2. **Object/overlay compatibility** — address-bar suggestion behavior and editable-text COM recovery are not notification rows. Give suggestions a separate ordinary checkbox; keep any COM recovery narrow, automatic, and independently live-tested.

Do not mix browser-native UIA notifications with shared Browse Mode buffer readiness. A Page Ready feature means NVDA’s buffer is usable; Edge `PageLoading` is a browser notification category and may not distinguish start from completion.

## Permanent, accessible settings pattern
- Put the Edge checklist in a **permanent** Web/Browse settings category even when Edge is not open.
- Reuse the existing Token Editor checklist interaction: Space toggles; F2 edits custom text; Delete clears custom text. Keep custom text independent of checked state.
- Use concise item-only labels; native checklist state already communicates on/off. Show a suffix only when useful, e.g. `custom message: Loading page`.
- Transactional dialogs must snapshot Edge config on open, live-apply changes, advance the snapshot on Apply, and restore it on both Cancel and Close. Test intentionally empty selections as well as default values.

## Config and event contract
- Keep a fixed, ordered registry of canonical Activity IDs. Persist IDs, never labels.
- Normalize malformed saved data to known defaults; preserve a deliberately empty saved list.
- Read the settings on every `event_UIA_notification`, not only at app-focus time.
- Unknown/missing Activity IDs: call `nextHandler()` exactly once.
- Known suppressed ID: return without native handling.
- Known enabled ID with custom text: speak exactly one replacement and do not call native handling.
- Known enabled native ID: call `nextHandler()` exactly once.

## Collision and validation
A ClassicSpeech `appModules/msedge.py` collides with another installed Edge add-on supplying the same module. For a live trial, temporarily disable—not delete—the other add-on. Do not claim a full replacement until both normal UIA notifications and any intentionally ported address-bar/text compatibility behavior have been live-tested in current Edge.
