# Presentation presets: product scope and regression lessons

Presentation profiles save ClassicSpeech settings; they do not emulate another reader's navigation or proprietary functionality. Reader-inspired terminology, ordering and cadence are appropriate. Keep editing in existing General categories with one preset manager.

Use versioned named domains. Token/timing support is only the first increment; the destination includes menus, hotkeys/key labels, verbosity and selected presentation-related Misc/Text settings. Audit allowlisted ownership rather than dumping all General settings. Exclude updater, diagnostics and operational hook controls. Voices and sound schemes remain separate initially. Import/export follows a settled design; literal token renames require intended-language metadata.

Use explicit Load: arrowing selects without changing settings. Protect ClassicSpeech defaults, not misleadingly named NVDA defaults. Compute modified status from content. Name the selected target in Update confirmation. Stage library changes with ordinary Apply/OK/Cancel/Close and retain existing disk-save semantics.

Preserve unsupported future-version libraries as exact opaque payloads; block mutation with accessible feedback. Loading built-in defaults must not stage a library rewrite. Preserve unknown fields inside known domains as well as unknown sibling domains; Update replaces only allowlisted fields.

Test preset load followed by actual VerbosityPanel events, profile switches and resets. Legacy combined profile payloads can replay stale shape into runtime while controls still show the loaded preset. Refresh global shape from its live owner before combined apply, or isolate ownership. Synchronize all shape-bearing copies and assert runtime/UI/status equality through Apply and Cancel. Do not let shape-only persistence write unrelated profile data through save_profile_data.

Loading legacy presets must leave absent newer domains unchanged; modified/discard status compares only supported domains present in the record. Updating a legacy record may add newly supported domains while retaining opaque fields. Preserve all three verbosity profiles, selected profile, and Tooltip overrides through save/reload.

For native preferences indirectly changed by presentation setters, capture and restore exact leaf values and presence rather than whole native sections. Test Apply → further edits → Cancel, Close, and persisted configuration reload; preserve unrelated controls.

Maintain transaction-local working configurations and behaviors for all three verbosity profiles. Flush outgoing controls before switching; Save as/Update must capture inactive profiles' unsaved edits. Live activation must not rebuild from saved configuration after previewing working changes. Apply saves changed inactive profiles without materializing untouched overrides. Test editing Beginner, switching to Intermediate without Apply, and saving; also verify an unchecked Name token remains disabled in runtime.

For incremental scratchpad deployment, certify overlapping files against the previous deployment report's recorded deployed hashes. The backup copies themselves are pre-deployment files, not the deployed increment. Preserve unrelated composed-runtime variants and app modules.

For a literal lift to a standalone preset dialog, reuse the existing library panel and model; replace panel-dependent capture/application with a configuration adapter rather than constructing a hidden General dialog. Retain General's independent three-profile working registry and shape ownership. Coordinate only overlapping General/Web transactions by raising the existing dialog; keep unrelated Voice/Schemes previews available.

Snapshot owned raw leaf paths and ancestor presence, not an entire ClassicSpeech section, for a cross-dialog manager. Restore runtime profile/shape and exact native write-target leaves alongside those paths while preserving unrelated/unknown siblings. Keep shared native leaf utilities outside the presets package so General does not depend on the manager it no longer contains.

Make preset capture observational even when legacy getters create containers. Normalize late-registered booleans before resolving saved profile flags; a cached read followed by a profile builder can interpret persisted string False as true before another getter normalizes it. Exercise actual settings.ini reload, inactive profiles and raw absent containers.

Use identity-filtered EVT_WINDOW_DESTROY cleanup for plain-wx standalone dialogs in addition to Close; Destroy does not promise EVT_CLOSE. Releasing popup state must be idempotent for OK, Cancel, Close, destruction and plugin unload. Keep the existing ID-based Preferences parent-menu removal and destruction, and extend menu-order/core-queue/suspension harness expectations with each new modeless settings entry.

Bind a standalone manager's concrete preset list EVT_CHAR_HOOK to the existing General/Web transaction mixin handler. Unmodified Return/numpad Enter accepts the current working presentation through onOK, never loads the selected preset. Keep the dialog, panel host, CRUD controls and focused Cancel/Apply unhooked; consume failed OK and Skip modified/other keys. Update earlier constructor tests that explicitly required no list hook. Native wx.KeyEvent checks can independently verify modifier/Skip flags without opening a GUI, but are not physical keyboard delivery tests.

Announce explicit successful Load once, after application, through message_priority.speak_message (the normal ui.message/System route), using a localized selected-name template. Selection, Save as/Update and cancelled discard prompts are silent. On known load/apply errors, restore a fresh existing owned-leaf Transaction captured immediately before that Load, not the dialog's Apply baseline; restore library loaded/reference metadata too, then report one localized failure with the available reason. Preserve exception propagation if rollback itself fails. Malformed/future records are normally filtered at library construction; future libraries still permit built-in defaults, so do not invent an unsupported-default rejection. Exercise missing selection/record, malformed token domain and a failure injected after actual adapter mutation; assert exact raw/native/runtime rollback and no success announcement.

Control-double tests do not certify native wx keyboard routing or spoken feedback. Use backed-up scratchpad trials and live audible validation separately.
