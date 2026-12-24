# CI package-versioning pattern

## When ordinary builds must not have static versions

1. Keep a neutral numeric source `manifest.ini` placeholder such as `0.0.0`.
2. Generate normal CI package versions from UTC date plus the immutable workflow run number, e.g. `20260724.18`.
3. Replace `manifest.ini` only in the staged archive. Never modify the checked-out source manifest during package creation.
4. Include the generated version and source short SHA in the package filename, e.g. `ClassicSpeech-20260724.18-gabc1234.nvda-addon`.
5. Expose a manual workflow `release_version` input. When non-empty, validate and use that numeric value for the archive manifest and artifact name. Leave it empty for ordinary branch, PR, and test builds.
6. Test generated and explicit-release package paths locally. After a workflow change, download one actual CI artifact and inspect its embedded manifest and expected archive members.

## NVDA compatibility

Current NVDA Add-on Store comparison parses side-loaded versions as two or three integer components. Avoid feature names, channel text, or other nonnumeric data in manifest `version`; put those in release notes, tags, and artifact names instead.
