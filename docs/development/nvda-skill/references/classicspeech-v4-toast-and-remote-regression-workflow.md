# ClassicSpeech v4: Windows Toast and Remote Regression Workflow

## When to use

Use this workflow when incoming Windows notifications are silent, Notification Center navigation behaves differently, or NVDA Remote logs JSON serialization errors after Voice Profile work.

## 1. Separate the two Windows notification paths

Do not treat Notification Center focus/navigation as proof that an incoming toast reached NVDA.

- **Incoming toast:** NVDA should log/speak a sequence shaped like `New notification from <app> ...`.
- **Notification Center navigation:** ordinary focus speech such as `Notifications from <app>`, grouping/list content, clear actions, and `No new notifications`.

If a notification appears in Notification Center but no incoming `New notification from ...` speech sequence reaches the log, ClassicSpeech's speech filter did not receive anything to suppress. Investigate Windows/NVDA event delivery instead of changing formatter or Voice Profile routing.

## 2. Use a deterministic local toast

For a repeatable delivery probe, create a local WinRT toast (rather than waiting for an update checker). Record a recognizable title/body and verify both:

1. Windows displays the toast / adds it to Notification Center.
2. NVDA's live log contains the exact title/body in a `Speaking [...]` sequence.

Run the probe with the scratchpad disabled and enabled when attributing a regression. Compare the log by time range, not only global text matches.

NVDA master routes Windows 8+/toast notifications through `NVDAObjects.behaviors.Notification.event_alert`, which calls `speech.speakObject`. The `presentation.reportHelpBalloons` setting gates that path. Current source details may change; inspect master before patching.

## 3. Preserve scope until a real event is captured

Do not remove the System toast route merely because a desktop log lacks an incoming event. First compare a working archive and current source, then capture a controlled toast. If a controlled toast works with and without ClassicSpeech, the missing-app behavior is upstream of the add-on.

## 4. NVDA Remote and profile trigger commands

`ConfigProfileTriggerCommand` objects are local queue operations and cannot be JSON-serialized by NVDA Remote. Remote must receive a copy of the speech sequence with only those commands removed; local SpeechManager must retain the original sequence.

### Critical callback-timing pitfall

Patching `FollowerSession.sendSpeech` at the class level only protects sessions created **after** the patch. NVDA Remote registers the bound method in `speech.extensions.pre_speechQueued` when a session connects. If Remote is already connected before ClassicSpeech loads/reloads, the extension action still holds the original bound callback.

Required approach:

1. Patch `FollowerSession.sendSpeech` for future sessions.
2. Enumerate the live `pre_speechQueued.handlers` callbacks.
3. For existing bound `FollowerSession.sendSpeech` handlers, unregister them and register wrappers that strip only `ConfigProfileTriggerCommand` objects before calling the original bound callback.
4. On plugin termination, unregister the wrappers and restore the original registered callbacks, as well as the class method.

## 5. Verification

- Add a regression that models a Remote callback registered before ClassicSpeech starts.
- Run the full ClassicSpeech harness gate and runtime compilation.
- Live-reload the plugin while Remote is connected.
- Send the deterministic toast.
- Confirm local toast speech and the absence of new `ConfigProfileTriggerCommand is not JSON serializable` errors after the v24/reload boundary.
- Treat unrelated terminal/UIA COM warnings separately unless they prevent the toast sequence itself.
