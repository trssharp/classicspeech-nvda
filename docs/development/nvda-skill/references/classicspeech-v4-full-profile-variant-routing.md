# ClassicSpeech v4 Full-Profile Variant Routing

## Trigger
Use when a Voice Profile preview can apply Variant/Voice but a live ClassicSpeech category does not, or when one category works while another remains rate/pitch/volume-only.

## Source-first live investigation
1. Read the log the user explicitly identifies (for example `v4/v05/log.txt`) before consulting a generic Temp/NVDA log.
2. Confirm NVDA version, scratchpad mode, and the loaded add-on path from that log header.
3. Compare the relevant category’s log scope and final speech sequence. Do not infer that Preview behavior proves persisted/runtime routing.
4. Treat a user-confirmed live category result (such as System/Shelly) as evidence even if the log omits the literal selected variant label.

## Architecture that worked
- Keep the active synthesizer unchanged.
- Wrap each complete ClassicSpeech-owned utterance with NVDA `ConfigProfileTriggerCommand` enter/exit commands backed by a temporary, in-memory same-synth config overlay.
- Let NVDA apply its own `supportedSettings` through the normal post-profile-switch loader.
- Never directly assign driver voice/variant attributes in normal queued routing.
- Preserve existing Rate/Pitch/Volume sequence commands as fallback for literal routes when no supported non-prosody difference exists.

## Category ownership
Use one category resolver for formatter-generated semantic speech:
1. explicit System-notification scope -> `systemNotifications`;
2. `speech_origin == "objectNavigation"` -> `reviewObjectNavigation`;
3. otherwise -> `focusNavigation`.

This matters because System position/hotkey and Focus tokenized output are formatter-owned. Per-token prosody commands alone cannot carry Variant. Wrap the final formatter sequence with the category’s full-profile trigger, but use **trigger-or-unchanged** behavior there: do not add a second whole-sequence rate/pitch/volume fallback because formatter output already contains token-level commands.

Literal Review Cursor, Keyboard Entry, and dedicated System notification sequences can retain the whole-sequence wrapper with its existing rate/pitch/volume fallback.

## Required regressions
- Every editable category ID (`focusNavigation`, `reviewObjectNavigation`, `keyboardEntry`, `systemNotifications`) with a Variant delta emits exactly one native enter/exit pair around the unchanged owned sequence.
- Formatter Focus, semantic object navigation, and System-scoped tokenized position/hotkey output select the correct trigger owner.
- Rate/Pitch/Volume-only profiles preserve current command shape.
- No test permits direct synth-driver assignment.
- Run compile, focused prosody/feedback/overlay/profile harnesses, then the full suite before scratchpad deployment.

## Delivery
Deploy only after full gates pass; create a timestamped scratchpad backup, compare the full runtime tree with source, compile the deployed modules, then ask for live reload/restart and category-by-category confirmation. Static gates do not prove real driver Variant behavior.
