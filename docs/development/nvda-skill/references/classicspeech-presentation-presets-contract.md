# Presentation Presets: design and verification contract

## Product boundary
- Treat profiles as saved ClassicSpeech presentation settings, not emulation of another screen reader's navigation, commands, or proprietary functionality. Reader-inspired terminology and cadence can be shared later through import/export.
- Reuse the existing preset model and controls. The manager belongs in its own Preferences > ClassicSpeech > Presentation Presets dialog, not a General category. Keep individual editing controls in their domain dialogs.
- Include only explicit presentation-domain allowlists. Tokens, timing, verbosity, menus, hotkeys/key labels, selected Misc announcements, and Browse/Focus messages are appropriate. Do not indiscriminately capture General settings, updater preferences, diagnostics, hook enablement, voices, or schemes.
- Keep Browse/Focus message editors and the native speech/audio indication choice together in Web/Browse. Capture all three in presets without moving their editing UI or replacing speech routing.

## Interaction and persistence
- Arrowing selects; explicit Load applies. Preserve protected ClassicSpeech defaults; do not label these NVDA defaults.
- Unmodified Enter and numpad Enter on the preset list must invoke the existing OK transaction, not Load. Preserve focused Cancel/Apply and native handling of other controls/modifiers. Enforce through repository AGENTS.md plus behavioral tests.
- Announce successful explicit loading once using normal NVDA message speech, e.g. '{name} preset loaded'. Give accessible failure feedback for actual loading errors, with no success announcement. User cancellation is not failure. Roll back partially applied settings on application failure.
- Stage library edits and loaded settings through normal Apply/OK/Cancel/Close transactions. Apply establishes a new cancellation baseline; do not force disk persistence. Accepted preset data writes to ClassicSpeech/settings.ini on native NVDA configuration save.

## Data compatibility
- Preserve existing saved presets. Missing domains in older presets leave those settings unchanged. Compare modified status only against supported domains actually present.
- Preserve unknown fields within known domains and at record/library levels. An unsupported future library version is read-only and must retain its exact stored payload, even when built-in defaults are loaded.
- Read accepted settings directly in the standalone manager; do not create hidden General dialogs or capture unfinished edits from independently open settings windows. Prevent overlapping transactions where ownership conflicts.

## Extending preset domains
1. Trace each requested key's getter, setter, native side effects, and panel working copy before adding capture/apply support; category placement alone does not determine presentation ownership.
2. For startup-announcement coverage, allowlist only `announceSpeechHookLoaded` and `speechHookLoadedMessage`; keep hook enablement and diagnostics excluded. Loading changes future announcement preferences, not lifecycle state: do not replay startup speech or restart/register the hook.
3. Add semantic validation and transfer round-trip coverage for the new domain. Preserve old presets' missing-domain behavior and opaque fields; update modified-state scope and protected defaults deliberately.
4. Test raw value/presence restoration and stale panel-copy synchronization through Apply, Cancel, Close, and configuration save/reload. Use non-materializing capture because getters that ensure sections can change configuration merely by opening the manager.
5. Update the existing domain inventory and user guide, then run focused tests and the complete gate. Report source verification separately from deployment and audible testing; approval of the design is not proof the implementation has passed.

## Regression gates
- Retain transaction-local working configurations and behaviors for all three verbosity profiles. Flush outgoing controls before profile switches; Save as/Update must capture inactive profiles' edits. Do not let live activation reload saved values over an edited preview.
- Test real panel event paths: edit Beginner, switch Intermediate before Apply, save, and confirm Beginner values survive. Verify unchecked Name affects live runtime, and Tooltip survives save/reload.
- Restore native configuration leaves with exact original value, presence, and write target. Do not reset unrelated native settings.
- Guard deferred initial focus by owner identity/liveness; invalidate before Cancel, Close, Destroy, and plugin unload. Never queue a bound native SetFocus method that can outlive the control. Test normal once-only execution and teardown-before-callback execution.
- Verify settings.ini persistence/reload, Apply then edit then Cancel, malformed/future libraries, legacy missing domains, and menu cleanup. Passing control doubles is not live wx/NVDA validation.

## Portable single-preset transfer
- Export the selected saved record, never capture live settings or serialize the whole library. If generated defaults are not directly exportable, disable the action and document Save as a named copy first.
- Validate bounded UTF-8 JSON, exact integer file version, duplicate keys and known semantic fields before staging. Preserve unknown record/domain fields as opaque JSON, not executable instructions. Preflight a copied candidate library against count/serialized-size limits before mutating the working library; importing must not call Load or change loaded/reference metadata.
- Use native FileDialog open/save styles with overwrite confirmation, invoked from native button events outside the core pump. Cancel silently; recheck owner teardown after nested file/name modals. Write exports immediately with a flushed/closed same-folder temporary file plus os.replace; verify failure preserves the previous target and cleans temporary files.
- Verify imported records through Apply/OK/Cancel/Close and the existing native base.write settings.ini wrapper with actual ConfigObj reload. Assert archive recursion includes the new runtime transfer module and the verifier discovers its new harness; do not add immediate configuration persistence.

## Narrow startup-announcement domain
- Keep `speechHookAnnouncement` limited to `announceSpeechHookLoaded` and `speechHookLoadedMessage`; exclude hook enablement, logging, priority, updates and voices. Capture stored blank/whitespace message text observationally rather than using the Advanced effective-message getter, which materializes config and substitutes spoken fallback text. Include both raw paths in exact rollback before any capture normalizes late Boolean strings.
- Trace actual panel participation before adding synchronization: the standalone config adapter constructs no General/Advanced panels, and the bidirectional opener guard prevents their transactions overlapping. Verify the next real Advanced constructor reads accepted Load values, then exercise its events and General Apply/Cancel; do not create a hidden panel merely to refresh a nonexistent copy.

## Composed runtime deployment
- Preserve unrelated Scratchpad features, especially live variants not identical to branch source. Prior deployment reports record deployed hashes; backup files may instead contain pre-deployment bytes. Use the report's deployed hashes to certify the current baseline.
- Back up runtime/app modules, copy only approved changed/new modules, remove obsolete modules only after baseline and import checks, clear affected caches, compile, and verify unrelated bytes and configuration hashes remain unchanged. Never restart NVDA automatically.
