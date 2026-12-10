# Native Voice/Variant selector transactions

Use when a Voice Profile Preview correctly uses an engine's defaults but live category routing, or the profile editor, does not.

## Core model

- `baseline` is the native driver state captured after selecting the profile's **Voice and Variant**.
- `overrides` contains only settings the user deliberately changes after that selection.
- A resolved editor display is `baseline + overrides`; it must not be replayed as a driver transaction.
- Legacy flat records remain full explicit snapshots for compatibility.

## Selector behavior

Treat both `voice` and `variant` as selectors. A Variant can synchronously establish dependent defaults such as Pitch, Breath, rate, or proprietary driver parameters.

When the editor changes a selector:

1. Capture all public supported live settings.
2. Apply Voice, then Variant through the driver setters.
3. Capture the resulting public native baseline.
4. Restore Voice, then Variant, then dependent settings; tolerate individual restore failures.
5. Preserve existing dependent explicit overrides; remove stale selector overrides.
6. Refresh the existing editor controls in place without changing the live synth merely because a list row is selected.

## Preview and automatic category routing

Apply settings strictly in this order:

```text
Voice -> Variant -> explicit dependent overrides
```

At automatic speech boundaries, use the `ConfigProfileTriggerCommand` contract only as the queue-boundary/lifetime mechanism. The enter/exit code should be a direct transaction that captures and restores public settings. Do **not** push a temporary NVDA config-profile overlay for a speech-only profile transaction: NVDA can reload inherited global synth config via `loadSettings(onlyChanged=True)`, which differs from direct native dialog setters and can overwrite Variant-derived defaults.

## Regression coverage

Build a generic fake driver where Voice and Variant each update dependent properties. Assert:

- selecting either selector captures the new baseline and restores the live synth;
- Preview and queue routing both apply `Voice -> Variant -> overrides` even when driver `supportedSettings` lists Variant after Pitch;
- a Variant-derived default survives unless explicitly overridden;
- explicit Pitch/Rate/etc. survives the Variant setter;
- direct queue transactions do not change the NVDA config-profile stack;
- enter/exit restores the exact previous native state.

## Live validation

For synths such as IBM TTS/Eloquence family, inspect the log separately for: trigger entry, requested Variant, active driver Variant after entry, and restored Variant after exit. Cached driver values are evidence of setter invocation, not independent engine audio proof; still perform an audible comparison of native Voice Settings, Preview, and each live category.
