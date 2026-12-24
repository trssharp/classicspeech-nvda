# ClassicSpeech CI-to-release gate

Use this when publishing a ClassicSpeech RC from the active Git checkout.

## Why this gate exists

A passing source/harness run does not prove the downloadable NVDA add-on is correct. A prior release omitted a root-level runtime module (`page_orientation_runtime.py`) even though the scratchpad source worked. The public release must therefore be built by CI and inspected as an archive before publication.

## Required sequence

1. **Establish synchronization and publication scope.** Read current repository guidance and inspect status, branch, and remotes before fetching. For requested synchronization of clean, nondivergent main, use `git merge --ff-only origin/main` and verify zero divergence. Prepare release changes on a focused branch; preparation alone does not authorize commits, pushes, merges, tags, publishing, deployment, or an NVDA restart. After explicitly approved publication actions, confirm the intended main commit matches the remote.
2. **Run the local gate and verify CI on the exact merged SHA.** Compile source and run every harness. Inspect runner summaries for skipped tests rather than treating zero exit codes as complete coverage; distinguish harness counts from test-case counts. Reproduce CI dependencies in an isolated environment and rerun affected checks before closing dependency-related gaps. For a release, dispatch the workflow with the intended explicit release version rather than publishing its ordinary date/run build.
3. **Before drafting release files, audit release identity and numeric ordering.** Read published releases and execute the current update comparator against the proposed version: integer components make `1.01` and `1.1` equal. Explain this as a comparison collision, not as evidence that a release with the proposed label already exists; ask before renumbering. Check the manifest, package-script release-notes target, and release notes. Write `docs/RELEASE-<version>.md`, point `RELEASE_NOTES` at it, and run `python scripts/package_addon.py --sync-changelog` before packaging. This is a maintainer command for the Add-on Store's What's new display, not an end-user installation step. Preserve the neutral source manifest version when the packager substitutes the version inside the archive. Commit or publish only with user authorization, then rerun CI if needed.
4. **Download the exact artifact from the successful workflow.** Do not substitute a locally rebuilt package for the release asset.
5. **Inspect the downloaded archive.** Verify at minimum:
   - `manifest.ini` has the intended version;
   - `globalPlugins/classicSpeech.py` exists;
   - every imported runtime module is present at its intended package path; require `globalPlugins/_speech_core/processors/web/page_entry.py` and reject obsolete `globalPlugins/page_orientation_runtime.py`, which NVDA could discover as a separate global plugin;
   - the current release-notes file is present if the packager includes it;
   - no Python cache members are present;
   - SHA-256 matches the uploaded `.sha256` sidecar.
6. **Create a new tag/release at that verified commit** and upload the inspected CI `.nvda-addon` plus its checksum sidecar. Mark an RC as a prerelease unless Tim directs otherwise.
7. **Read back release metadata**: tag, target commit, title, prerelease/draft state, and both asset upload states. Confirm the worktree remains clean and local `main` equals `origin/main`.

## Updater-only stable backports

- Start from the explicitly verified stable main SHA. Apply only the updater commit's config, Advanced-panel, discovery/provenance modules, packaging and focused-test hunks; selectively replace updater guide paragraphs when development documentation also contains unrelated features. Do not copy complete development guide files or rolling development-note machinery into a stable-only release.
- Preserve the source manifest's neutral version placeholder; set the exact release version through the established workflow input. Pass the workflow's full `github.sha` through the packager's `--commit` argument so the stable archive carries verifiable build provenance. Leave a separately pinned development publisher unchanged.
- Prove scope with byte comparisons of Git blobs: every existing runtime file outside the explicit updater integration allowlist must equal the stable baseline, and imported updater files must equal the selected backport source. After downloading the Linux CI archive, compare every packaged Python member byte-for-byte with its release commit, not merely normalized Windows working-tree text.
- Inspect Linux CI skips explicitly. A Windows-only native-dialog test may be skipped on Ubuntu while passing in the full local Windows/NVDA-venv run; report both rather than claiming CI had no skips.
- For public acceptance, load only downloaded updater modules into an isolated synthetic package. Discover stable/dev anonymously, then exercise transition decisions offline with configuration writes, UI offers, downloads and installation replaced by recording stubs. Verify automatic cross-channel offers are blocked and a lower stable target requires affirmative manual confirmation; do not touch installed NVDA or its configuration.

## Translation-only stable releases from an isolated worktree

- When the primary checkout is dirty, snapshot its branch, complete porcelain status (including untracked files), and hashes of every non-Git worktree file before creating a scratch worktree from official main. Repeat and compare after publication; shared remote-tracking refs may advance, but primary files, branch and status must not change.
- Preserve the user's literal numeric release spelling in the notes filename, workflow input, manifest and assets. Exercise the actual updater comparator; an integer tuple can accept `2.02` while treating `2.2` as equal. Do not silently normalize the displayed version.
- For reviewed PO/MO pairs, compare all gettext message keys and translations, not only whole-file recompilation hashes. A compiler may intentionally generate a minimal metadata header while the contributor's MO preserves translator/Poedit metadata; classify a header-only difference separately and preserve attribution. Compile to scratch, never overwrite the accepted catalog just to match a tool's header.
- Compare every downloaded runtime member both with the final commit's Git blob and the previous stable archive. Allow only the approved catalog, release-note/guide/changelog and generated provenance differences. Publish the exact inspected CI bytes, then anonymously redownload and verify their sidecar, ZIP metadata, stable discovery and unchanged dev discovery.

## Non-live boundary

Report automated checks, source review, artifact verification, contributor-reported live tests, and firsthand live NVDA tests separately. Successful CI alone does not establish reproducible builds or live NVDA/browser/synth behavior. A manifest compatibility range is a declaration, not proof that every listed version was exercised.

During review of newly introduced sound wrappers, test a later forwarding wrapper followed by uninstall: a retained old wrapper must become inert without overwriting the later wrapper. Exercise playback rejection of an existing invalid replacement file separately for ordinary sounds and startup/shutdown paths; an ordinary-event fallback test does not cover lifecycle-specific playback. Treat reproduced gaps as unresolved until a fix and its regressions pass, not as verified implementation guidance.
