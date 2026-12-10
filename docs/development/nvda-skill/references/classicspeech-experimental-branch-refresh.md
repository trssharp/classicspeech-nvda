# Refreshing a parked ClassicSpeech experiment safely

Use when an unmerged, browser-specific or diagnostic experiment needs current `main` behavior for a live trial while remaining permanently experimental.

## Branch boundary

A rebase of an experiment onto `main` updates its private baseline; it does **not** merge the experiment into `main`. Do not present rebasing as the default next step merely because an experiment is behind. First establish whether a live deployment actually needs the current baseline, and state explicitly that there will be no PR or merge.

Use a separate Git worktree so the stable `main` checkout remains untouched. If refreshing is approved, rebase only the experiment branch, resolve conflicts narrowly, run its gates, and use `--force-with-lease` only after verification.

## Rebase-conflict rule

Do not resolve an entry-point conflict by accepting all of `ours` or `theirs`. For an experiment that adds a runtime patch, preserve both:

- current-main imports, lifecycle logic, Page Summary / Page Orientation behavior, and settings semantics;
- experiment-specific imports, configuration exports, plugin initialization, live setter, and identity-safe `terminate()` restoration.

An apparently clean rebase can otherwise leave the patch module and settings files present but never instantiate or restore the patch. Extend a real startup/settings harness fixture with every newly added control; a `SimpleNamespace` fixture missing the control can hide the live-apply regression until the full NVDA-master harness runs.

## Diagnostic-only deployment

Before a diagnostic trial, explicitly persist:

- diagnostic logging enabled;
- every experimental suppression/mutation option disabled.

Deploy only after focused harnesses, relevant mainline regression harnesses, compilation, and `git diff --check` pass. Back up the scratchpad runtime, compare deployed source hashes, and do not restart NVDA automatically. Preserve the current log; correlate new records by timestamp after the user performs the agreed reproduction sequence.
