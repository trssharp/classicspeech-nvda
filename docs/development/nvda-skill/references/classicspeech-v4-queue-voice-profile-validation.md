# ClassicSpeech v4 queue-profile routing: validation and compatibility

Use this reference when changing full Voice Profile routing, Review Cursor movement, token-owned voices, or Remote forwarding.

## Design constraints

- The local speech path owns the actual synth transaction. Use queue-bound `ConfigProfileTriggerCommand` enter/exit pairs; never mutate a driver from an ordinary token hook.
- Automatic routing must follow Preview selector order: Voice, Variant, explicit overrides. A same-synth overlay must remain active because NVDA reloads synth config after a trigger enters.
- Profile transitions must be scoped to complete, semantically owned speech. Split ordinary Focus output only where a selected token is intentionally assigned another profile.

## Review movement boundaries

NVDA Review movement commands can emit a status (`Top`, `Bottom`, `Left`, `Right`) followed by command-only language fragments and then audible text. Hold only the boundary status and merge it into the first **text-bearing** fragment of the same Review script. Do not consume it on `LangChangeCommand`-only fragments. Discard an incomplete pending status before unrelated speech so Review cannot leak into Focus.

## Token-owned System voice

When Position/Hotkey need the full System profile, group adjacent tokens by route:

- ordinary semantic tokens: Focus;
- Position and Hotkey: System;
- explicit System scope: one whole System transaction;
- Review/object-navigation scope: one whole Review transaction.

Keep pauses in their original order. Add focused tests that assert transaction order, owners, text order, and zero direct synth assignments.

## NVDA Remote compatibility

`ConfigProfileTriggerCommand` is a local config operation and is not JSON serializable by NVDA Remote. Preserve the local sequence. At the Remote follower sender only, make a copied sequence and remove `ConfigProfileTriggerCommand` entries before serialization. The remote machine then speaks the text using its own active synth/voice. Install the wrapper only if NVDA Remote is loaded and restore its original method on plugin unload.

## Verification order

1. Extend the focused routing harness before or alongside the change.
2. Compile source and tests.
3. Run the focused System/full-synth harnesses, then every project harness.
4. Deploy only after the gate passes, with a backup plus byte-for-byte source/runtime comparison.
5. Reload or restart NVDA and treat Tim's audible result as the final behavioral verdict; inspect the fresh log for enter/post-reload/exit ordering and exceptions.
