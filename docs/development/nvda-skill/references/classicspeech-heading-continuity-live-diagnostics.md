# ClassicSpeech heading-continuity live diagnostics

Use when the opt-in Browse Mode heading-continuity experiment is deployed but a continuation line still announces `heading level N`.

## Evidence order

1. Verify the **active** `nvda.ini` has the persisted base-section value:
   ```ini
   [classicSpeech]
       [[headingContinuityData]]
           enabled = True
   ```
   Do not infer runtime state from a checkbox alone.
2. Confirm the Scratchpad runtime file hashes match the branch source, then reload plugins or restart NVDA manually. Deployment does not reload a running plugin.
3. Read the chronological NVDA log around the exact Quick Nav / Down Arrow sequence. Confirm:
   - the first long heading line speaks its level;
   - the next `script_moveByLine_forward` continuation still speaks the duplicate level;
   - ClassicSpeech's generic filter bypass is expected and is not the experiment's route.
4. Temporarily use structured runtime diagnostics that log **only offsets/ranges**, never page text. The heading-continuity wrapper should identify one of:
   - stale different VBuf;
   - malformed/no prior heading range;
   - enclosing range plus `continuation=True`;
   - `suppressing heading level N`.

## Private focus guard pitfall

For a line TextInfo from the current ready virtual buffer, `api.getFocusObject()` may not expose a `treeInterceptor`. Treat that absence as unknown, not stale. Reject only a non-`None` tree interceptor that is a different buffer. Continue to require a ready VBuf handle, a caret-line reason/unit, and an authoritative enclosing heading range.

## Scope boundary

Keep the transform at the structured `getTextInfoSpeech` / `getFormatFieldSpeech` seam. It must remove only `heading-level` from a copied format field, preserving first-line heading speech, Quick Nav, paragraphs, Say All, review, text, offsets, navigation, selection/copy, and braille.
