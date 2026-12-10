# ClassicSpeech v2/v04 release-hardening notes

Use when ClassicSpeech v2/v04 has passed feature work and the user asks what is next, packaging, manifest metadata, or RC preparation.

## Current release stance

After the 2026-07-07 pass, v2/v04 should be treated as release-hardening rather than feature expansion:

- Text processor: implemented; freeze for bug fixes only.
- Number/date/currency processor: implemented; freeze for bug fixes only.
- List/item selected state handling: implemented; Text Processing owns reporting/filtering only, token editor owns placement.
- Edit combo role: implemented; one public `edit combo` role owns variants such as `editable combo` / `editablecombo` via internal `editcombo`.
- Combo collapsed/expanded focus noise: implemented narrowly; suppress only when the speech sequence contains a combo/edit-combo role token, not state-only Alt+Down/Alt+Up change speech.

Do not start document/proofing, web semantics, voice/language profiles, international number/date expansion, or native object-token rewrite unless Tim explicitly reopens feature work.

## Status docs in the tree

The active status document is:

`v2/v04/docs/v2-v04-current-status-0707.md`

It supersedes the older roadmap interpretation for this phase. It records that `spec0707.docx` correctly identified the roadmap lag, but v2/v04 has now completed the list-state and edit-combo items that spec0707 proposed next.

The option map is:

`v2/v04/docs/text-processing-option-map.md`

It should stay aligned with the status doc.

## Informal manifest decision

Tim chose informal local packaging first:

- create/use a basic `manifest.ini`,
- defer `buildVars.py`, standard add-on template tooling, and add-on store formalization,
- formalize later only if store submission becomes a real goal.

Current informal manifest path:

`v2/v04/manifest.ini`

Current known fields from the 2026-07-07 pass:

```ini
name = ClassicSpeech
summary = "ClassicSpeech verbosity and speech processing tools"
version = 2.0-preview-v04
author = "Tim and Calli"
description = "ClassicSpeech provides configurable speech verbosity, token ordering, text processing, number/date/currency handling, list item state reporting, and edit-combo cleanup for NVDA. This is an informal local preview manifest for v2/v04; packaging can be formalized later if the add-on is prepared for store submission."
url = ""
minimumNVDAVersion = 2025.1
lastTestedNVDAVersion = 2026.1
```

`manifest.ini` is the runtime/install-time metadata NVDA reads. `buildVars.py` is build-template metadata and should not be introduced for this informal phase unless Tim asks to adopt standard tooling.

## Packaging workflow and pitfalls

`v2/v04` is shaped like scratchpad `globalPlugins` contents, not a clean `.nvda-addon` staging directory. Before building an RC package, create or verify a clean staging layout:

- `manifest.ini` at package root,
- plugin source under `globalPlugins/`, especially `globalPlugins/classicSpeech.py` and `globalPlugins/_speech_core/...`,
- optional user-facing docs under `docs/`,
- exclude `__pycache__`, `.pyc`, `.pyo`, backup folders, `tests/`, temporary logs, source-feedback files such as `feedback.docx`, and scratchpad-only artifacts,
- inspect zip contents before handing off.

Important sequencing lesson from the v2/v04 RC pass:

1. Run the source compile + harness gate before staging.
2. Build the archive from a fresh staging directory.
3. Verify archive contents for required entries and forbidden entries.
4. If compiling the staged copy, either set `PYTHONDONTWRITEBYTECODE=1` or compile **before** zipping and remove any generated `__pycache__`/`.pyc` before the final archive. Otherwise the staged compile creates byproducts that can accidentally land in a later rebuild.
5. If the staging directory itself lives under a release directory named `release-candidate`, safety checks must inspect paths relative to the stage (`path.relative_to(stage).parts`), not absolute `path.parts`; otherwise the outer release directory is falsely reported as forbidden package content.
6. Do not write the exact package SHA into a document that is included inside the package. That creates a circular hash problem: changing the included doc changes the package hash. Keep the final SHA in a sidecar `.sha256` file and refer to that sidecar from docs.
7. After any status-doc/doc change that is included in the package, rebuild the archive and regenerate the sidecar SHA.

A reusable helper script is available at `scripts/package_classicspeech_v2_v04.py`; prefer using or adapting it rather than hand-typing zip/stage commands.

## Next release-hardening tasks

Recommended order after `manifest.ini`:

1. Write readme/manual content.
2. Write changelog.
3. Write known limitations.
4. Run focused live QA.
5. Build `.nvda-addon` RC from a clean staging directory.
6. Report exact output path and SHA-256.

Focused live QA should cover Notepad, Word, Open/Save dialogs, NVDA settings, Firefox, Outlook if practical, PowerShell/terminal, and Electron/Codex-style menus. Behaviors to check: mixed case, repeated chars, alphanumeric spelling, long numbers, dates, phone numbers, dollar/cents, list item Space selection toggles, Word/File name edit combo, Alt+Down/Alt+Up combo open/close state speech, menu hotkeys, editable selected value handling, and Say All newline behavior.

## Manual/user-guide drafting rule

When Tim asks for a ClassicSpeech manual from the current codebase, treat that as source-bounded documentation work:

- use only the active `v2/v04` files unless Tim explicitly names another source,
- inspect `manifest.ini`, `classicSpeech.py`, settings panels, config specs/defaults, processors, base-processor behavior, and harnesses before drafting,
- do not use old roadmap/spec text as product documentation unless the current code proves the feature exists,
- write in third person with a friendly, screen-reader-friendly structure,
- save as a Word `.docx`,
- verify by reading/extracting the generated `.docx` text before reporting completion.

Current generated manual path from the 2026-07-07 pass:

`v2/v04/docs/ClassicSpeech-user-manual-v2-v04.docx`

The manual currently covers: what ClassicSpeech does, opening/settings, keyboard commands, verbosity profiles, Token Editor, Speech Timing, Text Processing, Number Processing, Menus, Key Labels, Hotkeys, Misc, Advanced, Speech History, protected native behavior, and current limitations. Keep it aligned with code when features change.
