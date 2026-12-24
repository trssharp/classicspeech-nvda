# ClassicSpeech Voice Profiles: Bridge performance without semantic drift

## Use when

Use this note when same-synth Voice Profile switching is correct but delayed on an NVDA proxied synthesizer, especially a 64-bit NVDA to 32-bit synth-host bridge.

## Proven constraint

`VoiceProfileOverlay.synchronize_from_driver()` captures every supported public driver setting after the queue-bound direct transaction. This is not merely defensive overhead. Voice or Variant setters may change dependent engine defaults, and NVDA SpeechManager performs a mandatory post-trigger configuration reload. The overlay must contain the driver's post-selector live state so that reload does not overwrite those dependent values and make automatic routing differ from Preview.

Therefore, replacing the full capture with “read only keys explicitly declared by the profile” changes semantics:

- it reduces bridge RPCs;
- but undeclared dependent settings fall through to ordinary NVDA configuration on reload;
- automatic category speech may no longer match Preview on stateful synthesizers.

Do not describe this as a behavior-preserving generic optimization. It is acceptable only after the user explicitly chooses config-wins semantics for undeclared settings and focused regressions are updated accordingly.

## Standard bridge boundary

In the inspected NVDA standard synth bridge:

- `SynthDriverProxy` caches supported-setting metadata;
- each setting getter calls remote `getParam(setting_id)` separately;
- `SynthDriverService` exposes single-setting `getParam` and `setParam` operations;
- there is no generic exposed batch settings-snapshot operation.

Consequently, ClassicSpeech cannot collapse a full behavior-preserving snapshot to one RPC using the public/current standard proxy interface.

## Safe decision order

1. Preserve Preview-equivalent behavior as the default contract.
2. Add a fake-driver regression where Voice or Variant changes an undeclared dependent setting; simulate NVDA's mandatory reload and prove that setting remains at the post-selector live value.
3. Measure setting reads/RPCs separately from speech synthesis time.
4. If performance remains unacceptable, choose an explicit implementation boundary:
   - a generic batched snapshot operation in the bridge/proxy/service, with backward-compatible fallback;
   - a driver-specific coarse-grained bridge/cache design;
   - or an explicitly approved semantic change where normal NVDA config owns undeclared settings.
5. Do not add an engine-name special case inside ClassicSpeech's generic profile overlay.

## Branch and safety checkpoint

Before implementation, create the focused branch from a clean, fast-forwarded `main`, run the existing full-synth overlay harness, and keep Scratchpad/installed NVDA untouched. If source inspection reveals the planned optimization violates Preview equivalence, stop before editing and present the behavior/performance trade-off rather than landing an apparently faster regression.

## Required verification for a batched solution

- generic fake drivers with different setting counts;
- Voice-only, Variant-only, selector-less, partial-override, and all-settings profiles;
- selector-dependent native defaults survive the mandatory reload;
- explicit overrides win;
- ordinary configured Rate carry remains intact;
- non-proxied drivers retain the same behavior;
- proxied path proves one batch transaction rather than N setting reads;
- focused overlay harness, full ClassicSpeech harness gate, then live audible testing on at least one stateful legacy engine.
