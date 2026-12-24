# ClassicSpeech Voice Profiles and Web/Browse settings audit lessons

Use when finishing a transaction/persistence audit across ClassicSpeech’s three Preferences surfaces: General, Web / Browse Mode, and Voice Profiles.

## Scope inventory

ClassicSpeech has exactly three persisted settings entry points under Preferences:

1. General Settings
2. Web / Browse Mode Settings
3. Voice Profiles

Speech History is runtime-only/in-memory; it is not a configuration transaction. Rename/mute child dialogs belong to their owning General panels rather than separate settings surfaces.

## Voice Profile Reset All contract

`Reset all Voice Profile overrides` is **per active synth**, not per currently selected category and not a reset of NVDA’s native Voice Settings.

It must:

- remove every ClassicSpeech profile record for the active synth: Focus/navigation, Review/object navigation, Keyboard entry, and System/notifications;
- preserve profile records for other synths;
- save immediately only after explicit Yes confirmation;
- establish the cleared data as the transaction baseline, so a following Cancel or ordinary Close cannot restore overrides;
- return ClassicSpeech routing to native NVDA Voice Settings for all those categories.

Important lifecycle trap: a dialog redraw after reset can call a getter that materializes the selected profile in a **working** registry. Test that this does not become persisted after Cancel/Close. Test the invoked Yes and No paths, not only source strings.

## Web / Browse transaction audit contract

Opening and closing/cancelling an untouched dialog must be read-only with respect to absent config. Getters and transaction snapshots must not use an `ensure` helper that creates native sections or ClassicSpeech subsections.

For each owned area, snapshot and restore both **presence** and a defensive copy of the **raw mapping**:

- NVDA `virtualBuffers`, `documentFormatting`, `annotations`, and `braille` sections;
- ClassicSpeech `pageSummaryData` subsection;
- Edge notification subsection.

On Cancel/ordinary Close, preserve exactly:

- absent sections;
- legacy-only page-summary data such as `automaticReportOnPageLoad`;
- intentional empty lists;
- malformed-but-existing values;
- unknown forward-compatible fields;
- unrelated sibling configuration.

Only explicit setters/live edits may materialize their target. Apply must recapture the complete raw/presence snapshot as the new baseline.

## Required test matrix

For both Voice Profiles and Web/Browse settings, do not stop at a reused in-memory config stub. Include:

```text
control edit -> live state -> Apply rebase -> later edit + Cancel
-> ordinary Close -> modeled NVDA global save -> fresh config reconstruction
-> fresh plugin/dialog/runtime readback
```

State precisely when reload coverage uses an NVDA-shaped model rather than a live ConfigManager; live NVDA behavior still needs explicit approved deployment/restart validation.
