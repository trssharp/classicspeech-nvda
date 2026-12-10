# Scratchpad provenance before ClassicSpeech cleanup

## Trigger

Use before classifying, deleting, archiving, or deploying over a ClassicSpeech runtime copy, and when asked whether Scratchpad changes are preserved in a branch.

## Rule

A missing commit or an empty feature branch does **not** prove that a feature is unproven. The active Scratchpad may contain the only live-validated implementation. Do not label it failed or delete its repository copy until its provenance has been checked with Tim.

## Required sequence

1. Inspect local branches, `main..HEAD`, and working-tree status to distinguish committed history from uncommitted source.
2. Inspect the active Scratchpad files and compare their hashes/diffs with the checkout.
3. Ask whether the Scratchpad behavior has been live validated before retiring code whose runtime copy exists there.
4. If the user confirms it works, preserve the Scratchpad untouched, restore the matching source into the feature branch, and add/recover focused harness coverage before cleanup documentation or staging.
5. Compile restored files; run the focused harnesses plus the complete local harness suite. Stage only after passing checks, and never commit/push/deploy/restart unless separately authorized.

## Branch coverage and targeted deployment

1. Resolve the active configuration directory from the running NVDA log before choosing a Scratchpad target.
2. Compare each deployed ClassicSpeech source file against committed `HEAD` using `git show HEAD:<relative-path>`, not just the working tree; concurrent implementation edits otherwise contaminate the baseline comparison. Normalize CRLF/LF only for semantic comparison and retain byte hashes for backup/deployment verification.
3. For every differing file, compare the exact deployed content against likely integration and feature refs with `git show <ref>:<relative-path>`. Check `dev` and relevant integration branches before calling a difference Scratchpad-only: an older checked-out feature branch may lack already-integrated accessibility fixes.
4. If no candidate tip matches, enumerate file revisions with `git log --all --format=%H -- <relative-path>` and compare each committed version. Use `git branch --contains <matching-commit>` to identify branches preserving it. Report exact matches separately from unrecorded differences; branch names or commit subjects alone do not establish content coverage. Say no match was found in the inspected history rather than asserting the code never existed elsewhere.
5. Read every unmatched hunk before deployment. Back up the runtime copy, deploy only the authorized fix, and preserve unrelated runtime differences such as keyboard mnemonics. If a changed source file overlaps an existing runtime-only hunk, explicitly reconcile both rather than overwrite the whole tree. Do not silently import unrelated runtime changes into the feature branch.
6. Verify deployed content against the expected reconciled result and confirm untouched differing files retain their pre-deployment hashes. Report branch coverage, preserved runtime-only differences, and whether the running process has loaded the new code as separate facts.

## Heading-continuity example

The branch name `feat/heading-continuity-presentation` can point at the same commit as `main` while Scratchpad has an uncommitted, working heading-continuity wrapper. Recovery must include its runtime, config schema/helper, Web-dialog transaction wiring, and focused regression harness—not merely `classicSpeech.py`.
