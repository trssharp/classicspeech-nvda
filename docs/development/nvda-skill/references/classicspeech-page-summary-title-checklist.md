# ClassicSpeech Page Summary Title checklist placement

Use when exposing the optional document-title presentation setting in ClassicSpeech Page Summary.

## User-facing contract

- **Title** is the first item in the existing accessible `Page Summary choices:` checklist, immediately before **Annotations**.
- Do not expose Title as a separate checkbox above or below the checklist.
- Default it to unchecked.
- When selected, speak the title naturally, followed by the count summary; do not prepend the literal word `Title`.
- Example: `Example page. 4 landmarks, 2 headings, 12 links.`

## Persistence and model boundary

- Title is presentation metadata, not an NVDA quick-navigation type. Do not add it to `SUMMARY_ITEM_TYPES` or pass it to `_iterNodesByType`.
- Preserve the existing `includeDocumentTitle` boolean for persistence and compatibility.
- The UI adapter may model the first row as `("documentTitle", "Title")`; on save, map that row to `includeDocumentTitle` and persist only remaining selections as `includedElementTypes`.
- On load, merge the boolean into the checklist selection solely for display.

## Dialog transaction rules

- Include title state in the dialog's initial snapshot, Apply baseline, Cancel restore, and close restore paths.
- Keep `CustomCheckListBox` and `wx.EVT_CHECKLISTBOX`; keyboard/mouse changes must mark Apply dirty and let the control propagate its native accessibility state notification.

## Validation

- Test Title first in the list, with Annotations second.
- Test list save maps checked Title to the boolean and excludes `documentTitle` from stored count types.
- Test Apply then a changed selection then Cancel restores both count selections and title state.
- Test title formatter normalizes whitespace, preserves count-only output for blank/non-string titles, and emits no `Title:` prefix.
- Re-run the Web Summary, Web/Browse Settings, Page Orientation, and full harness gates before scratchpad deployment.
