# NVDA skill documentation migration

ClassicSpeech-specific material belongs in this repository, not the default-profile generic NVDA development skill.

## Entry points

- [Original development guide](ORIGINAL_SKILL.md): complete historical main skill, including old versions, test procedures, implementation lessons and source/workspace policies.
- [Migration manifest](MIGRATION.json): every source/destination, SHA-256, classification, retained-file hash, plan migration and reference-resolution result.
- [Historical reference routing](LINK_INDEX.md): resolves original skill reference tokens.
- [Current labeling research](../../CUSTOM_LABELS_RESEARCH.md), [feature documentation](../../CUSTOM_LABELS.md), [native fixture](../../CUSTOM_LABELS_TEST_APP.md).
- [Implementation plan](../../plans/2026-12-10_095526-custom-control-labels.md), originally migrated from the local planning folder.

## Preservation and authority

The original tree comprised 141 files: the main guide, 139 references, and one historical packaging script. The public working copy replaces workstation-specific home paths with `<USER_HOME>` and normalizes line endings and trailing whitespace. The migration manifest distinguishes the original SHA-256 provenance from the published Git blob contents. A byte-for-byte original is retained locally outside the repository. Generic reference copies are historical dependencies, not a second active skill.

These are historical source records, not a claim that old experiments still work or that every recorded test result applies today. In particular, earlier voice-profile transaction experiments include failed live designs and mutually superseded policies. Follow current repository instructions, source and feature documentation first. Do not execute the historical packager or deployment/restart instructions merely because they are preserved here. No current feature documentation was overwritten.

## Classification and reusable skill

130 supporting files were removed from the skill after archive verification: 123 explicitly project-named documents/scripts and seven mixed/project-contract references. The latter are Edge notification replacement, installed JAWS notification research, multi-branch versioning recovery, settings reset cleanup, and three voice-profile persistence/selector/prosody references. Their project contracts, historical claims and exact APIs remain here; broadly reusable source-checking, serialization, synth-selector and transaction principles remain summarized in the generic guide, without prescribing a project architecture.

Ten reusable references remain in the skill: four unchanged and six with project examples or project-specific compiler procedures removed. They cover native checklist events, store/community provenance, CI numeric versions, Edge UIA event contracts, gettext, catalog auditing, core Windows build setup, a source-backed Firefox core design, settings persistence and Windows notification delivery. The original full versions remain archived here.

The generic main guide now covers source-backed APIs, accessibility, object overlays, settings transactions, localization, synth boundaries, packaging and evidence-layered verification. Its only ClassicSpeech content is a repository documentation routing paragraph. The separate object-overlay lifecycle skill was audited in full; it already contains generic mechanics plus a single documentation-routing bullet and required no change. Neither specialist synth skills nor other profiles were modified.

## Reference verification

All 126 historical `references/*.md` and `scripts/*.py` tokens resolve through LINK_INDEX: archive-local references stay in this tree, repository code paths resolve to the actual checkout, and the previously migrated custom-label design resolves to current labeling research. The original guide had a dangling custom-control-labeling reference because its prior migration preceded this snapshot; the index explicitly repairs that route rather than inventing a replacement historical file. No unresolved historical reference tokens remain. The archived originals contain no Markdown relative-link syntax; their backtick path references are indexed explicitly.

All ten generic main-guide reference paths exist. The migration index's actual relative Markdown links were checked against disk. The active default-profile skill and all remaining references were scanned for project names and project-only APIs, then mixed references were reviewed for architecture-specific statements. Only the main guide's and overlay skill's routing mentions remain.

No branch changes, commits, pushes, production/test/fixture edits, deployment, restart or live configuration writes were performed by this migration.
