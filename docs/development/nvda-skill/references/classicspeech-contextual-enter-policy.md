# Contextual default-button reporting and list Enter

## User-approved behavior

Treat Insert+E/NVDA+E as a contextual question: what would Enter do here, rather than what is the dialog's permanent default. Prefer an eligible focused push button or split button; with non-button focus retain existing default detection. Preserve the unresolved wording "No default button". Keep improved split-button/API and qualified appearance detection. Do not assume visual highlighting proves keyboard behavior.

Distinguish query policy from automatic default-state focus decoration; the focused-priority change was query-only. Preserve existing permanent-default detection for automatic speech unless separately authorized.

## Native event-routing evidence

Do not infer that NVDA Settings always forces OK from the unconditional Return branch in its dialog EVT_CHAR_HOOK. The hook starts at the focused control. wxWidgets' Windows button handler consumes ordinary Return without Skip while allowing native processing, preventing propagation to the dialog hook. Tim live-tested changing an NVDA setting and pressing Enter on Cancel: it cancelled the change. No NVDA Settings exception to focused-button priority is justified by that source branch alone.

NVDA's dialog hook solves Enter being consumed as activation by a list. ClassicSpeech General/Web dialogs inherit wx.Dialog rather than NVDA SettingsDialog, so importing AutoWidthColumnListCtrl does not import NVDA's dialog keyboard policy.

## ClassicSpeech list acceptance contract

Bind EVT_CHAR_HOOK narrowly to General/Web category lists and the main Voice Profiles list. Unmodified Return and numpad Enter invoke the existing onOK exactly once; consume even failed-save events to avoid duplicate native default activation. Skip Space, arrows, modified keys and other input. Do not bind EVT_LIST_ITEM_ACTIVATED as an equivalent: it can also fire for Space. Preserve button handlers, editor controls, preview and voice routing.

Reuse General/Web transaction lifecycle; Voice Profiles has its own save/preview lifecycle and must not inherit a different transaction model casually. Existing voice/scheme saving is non-atomic: scheme failure after voice save can leave voice data accepted. Treat that as a separately scoped reliability issue.

Test concrete bindings and dispatch, both Enter variants, once-only saves, save failure keeping dialog open, Cancel/Apply rollback, and Insert+E reporting OK from lists versus Cancel from focused Cancel. Stub tests are not live keyboard evidence; require a separate user-authorized live pass. Never restart NVDA solely because deployment was requested.
