# ClassicSpeech v4 Windows Toast Routing

## Trigger

Use this reference when incoming Windows toast notifications are silent while Notification Center navigation still speaks, or when considering System Voice routing for notifications.

## Separate the two paths

- **Notification Center navigation** is ordinary focus speech. Keep it native unless a distinct supported requirement says otherwise.
- **Incoming transient Windows toasts** use NVDA UIA toast overlays and `Notification.event_alert()`, which calls `speech.speakObject(..., reason=FOCUS)` when NVDA Presentation > Report help balloons is enabled.

Do not treat either as generic `ui.message`.

## NVDA master facts

- UIA toast overlay classes include `Toast_win8` and `Toast_win10` in `source/NVDAObjects/UIA/__init__.py`.
- Toast overlay events call `Notification.event_alert()`.
- `source/NVDAObjects/behaviors.py:Notification.event_alert` is gated by `config.conf["presentation"]["reportHelpBalloons"]`.

## Historical issue, not a global routing prohibition

Driver-sensitive full-profile transactions previously made a toast inaudible despite reaching the speech filter without a logged exception. Diagnose that on the affected runtime; do not infer that all toast System Voice routing is unsafe. Current source, baseline regression tests and explicit user approval govern preservation of working behavior.

For text-only compaction, preserve the existing dedicated-toast System route and lifecycle calls exactly. Do not remove profiles, bypass schemes or change message priority. Keep ordinary Notification Center focus speech and generic UIA notifications outside this dedicated-arrival adapter. New routing behavior or removal requires a separately authorized change.

## Diagnosis sequence

1. Confirm the event is present in `nvda.log` and inspect its ClassicSpeech filter input.
2. Check `reportHelpBalloons` before blaming the add-on.
3. Determine whether profile-trigger commands surround the incoming toast sequence. If they do, the toast is not native, even if the configured voice appears visually similar.
4. Compare a working scratchpad archive with the target source using whole-tree diff plus hashes of `classicSpeech.py` and `_speech_core/prosody_routing.py`. Do not assume an older archive differs merely because behavior differs.
5. Preserve working Notification Center navigation and baseline toast routing; add a narrow regression for the explicitly authorized behavior.

## Required regression

Stub the three dedicated toast entry points:

- `Toast_win8.event_UIA_toolTipOpened`
- `Toast_win10.event_UIA_window_windowOpen`
- `Toast_win10.event_UIA_toolTipOpened`

Preserve the existing `WindowsToastSystemVoiceTests` regression unchanged: dedicated arrivals use the baseline System profile and termination restores the original methods. For compaction, additionally verify enabled/disabled formatting leaves profile calls, route precedence, schemes, message completion commands and raw history intact. Use actual supported overlay methods for native-source harnesses; some NVDA versions lack the Win10 tooltip alias. Assert restoration of both text-context and voice wrappers, not absence of profile routing.
