# Native token identity checks

- Inventory native role-label collisions before creating a spoken-to-semantic map. Retain candidate enum identities and resolve a shared label against the actual focused enum; never let dictionary iteration choose identity or turn off role validation.
- Keep MENU/POPUPMENU structural navigation policy separate from ordinary shared-label collisions such as FRAME/INTERNALFRAME.
- Inventory emitted negative states from native processAndLabelStates, not only _negativeStateLabels. SORTED uses negativeDisplayString's translated generic fallback on sort removal. Allowlist this emitted negative rather than generating negatives for every enum.
- Use the same native-negative-label helper in discovery and formatter rename/mute candidate isolation, otherwise adding a negative editor row leaves positive canonical fallback leaking onto it.
- Load real local NVDA enums and processAndLabelStates before importing ClassicSpeech in an isolated harness. Provide native reportMultiSelect/reportLinkType config fixture values required by the state generator. Separate host stubs, real source execution, and live NVDA/audio evidence.
- On Windows verify TMPDIR from the actual tool environment; explicitly point harness temporary config folders and evidence to Hermes scratch if the shell reports /tmp.
