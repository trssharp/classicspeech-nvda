# ClassicSpeech v4 Voice Profile persistence and deferred System notifications

## Voice Profiles: persist arbitrary synth snapshots safely

### Failure pattern

If a Voice Profiles dialog appears to retain values during the session but categories reset after NVDA restart, inspect the **on-disk** `[classicSpeech]` section in the active `nvda.ini`, not only `config.conf` or a successful `ConfigManager.save()` log entry.

A ConfigObj/NVDA config spec entry such as:

```python
"voiceProfileData": {}
```

accepts the top-level section but can discard unknown nested synthesizer/profile records when NVDA validates and writes config. This creates the misleading outcome “Base configuration saved” with no `voiceProfileData` in `nvda.ini`.

### Durable representation

Persist arbitrary profile records as a schema-approved JSON string:

```python
"voiceProfileData": "string(default='{}')"
```

Keep two helpers at the storage boundary:

- `load_registry`: accepts a legacy in-memory dict for migration or decodes JSON to a plain dict; malformed data becomes `{}`.
- `dump_registry`: serializes the complete registry using deterministic compact JSON.

Both the Voice Profile store/dialog **and** the routing resolver must use the same decoder. Otherwise Apply may save valid data but runtime routing sees none after restart.

### Dialog transaction contract

- Treat one Voice Profiles dialog instance as owning all editable categories; materialize missing editable records when the transaction opens.
- A profile list/category move snapshots the outgoing editor but does **not** apply native synth settings.
- Apply and OK persist the full registry through `config.conf.save()`; OK must close only after a successful save.
- Cancel restores the last successfully applied/opening snapshot.
- Never use immediate live native-synth mutation on category focus as a workaround for a persistence problem. It compromises Cancel semantics and can unexpectedly alter ordinary NVDA speech.
- On a schema migration, values that were never persisted cannot be recovered from disk; explain this plainly and ask for one clean post-migration Apply.

### Required regressions

1. Apply invokes the config-manager save path.
2. All editable categories survive as independent records after an apply/reload round trip.
3. Cancel removes only later unapplied edits.
4. A fresh transaction can Apply all editable category records without requiring a slider change.
5. The prosody resolver consumes the same serialized form that the store writes.

## System Voice: scripts versus deferred GUI notifications

Do not use broad `ui.message` interception. A named command script is safe only when the relevant utterance is emitted while that script remains active.

### Direct script status messages

A narrow active-script allowlist can safely cover a command that directly calls `ui.message`, including dynamic script families only when their generated-name prefix has been source-verified. For NVDA config profiles, current NVDA master uses:

- `script_reportActiveConfigurationProfile`
- `script_toggleConfigProfileTriggers`
- dynamically generated manual profile scripts beginning `script_profile_`

Those direct profile-status messages are appropriate System Voice candidates.

### Deferred GUI feedback

Some Global Commands merely schedule GUI work; by the time the GUI queues `ui.message`, `scriptHandler.getCurrentScript()` is no longer the originating command. Do **not** add those script names to an active-script allowlist and expect routing to work.

Source-map the GUI method and wrap only that exact source if it is approved. Example current NVDA source boundaries:

- Save Configuration: map the user's gesture/custom mapping to `gui.mainFrame.onSaveConfigurationCommand`, which queues “Configuration saved”.
- `NVDA+Ctrl+R`: `script_revertConfiguration` delegates to `gui.mainFrame.onRevertToSavedConfigurationCommand`, which queues “Configuration applied”.
- Factory reset must remain native: the triple-press reset path can remove the persisted System profile before its own feedback is emitted.
- `NVDA+Ctrl+S`: opens the Select Synthesizer dialog. Its dialog/control speech is intentionally native, not a short System notification.

For an approved deferred notification, temporarily substitute the **queued `ui.message` callback** only within the exact GUI handler so the queued callback re-enters under `system_notification_profile_routing()`. Restore the original module attribute in `finally`, restore the handler at plugin termination, and regression-test that unrelated GUI messages and factory reset remain native.

### Additional direct System candidates

Current NVDA master direct-script candidates verified in this session:

- `script_cycleAudioDuckingMode` — audio-ducking state or unsupported notice.
- `script_toggleCurrentAppSleepMode` — “Sleep mode on/off” for the active application.

Add exact names to the named-System allowlist and the System-route harness. Do not infer adjacent Global Commands are System candidates.

Before claiming a command is covered, map its gesture, script, and actual emission point in the target NVDA source.

## Reporting and live evidence

- Do not claim a live persistence or routing result solely from harnesses.
- Confirm the log being inspected was written after the deployed build and test; compare timestamps and active scratchpad hashes first.
- For long validation runs, send a short progress message before the full gate and avoid leaving Tim without status. If tool output is unexpectedly large or appears stalled, stop/interrupt rather than silently iterate.
