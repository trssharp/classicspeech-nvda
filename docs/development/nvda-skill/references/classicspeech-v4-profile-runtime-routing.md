# ClassicSpeech v4 Voice Profile Runtime Routing

Use this when extending or debugging automatic v4 Voice Profile prosody routes in `v4/v01`.

## Stored-record contract

Editable rows are persisted per synth and profile as:

```python
{
    "baseline": {"voice": ..., "rate": ..., "pitch": ..., "volume": ...},
    "overrides": {"rate": ...},
}
```

The runtime routing layer must resolve the effective snapshot as:

```python
effective = dict(baseline)
effective.update(overrides)
```

Continue accepting legacy flat records (`{"rate": 70, ...}`) for existing user data. Do not route from the raw `baseline`/`overrides` container directly: it has no top-level numeric synth settings and silently produces no prosody commands.

## Safe automatic-routing boundary

- Use only `RateCommand`, `PitchCommand`, and `VolumeCommand` sequence commands.
- Place begin commands immediately before ClassicSpeech-owned token text and default resets immediately after it.
- Do not set live synth attributes (especially Voice, Variant, Rate, Pitch, or Volume) during ordinary routed speech.
- Focus and navigation owns Name, Role, Value, and State.
- System and notifications owns Position and Hotkey.
- Keep review/object navigation, literal review, Say All, and browse-mode expansion separate until individually specified and tested.

## Regression pattern

The prosody harness must test both storage shapes:

1. legacy flat System profile record;
2. nested Focus and System records where overrides beat baseline;
3. exact begin/text/reset placement;
4. no fake-driver assignments.

A flat-only harness can pass while the live editor-created profiles fail.

## Live scratchpad verification

Before asking for a live retry:

1. Read the supplied NVDA log and confirm actual filter output contains/omits prosody commands.
2. Compare source and `%APPDATA%\nvda\scratchpad\globalPlugins` hashes for every affected runtime file; source tests alone do not prove the running copy changed.
3. Back up only the affected runtime files under `_classicspeech-backups/<timestamp>/`.
4. Copy the verified files and hash-compare source/runtime afterward.
5. Tell the user that NVDA must reload or restart before imported modules reflect the new files; do not restart NVDA without instruction.
