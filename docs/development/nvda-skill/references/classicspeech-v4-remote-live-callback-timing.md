# ClassicSpeech v4 Remote: Live Callback Timing

## Trigger

Use this when ClassicSpeech adds `ConfigProfileTriggerCommand` objects and NVDA Remote reports:

```text
TypeError: Object of type ConfigProfileTriggerCommand is not JSON serializable
```

## Core finding

Wrapping `FollowerSession.sendSpeech` on the class is insufficient if a Remote follower session was created before the ClassicSpeech plugin loads. The Remote speech extension holds an already-bound callback to the original method; replacing the class attribute does not update that registered callback.

A log line such as `installed NVDA Remote local-trigger compatibility` proves the class patch ran, **not** that the live Remote callback was replaced.

## Safe repair shape

1. Preserve local speech unchanged: profile trigger commands are required for the local same-synth transaction.
2. Keep the class-level wrapper for Remote sessions created after ClassicSpeech loads.
3. Also locate and wrap/replace each already-registered `FollowerSession.sendSpeech` callback in the Remote speech extension action.
4. Send Remote a copied sequence with only `ConfigProfileTriggerCommand` objects removed.
5. Preserve text, ordinary NVDA speech commands, priorities, and all non-local commands.
6. Test with an already-connected follower, not only a new follower created after plugin reload.

## Verification

- Trigger Focus/Position/Hotkey and System-toast speech while Remote is connected before plugin load.
- Confirm local overlay enter/exit still occurs.
- Confirm Remote receives the spoken text.
- Confirm no `_remoteClient.serializer` JSON error occurs.
- Repeat after a plugin reload and after a newly created Remote connection.

## Related toast diagnostic lesson

When an incoming toast has no ClassicSpeech filter input or native `Speaking` entry, it was not delivered to NVDA speech and cannot be fixed in ClassicSpeech routing. A controlled WinRT toast can distinguish Windows/NVDA event delivery from add-on speech filtering.
