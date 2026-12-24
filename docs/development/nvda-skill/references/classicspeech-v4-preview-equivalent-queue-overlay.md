# ClassicSpeech Voice Profiles: Preview-Equivalent Automatic Routing

Use this reference when Preview applies a synth's native Voice/Variant defaults correctly but automatic category routing either replays stale settings, loses the route, or differs audibly.

## NVDA constraint discovered from source

`SpeechManager._switchProfile()` calls a trigger's `enter()` and then unconditionally calls:

```python
synthDriverHandler.handlePostConfigProfileSwitch(resetSpeechIfNeeded=False)
```

Therefore a direct driver transaction alone cannot survive a `ConfigProfileTriggerCommand`: the following post-profile reload restores effective config settings before speech.

## Correct queue transaction

At an owned utterance boundary:

1. Enter a same-synth `VoiceProfileOverlay` with the route's selector/override snapshot. The overlay is necessary for NVDA's config reload lifecycle.
2. Apply a direct Preview-style transaction in strict order:
   `voice`, then `variant`, then explicit non-selector overrides.
3. While the overlay is active, capture every supported public setting from the driver and replace the overlay's synth section with that captured snapshot. Refresh the config aggregate without notifying unrelated consumers.
4. Let SpeechManager perform its mandatory post-trigger reload. It now reloads the engine's just-established Voice/Variant defaults plus explicit overrides.
5. On exit, restore the original driver state, then pop the overlay; NVDA reloads the normal effective config.

This bridges Preview semantics with NVDA queue safety. Do not remove the overlay merely because the direct transaction itself works in a pure harness.

## Storage/editor model

- Treat **Voice and Variant** as baseline selectors. A selector probe must set Voice then Variant, capture public driver settings, and fully restore the live driver.
- Stored baseline means engine state after the selected Voice/Variant pair. Store only deliberate later setting edits in `overrides`.
- Preview and automatic route snapshots are `voice + variant + overrides`, never the historical baseline values.
- On a Variant change, refresh existing editor controls in place without changing focus; list navigation must never mutate the synth.

## Regression requirements

Use a generic fake driver where Voice and Variant setters reset dependent values. Cover:

- Voice → Variant → explicit Pitch ordering, even if `supportedSettings` lists Variant after Pitch.
- Selector probes restore all live values.
- After trigger enter, simulate the mandatory NVDA config reload and verify the driver remains on the selected route.
- Trigger exit restores the ordinary effective synth state.
- Legacy flat records retain compatibility.

## Live evidence

Enable ClassicSpeech debug logging temporarily. Expected trace order is:

```text
trigger enter
enter synth=... requestedVariant=...
synchronized synth=... requestedVariant=...
post-reload ... liveVariant=...
trigger exit
exit synth=...
```

Do not treat cached `driver.variant` alone as audible proof. Confirm both a log sequence and live category speech for affected drivers (especially IBM TTS/Eloquence-family and DECtalk).
