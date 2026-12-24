# ClassicSpeech v4 Review movement boundary transactions

## Trigger

Use this when Review Voice is correct during ordinary Review movement but briefly returns to native/Focus sound at `Top`, `Bottom`, `Left`, or `Right`, or when the reviewed unit immediately after a boundary sounds wrong across synths.

## Evidence pattern

NVDA Review movement scripts in `source/globalCommands.py` emit `ui.reviewMessage(...)` for a boundary and then `speech.speakTextInfo(...)` for the reviewed content in the same script. The ClassicSpeech filter receives separate sequences. Thus both may be correctly classified as Review while logs still show:

```text
Review enter -> boundary status -> Review exit -> native restoration
Review enter -> reviewed content -> Review exit
```

Do not misdiagnose this as Focus classification.

## v14 safe pattern

Only for the allowlisted Review literal movement scripts, hold a status-only sequence whose exact text is `Top`, `Bottom`, `Left`, or `Right`, then prepend it to the immediately following Review literal sequence. Send the combined sequence through the existing Review wrapper for one queue-bound transaction.

Safety:

- Do not hold arbitrary Review text.
- Clear pending boundary state if the next sequence is not Review literal, preventing Focus/System leakage.
- Exclude Review Say All, formatting, copy, activation, and system-caret speech.
- Apply to line, word, character, start/end-of-line, and boundary movement through the shared mechanism.

## Related v13 full-synth prerequisite

Keep a temporary same-synth overlay for automatic routes. NVDA reloads configuration after each `ConfigProfileTriggerCommand`, so direct driver-only settings are wiped out. Enter an overlay, apply `Voice -> Variant -> explicit overrides`, synchronize the overlay from resulting public driver values, then allow NVDA's reload before queue exit.
