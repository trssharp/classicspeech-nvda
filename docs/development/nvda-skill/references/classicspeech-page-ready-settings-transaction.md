# ClassicSpeech Page Ready settings transaction

Use this pattern when adding a Ready-only page-load notification to the ClassicSpeech Web / Browse Mode dialog.

- Persist only `notifyWhenPageReady` and `pageReadyMessage` in `pageSummaryData`; defaults are `False` and `"Page ready"`.
- Parse booleans strictly: actual booleans or trimmed, case-insensitive `true`/`false`; malformed values fail closed. Trim message strings and replace empty/invalid values with the default.
- Do not retain speculative Loading keys, helpers, or their tests when the approved feature is Ready-only. Add a scoped absence search to the focused verification gate.
- Place the native `Notify when page is ready` checkbox immediately before `Page-load summary:`. Its dependent row must contain both the `Page ready message:` label and the `wx.TextCtrl`, and hide/show as one `wx.Panel` row—not by disabling only the input.
- On visibility changes, call layout and `ScrolledPanel.SetupScrolling(scroll_x=False)` so keyboard users can reach the changed controls.
- Add new values to the dialog snapshot at construction, refresh that snapshot in Apply/OK, and restore it in both Cancel and window Close. The harness should prove live apply, Apply then Cancel, and Close restoration.

Focused gates:

```sh
python tests/classic_speech_web_summary_harness.py
python tests/classic_speech_web_settings_harness.py
python -m py_compile _speech_core/settings/web_summary_config.py _speech_core/settings/web_settings_dialog.py
git diff --check
```
