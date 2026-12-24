# ClassicSpeech NVDA-master layout drift

## Trigger

Use when a ClassicSpeech NVDA-master compatibility harness passes against Tim's local checkout but GitHub Actions fails after checking out current `nvaccess/nvda` master.

## Refresh and baseline verification

When asked to update the local reference checkout:

1. Inspect `git status --short`, the current branch, and the origin URL. Preserve unrelated untracked files; stop rather than overwrite tracked local work or merge divergent history.
2. On the intended upstream `master`, run `git fetch origin master`, record `git rev-list --left-right --count HEAD...origin/master`, then `git merge --ff-only origin/master`.
3. Run `git submodule update --init --recursive`; verify HEAD matches origin/master and report any pre-existing worktree residue separately.
4. Summarize noteworthy additions from the actual old-to-new commit range and English changes document, not from the entire current release notes. Separate upstream source changes from the installed NVDA runtime.
5. Before continuing ClassicSpeech work after a substantial refresh, run the complete existing compatibility suite with an explicit reference path:

   ```sh
   CLASSICSPEECH_NVDA_MASTER='<USER_HOME>/Documents/development/nvda development/nvda master' '<USER_HOME>/Documents/development/nvda development/nvda master/.venv/Scripts/python.exe' scripts/verify.py
   ```

   Run this from the ClassicSpeech checkout. Use a scratch-backed temporary directory for subprocess test artifacts. Aggregate harness/test/skip counts from real output rather than recalling an earlier baseline; verify the source worktree remains unchanged.
6. Treat green harnesses as the automated baseline, not live wx accessibility validation. Review upstream GUI/toolkit removals and speech-extension changes for targeted follow-up without assuming a regression merely because an API changed. Do not build, install, or restart NVDA as part of a reference-source update.

## Durable boundary

A compatibility harness must test the intended NVDA semantic seam, not freeze an implementation file path. NVDA can reorganize modules while retaining behavior.

For the shared typed-entry/Braille-input contract:

- Older NVDA source uses `source/brailleInput.py`.
- Current NVDA source uses `source/braille/input/inputHandler.py`.
- Both implementations should be checked for `focusObj.event_typedCharacter(ch=ch)`.
- `source/NVDAObjects/__init__.py` remains the companion boundary for `speech.speakTypedCharacters(ch)`.

## Test pattern

1. Define an ordered tuple of accepted canonical source paths, preferring the current canonical module before any deprecated compatibility shim that may still exist.
2. Select the first existing path and fail with a clear assertion if none exists.
3. Read the selected file and assert the behavior-level call, rather than merely asserting the path.
4. Keep the local NVDA checkout and CI's current upstream checkout as distinct validation targets.

This lets the harness accommodate confirmed upstream refactors while still failing closed if neither known implementation contains the expected typed-entry route.

## Same-synth handler formatting and refactors

Avoid literal assertions such as `if conf["synth"] != _curSynth.name`: upstream can add a missing-driver guard or reformat the condition without breaking the queue contract. Execute the AST-extracted actual `handlePostConfigProfileSwitch` function with injected config, a mock driver and instrumented selection entry points. Assert identical synth/output calls `loadSettings(onlyChanged=True)` without selection; changed synth or output must select instead. Support confirmed old/new `setSynth` versus `_setSynth` entry points without weakening those outcomes. Keep SpeechManager queue-command and `resetSpeechIfNeeded=False` source checks. Verify against both the local reference and pinned current-upstream handler/manager files in scratch storage, leaving the user's NVDA checkout and installed runtime untouched. A test-only correction does not require another runtime deployment when all deployed source hashes still match the final branch.

## CI diagnosis

When an action fails only in the NVDA-master source assertion:

1. Read the failed Action log and identify the missing source path.
2. Inspect current upstream source layout through GitHub API or an isolated checkout; do not alter Tim's NVDA checkout for this investigation.
3. Confirm the required call still exists in the replacement module before broadening the accepted paths.
4. Add or adjust the compatibility test, run its focused local harness, push, and dispatch the workflow again.
