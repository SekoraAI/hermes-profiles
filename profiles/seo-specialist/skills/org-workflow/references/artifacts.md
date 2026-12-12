# Artifacts: where to write so handoff paths stay valid

Every handoff passes the absolute path to a pyramid's `00-index.md`. That path must still exist when the next profile reads it, which may be hours later and after your card has completed.

## Where: the instance work directory, never the card workspace

Kanban gives each card a workspace (`$HERMES_KANBAN_WORKSPACE`). By default that is a scratch directory, **deleted when the card completes**. Use it for temporary files only.

Write every pyramid under the instance work directory. The installer writes its absolute path into `$HERMES_HOME/org-workdir`:

```sh
work=$(cat "$HERMES_HOME/org-workdir")
```

There is no fallback. If the file is missing, or the directory does not exist or is not writable, return the card as `intake.md` step 4 says; never write somewhere else or edit `org-workdir`. The handoff check reads the work directory once when your worker starts, so changing the file does not make a handoff pass.

| You are working on | Write the pyramid to |
|---|---|
| A card | `$work/<root card id>/<your card id>/` |
| A chat prompt (no card) | `$work/chat/<yyyy-mm-dd>-<short slug>/` |

The **root card** is the first card in the chain: the one a person or a chat created.

- A card from another profile names it in the body's **Output** section.
- If you are the root (no "Sent by" section and no parent), use your own card id.
- When you create cards, pass the root id on in their **Output** section.

Create the directory first (`intake.md`, step 4, gives the command) and write every file with an absolute path inside it. Your current directory is the card workspace, so a relative path such as `01-summary/recommendation.md` lands in the workspace and is deleted.

## Check before you report

On an instance set up with the org workflow, `kanban_complete` checks your handoff before it changes the card (the `org-handoff-check` plugin). It refuses the call, with a list of what to fix, when:

- `metadata` is missing or has no valid `status`;
- `metadata.pyramid` is missing (for `done`), or is not `<work dir>/<root card id>/<your card id>/00-index.md`, or does not exist;
- a link in any `.md` file of your pyramid does not resolve;
- `summary` contains the text of other arguments.

A refusal leaves your card unchanged and still yours. Fix what it lists and call `kanban_complete` again:

- **Not in the work directory, or wrong directory name:** your pyramid is somewhere else, usually the workspace (`pwd`). Move it to your output directory (`mv`).
- **Broken link:** correct the path. Link to another profile's pyramid by its **absolute** path; relative links between pyramids are easy to get wrong by a directory level. A path that contains spaces must be written as `[text](</path with spaces/00-index.md>)` or with each space as `%20`; a bare path stops at the first space.

Never report a path outside the work directory.

## What to pass on

Call `kanban_complete` with exactly these arguments:

- `summary`: one or two sentences of answer, then `Pyramid: <abs path>/00-index.md`. When the work is code, the PR/MR URL comes first (see *Code changes* below). Plain text only: no JSON, lists of files or other arguments.
- `metadata`: a JSON object argument of its own, with flat string values only: `{"status": "done", "pyramid": "<abs path>/00-index.md"}`. Add `"needs": "<text>"` for `returned` or `reroute`. When the work is code, add `"pr_url"`, `"head_sha"`, `"branch"` and `"worktree"` (see *Code changes* below). Nothing else. Open questions and file lists go in the pyramid, not in metadata. The profile waiting on you reads `status` and `pyramid` to decide what to do next.
- `artifacts`: `["<abs path>/00-index.md"]`, plus any file (chart, PDF, spreadsheet) a person should get with the completion message.

## Reading other profiles' output

A child's pyramid path comes from its handoff (`kanban_show` → parent handoffs → `metadata.pyramid`, or the `Pyramid:` path in the summary). Read `00-index.md` and the L1 summary first, and go deeper only when the request needs it. Never copy a child's files into your pyramid; link to them as sources, by absolute path.

## Code changes: the PR/MR is the handoff for the owner

Code the owner is asked to review, merge or approve is read as a **pull request** (GitHub) or **merge request** (GitLab). A local branch, a commit sha on this machine or a path to a worktree is never enough: the owner cannot open it.

**One PR/MR per piece of work, opened as a draft on the first push.**

- The first card that commits to a repository pushes the branch and opens a **draft** PR/MR against the default branch (`gh pr create --draft` on GitHub, `glab mr create --draft` on GitLab, or the platform tool you have).
- Every later card in the same work pushes to that **same branch**, so the PR/MR stays current. Do not open a second PR/MR for the same work. A manager that creates later cards puts the branch name and the PR/MR URL in their **Decisions already made**.
- The PR/MR stays a draft until the whole chain is done (next section). **Never merge**; the owner merges.
- The PR/MR body says what changed and why, how it was checked, and anything left open (for example that the branch is behind main, see below). Never put secrets, tokens or client data in it.
- Push only to the branch your manager named in **Decisions already made**. Never push to the default branch and never force-push.
- The manager serializes pushes: it starts the next card that commits only after the previous one has pushed, and parallel cards never push the same branch (a second push to a branch that has moved is rejected, and a worker may not force it).

**Keep it a draft until the whole chain is done.** A PR/MR that is not ready to merge must not be mergeable by accident. It is a draft (GitHub draft PR; GitLab MR whose title starts with `Draft:`) from the first push until every step of the work is done: reviews, fixes, and any supervised SOUL/AGENTS install and regeneration.

- **Who converts it to ready: only the last card in the chain, or the CEO.** You are the last card when both are true: no later card in the chain will push to or review this PR/MR, and every review your card depends on is done. If either is false, leave it a draft and say in your result what is left. A manager that creates the final card says in its body "this card converts the PR/MR to ready". Reviewers and mid-chain cards never convert, whatever their verdict.
- **First line of the body.** While it is a draft, the first line of the body is exactly `⛔ Not ready to merge: <what is left>`, short, for example `⛔ Not ready to merge: SOUL/AGENTS install pending` or `⛔ Not ready to merge: waiting for review`. Update it when what is left changes. Remove it when you convert to ready. Edit the body with `gh pr edit <n> --body-file <file>` (GitHub) or `glab mr update <iid> --description "<text>"` (GitLab); both replace the whole body, so read it first with `gh pr view <n> --json body -q .body` or `glab mr view <iid> --output json --jq .description`.
- **Convert to ready** (last card or CEO only): `gh pr ready <n>` on GitHub, `glab mr update <iid> --ready` on GitLab (removes the `Draft:` prefix).
- **If the owner marks it ready early,** the agent that notices converts it back to draft and leaves a PR/MR comment saying why. Any card that pushes to, reviews, or reports on the PR/MR checks its draft state first: `gh pr view <n> --json isDraft -q .isDraft` (GitHub), `glab mr view <iid> --output json --jq .draft` (GitLab), either prints `true` for a draft. If it should still be a draft:
  - GitHub: `gh api graphql -f query='mutation($id: ID!) { convertPullRequestToDraft(input: {pullRequestId: $id}) { pullRequest { number isDraft } } }' -f id="$(gh pr view <n> --json id -q .id)"` (`gh pr ready <n> --undo` does the same where your plan supports it).
  - GitLab: `glab mr update <iid> --draft` (adds the `Draft:` prefix).
  - Restore the `⛔` line if the owner's edit removed it, and comment, for example "Converted back to draft: the SOUL/AGENTS install is still pending."
- **Plain words, no internals, on public repositories.** On this org's public repositories (its GitHub ones), the `⛔` line, the comments and the rest of the PR text carry no card ids, no local paths, no pyramid references and no hostnames. Say what is left in plain words. A private repository's own conventions (for example the automation team's merge request template) may name a card; the `⛔` line is still short and plain.
- **Enforcement.** The repository's validator (`scripts/validate_profiles.py`) fails the Profile Checks check when a `*.draft.md` file, or a `TODO:` placeholder line in a profile's `SOUL.md` or `AGENTS.md`, is present, so a PR that still carries drafts cannot pass checks. A scaffold branch is expected to fail until the install; the draft state and the `⛔` line explain why.

**What the handoff carries.**

- `summary`: the PR/MR URL first, then the one or two sentences of answer, then `Pyramid: <abs path>/00-index.md`.
- `metadata`: add `"pr_url"`, `"head_sha"`, `"branch"` and `"worktree"` to the flat strings. Example: `{"status": "done", "pyramid": "<abs path>/00-index.md", "pr_url": "https://github.com/<org>/<repo>/pull/12", "head_sha": "<full sha>", "branch": "<branch name>", "worktree": "/abs/path/to/<repo>-wt-<name>"}`.
- `head_sha` is the sha you pushed (`git rev-parse HEAD` after the push), so a reader can tell whether the PR/MR has moved since.
- `pr_url` is the URL the push or PR/MR-create command printed, never one copied from card text.
- `worktree` is the absolute path of the checkout you committed in (`git rev-parse --show-toplevel`): a worktree, or the main clone if you worked there. `branch` is its local branch. Whoever confirms the merge uses both to clean up (*After the merge* below). Every later card on the same work carries the same two keys forward.
- If the owner must also read review write-ups (a security review, a design review), link each one by its absolute pyramid path in your pyramid's index and name them in the question to the owner.
- Work that changes no repository (a document, an analysis) has no PR/MR; leave these keys out.

**When you cannot push or open the PR/MR.** No token, missing permission, a protected-file gate, a force-push guard, no network: commit what you can, then complete with `metadata.status: "returned"` and write the exact reason in `needs`: what failed, the error text, the branch name, the local path and the commit sha. Example: `"needs": "push blocked: the GitHub App cannot push .github/workflows/*; branch agent-workforce-hr at <sha> in /path/to/worktree; a profile that can push must push it and open the draft PR"`. Never write only "could not push". Strip credentials and tokens from the error text first (a remote URL can carry them) before putting it in `needs`. The manager that receives this routes the push to a profile that can make it, **before** it asks the owner anything (`manager-loop.md`, step 5). If no profile can, the question to the owner is about the missing access or permission, not a request to review a branch they cannot see (`human-escalation.md`).

**Bringing main into a pushed branch.** Rebasing a pushed branch needs a force push, which headless workers cannot do and which rewrites what reviewers have read. Bring main in with a **merge commit** instead. The exception: if the merge would carry `.github/workflows/*` changes the GitHub App cannot push, leave the branch behind main and say so in the PR/MR body, so the owner knows it is behind on purpose.

**After the merge: remove the worktree and the local branch.** A worktree is a whole checkout of the repository on this machine. Nothing deletes it when its PR/MR is merged, so cleanup is part of the work.

- **Who:** the card that finishes the work, if the PR/MR is already merged when it ends; otherwise whoever later confirms the merge (the manager that reports it, the CEO, or the periodic check below). Find the paths in the handoff's `worktree` and `branch` keys.
- **Check it is merged:** the PR/MR state is merged (`gh pr view <n> --json state -q .state` prints `MERGED`; `glab mr view <iid> --output json --jq .state` prints `merged`), or after `git fetch origin` every commit of the branch is in the default branch (`git cherry origin/main <branch>` prints no `+` line). A squash or rebase merge changes the shas: then compare the trees instead (`git diff <branch> origin/main -- <changed paths>` is empty).
- **Remove:** from the main clone, `git worktree remove <worktree>`, then `git branch -d <branch>` (`-D` only after the check above shows the work is in the default branch under other shas). If the worktree is the main clone itself, switch it to the default branch and fast-forward it (`git switch main && git merge --ff-only origin/main`) instead of removing it.
- **Never `--force` on a dirty tree.** If `git worktree remove` refuses because of uncommitted or untracked files, stop: someone's work is there. Commit and push it to a branch with a draft PR/MR, or ask the owner whether to drop it, and report the path. Never discard it yourself.
- **Leave remote branches alone** unless the owner asks; the platform can delete them on merge.
- Review worktrees made by `github-pr-review` are removed by their reviewer when the review card ends, merged or not.
- **Periodic check (optional, CEO's choice):** a scheduled job lists every worktree and local branch whose work is in the default branch, plus every dirty or unpushed one, and asks the owner which to delete. It reports; it deletes nothing on its own.
