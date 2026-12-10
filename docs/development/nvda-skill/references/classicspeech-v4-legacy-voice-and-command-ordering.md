# ClassicSpeech v4/v01: Legacy Voice Migration and Speech-Command Ordering

Use when modifying v4 Voice Profiles storage or any ClassicSpeech speech-filter path that handles `SpeechCommand` objects.

## Legacy flat Voice Profile records

Older editable records can be flat snapshots such as:

```python
{"voice": "voiceA", "rate": 99, "pitch": 98}
```

They remain full explicit overrides for ordinary non-Voice edits. However, an explicit editor Voice change is a migration boundary:

1. Probe the newly selected voice and capture its native baseline.
2. Restore the live driver (Voice first, then dependent settings).
3. Replace the flat record with:

```python
{"baseline": captured_native_values, "overrides": {}}
```

Do **not** carry legacy dependent values into the new voice. They are historical full-snapshot values, not explicit edits against the selected voice. After migration, a newly edited dependent setting belongs in `overrides` and preview must apply the selected Voice, let the driver load its defaults, then apply only those overrides.

### Required regression shape

Use a generic two-voice fake synth whose Voice setter changes several dependent properties. Assert:

- legacy Voice selection produces the selected voice's native baseline;
- the live synth is fully restored after probing;
- preview sees native defaults after selection;
- a post-migration explicit dependent override wins over those defaults;
- preview restoration returns the original Voice and dependent values.

## Speech command position contract

ClassicSpeech may classify/reorder semantic strings and add `BreakCommand`s, but it must not move surviving non-string speech commands across text. `IndexCommand` is particularly position-sensitive: a terminal index following preview text must remain after that text.

Do not use `commands + formatted_text`: that prepends a terminal command and breaks indexed preview lifecycle completion. Instead:

1. Record each surviving command at its original boundary: number of preceding source strings.
2. Format semantic text as usual.
3. Reinsert commands at the corresponding formatted text boundary, preserving command order.
4. Place a terminal command after its final formatted string and before any formatter-added trailing break.

### Required regression

In the NVDA-like filter harness, pass:

```python
terminal = IndexCommand(1)
sequence = ["Preview text", terminal]
plugin._filterSpeechSequence(sequence)
```

Assert the output begins with `"Preview text"` and the next item is the identical `terminal` object. This guards the actual filter boundary used by the preview transaction, rather than only testing an isolated formatter.
