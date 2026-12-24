# ClassicSpeech v2/v01 baseline and roadmap

Session context: user asked for a deep dive into `<USER_HOME>\Documents\development\nvda development\nvda verbosity addon\v2\v01` and `spec.docx`.

## Durable facts

- `spec.docx` is the authoritative roadmap/spec document for ClassicSpeech.
- `v1/v31` is the completed v1 candidate baseline.
- `v2/v01` is the active v2 work area and started as a baseline copy of `v1/v31`.
- At inspection, `diff -qr -x '__pycache__' v1/v31 v2/v01` returned no source differences.
- `v2/v01` compiled cleanly with:
  `python -m py_compile v2/v01/classicSpeech.py v2/v01/_speech_core/*.py v2/v01/_speech_core/processors/*.py`
- `v2/v01` currently has source only; no `manifest.ini`, `buildVars.py`, or packaged `.nvda-addon` was found in that folder.

## Architecture summary

ClassicSpeech is a global plugin that hooks `speech.extensions.filter_speechSequence`. The pipeline is:

1. receive NVDA speech sequence;
2. bypass protected paths when needed;
3. unwrap cancellable speech;
4. classify strings into semantic tokens;
5. apply token policy;
6. format tokens according to profile/shape settings;
7. insert pauses;
8. record final speech in history;
9. return the modified sequence to NVDA.

Important modules:

- `classicSpeech.py`: global plugin, config spec, gestures, speech hook, native bypasses, active container/item merge logic.
- `_speech_core/base_processor.py`: main orchestration; guarded handling for browse mode, literal review, spelling, menus, roles, positions, hotkeys, editable text, default buttons.
- `_speech_core/base_classifier.py`: raw speech fragments -> tokens.
- `_speech_core/tokens.py`: `SpeechToken` model and token constants.
- `_speech_core/token_policy.py`: editable-surface value suppression and hotkey deferral/attachment.
- `_speech_core/formatter.py`: enabled tokens, order, renames, muted labels, pauses, final rendering.
- `_speech_core/verbosity.py`: profile and shape config owner.
- `_speech_core/settings.py`: wx settings dialog and panels.
- `_speech_core/hotkey_extractor.py`: v31 right-biased trailing shortcut parser.
- `_speech_core/menu_hints.py`: menu/menubar open/close hint state machine.
- `_speech_core/key_labels.py`: key-label renames/mutes; preserves input help and uppercase pitch behavior.
- `_speech_core/interrupt_control.py`: automatic speech interruption queueing and keyboard interrupt setting.
- `_speech_core/history.py` / `history_viewer.py`: final-speech history and dialog.
- `_speech_core/dialog_helpers.py`: default button scanning/caching.
- `_speech_core/sequence_merger.py`: exists but is not wired into active path; active merge logic is inline in `classicSpeech.py`.

## v31 baseline features

- Token categories: name, role, value, state, position, description, tooltip, hotkey.
- Verbosity profiles: Beginner, Intermediate, Advanced.
- Global shape settings: order, renames, muted labels, global/per-token pauses, pause placement, final pause.
- Hotkey speech modes, formatting, access/command filtering, and dialog access-key simplification.
- v31 hotkey fix: right-biased parsing of trailing menu shortcuts such as `New Window Ctrl+Shift+N`, `Alt+Ctrl+N`, `Ctrl+Shift+Del`, `Ctrl+Comma`; recognizes textual keys like Comma, Del, Period, Slash, Backslash, Minus, Plus, Equals.
- Menu hints with browse-mode/ARIA guards and root menu exceptions.
- Query current object sourced from focus, navigator, or native NVDA output.
- Optional object-navigation processing; default bypass preserves native object/review speech.
- Editable text/document guards: suppress blank/empty value chatter, remove selected state from focus speech, inject real selected text only when the sequence represents the editable surface.
- Literal text safety guards for editable text, document, terminal, Say All/review/caret text.
- Role validation against focused object role and protected leading control names.
- Position announcements: off, each item, first item per container.
- Selected/not selected state ordering stabilized for item-like controls.
- Key-label customization with NVDA table reuse, input-help bypass, typed-key context tracking, separate uppercase/lowercase labels, and uppercase pitch preservation.
- Default button detection and command.
- Speech interruption controls and speech history.

## Cleanup items before feature work

1. Update stale comment in `interrupt_control.py` that still implies keyboard non-interrupt is future work even though `allowKeyboardSpeechInterrupt` exists.
2. Decide `sequence_merger.py`: delete, wire into active path with tests, or mark as planned extraction target. Do not leave it ambiguous.
3. Decide whether tooltip should become first-class in order/timing UI.

## Refactor notes

- The former monolithic `_speech_core/settings.py` has been split into an `_speech_core/settings/` package.
- Settings dialog/panel classes now live in separate modules: `dialog.py`, `verbosity_panel.py`, `token_editor_panel.py`, `speech_timing_panel.py`, `menus_panel.py`, `key_labels_panel.py`, `hotkeys_panel.py`, `misc_panel.py`, and `rename_list_panel.py`.
- Shared settings constants/helpers live in `constants.py`, `config.py`, and `accessibility.py`.
- `_speech_core/settings/__init__.py` preserves the old public imports used by `classicSpeech.py`, `base_processor.py`, and `verbosity.py`.
- Source-backed NVDA settings-dialog lesson: NVDA master's `MultiCategorySettingsDialog` uses `nvdaControls.AutoWidthColumnListCtrl` for categories and a `ScrolledPanel` for the panel host, not a plain `wx.ListBox`; ClassicSpeech's dialog now follows that pattern for categories/panel hosting. This matters for position reporting because NVDA's list-view objects can expose position through real list/grid/UIA/IAccessible data, while plain wx list boxes may fall back to `guessObjectPositionInformationWhenUnavailable`.

## Roadmap interpretation

- First safe v2 move: add a post-format `text_processor.py` seam plus tests; start with repeated-character filtering.
- Then add mixed-case and alphanumeric processing.
- Then implement `number_processor.py` for digits/full number/pairs/ordinals, U.S.-style phone numbers, dates, and dollars/cents.
- Selected/not selected configurability belongs in `token_policy.py` / formatter, not in the general text processor.
- Edit combo token should follow selected/value policy cleanup.
- Voice profiles, web processing, and native object-token derivation are later/higher-risk phases.
- NVDA Remote Audio/Video is explicitly separate from ClassicSpeech and should not be folded into this add-on.
