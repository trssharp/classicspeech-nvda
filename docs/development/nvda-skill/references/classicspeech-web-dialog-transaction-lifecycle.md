# ClassicSpeech Web dialog transaction lifecycle

Use this for any live-applying control in `WebBrowseSettingsDialog`, including Page Summary, Page Ready, native web/browse settings, and Edge notification controls.

## Baseline lifecycle

Match `ClassicSpeechDialog` rather than adding an accepted-close exception:

1. At dialog construction, call one `_captureOriginalState()` helper.
2. The helper must snapshot every configuration family the dialog can mutate: web/browse buckets, Page Summary and Page Ready values, and Edge notification state.
3. `onApply` must write current controls, call `_captureOriginalState()` only after that write succeeds, clear dirty state, and return `True`. If it catches an error, return `False` without replacing the prior baseline.
4. `onOK` must stop on a false Apply result; otherwise it calls `Destroy()`.
5. `onCancel` must call one `_restoreOriginalState()` helper, then `Destroy()`.
6. `onClose` must always call the same restore helper before `evt.Skip()`. This includes the close event triggered by `Destroy()` after OK: the Apply-rebased snapshot restores the just-accepted values safely.
7. `_restoreOriginalState()` should restore all captured families and log failures rather than allowing a close-path exception to prevent cleanup.

Do not add an `_closeAfterOK`/accepted-close flag. It duplicates the transaction state machine and can cause accepted state to depend on a special close path.

## Required harness coverage

Exercise actual handler order using dialog stubs:

- OK -> Apply -> Destroy -> Close keeps accepted Edge/page-summary values.
- A failed Apply after a live edit leaves the earlier baseline, and Close restores it.
- Apply -> a later edit -> Close restores the rebased applied state.
- Cancel -> Destroy -> Close restores idempotently.
- Preserve focused Page Summary/Page Ready and native web/browse helper regressions.

Run:

```sh
python tests/classic_speech_web_settings_harness.py
python tests/classic_speech_web_summary_harness.py
python tests/classic_speech_document_settings_harness.py
python tests/classic_speech_edge_notifications_harness.py
python tests/classic_speech_nvda_master_harness.py
python tests/classic_speech_core_harness.py
python -m py_compile _speech_core/settings/web_settings_dialog.py tests/classic_speech_web_settings_harness.py
git diff --check
```
