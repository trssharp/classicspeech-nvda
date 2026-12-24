# Notification formatting: staged design and evidence gates

Use for notification shortening/filtering inspired by JAWS Notification History and Doug Lee JAM.

## Sources
- https://dlee.org/jam/ : JAM docs (revision 99, 2023) describe removing New notification from, cautious duplicate app suffix cleanup, focus-preserving history navigation, persistent bounded history, optional UIA handling, and consecutive identical-alert suppression. Relative-history common-prefix/suffix shortening explicitly risks removing content; do not copy as an arrival default.
- https://blog.freedomscientific.com/wp-content/uploads/2022/06/FSCast216Transcript-June-2022.html : JAWS rules from selected history, app scope/text matching, speech/sound and braille independently, history exclusion, master rule bypass.
- https://blog.freedomscientific.com/wp-content/uploads/2022/10/FSCast222Transcript-October2022.html : named rules, regex captures and preview before save. Search-index extracts can recover these when direct fetch returns 403; label evidence accordingly.

## Evidence boundary
Never equate absence of current script with notification origin. Focus/value/status events are often scriptless too. Do not infer CharacterModeCommand leakage from a report of spelled words. Speech Viewer text alone is not the raw command stream. The prior Edge/YouTube spelling diagnosis and scriptless bypass proposal were unsupported and must not be reused.

## NVDA boundaries
Current upstream source: Toast_win8/Toast_win10 in source/NVDAObjects/UIA/__init__.py invoke behaviors.Notification.event_alert, which honors presentation.reportHelpBalloons, speaks the object and separately sends braille. Toast_win10 also deduplicates by runtime ID/time. Generic event_UIA_notification instead carries displayString/activityId/notificationProcessing and foreground and priority policies. These are different sources. Inspect the actual supported released NVDA source before implementing; current master inspection does not validate all releases.

Keep transient toast arrival separate from Notification Center focus navigation, browser live regions, app UIA progress messages, and Windows sounds. Preserve native event gating and duplicate guards, and preserve the currently tested/user-approved System Voice and profile wrappers. Historical driver-sensitive toast failures are diagnostic context, not permission to remove baseline routing (see windows-toast-routing reference).

## Small first increment
Tim wants gradual work, starting with speech App name: message instead of New notification from App name. Apply removal universally across genuine notifications from all applications, not via a per-app allowlist or individually configured rules. Different event-source adapters may be needed; distinguish engineering coverage from the user-facing global policy. Propose opt-in compact Windows-toast presentation, off/baseline-equivalent default. Capture representative redacted event metadata and raw speech first. Prefer structured toast app/title/body data; shell host process is not necessarily originating app. Only remove verified localized leading boilerplate and positively identified separators; retain message body exactly. Missing/ambiguous data must fall back to native speech. Never strip matching phrases from arbitrary global speech or change the source object's name globally.

Use a pure formatting helper and narrowly identified toast-arrival context; verify supported overlay/event seam before choosing implementation. Leave braille native initially and document that speech-only scope. Tests: recognized normal/multiline forms, body literal retention, unknown locale and source fallback, same phrase in ordinary documents unchanged, disabled/baseline parity including unchanged message voice, lifecycle cleanup of both wrappers, no duplicate speech, native notification disable honored, unchanged System profile calls and scheme/message-priority semantics with compaction both enabled and disabled. Live audible tests across representative apps are required.

Later: bounded session-only notification history with read-current/previous/next/latest and read-only full-text dialog; then simple app-scoped rules with independent speech/braille/history actions and preview; persistent history, advanced regex, dedupe/coalescing only with concrete need and privacy controls. Preserve original records separately from spoken presentation. Do not mutate the existing Edge policy during phase one.
