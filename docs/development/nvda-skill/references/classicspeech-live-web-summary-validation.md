# ClassicSpeech Web Summary: live NVDA validation

Use this when validating an on-demand Browse Mode summary after scratchpad deployment.

## Deploy and preserve rollback

1. Verify the source worktree is clean and record its commit.
2. Back up the existing scratchpad `classicSpeech.py` and `_speech_core` before replacing them.
3. Copy only the plugin runtime source to `AppData\Roaming\nvda\scratchpad\globalPlugins`; do not copy tests/docs.
4. Hash-compare changed runtime files against source.
5. Restart the installed NVDA before live testing; copying files alone does not reload the plugin.

## Screen-reader UI wording

For native `CustomCheckListBox` choices, keep the label to the item name only, e.g. `Graphics` or `Check boxes`.

- Do not append QuickNav keys such as `G and Shift+G` to a checkbox choice.
- Let NVDA provide native role and state speech: `Graphics, checkbox, checked` / `not checked`.
- Documentation should state: checked means included/on; unchecked means excluded/off.

## Evidence protocol for dynamic pages

Counts are page-, browser-, location-, consent-banner-, and load-state-dependent. Do not certify a spoken count from a static DOM/browser automation snapshot alone.

For each tested URL:

1. Wait for the Browse Mode document to finish loading.
2. Invoke the command once with `NVDA+Shift+U`.
3. Capture the exact spoken result and exact URL.
4. Corroborate it in `%LOCALAPPDATA%\Temp\nvda.log` (typically `C:\Users\<user>\AppData\Local\Temp\nvda.log`).
5. Require nearby log evidence of all of:
   - a newly created/current Browse Mode tree interceptor for the intended URL;
   - `Input: kb(desktop):NVDA+shift+u` (or the rebound gesture);
   - `script=script_pageSummary`;
   - the exact summary text in NVDA's `Speaking [...]` record.

If two unrelated pages report identical counts, treat that as unverified until logs show separate current-document command invocations. A prior page's count must not be inferred as current-page evidence.

## Cross-browser interpretation

NVDA counts the active browser's Browse Mode accessibility tree, not raw HTML tags. Firefox/Gecko and Edge/Chromium may expose a dynamic page differently: an element can be a link in one browser and a form control in another.

- Validate each browser independently; do not require identical counts across engines.
- A stable per-browser result plus separate current-document log evidence is correct behavior.
- Use a second browser as a stale-buffer check: unchanged results on less dynamic pages and a small, repeatable difference on a dynamic page are both valid outcomes.
- When comparing browser automation/DOM evidence, label it supporting evidence only; hidden, consent, responsive, and browser-specific controls make raw DOM totals unsuitable as the acceptance oracle.

## Completion rule

Do not call live Web Summary validation complete until each target URL has a separate NVDA log-backed invocation and the user confirms the audible result. Browser accessibility-tree/DOM inspection is supporting evidence only; NVDA's virtual buffer and log are the authority.
