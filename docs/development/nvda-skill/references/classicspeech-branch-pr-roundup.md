# ClassicSpeech branch-to-PR roundup and recovery

## Publication contract

For Tim’s ClassicSpeech work, a completed local branch is not the same as GitHub publication. Scratchpad deployment, a local commit, a local merge into `main`, a branch push, and a pull request are distinct states and must be named explicitly.

Do not infer that “round up,” “wrap this up,” or “finish everything” authorizes a local merge or branch deletion. The normal workflow is:

1. Keep each focused code or documentation change on its own branch from the current GitHub `main` baseline.
2. Complete focused tests, the full local harness gate, and any requested live Scratchpad validation.
3. Ask for or rely on explicit authorization before pushing.
4. Push the focused branch, open a separate PR, read it back, and wait for the exact CI run.
5. Tim merges the PR. Only after the remote merge is verified should local/remote temporary branch cleanup occur.

A repository-guide change belongs on a `docs/` branch; do not mix it into a code-fix PR merely because both were completed in one session.

## GitHub visibility explanation

When GitHub’s browser does not show recent work, report the exact state rather than saying only “done”:

- Scratchpad deployed: runtime changed locally; GitHub is unaffected.
- Local commit: protected by Git locally; GitHub is unaffected.
- Local `main` ahead: GitHub still shows `origin/main` until a push or PR merge.
- Branch pushed: GitHub has the branch, but default-branch browsing still shows `main`.
- PR open: the browser shows the proposed diff; `main` remains unchanged until merge.

## Safe recovery after premature local integration

If focused branches were merged into local `main` and deleted before PR publication, the commits are normally recoverable. Do not reset first.

1. Require a clean worktree and fetch/prune `origin`.
2. Identify each exact commit and inspect its parent and changed files with `git show -s` and `git diff-tree`/`git diff`.
3. Recreate a protective branch ref for every intended PR before modifying `main`.
4. If one commit was rebased or stacked during local integration, recover the original independent commit from the object database or reflog and prove that its parent is the intended `origin/main` commit. This keeps code and docs PRs independent.
5. Verify each recreated branch contains exactly its scoped files and is based on `origin/main`.
6. Only with explicit approval, reset local `main` to `origin/main`. Never do this with uncommitted work or before every local-only commit has a protective ref.
7. Push each branch and create a separate PR with explicit `--base main` and `--head <branch>`.
8. Read back each PR’s state, base, head name, head SHA, commits, and changed files. Confirm local and remote branch SHAs match.
9. Track the CI run whose `headSha` equals the PR head commit until completion; report the run URL, conclusion, and artifact identity when packaging runs.

Resetting or switching Git branches does not alter an already deployed Scratchpad runtime. Verify Scratchpad provenance separately and do not redeploy merely to make it resemble the currently checked-out branch.

## Serial merges under up-to-date branch protection

Two independent PRs can both be clean and green before either merges. After the first merges, GitHub may mark the second `BEHIND` and refuse a normal merge because its head no longer contains current `main`; an earlier successful check on the old head is not sufficient.

1. Merge and read back the first PR before touching the second.
2. Refresh the second PR. Treat transient `UNKNOWN` mergeability as a recalculation state—do not bypass it with administrator privileges.
3. If the PR is mergeable but `BEHIND`, fetch `origin`, rebase its local branch onto the new `origin/main`, and verify its scoped diff is unchanged.
4. Push the rewritten branch with `--force-with-lease`, never plain `--force`.
5. Identify the replacement CI run by exact new `headSha`, wait for success, then merge normally.
6. After the final merge, wait for any push-triggered `main` workflow, identify its artifact, fast-forward local `main`, and verify local/remote equality.

## Cleanup gate

After Tim merges:

1. Fetch and verify the PR’s merged state and resulting `origin/main` content.
2. Fast-forward local `main` to `origin/main`.
3. Run the required post-merge verification if branch interaction could matter.
4. Inspect `git worktree list` before deleting any branch.
5. Delete only the merged temporary branches/worktrees in scope; leave unrelated historical or experimental branches untouched.
