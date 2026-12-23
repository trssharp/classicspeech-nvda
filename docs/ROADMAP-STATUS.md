# ClassicSpeech current status and documentation index

This document summarizes the active `dev` baseline alongside the published stable `2.0` baseline on `main`, and indexes maintained repository documentation. It is an orientation reference, not a release note or authorization to deploy, package or publish.

Historical files under `docs/plans/`, `docs/development/` and versioned RC notes preserve past design and validation evidence; do not treat them as active task lists.

## Stable and development baselines

- **Stable baseline (`main`, ClassicSpeech 2.0)**: tracked in [ClassicSpeech 2.0 release notes](RELEASE-2.0.md) and served by GitHub's `releases/latest`.
- **Active development baseline (`dev`)**: tracked in [rolling development changes](DEVELOPMENT.md) since the shared `2.0` baseline (`09b238f`). Development builds are published only by manual workflow dispatch as GitHub prereleases (`dev-YYYYMMDD.RUN`) and never replace `releases/latest`.

### Capabilities on `dev`

- **General Settings and Token Editor**: organized panels, native **Spoken object details** checklist, per-profile Verbosity defaults (including **Read edit field contents when focused**), independent positive/negative state token renames and mutes, intact token splitting with mixed-case processing, literal `%` preservation, immediate checkbox sync and category-scoped resets.
- **Custom Labels**: **Label focused control** and **Label navigator object** commands (unbound by default), editor dialog (**Control information**, **Custom name**, **Suggest name**, **Remove custom label**), searchable **General Settings → Custom Labels** library with JSON import/export preview, opt-in temporary focus/review inference and notification, and opt-in positional button identification.
- **Presentation Presets**: passive, explicitly loaded allowlisted snapshots under **Preferences → ClassicSpeech → Presentation Presets** (and an unbound gesture command), with staged library edits, protected defaults and single-preset JSON import/export.
- **Voice Profiles**: **Focus and navigation**, **Review and object navigation**, **Mouse**, **Keyboard entry**, **System and notifications**, and **Document and web formatting** (including cross-synthesizer items), live category audition inside the Voice Profiles dialog, inheritance of untouched settings from current NVDA voice settings, trigger-suspension pausing while NVDA menus or settings dialogs are open, and `.classicspeech-voices` import/export.
- **Speech and Sound Schemes**: folder-backed schemes under `ClassicSpeech\Schemes`, WAV sounds and custom voices for roles, states, unlabeled graphics, custom window classes, document formatting and web elements, NVDA sound overrides via `nvwave.playWaveFile`, `.classicspeech-scheme` import/export, and unbound toggle/next-scheme commands.
- **Number Processing, titles, notifications and NVDA+E**: opt-in whole-number modes (also applied to recognized `Position` tokens), long-number threshold, supported dates, currency, ordinals and phone numbers while preserving mixed tokens like `5'5`; optional foreground window state on first **NVDA+T**; source-scoped Windows toast prefix/scaffolding cleanup and allowlisted Microsoft Edge (`appModules/msedge.py`) notifications; and **NVDA+E** focused push/split button priority ahead of dialog-default and pixel/Screen Curtain fallback.
- **Web / Browse Mode, speech history and updates**: custom Browse/Focus mode messages when native audio indication is cleared, Page Summary (**NVDA+Shift+U**), Page Ready and heading continuity; speech history review/copy/dialog (**Shift+F11**, **Shift+F12**, **Control+Shift+F11**, **Control+Shift+F12**, **F12**, **NVDA+Shift+H**); consistent **Alt+A** Apply and list **Enter** acceptance; and **Stable** / **Development** update channel selection in **General Settings → Advanced** backed by `build_info.json`.

Automated verification runs under Python `3.15.3` via `python scripts/verify.py`; automated checks never substitute for live NVDA validation.

## Current architectural boundaries

- **No virtual-buffer mutation**: ClassicSpeech does not modify NVDA virtual buffers, inject synthetic lines or replace native Browse Mode rendering. Page Summary and Page Ready remain additive and current-document scoped.
- **Settings and NVDA config isolation**: ClassicSpeech stores its settings in `ClassicSpeech/settings.ini`, schemes in `ClassicSpeech/Schemes`, and records any NVDA setting changes through `nvda_settings_backup` without automatically switching the user's active synthesizer or forcing disk saves on OK/Apply.
- **Source-scoped routing and timing**: tooltip timing remains native; notification cleanup and System Voice routing remain strictly source-scoped; `sequence_merger.py` remains removed unless a new tested requirement justifies it.

## Documentation map

| Document | Role |
| --- | --- |
| [Repository README](../README.md) | `dev`-branch feature, command, safety, update-channel and verification overview. |
| [English user guide](../doc/en/readme.html) | Complete end-user reference opened by NVDA's Add-on Store **Help** action. |
| [Rolling development changes](DEVELOPMENT.md) | User-facing `## What's new` log on `dev`, used for dev package changelogs and manual prereleases. |
| [ClassicSpeech 2.0 release notes](RELEASE-2.0.md) | Current stable `2.0` release notes referenced by `RELEASE_NOTES` in `scripts/package_addon.py`. |
| [Development workflow](DEVELOPMENT-WORKFLOW.md) | Branching (`main` and `dev`), local `scripts/verify.py`, GitHub Actions, Scratchpad and release rules. |
| [Versioning guide](VERSIONING.md) | Numeric `YYYYMMDD.RUN` and release versions, `manifest.ini` `0.0.0` placeholder and changelog sync. |
| [Update channels](UPDATE-CHANNELS.md) | Stable vs `dev` update channel behavior, `build_info.json` provenance and manual prerelease publication. |
| [Custom Labels guide](CUSTOM_LABELS.md) | Persistent control identity, inference, positional opt-in and user workflows (with [research](CUSTOM_LABELS_RESEARCH.md), [status](CUSTOM_LABELS_STATUS.md) and [test fixture](CUSTOM_LABELS_TEST_APP.md)). |
| [Presentation Presets reference](PRESENTATION_PRESETS.md) | Allowlisted preset domains, staging semantics and JSON import/export rules. |
| [Voice Profile live audition](VOICE_PROFILE_LIVE_AUDITION.md) | Dialog-scoped live category audition and native voice restoration boundaries. |
| [Historical skill migration index](development/nvda-skill/README.md) | Archived engineering notes migrated from development skills (historical evidence, not active policy). |
| [Web buffer load research](WEB-BUFFER-LOAD-RESEARCH.md) | Historical NVDA virtual-buffer lifecycle findings and the no-buffer-mutation boundary. |
| Historical RC notes ([V24](VOICE-PROFILES-RC-V24.md), [V25](PAGE-ORIENTATION-RC-V25.md), [V26](EDGE-NOTIFICATIONS-RC-V26.md)) and `docs/plans/` | Archived milestone and design records retained for provenance; not current roadmaps. |

Update this index, the README, the user guide and the relevant release or development notes together whenever user-facing behavior or workflow policy changes.
