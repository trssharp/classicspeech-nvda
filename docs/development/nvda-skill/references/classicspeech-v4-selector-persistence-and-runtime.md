# ClassicSpeech v4: selector persistence and generic runtime routing

## Trigger

Use for synth-specific-looking Voice Profile failures where a category transaction enters/exits in the NVDA log but some engines do not audibly switch, especially same-Voice/different-Variant configurations.

## Diagnose from the saved profile record first

A new record has:

```json
{"baseline": {"voice": "...", "variant": "...", "rate": 50}, "overrides": {}}
```

Do not conclude an engine is ignoring ClassicSpeech solely from a successful trigger log. Compare selector state across categories:

- Different `baseline.voice` is a category selector.
- Different `baseline.variant` is also a category selector.
- Numeric/boolean fields in `baseline` are driver-established dependent defaults and must not be replayed automatically.
- `overrides` are intentional departures from the selected Voice/Variant state.

A deterministic failure pattern is:

```text
same Voice across categories + different baseline Variant + no Variant override
```

This affects any driver; Eloquence and SoftVoice are examples, not special cases.

## Correct runtime contract

For a complete ClassicSpeech-owned queue transaction, build the driver snapshot in order:

1. selected baseline `voice`, if supported/present;
2. selected baseline `variant`, if supported/present;
3. current NVDA configured values for supported public **non-selector** settings;
4. explicit category `overrides` last.

Apply selectors in Voice -> Variant order. The configured-base layer is read at transaction time, not from ClassicSpeech’s historical category baseline. It prevents a Variant from silently changing shared configured Rate/Pitch/Volume, while explicit category values still win.

Keep the queue-bound same-synth overlay and post-selector synchronization; NVDA reloads synth configuration after trigger entry. Never flatten the full historical baseline into runtime settings: captured Rate/Pitch/Breath/etc. can be stale.

Synths lacking Voice or Variant need no special case: include only selectors advertised/present, then configured supported settings and explicit overrides.

## Editor persistence contract

When a user selects Voice or Variant in a category editor:

1. temporarily probe/capture dependent native defaults safely;
2. store the resulting snapshot as `baseline` for display/comparison;
3. preserve the chosen selector as active category state; and
4. for an explicitly selected Variant, retain it in `overrides` as well so preview and automatic paths agree.

Do not remove Variant from `overrides` after a Variant edit. Do not let Preview overwrite an explicit Variant override with a stale baseline value.

A numeric edit equal to an old category baseline must not be mistaken for proof it is unnecessary after a selector changes engine defaults. The configured-base transaction layer is the default shared-setting solution; explicit overrides are for intentional category differences.

## Diagnostics

A Variant-only trace is insufficient. Log a compact supported-setting snapshot at both stages:

- after the direct transaction, before overlay synchronization;
- after NVDA’s mandatory post-trigger reload.

Include Voice, Variant, Rate, Pitch, Volume, Inflection, and the relevant engine-specific public settings. This separates setter/order failures from overlay/reload loss.

## Regression coverage

Add or update outside-NVDA harness tests for:

- Voice+Variant driver: same Voice with category-specific Variant routes the Variant;
- configured Rate/Pitch/Volume survive a selector’s dependent defaults;
- explicit category Rate/Pitch/etc. wins over configured base;
- Voice-only, Variant-only, and selector-less drivers do not raise and apply supported fields only;
- stale dependent baseline values do not appear in the runtime snapshot;
- selecting Variant persists it into `overrides` and Preview honors it;
- every legacy/full profile form remains supported.

Then compile the complete source and run all `tests/*harness.py`. Validate live with a same-Voice/different-Variant synth and inspect the two diagnostic snapshots.

## Related route pitfalls discovered in the same workstream

- Review movement boundaries can arrive as separate status, command-only language, and text-bearing sequences. Hold only known boundary messages and merge them with the next text-bearing Review fragment; never retain Review state on a timer.
- NVDA Remote follower transport cannot JSON-serialize local `ConfigProfileTriggerCommand` objects. Preserve the host sequence; strip those commands only from a copied outbound Remote sequence.
