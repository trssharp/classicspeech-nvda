# ClassicSpeech v4: Preview-semantic automatic profiles and Review fragments

## Use when

Use this note when a Voice Profile Preview is reliable on a stateful synth (especially IBMTTS/Eloquence-family drivers), but automatic Focus/Review/Keyboard/System routing produces wrong dependent settings or inconsistent Review output.

## Proven storage distinction

New Voice Profile records use:

```json
{
  "baseline": {"voice": "...", "variant": "...", "bth": 0},
  "overrides": {"variant": "4"}
}
```

- `baseline` is an editor/display comparison snapshot, captured after a temporary Voice selection.
- `overrides` are the only user-intentional departures from that selected voice's defaults.
- Automatic routing must **not** flatten `baseline + overrides`: doing so replays stale dependent values after Voice and defeats driver/engine defaults.

For a new record, the runtime transaction snapshot is:

1. baseline `voice`, if present;
2. explicit `overrides` only.

This exactly matches Preview's application contract: Voice first, then profile overrides. Keep legacy flat records as complete explicit snapshots for compatibility.

### IBMTTS/Eloquence evidence pattern

An observed persisted `ibmeci` profile had `baseline.bth = 0` and `overrides.variant = "4"`. Preview applied Voice plus Variant and retained the engine's Breath default. The old automatic path reapplied baseline `bth = 0` after Voice, causing the bad audible setting. The runtime resolver must return only `{voice, variant}` in this case.

## Native NVDA relationship

NVDA's `SynthDriver.loadSettings()` calls `changeVoice(...)` first and then applies configured settings. ClassicSpeech should preserve the Voice-first ordering and NVDA's driver ownership of Voice/Variant, but must not treat its captured baseline as native configuration to replay. Do not make list selection mutate the live synth; only Preview and a queue-boundary owned utterance may apply a profile.

## Review Cursor fragment guard

NVDA can send command-only Review fragments (for example, `LangChangeCommand` or other state commands) before the text-bearing fragment. Do not surround a sequence with a Voice Profile trigger unless it contains a non-empty string. Entering/exiting a transaction for command-only fragments creates needless Review churn and can make stateful synth output inconsistent.

## Required regressions

1. A nested profile record with baseline `voice`, stale dependent setting, and Variant override resolves to exactly Voice plus Variant for automatic routing.
2. Explicit Preview remains fully suppressed from automatic profile wrapping.
3. A Review command-only sequence returns unchanged even when a Review profile differs.
4. A text-bearing Review sequence gets one enter/exit transaction and preserves native commands in its interior.
5. Run the focused System/Review harness and the full-synth overlay harness, then the full ClassicSpeech harness gate.
