# ClassicSpeech notification-delivery evidence ladder

Use this before attributing a missed Windows notification, toast, or live announcement to ClassicSpeech, NVDA, or a Voice Profile route.

## Causal order

```text
Windows notification policy / Focus Assist
→ Windows notification delivery
→ NVDA toast or notification event
→ add-on callback / routing
→ speech output
```

A failure at an earlier layer means later layers cannot be the cause of a missing announcement.

## Required investigation order

1. **Check Windows Do Not Disturb / Focus Assist state and automatic rules first.**
   On Windows, inspect:

   ```text
   HKCU\SOFTWARE\Microsoft\Windows\CurrentVersion\Notifications\QuietHours
   ```

   `QuietHoursServiceState = 0` means the service is currently off. `FullScreenProcess` records the process Windows last treated as full-screen; it is evidence of a possible automatic-rule trigger, not proof the process is actively controlling the screen.

2. **Identify whether a background utility is falsely triggering the full-screen rule.**
   A resident `cua-driver.exe` (Hermes Computer Use) can be classified as a full-screen process by Windows even while idle. The practical remedy is to disable only:

   ```text
   Settings → System → Notifications → Turn on do not disturb automatically
   → When using an app in full-screen mode → Off
   ```

   Preserve manual Do Not Disturb and unrelated schedule/game rules unless the user asks otherwise.

3. **Check the active NVDA log and configuration.**
   On this host, current/previous logs are normally under:

   ```text
   <USER_HOME>\AppData\Local\Temp\nvda.log
   <USER_HOME>\AppData\Local\Temp\nvda-old.log
   ```

   Verify the loaded add-on path, the event/script timestamp, and whether NVDA ever received/scheduled the message before examining ClassicSpeech routing.

4. **Only then inspect ClassicSpeech source, callbacks, and live routing.**
   Preserve working routes until event delivery is proven. Do not add a ClassicSpeech workaround to compensate for a suppressed Windows notification.

## Automated live toast checks

Use Windows PowerShell WinRT `Windows.UI.Notifications.ToastNotificationManager` and `Windows.Data.Xml.Dom.XmlDocument` to send clearly labeled `ToastGeneric` tests. Discover the installed app identity with `Get-StartApps`; Hermes is `com.nousresearch.hermes` on this host. Use unique test IDs, a dedicated `ClassicSpeechTests` group and short duration. Do not activate test actions or change notification settings. A system `dismiss` action can exercise the Actions-bearing layout safely.

Record the NVDA log byte offset before submission, wait a bounded interval, and parse only the appended window for that unique ID. Assert exact leading-prefix removal, preserved body/commands, System profile enter/exit and restored variant. Save evidence under the explicit Hermes cache/scratch path; the shell TMPDIR may unexpectedly resolve to system Temp. Nonzero QuietHoursServiceState alone is not proof delivery is blocked: actual submission/event evidence takes precedence. Live WinRT tests have produced both comma-separated notification names and names with `. Actions. 1 of 1` plus a separate `window` speech item. Preserve words such as Actions/window or New notification from inside the message; no blanket substring deletion.

### Reproducible submission recipe

Run this through Windows PowerShell, with a unique test ID per submission and an app identity discovered above:

```powershell
[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType=WindowsRuntime] > $null
[Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType=WindowsRuntime] > $null
$xml = New-Object Windows.Data.Xml.Dom.XmlDocument
$xml.LoadXml('<toast duration="short"><visual><binding template="ToastGeneric"><text>ClassicSpeech automated test UNIQUE-ID</text><text>Keep this message ending: 2 of 3</text></binding></visual></toast>')
$toast = [Windows.UI.Notifications.ToastNotification]::new($xml)
$toast.Tag = 'UNIQUE-ID'
$toast.Group = 'ClassicSpeechTests'
[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('com.nousresearch.hermes').Show($toast)
```

For the action-bearing case, add `<actions><action content="Dismiss test" arguments="dismiss" activationType="system"/></actions>` directly before `</toast>`. Escape dynamic body text as XML rather than interpolating it raw.

Before sending the tests, tell the listener that deliberately embedded Actions/window words and a message count should remain; distinguish them from the Windows-added suffix so expected speech is not mistaken for a regression. Run a basic toast, an action-bearing toast with Actions/window in the body, and a toast whose actual message ends in a count such as `2 of 3`. Assert that body text survives byte-for-byte while only the separately appended recognized scaffold disappears. Check profile entry, exit and restoration against the observed pre-test variant rather than hard-coding a variant number. Persist each test's appended log and parsed result before the next submission. A successful submission API call is not proof of delivery; require both input and output records with the unique ID.

Separate real delivery coverage from harness coverage: live Windows may keep emitting `1 of 1` even across several tests. Report alternate counts as synthetic coverage unless the log actually contains them; do not claim queued/multiple-count behavior was live-tested from a message body containing a count.

Filter-output logs describe the core filter before outer scheme processing, not recorded audio. Keep automated live evidence distinct from audible user validation. After an explicitly authorized restart, verify ClassicSpeech startup and NVDA initialization, then ask whether speech recovered normally; do not infer audible recovery from process existence.

## Computer Use cleanup caution

Hermes may keep a gateway-owned `cua-driver.exe mcp` resident for optional native desktop control. An older orphan can also survive after its parent exits. Removing a stale process does not solve the notification issue while the gateway-owned driver remains; disabling Windows' full-screen automatic rule does.

If a gateway restart is needed to recreate a stale computer-use session, do it from a shell outside the running gateway; a gateway cannot safely restart itself from inside its own live process.
