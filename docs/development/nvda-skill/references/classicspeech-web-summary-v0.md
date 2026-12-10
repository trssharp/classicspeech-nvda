# ClassicSpeech Web Summary v0

Use this reference before adding or changing ClassicSpeech’s on-demand Browse Mode summary.

## Scope boundary

Web Summary v0 is deliberately **on demand only**:

- It reports selected quick-navigation element counts for the active Browse Mode document.
- It must not move focus, browse cursor, caret, selection, or document mode.
- It must not call `QuickNavItem.report()` or `QuickNavItem.moveTo()`.
- It must not filter/suppress normal browser speech, attach page-load hooks, or alter Say All.
- It uses the native NVDA speech path, not a Voice Profile route.

Do not add an automatic-reporting setting until page-ready behavior has its own source-backed plan and Firefox/Chromium live validation. Never expose a no-op setting.

## Result wording

- Omit selected categories whose count is zero.
- Do not prepend a redundant `Page summary` label to ordinary output.
- Use natural singular/plural forms, for example: `2 landmarks, 42 links, 1 table.`
- If every selected supported type has a zero count, say exactly: `No selected element types found.`

## Confirmed NVDA master quick-navigation registry

The following are countable Web Summary v0 options. The shown key moves forward; `Shift` plus that key moves backward:

| Key | NVDA item type | Label |
| --- | --- | --- |
| A | `annotation` | Annotations |
| B | `button` | Buttons |
| C | `comboBox` | Combo boxes |
| D | `landmark` | Landmarks |
| E | `edit` | Edit fields |
| F | `formField` | Form fields |
| G | `graphic` | Graphics |
| H | `heading` | Headings |
| K | `link` | Links |
| L | `list` | Lists |
| M | `frame` | Frames |
| O | `embeddedObject` | Embedded objects |
| Q | `blockQuote` | Block quotes |
| R | `radioButton` | Radio buttons |
| S | `separator` | Separators |
| T | `table` | Tables |
| W | `error` | Errors |
| X | `checkBox` | Check boxes |

`N` is not a countable item: it skips a block of links. Defer overlapping link subsets, heading levels, and paragraph variants until after the base summary is live-proven.

## Model and API boundary

Keep the counting model pure Python and free of UI, config, speech, and global-plugin imports. Normalize persisted selections deterministically in canonical registry order:

- `None` means the default selection is not initialized yet.
- An explicit empty selection remains empty.
- Unknown, duplicate, and non-string values are dropped.
- Treat `NotImplementedError` for one element type as unavailable for that document; continue counting the others.

NVDA `BrowseModeTreeInterceptor._iterNodesByType(itemType, direction="next", pos=None)` is an underscore-prefixed/internal API. Isolate it in one small integration boundary and keep the count model testable with a fake document. The iterator may be consumed, but items must never be reported or moved.

## Settings UI

Add Page Summary as a separate category in ClassicSpeech Web / Browse Mode Settings:

- Use `nvdaControls.CustomCheckListBox`, not raw `wx.CheckListBox`.
- Checked means included/on; unchecked means excluded/off.
- For this screen-reader-first dialog, each row must contain only the canonical element label (for example, `Graphics`). Let NVDA provide native state speech such as `Graphics, checkbox, checked`; do not append forward/backward quick-navigation keys to every row. Preserve key mappings in the documented registry table instead.
- Bind `wx.EVT_CHECKLISTBOX`, call the dialog dirty/apply handler, and call `event.Skip()` to preserve native checklist accessibility feedback.
- Preserve the dialog’s existing Apply / OK / Cancel transaction semantics.

## Gesture and Input Gestures contract

A requested shortcut such as `NVDA+Shift+U` is a **default binding**, not a fixed-only command. Implement both:

1. Add the default mapping in `GlobalPlugin.__gestures`, e.g. `"kb:NVDA+Shift+U": "pageSummary"`.
2. Define a named `script_pageSummary` with `@scriptHandler.script(description=..., category="ClassicSpeech")`.

This exposes the command under **NVDA menu > Preferences > Input Gestures > ClassicSpeech**, where it can be rebound, supplemented, or removed. The command harness must inspect the exact decorator immediately preceding `script_pageSummary`; a whole-file category search can pass because another ClassicSpeech script has that category.

## Command harness boundary

In addition to the pure-model harness, test the integration command with a fake Browse document and focus object:

- default gesture plus exact decorator category;
- configured count output through native `ui.message`;
- exact unavailable-context message: `Page summary is not available here.`;
- no `QuickNavItem.report` / `moveTo` calls and unchanged focus;
- no mutation of `speech.extensions.filter_speechSequence.callbacks`, preserving separation from ClassicSpeech Voice Profiles and ordinary speech filtering.

## Transaction checklist coverage

For the Page Summary `CustomCheckListBox`, use the direct accessible label `Page Summary choices:`. In the Web Settings harness, simulate a mutable checklist toggle and prove config mutation, dirty Apply visibility/enabled state, and layout. Extend the dialog transaction fixture with the new snapshot: Apply establishes the new baseline, a later toggle persists, and Cancel restores that applied checklist selection.

## Browser accessibility-tree boundary

Web Summary counts NVDA Browse Mode quick-navigation items, not HTML source or DOM nodes directly. The browser renders page HTML/CSS/JavaScript/ARIA and exposes an accessibility tree; NVDA builds the active virtual buffer from that API surface:

- Firefox uses the Gecko `IAccessible2` / IA2 virtual-buffer path.
- Edge and Chromium browsers use the UI Automation (UIA) web Browse Mode path.

`_iterNodesByType` is also the iterator used by NVDA's Elements List (`NVDA+F7`), but Elements List retains items for navigation while Web Summary discards them after counting. Expect a dynamic page such as Google to expose a small, stable per-browser difference (for example, one link versus one form field) when the browser maps a control differently. Treat matching results on repeated runs within the same browser as valid; do not normalize counts across browsers or infer stale data solely from a Firefox/Edge difference.

## Verification order

1. Add a focused outside-NVDA harness before implementation. Cover registry, defaults, normalization, zero omission, all-zero output, singular/plural wording, unsupported types, and no item movement/reporting.
2. Compile changed Python and run the focused harness plus current regression harnesses.
3. Add config, settings-panel, and command harness coverage separately; do not conflate them with the pure model.
4. Run repository `*harness.py` files independently when they share mutable NVDA stub state; do not classify broad `unittest discover` cross-harness failures as feature failures without isolation.
5. After source gates and explicit approval, make a timestamped scratchpad backup, copy only runtime plugin content (`classicSpeech.py` and `_speech_core/`, excluding caches), and verify source/runtime hashes before restarting installed NVDA.
6. Live-test the command in Firefox and Chromium on pages with structure, no selected types, long link lists, and forms. Verify focus/browse cursor remain unchanged before and after invocation.
