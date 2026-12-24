# ClassicSpeech Development Workflow

## Purpose

This document describes how changes move from a focused branch through testing, review and release without editing an active NVDA installation in place.

## Source of truth and locations

| Purpose | Location |
| --- | --- |
| Active Git source | ClassicSpeech checkout (`classicspeech-nvda`) |
| Remote repository | [ClassicSpeech GitHub repository](https://github.com/trssharp/classicspeech-nvda) |
| NVDA reference source | Sibling NVDA checkout or `CLASSICSPEECH_NVDA_MASTER` |
| Scratchpad runtime | `%APPDATA%\nvda\scratchpad` (`globalPlugins`, `appModules` and `doc`) |
| Historical snapshots | Separate read-only archive folder outside this repository |

Edit only in the Git checkout. Do not edit Scratchpad copies as source, and do not mix Scratchpad testing with an installed ClassicSpeech add-on.

## Branch policy

- `main` holds the stable release baseline and the registered manual publisher workflow.
- `dev` integrates ongoing development work after automated verification.
- Create one short-lived branch (`feat/...`, `fix/...`, `docs/...`, `chore/...` or `research/...`) from the target baseline (`dev` for active development, or `main` for an isolated stable fix or workflow registration).
- Do not commit feature or bug-fix work directly to `main` or `dev`, and do not mix `main` workflow maintenance with `dev` runtime changes.
- Remove merged branches and any temporary worktrees after checking `git worktree list`.

## Intake: classify every item before coding

Every request begins as one of these types:

| Type | Meaning | Typical output |
| --- | --- | --- |
| Bug | Existing behavior is wrong or regressed | Reproduction, regression test, focused fix |
| Feature | New user-visible capability | Scope, design, tests, docs, implementation |
| Research | A question must be answered before deciding | Evidence note and recommendation; no behavior change yet |
| Chore | Tooling, packaging, CI, docs, cleanup | Narrow maintenance change |
| Release | A validated baseline is packaged for testers | Date-named add-on, SHA-256, release notes |

For any item, record:

1. the user problem or desired outcome;
2. exact reproduction steps or an example speech sequence, where relevant;
3. expected versus current behavior;
4. affected NVDA version, Windows version, synthesizer, voice/variant, and ClassicSpeech profile when relevant;
5. explicit non-goals.

## Required planning before implementation

Before changing behavior, write a concise implementation plan in `.hermes/plans/` or a tracked `docs/plans/` document when it is useful to other contributors.

A plan must answer:

1. What problem are we solving?
2. What will not change?
3. Which source files and NVDA APIs are involved?
4. Which existing behavior is the baseline to preserve?
5. What regression test fails before the fix?
6. What harness and live NVDA checks prove success?
7. What risks or rollback path exist?

Research items end with a recommendation before any feature branch is created. Do not convert an uncertain theory into a code change without evidence.

## Implementation loop

1. Start from a clean, up-to-date target baseline (`dev` or `main`) and create a focused branch.
2. Add or extend the narrowest failing harness before changing subtle speech, settings or provider behavior.
3. Implement the scoped change, keeping user-facing documentation (`doc/en/readme.html`, `README.md`, relevant reference pages and [rolling development changes](DEVELOPMENT.md) for `dev` changes) in sync.
4. Run focused harnesses, then the full local gate with `CLASSICSPEECH_NVDA_MASTER` pointing at the NVDA source checkout and `configobj` available:

   ```bash
   python scripts/verify.py
   ```

5. Check `git diff --check`, `git diff` and `git status --short`, then commit one coherent change when authorized.
6. Push and open a pull request to the target branch (`dev` or `main`) when authorized, and wait for the GitHub Actions run to pass. Report pending or failed CI plainly.

## GitHub Actions workflows

GitHub Actions currently runs Python `3.15.3` with `configobj==5.0.9` against a fresh `nvaccess/nvda` checkout:

- **Verify and package ClassicSpeech** (`.github/workflows/verify-and-package.yml`): runs on pull requests, pushes to `main` and manual dispatch. Compiles source, runs all `tests/*harness.py` scripts and uploads `ClassicSpeech-YYYYMMDD.RUN-gCOMMIT.nvda-addon` (or `ClassicSpeech-<version>.nvda-addon` when `release_version` is given) plus `.sha256`.
- **Verify development branch** (`.github/workflows/verify-dev.yml`): runs on pushes to `dev`, executes `python scripts/verify.py` and uploads an unchannelled `verified-<sha>` package artifact (not a public release).
- **Publish development prerelease (manual only)** (`.github/workflows/publish-dev.yml`): manual `workflow_dispatch` only, never triggered by push, PR or schedule. Dispatched from `main` (where GitHub registers the default-branch workflow guard) with the full 40-character `dev` commit SHA after `Verify development branch` succeeds for that exact SHA. It checks out, verifies and packages that pinned `dev` commit with `--channel dev --commit <sha>`, tags `dev-YYYYMMDD.RUN`, and publishes an undrafted GitHub prerelease (`--latest=false`) so `releases/latest` stays on stable. See [update channels and dev publication](UPDATE-CHANNELS.md).

## Verification ladder

CI does not replace live NVDA validation.

| Layer | Evidence |
| --- | --- |
| Source and regression | `python scripts/verify.py` compiles source, `appModules`, scripts and tests, and runs every harness in a fresh process |
| CI | Relevant GitHub Actions workflow passes and produces expected package + `.sha256` |
| Package | Archive layout (including root `appModules/` when present), `build_info.json`, manifest `changelog` and checksum verified |
| Scratchpad | Authorized backup, deployment and byte-comparison of runtime and user guide |
| Live NVDA | Target speech, keyboard, focus, review or synthesizer path verified in a running NVDA session |

## Scratchpad deployment rule

Deploy to `%APPDATA%\nvda\scratchpad` only when explicitly authorized, after automated checks pass:

1. Back up existing Scratchpad `globalPlugins`, `appModules` (such as `appModules/msedge.py`), `doc` and configuration outside plugin discovery paths; do not alter installed add-on state implicitly.
2. Deploy the verified runtime files, required `appModules/` and `doc/en/readme.html` (plus any changed localized guides), and clear stale bytecode.
3. Compile deployed Python files and byte-compare deployed runtime and guide files against source (never overwrite an installed add-on's guide).
4. Let the user reload or restart NVDA—never restart NVDA automatically—and record the backup path and live validation outcome.

## Merge and release rule

Merge only when the scoped plan is satisfied, local and GitHub Actions verification pass, required live NVDA checks are complete, and documentation matches the code.

- **Verification artifacts**: date-and-run packages use `YYYYMMDD.RUN` with `-gCOMMIT` in the filename (`ClassicSpeech-YYYYMMDD.RUN-gCOMMIT.nvda-addon`), leaving source `manifest.ini` at `0.0.0`. See [versioning and manifest changelog rules](VERSIONING.md).
- **Development prereleases**: update `## What's new` in [rolling development changes](DEVELOPMENT.md); `--channel dev` injects those notes and `build_info.json` into `ClassicSpeech-YYYYMMDD.RUN.nvda-addon` without modifying the stable `manifest.ini`. Publish only through the manual workflow documented in [update channels](UPDATE-CHANNELS.md).
- **Official stable releases**: curate `docs/RELEASE-<version>.md` with a basic-Markdown `## What's new` section, set `RELEASE_NOTES` in `scripts/package_addon.py`, run `python scripts/package_addon.py --sync-changelog`, and package `ClassicSpeech-<version>.nvda-addon`.

## Documentation-only fast path

A documentation-only branch (`docs/...`) may skip live NVDA runtime deployment when no code or packaged guide behavior changes, provided links and formatting are checked, `git diff --check` is clean, relevant documentation harnesses pass, and CI succeeds.

## Safety rules

- Never delete or overwrite historical ClassicSpeech snapshots without explicit approval.
- `sequence_merger.py` was removed with explicit approval after a repository-wide dependency audit found no active source or packaging dependency. Do not restore its delayed speech-merging behavior without a concrete, tested requirement.
- Never automatically switch the active NVDA synthesizer.
- Keep same-synth Voice Profile settings limited to driver-supported public settings.
- Preserve native NVDA behavior outside the explicitly owned ClassicSpeech speech route.
- Do not include private logs, personal NVDA configuration, credentials, or backups in Git commits or issue reports.