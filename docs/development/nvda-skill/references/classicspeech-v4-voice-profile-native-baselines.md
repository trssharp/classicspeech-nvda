# ClassicSpeech v4/v01 Voice Profiles: Native Baselines and Explicit Overrides

Use when extending the editable Voice Profiles model or preview behavior.

## Storage contract

For each editable profile under a synth ID, use:

```python
{
  "baseline": { ...native settings captured after selecting the voice... },
  "overrides": { ...only user-edited non-baseline values... },
}
```

- The resolved editor view is `baseline` merged with `overrides`.
- New profiles capture the current synth values as their baseline and start with no overrides.
- Existing flat `{settingId: value}` records must remain readable as full explicit overrides, unless a deliberate migration path is implemented and tested.

## Selecting a voice in the editor

Selecting a voice is not merely an ordinary value update: drivers may synchronously load voice-specific values for dependent settings.

1. Capture every advertised public live setting.
2. Temporarily assign the selected voice.
3. Capture the resulting native baseline.
4. Restore the original voice **first**, then all captured dependent values; continue after individual restore errors.
5. Preserve current explicit non-voice overrides, discard any stale voice override, and refresh controls from the resolved new baseline.

The probe must leave no live synth settings changed after it returns.

## Preview contract

The preview transaction already owns live driver mutation. Its applied set must be:

1. selected voice from the baseline;
2. explicit overrides only.

Never replay the entire inherited baseline after selecting the voice, because that would overwrite its native dependent defaults. On transaction finalization, restore original voice first and then original dependent settings. Retain the existing indexed-utterance/cancellation/timeout restoration lifecycle.

## Generic regression harness

Use a generic two-voice fake driver whose `voice` setter changes several dependent numeric properties. Cover all of:

- selecting voice B captures B's native defaults while live voice A stays fully restored;
- an explicit dependent override remains effective after changing voice;
- preview observes B's native defaults plus that explicit override;
- preview restoration returns all of voice A's values, even if `supportedSettings` lists `voice` after dependent settings;
- no driver-vendor-specific labels, names, or assumptions are needed.

## UI mnemonic

Use `Pre&view selected profile` for Alt+V. Give preview text a non-conflicting mnemonic, e.g. `Preview &text:`.
