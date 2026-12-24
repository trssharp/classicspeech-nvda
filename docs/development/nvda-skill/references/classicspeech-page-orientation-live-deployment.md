# ClassicSpeech Page Orientation: live deployment and title follow-up

## Scope

Page Orientation is an opt-in ClassicSpeech runtime wrapper around the shared ready Browse Mode virtual-buffer entry method. It is **not** an NVDA fork/core build. Preserve native buffer construction, focus/caret setup, Browse/Focus Mode reporting, braille updates, and native Auto Say All semantics; replace only the initial presentation branch.

## Page-load policy

Use one mutually exclusive Page-load summary list:

1. `NVDA native, no summary`
2. `Summary after page is ready`
3. `Replace initial page speech with summary`

Migrate an older enabled automatic-summary boolean to option 2. Do not keep independent delayed-summary and orientation checkboxes.

## Live Firefox title observation

A Page Orientation summary and a Firefox document-title/root sequence can arrive as separate speech sequences. Do not suppress it with a text filter. Logs that contain only speech-filter sequences may prove the title is separate but do not prove its backend event provenance; add source/context diagnostics before changing Firefox title handling.

If restoring the historic summary title option, restore its established contract exactly:

- a separate `Title` checkbox at the top of Page Summary, default off;
- title is not a quick-navigation count item;
- formatting is `Title: <title>. <selected counts>`;
- apply/cancel must snapshot and restore it;
- allow temporary Firefox duplication only with explicit user acceptance.

## Scratchpad deployment transaction

1. Run compile and all harnesses before deployment.
2. Back up `<USER_HOME>\AppData\Roaming\nvda\scratchpad\globalPlugins\.` to a timestamped scratchpad backup directory.
3. Replace only approved runtime paths: `classicSpeech.py`, `_speech_core/`, and any new approved root runtime module (for example `page_orientation_runtime.py`). Remove `__pycache__`.
4. Compile the deployed runtime and hash-compare all deployed `.py` files against source.
5. When calling Windows Python from Git Bash/MSYS, convert `/c/...` paths with `cygpath -w` before constructing Python `Path` objects. Do not treat an MSYS-path hash mismatch as evidence that the copy failed; verify the already-deployed files with native Windows paths.
6. Never restart NVDA automatically. Report the backup path and verification result; live behavior still needs user validation.
