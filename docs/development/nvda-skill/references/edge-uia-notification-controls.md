# Edge UIA notification controls in NVDA add-ons

Use this when replacing or integrating an Edge-specific NVDA notification add-on.

## Architecture

- Keep ordinary Edge UIA notification policy in `appModules/msedge.py`; do not put it in a global speech filter.
- Use a fixed, canonical Activity-ID registry. Store IDs, not display labels. Deduplicate source lists before exposing settings.
- For each recognized Activity ID, read current configuration per event:
  1. suppressed → return without native delivery;
  2. enabled with nonblank custom message → `ui.message(custom)` once, no native delivery;
  3. enabled without custom message → call `nextHandler()` exactly once.
- Unknown, missing, or non-string Activity IDs must fail open to `nextHandler()` exactly once.
- Avoid unguarded substring checks such as `"HubDownloads" in activityId`; `activityId` can be `None`.

## Accessible settings pattern

A permanent Web/Browse settings category may use a `CustomCheckListBox` with:

- checked = announce;
- unchecked = suppress;
- F2 = custom notification message;
- Delete = restore native message;
- Shift+F10 = context menu.

Use concise item-only labels; native checkbox state already communicates enabled/suppressed. Retain custom text independently from suppression, so F2 does not implicitly re-enable an unchecked item.

When handling `wx.EVT_CHECKLISTBOX`, always call `evt.Skip()` before returning, including during suspended programmatic changes. NVDA's `CustomCheckListBox` needs propagated events to emit its accessibility state-change WinEvent.

## Config and dialog transactions

- Read paths and snapshot/capture helpers must not materialize absent config sections. Only setters should write.
- Snapshots must distinguish an absent settings bucket from an intentionally empty saved list.
- On Cancel/Close, restore the prior raw settings bucket exactly; when the baseline was absent, remove only that bucket and preserve unrelated add-on configuration.
- Apply establishes a new restore baseline.

## Scope boundaries

Keep ordinary UIA notifications separate from Edge address-bar object behavior such as `ShowSuggestions` and from legacy COM editable-text recovery. Those need their own source-derived tests and live Edge validation; do not smuggle them into a generic notification list.

## Packaging and tests

- Add `appModules/` at archive root, not under `globalPlugins/`.
- Assert `appModules/msedge.py` is present in a generated `.nvda-addon` archive.
- Harness the app module with fake `ui.message`, `nextHandler`, and config values. Cover unknown/native, suppressed, custom, per-event live config changes, malformed configuration, and archive membership.
- Do not live-test a ClassicSpeech `appModules.msedge` module while another Edge add-on supplies the same app-module path; disable the old add-on reversibly for the trial.
