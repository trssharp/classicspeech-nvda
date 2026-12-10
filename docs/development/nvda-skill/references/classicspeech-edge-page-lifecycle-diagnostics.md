# ClassicSpeech Edge page-lifecycle diagnostics

Use when a user reports Edge page-start or completion speech and wants narrowly configurable loading/ready feedback without changing the integrated Edge-notification replacement.

## Product boundary

Do not treat the permanent Edge notification panel as disposable scope creep merely because many non-lifecycle activities are obscure. It is a practical replacement for the unavailable `MSEdgeDiscardAnnouncements` add-on. Preserve its existing behavior unless a concrete regression calls for change.

Keep these routes distinct:

```text
Edge PageLoading activity ID
  Browser-native UIA page-start notification.
  Edge-specific; independently enable/disable/customize through the Edge panel.

ClassicSpeech Notify when page is ready
  Shared focused virtual-buffer readiness notification.
  Browser-neutral; speaks only after NVDA reports the current document ready.
```

`PageLoading` must not be relabeled as completion, and a ready notification must not claim it is an Edge UIA activity. A future explicit Edge completion Activity ID, if live evidence establishes one, belongs alongside `PageLoading` as a separate Edge checklist item; it must not replace the shared ready path.

## Evidence-first workflow while controls are off

1. Inspect the persisted `classicSpeech` configuration before changing anything:
   - `edgeNotificationData.enabledActivityIds` — `PageLoading` / `RefreshingPage` state.
   - `pageSummaryData.notifyWhenPageReady` and `pageReadyMessage`.
   - `pageLoadSummaryMode`; it is separate presentation behavior and can be enabled while Ready is off.
2. Verify the active scratchpad `appModules/msedge.py` hash matches source and determine whether the legacy add-on is disabled. Do not infer active behavior from source alone.
3. If a user still hears start/completion speech with both lifecycle controls off, do not assume ClassicSpeech emitted it. Add or use a **debug-gated, log-only** UIA probe.
4. The probe must produce one searchable record per Edge UIA notification, including unknown/missing activity IDs, with only:
   - an activity-ID value or safe placeholder;
   - routing decision: `suppressed`, `native`, or `custom`.
5. Never log `displayString`, page title, URL, object name, or arbitrary notification text. Debug off must produce no probe record and event routing must remain byte-for-byte equivalent.
6. Live test in Edge with the lifecycle controls still off. A log result classifies the speech source:
   - recognized `PageLoading` + `suppressed`: ClassicSpeech correctly blocked the Edge start event, so audible start text came from another path;
   - an unknown activity ID + native: consider a future separate, named Edge completion/start row only after repeated useful evidence;
   - no UIA record: the report is outside the Edge app-module notification path; retain shared Ready as the safe completion option.

## Required regression coverage for the diagnostic

Use the real app-module handler harness, not source-string assertions. Cover:

- debug off: no probe record;
- disabled `PageLoading`: `suppressed` and no native handler;
- enabled native event: `native` and exactly one `nextHandler()`;
- enabled custom event: `custom` and exactly one `ui.message()`;
- unknown/missing activity: `native` and exactly one `nextHandler()`;
- no arbitrary `displayString` or other page content appears in the record.

Do not deploy/restart NVDA automatically. Source test and scratchpad deployment are separate from a user-controlled audible test.
