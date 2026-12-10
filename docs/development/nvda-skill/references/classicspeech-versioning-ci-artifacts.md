# ClassicSpeech generated versions and CI artifact identity

## Why this rule exists

NVDA’s current Add-on Store parses side-loaded add-on versions as two or three integers. Feature-string versions such as `4.0-page-orientation-rc-v25` cannot be reliably ordered for update decisions.

## Required schema

Generate the package-only manifest version for every workflow run:

```text
YYYYMMDD.RUN_NUMBER
```

For example, UTC 2026-07-24 and GitHub Actions run 17 produces `20260724.17`.

- The UTC date preserves chronological ordering.
- GitHub’s per-workflow run number makes multiple builds on one date unique.
- The checked-in `manifest.ini` stays at the neutral numeric placeholder `0.0.0`.
- The packager must replace the version only in the archive manifest; it must not dirty the source worktree.
- Artifact names include the generated version plus commit identity, e.g. `ClassicSpeech-20260724.17-gd413cb2.nvda-addon`.
- The `.sha256` sidecar has the same basename.

Human-facing RC/stable labels may be Git tags or GitHub release metadata, but they do not replace the generated installed version.

## Implementation and verification pattern

1. Make the packager require a numeric `--version`, validate two or three numeric components, and replace exactly one manifest version line while writing the ZIP.
2. In the workflow, derive the version from `date -u +%F` plus `${{ github.run_number }}` and include `g<shortSHA>` in the artifact name.
3. Add focused coverage for date/run generation, invalid versions/labels, generated archive metadata, and preservation of the source placeholder.
4. Run the documented per-harness loop, compile changed Python, and run `git diff --check`.
5. Dispatch the actual workflow after push; download its exact artifact and inspect the embedded manifest version, required runtime members, release notes, and checksum.

## Publishing safety

If a previous versioning commit is already remote, do not force-push an amended replacement. Preserve the published commit and fast-forward with a corrective commit.

## Boundary

CI/package inspection does not replace live NVDA audible/browser validation.
