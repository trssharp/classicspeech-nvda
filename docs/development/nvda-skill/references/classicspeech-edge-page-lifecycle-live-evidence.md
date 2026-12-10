# ClassicSpeech Edge page-lifecycle live evidence

Use when Edge’s native page-start/completion announcements appear to overlap with ClassicSpeech Page Ready.

## Evidence-first workflow

1. Inspect the **active NVDA log actually used by the running instance** before proposing a probe, a new option, or a source-level explanation. On this host, the running log was `<USER_HOME>\AppData\Local\Temp\nvda.log`; verify from its current startup header rather than assuming the config directory is the log directory.
2. Search the local time window around the user’s navigation or refresh for `Input:`, `ClassicSpeech debug: filter input`, and `Speaking` records.
3. Keep three facts distinct:
   - a literal speech message observed in the speech pipeline;
   - an Edge UIA `activityId` (only proven when captured at that handler);
   - ClassicSpeech’s focused-virtual-buffer Ready lifecycle.
   Do not infer one from another merely because their English labels are similar.

## Confirmed July 24, 2026 reproduction

Read the whole surrounding chronology, not only the first matching line. The active log recorded this sequence:

```text
10:25:09.920  Page loading: not checked
10:25:11.918  Space pressed on Page loading
10:25:11.944  checked
10:25:11.947  Page loading: checked
10:25:15.054  Input: F5
10:25:15.100  Speaking: Loading page
10:25:15.525  Speaking: Loading complete
```

It then repeated for address-bar navigation at `10:25:24.499` / `10:25:25.015`. Thus, enabling the existing `PageLoading` item lets both native literal sequences through. The log proves those are independently spoken messages, but does **not** by itself expose their UIA activity IDs or prove that `Loading complete` is ClassicSpeech Page Ready.

## Implemented product boundary

Preserve the working general Edge notification list and do not globally filter literal speech. The narrow Edge app-module policy is:

- Only actual `activityId == "PageLoading"` and exact trimmed display strings are special-cased.
- `Loading page` retains the existing PageLoading enabled/suppressed/native policy; its existing F2 custom message applies **only** to this start event.
- `Loading complete` never reuses the start custom message. If ClassicSpeech Page Ready is enabled, suppress the native Edge completion so the shared customizable Ready message has sole ownership. If Page Ready is off, retain the existing PageLoading enabled/suppressed policy, delivering native completion only when that item is enabled.
- Other PageLoading display text, all other activity IDs, unknown IDs, and malformed-config fail-open behavior remain unchanged.

This was covered by the focused Edge handler harness and Page Ready harness. It requires no new checkbox, pseudo activity ID, settings migration, or global speech filter.

## Diagnostic boundary

If the active log lacks activity IDs, ask before adding or deploying a debug-only, privacy-preserving handler probe. A user who says they do not need diagnostics has declined that extra work; do not create/deploy it speculatively. Do not leave an unrequested source-only diagnostic commit in the feature branch: remove it before delivering the requested behavior.

## Communication pitfall

When a user points to the familiar active NVDA log, acknowledge and inspect that exact file directly. Do not over-explain `%APPDATA%` versus `%LOCALAPPDATA%` paths or claim the log has no relevant evidence until the active log has been searched.
