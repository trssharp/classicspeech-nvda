# ClassicSpeech translator PRs and catalog path gate

Use when reviewing a ClassicSpeech localization PR, installing a human-authored catalog, or explaining why Spanish does not appear after merge.

## Runtime load path

NVDA loads add-on translations only from:

```text
locale/<language>/LC_MESSAGES/nvda.mo
```

inside the **installed** `.nvda-addon`. Packaging copies the `locale/` tree and must include compiled `.mo` while excluding editable `.po` / `.pot`.

Scratchpad cannot initialize the add-on gettext domain. ClassicSpeech-specific strings stay English there even when the catalog is complete on `main`.

## Translator access

The repo is public; translators have no write access. Intended path:

1. Fork
2. Branch from `main`
3. Edit `locale/<lang>/LC_MESSAGES/nvda.po` in Poedit
4. PR to `main`

Do not send translators to a deleted `feature/localization-foundation` branch after that work has merged.

## Path gate before merge

Inspect the PR file list first. A PR that adds `nvda.po` / `nvda.mo` at the **repository root** is not installable, even if every string is translated. Relocate into `locale/<lang>/LC_MESSAGES/`, compile without refreshing POT/source inventories when the authorization is catalog-only, then merge. Inspect the current compiler before using it: the existing compiler preserves contexts but replaces arbitrary PO header metadata. If translator attribution must survive, reuse its compiled translation map and rebuild the MO tables with the exact original PO header, then verify every gettext lookup and the header byte-for-byte. Keep any one-off repair script outside the repository; do not expand a translation-only task into compiler maintenance.

Luis's first Spanish PR (#10) hit this: complete 352-string catalog, wrong path. Installed via #11 after relocation.

## Catalog review checklist

- Placeholders preserved: `{name}`, `{tokenLabel}`, `{ms}`, `{text}`, `{profile}`, `{display}`
- Accelerator `&` markers preserved
- Visible labels translated; stored config IDs / profile keys / token kinds stay English
- Incomplete catalogs are fine: missing strings fall back one by one

## Gettext wrapping pitfalls (foundation)

- Never `_ (f"...")`. Extractors need a literal msgid: `_("Default button {name}").format(name=name)`
- Wrap Input Gestures `category=_("ClassicSpeech")`
- Native-wrapper panels often leave group headings and checkboxes unwrapped after the panel title
- A PO/MO compiler that keeps only `msgstr[0]` drops Spanish plurals; NUL-join both forms in the MO

## Maintainer edits and attribution

Read the live PR's `maintainer_can_modify`; a fork repository's general `permissions.push=false` does not rule out PR-scoped maintainer editing. With explicit correction/push authorization, use a normal fast-forward Git push to the PR head branch and read back both the fork ref and PR head SHA (PR metadata can lag briefly). Never force-push or treat a failed permission check as permission to bypass it. A normal merge retains the contributor's original commits; verify their ancestry and retain translator metadata. Require corrected-head CI and inspect its artifact before merging, then separately verify exact-main CI and its artifact. PR artifact names may embed GitHub's synthetic merge SHA rather than the PR head; verify catalog content and the run's head SHA explicitly.

## First-time fork CI

GitHub Actions for a first-time fork contributor often stays `action_required` with **zero jobs** until the owner approves the workflow. Approve:

```sh
gh api repos/<owner>/<repo>/actions/runs/<id>/approve -X POST
```

That is not a test failure. Watch the run after approval.

## `gh pr create` on Windows git-bash

Do not pass a long `--body` containing backticks, `$()`, or `locale/` paths as a raw CLI argument. The shell expands them and can execute `.po` / `.py` as commands. Write the body to a temp file and use `--body-file`.
