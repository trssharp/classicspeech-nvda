# ClassicSpeech v4: Preview-Compatible Queue Transactions

## Trigger
Use this reference when a Voice Profile Preview audibly switches full synth settings, but automatic category routing does not—especially with IBM TTS, Eloquence-family, or other legacy/native engines.

## Evidence ladder
Do not infer audible success from any single layer. Verify separately:

1. The Voice Profile registry persists the desired override in the active synth branch.
2. The category trigger enters at an NVDA SpeechManager utterance boundary.
3. The temporary effective `config.conf["speech"][synth]` value changes.
4. The driver reload is invoked after the trigger boundary.
5. The driver’s public property updates.
6. The user confirms the audible voice changed.

For IBM TTS, `SynthDriver._get_variant()` returns the driver's `_variant` cache. That is not an independent ECI-engine readback: its setter calls `_ibmeci.setVariant`, which posts `WM_COPYVOICE` / `eciCopyVoice(handle, variant, 0)` to the engine thread.

## Preview vs automatic routing
Preview is a restoration-guarded direct transaction:

- capture every advertised public driver setting;
- apply Voice first, then all supported snapshot settings in driver order;
- queue an indexed preview utterance;
- restore only after that exact utterance completes/cancels.

The existing automatic path uses a temporary NVDA configuration overlay plus `handlePostConfigProfileSwitch`. That is queue-safe, but NVDA's `loadSettings(onlyChanged=True)` may not be behaviorally equivalent to Preview for driver-sensitive full settings even when config and the driver's cached property both show the desired value.

## Safe next design
Do **not** reuse Preview directly for ordinary speech: it mutates the live synth outside the queue and can leak across interruption.

Instead, research/implement a **serialized queue transaction** behind `ConfigProfileTriggerCommand`:

1. SpeechManager reaches a no-speech boundary.
2. Trigger captures the active driver’s complete public setting snapshot.
3. Trigger applies the saved resolved profile using Preview’s ordering (Voice first, then supported settings).
4. SpeechManager sends only the owned sequence.
5. Exit trigger restores the captured native snapshot at the next safe queue boundary.

Add fake-driver harness coverage for apply order, full restore, cancellation/pre-emption, and nested/LIFO trigger handling before deployment. Final confidence remains a live audible test per affected synth.

## System position/hotkey pitfall
In v09, `SpeechFormatter._get_token_prosody_commands()` still routes `TOKEN_POSITION` / `TOKEN_HOTKEY` through `system_notification_prosody_commands()`, which provides only Rate/Pitch/Volume commands. Whole System notifications can therefore use the full overlay while tokenized position/hotkey reports cannot.

Preserve narrow System scope. Replace that token-only prosody path with a queue-owned, full-profile transaction scoped to the owned token segment—not a full-profile wrapper around unrelated Focus/Object token content. Object-navigation precedence remains Review.
