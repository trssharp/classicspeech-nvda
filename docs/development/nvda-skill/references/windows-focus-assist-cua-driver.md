# Windows Focus Assist / Do Not Disturb and computer-use driver

## Use when

Use this evidence ladder when Windows turns on Do Not Disturb / Focus Assist after Hermes computer-use starts, or when a live NVDA / add-on notification appears missing.

## Rule: prove delivery before changing add-on routing

Do not attribute a missed live notification to an NVDA add-on until these layers are separately evidenced:

```text
Windows notification delivery → NVDA event → add-on routing / speech.
```

A system-level suppression prevents every later layer from receiving the event.

## Evidence-first diagnosis

Read the current user Quiet Hours state without opening Settings:

```sh
reg.exe query 'HKCU\SOFTWARE\Microsoft\Windows\CurrentVersion\Notifications\QuietHours' /s
```

Interpretation:

- `QuietHoursServiceState = 0`: Do Not Disturb is currently off.
- `FullScreenProcess = cua-driver.exe`: Windows associated the background driver with its full-screen automatic rule. This is a retained last-process value, not proof that the rule is still enabled.

A registry read is not visual verification of Settings checkbox states. Say exactly what was inspected.

## Remediation

In Windows Settings:

```text
System → Notifications → Turn on do not disturb automatically
→ When using an app in full-screen mode → Off
```

If the user wants no automatic Do Not Disturb, verify that every automatic rule is unchecked. Do not alter the distinct Focus-session `Turn on do not disturb` checkbox unless requested.

Afterward, send or receive a controlled real notification and confirm the full delivery path before resuming add-on diagnosis.

## Computer-use process note

A gateway-owned `cua-driver` may be resident while idle. Its existence does not establish active desktop control. If a Settings UI was opened but automation cannot inspect/operate it, say so immediately rather than implying visual verification or leaving the user waiting.

## CUA update triage

When an update appears hung, distinguish binary installation from daemon/autostart registration before killing anything:

```sh
cua-driver --version
cua-driver autostart status
cua-driver status
hermes computer-use doctor
schtasks.exe /Query /TN "\cua-driver-serve" /XML
```

A new binary with an autostart task still pointing to an older release is a partial update. Inspect the task target, daemon state, and process ownership before repair.
