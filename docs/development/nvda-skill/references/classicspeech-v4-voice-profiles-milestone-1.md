# ClassicSpeech v4 Voice Profiles — Milestone 1 implementation notes

Use this reference when implementing or reviewing the v4 Voice Profiles milestone in the active `v4` workspace.

## Completed scope: Tasks 1–5

- Store profiles as per-current-synth plain snapshots under the base-only `classicSpeech` section: `synth ID -> profile ID -> setting ID/value`.
- Fixed rows and order: `NVDA default voice` (read-only), `Focus and navigation`, `Review and object navigation`, `System and notifications`.
- First editable access snapshots the active driver’s public `supportedSettings`; snapshots remain independent and inactive synth records are preserved.
- Selection and edits only change the working snapshot. They must not call `setSynth`, `changeVoice`, assign live driver settings, or use NVDA’s normal Voice Settings save path.
- `Apply` persists the working registry and establishes a new Cancel baseline; `Cancel` restores opening/config state.
- Preferences > ClassicSpeech contains `General Settings...`, `Web / Browse Mode Settings...`, and `Voice Profiles...`. The global plugin must retain the existing ID-based, stale-entry-safe parent submenu cleanup on reload.

## Safe explicit preview

Preview is allowed only for editable rows and must remain explicit (never preview on focus).

1. Read every public, named setting in the active driver’s `supportedSettings` **before any write**.
2. Apply only values present in the selected stored snapshot; leave values missing from older/partial snapshots unchanged for the sample.
3. Speak a fixed, minimal NVDA announcement through `ui.message` (`Voice profile preview`).
4. In `finally`, attempt to restore **every** captured setting, even when snapshot application or sample speech raises.
5. A single restore failure must be logged and must not stop restoration attempts for later settings. The native row cannot be previewed.

Keep the preview helper free of wx/NVDA UI imports so fake-driver tests can validate its state contract directly. The dialog is responsible for routing preview/restore errors to NVDA logging.

## UI/lifecycle pattern

- `voice_profiles_dialog.py`: two-pane resizable `wx.Dialog`; left uses `nvdaControls.AutoWidthColumnListCtrl`; right uses `wx.lib.scrolledpanel.ScrolledPanel` with `SetupScrolling(scroll_x=False)`.
- The Preview button is disabled on the native row and enabled for editable rows. Apply starts hidden and moves after Cancel in tab order.
- The global plugin owns `prePopup`/`postPopup`, single-dialog reuse, and clearing its dialog reference on close, following the existing Web dialog pattern. Do not let both the dialog and plugin independently call `postPopup`.

## Harness gate

`tests/classic_speech_voice_profiles_harness.py` should cover:

1. fixed labels/order, native-row protection, inheritance, copy independence, synth isolation, and Apply/Cancel;
2. numeric, choice, and boolean snapshot adapter behavior without live-driver writes;
3. preview restoration after success, sample failure, and snapshot-application failure;
4. continued restoration of later settings after a restore error;
5. dialog structural/accessibility and explicit-preview guards.

Extend `tests/classic_speech_nvda_master_harness.py` with a fake-menu test proving that `Voice Profiles...` is appended, bound, and tracked with the existing ClassicSpeech submenu items. Then compile changed code and run the full ClassicSpeech harness gate. Static/harness success does not replace a live NVDA dialog/preview pass.
