# ClassicSpeech v4 voice profiles

## Branch discipline

- Active branch: `v4`.
- Baseline: parked, live-verified `v3/v02` — verify this with a recursive diff before adding v4-only files.
- Do not infer branch ancestry from filenames, roadmap labels, or a copied folder’s contents. Confirm the intended baseline with Tim before creating/copying a version directory.
- Preserve `v3/v02`; all voice work belongs in `v4`.

## Original spec: required first concept

The original `spec.docx` defines a **Voice Profile System**, not automatic language detection.

Profiles:
1. **NVDA default voice** — no ClassicSpeech override.
2. **Focus and navigation**.
3. **Review and object navigation**.
4. **System and notifications** — UI messages, time/date, status, hotkeys, position/info, history messages.

Profiles inherit current synthesizer settings by default, are synthesizer-specific, and populate controls from the current synth like NVDA Voice Settings.

Per-profile synthesizer selection is experimental only due to lag, driver instability, queue behavior, and inconsistent synth switching. Keep it out of the first milestone.

## Approved first milestone

Build a separate **Preferences > ClassicSpeech > Voice Profiles** dialog:

- Accessible two-pane UI: `nvdaControls.AutoWidthColumnListCtrl` profile list and scrollable settings editor.
- Profiles store snapshots keyed by synth driver ID and setting ID/value.
- List focus selects the snapshot to edit; it must not alter the live synth just because a user navigates the list.
- Use an explicit Preview action: capture live supported settings, temporarily apply the selected snapshot, speak a stable sample, restore in `finally`.
- Apply/OK/Cancel must be transactionally safe. Cancel restores opening profile data and any temporary preview changes.
- No automatic speech-category routing yet; research/mapping of NVDA speech origins comes after accepted UI/storage/preview behavior.

## NVDA integration lessons

- Do not embed/reuse NVDA `VoiceSettingsPanel` directly: it writes to live `SynthDriver` and NVDA config.
- Build a ClassicSpeech-owned snapshot adapter based on `getSynth().supportedSettings` and NVDA driver-setting metadata (`id`, display name, numeric limits, choices, boolean shape).
- Do not hard-code rate/pitch/voice/variant controls; synth capabilities differ.
- Local NVDA master source is under `...\nvda development\nvda master`. A master-aware ClassicSpeech harness must derive or explicitly target that path; verify `source\config\configSpec.py` before diagnosing compatibility failures.
