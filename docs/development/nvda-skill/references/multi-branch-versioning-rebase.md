# Multi-branch versioning / same-file policy rebase

## Symptom

After rolling a packaging/versioning scheme to `main` and also applying near-identical commits to open feature branches, GitHub PR pages show **"Can't automatically merge"** even though both sides claim the same generated-version behavior.

## Cause

Parallel history: both sides edited the same lines in `manifest.ini`, `scripts/package_addon.py`, workflow YAML, and packaging tests. Content may converge, but merge bases diverge.

## Verified repair pattern (ClassicSpeech, 2026-07-24/25)

1. Confirm canonical `main` already has generated `YYYYMMDD.RUN` packaging and `version = 0.0.0` placeholder.
2. For a healthy feature branch tip that is *only* a duplicate versioning commit on top of already-merged feature work:
   - `git reset --hard origin/<branch>`
   - `git rebase --onto origin/main HEAD~1` then skip/resolve the empty policy commit, **or**
   - Hard recover feature tip from reflog if a bad `--skip` collapsed the branch onto bare `main`.
3. For a long feature branch (Edge notifications):
   - Rebase the full stack onto post-settings `main`.
   - Keep feature dialog/transaction API (`SettingsDialogTransactionMixin`, Edge panel imports).
   - Re-inject mainline settings-safe capture/restore (`capture_page_summary_state` presence/raw, shaped-or-legacy restore).
   - Harden harness seeds when getters no longer materialize absent sections.
4. Always verify before trust:

```bash
git merge-base --is-ancestor origin/main origin/<branch>
git rev-list --left-right --count origin/main...origin/<branch>  # expect 0 <ahead>
```

5. Push with `--force-with-lease` only after the ancestor check passes.

## Anti-patterns

- `git rebase --skip` on the first duplicate packaging commit **without** inspecting remaining feature commits / rebase todo. This can collapse a branch to bare `main`.
- Accepting `--theirs` for a whole settings dialog when the "theirs" side is the feature branch that imports modules absent on `main`.
- Shell loops that run `git pull` + `git rebase` across many branches while a prior rebase-merge directory still exists.
- Relying on GitHub's PR `mergeable` field while it still shows `UNKNOWN` immediately after force-push; wait for recomputation or use the ancestor count above.
- Leaving `unix2dos`/default commit-message editors in the path during `git rebase --continue`. Use `git -c core.editor=true rebase --continue` (or `GIT_EDITOR=true`) so the agent never hangs on an interactive editor.
