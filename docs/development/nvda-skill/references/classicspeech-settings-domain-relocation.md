# ClassicSpeech Settings-Domain Relocation

Use this for a settings-only organization pass such as Web or Text Processing.

## Boundary

- Move persistence helpers and native panel code together under `_speech_core/settings/<domain>/`.
- Leave an already focused runtime module such as `_speech_core/processors/text.py` untouched unless the user explicitly requests runtime restructuring.
- Keep the host dialog as the UI owner; update only its import to the moved panel.
- Avoid compatibility aliases at obsolete flat paths when every tracked caller can move. Scan executable imports after the move.

## Safe target shape

```text
_speech_core/settings/<domain>/
  __init__.py       # re-export the stable panel name when callers need it
  config.py         # persistence, normalization, compatibility helpers
  panel.py          # native wx/NVDA panel
```

## Regression sequence

1. Run the focused baseline before changes.
2. Change direct harness imports to the destination path and record the expected missing-package RED failure.
3. Move config first, preserving keys/defaults/helper bodies; fix only relative-import depth.
4. Verify processor and configuration callers before moving the panel.
5. Move the panel, preserving labels, control names, event bindings, Apply/OK/Cancel behavior, and category order exactly.
6. Verify full source compilation, package membership, stale-import scans, and NVDA-style startup/import harnesses.
7. Keep deployment and NVDA restart as separate, explicitly approved steps; deploy with a timestamped backup and source/runtime comparison.

## ClassicSpeech Text Processing gate

A Text Settings relocation needs, at minimum:

```text
python tests/classic_speech_text_processor_harness.py
python tests/classic_speech_core_harness.py
python tests/classic_speech_number_processor_harness.py
python tests/classic_speech_general_panel_contract_harness.py
python tests/classic_speech_nvda_master_harness.py
python tests/classic_speech_packaging_harness.py
```

The Text Processor, Core, and Number Processor harnesses protect literal-text behavior while the General Panel Contract and NVDA-master harnesses protect the settings panel/import contract.
