# ClassicSpeech local Voice Profile triggers and NVDA Remote

## Symptom

With an NVDA Remote follower/client connected, local category-profile utterances can speak on the host but be silent remotely. The log reports:

```text
TypeError: Object of type ConfigProfileTriggerCommand is not JSON serializable
```

## Cause

ClassicSpeech correctly adds NVDA `ConfigProfileTriggerCommand` enter/exit objects to a local speech sequence to make a queue-bound Voice/Variant profile transaction safe. NVDA Remote forwards the same sequence and attempts JSON serialization. The trigger holds a live configuration-trigger object and is not portable.

## Correct compatibility boundary

Do **not** remove or disable ClassicSpeech Voice Profiles when Remote is connected: that would break the host's local category speech.

Instead, at NVDA Remote's outbound `FollowerSession.sendSpeech` boundary:

1. copy the outgoing sequence;
2. remove only items whose type name is `ConfigProfileTriggerCommand`;
3. send the copy to Remote;
4. leave the original sequence untouched for local NVDA SpeechManager.

The remote/client then receives spoken text and ordinary speech commands, but uses its own current synth and voice. It must not attempt to reproduce the host's Voice/Variant state.

## ClassicSpeech fallback implementation

If NVDA Remote cannot be patched upstream, ClassicSpeech may install an optional, reload-safe compatibility wrapper around `_remoteClient.session.FollowerSession.sendSpeech`:

- install only when `_remoteClient.session` imports successfully;
- preserve/restore the original method on ClassicSpeech unload and plugin reload;
- use a marker on `FollowerSession` to avoid wrapper stacking;
- accept `*args`/`**kwargs` after the sequence argument;
- identify the command by class name rather than a hard import, so older/stubbed NVDA environments that do not expose the class still start.

## Verification

1. Compile and run the complete ClassicSpeech harness gate.
2. Reload plugins with `Control+Insert+F3`.
3. With NVDA Remote connected, trigger Review/System/Keyboard-profile speech on the host.
4. Confirm: host retains its category profile; client speaks the text using its own active voice; the serialization traceback no longer occurs.
