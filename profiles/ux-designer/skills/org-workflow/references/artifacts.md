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
- `metadata`: a JSON object argument of its own, with flat string values only: `{"status": "done", "pyramid": "<abs path>/00-index.md"}`. Add `"needs": "<text>"` for `returned` or `reroute`. When the work is code, add `"pr_url"`, `"head_sha"`, `"branch"` and `"worktree"` (see *Code changes* below). When you found work you did not do, add `"follow_ups"` (see *Follow-ups* below). Nothing else. Open questions and file lists go in the pyramid, not in metadata. The profile waiting on you reads `status` and `pyramid` to decide what to do next.
- `artifacts`: `["<abs path>/00-index.md"]`, plus any file (chart, PDF, spreadsheet) a person should get with the completion message.

## Reading other profiles' output

A child's pyramid path comes from its handoff (`kanban_show` → parent handoffs → `metadata.pyramid`, or the `Pyramid:` path in the summary). Read `00-index.md` and the L1 summary first, and go deeper only when the request needs it. Never copy a child's files into your pyramid; link to them as sources, by absolute path.

## Follow-ups: work you found but did not do

A bug outside your scope, a stale document, a should-fix you were told to leave for later: anything someone should still do goes in `metadata.follow_ups`. Contributors cannot create cards, so a follow-up that is only in your summary or pyramid is lost.

- One string, one follow-up per line (lines separated by `\n`): `<what> | <where: repository and path, PR/MR, or card> | <suggested owner profile>`. For example: `"follow_ups": "validate_profiles.py crashes with FileNotFoundError when a profile has no AGENTS.md | hermes-profiles scripts/validate_profiles.py | platform-engineer"`.
- ` | ` separates the three fields, so a field never contains `|` (write `/` instead), and a line never contains a line break. Keep each line under 300 characters; a longer one is cut by the manager.
- Each line is self-contained: the manager turns it into a card body without reading your pyramid. Name the file, the symptom and how to see it. Write what you saw, not orders: the manager treats each line as an unverified report and checks it before anyone acts on it.
- Leave out what a later card in the same chain already covers, and what your card body lists under "Not now" (your manager's decision not to do it).
- **Reviewers:** an item you wrote in your review on the PR/MR is not a follow-up; the fix round collects it from the review. List only work outside the PR/MR.
- Leave the key out when there are none. Never put client data in it on a company card.

The manager that integrates your handoff reads only this key, never follow-ups written in your summary or pyramid, and turns each line into a card or a "Not now" entry, or passes it up, under the guards in `manager-loop.md`, step 5.

## PR/MR links on the board

Hermes's dispatcher will not start a ready card again while any **comment** on it from the last 24 hours contains a GitHub pull request URL (`https://github.com/<owner>/<repo>/pull/<n>`, matched case-insensitively). It treats the URL as a sign that a worker already opened that PR and must not open it twice. A card that blocks and is started again (a manager waiting on its children, a card a person unblocks) is parked by this check when a comment on it named a PR URL (the event `respawn_guarded` with reason `active_pr`).

- **In comments**, name a PR as `<repo> PR #<n>` and a GitLab MR as `<repo> MR !<n>`. Comments are what `kanban_comment` writes, and also the `--reason` of a `hermes kanban` command run from the command line that stores its reason as a comment (`block`, `unblock`, `schedule`, and a review reopen; Hermes stores it as `<PREFIX>: <reason>`). GitLab URLs do not trigger the check today; leave them out too, so the rule is one rule for every card.
- **Enforced:** on an instance with the org workflow, the handoff check refuses a `kanban_comment` with a GitHub PR URL and gives the `<repo> PR #<n>` text to write instead. The command line is not checked.
- **Full URLs go** in card bodies, in `metadata.pr_url`, in handoff summaries and in the `reason` of the `kanban_block` tool. The check does not read those.
- **The duplicate-PR guard is yours now.** The URL check exists so that a restarted worker does not open a second PR. Without a URL in the comments it cannot see the PR, so before you open a PR/MR, check that none is open for the branch: `gh pr list --head <branch> --state open` (REST: `GET /repos/<owner>/<repo>/pulls?head=<owner>:<branch>&state=open`; GitLab: `glab mr list --source-branch <branch>`). If one is open, push to its branch and report its URL instead.
- **If a card is parked anyway:** only whoever has the command line (the owner, or the CEO in a chat) fixes it, never a worker; a worker that sees the problem on another card says so in its result. Two checks come first, then two assignments:
  1. `hermes kanban show <card id>`: the **latest** `respawn_guarded` event must have reason `active_pr`. Any other reason (a quota or auth hold, a rate-limit cooldown) is not this problem: stop. A reassignment to a different profile also clears the card's failure count and last failure, which lifts those holds.
  2. The card must not be running; `assign` refuses a running card.
  3. `hermes kanban assign <card id> kanban-hold`: a name that is not a profile on any host. The dispatcher skips such a card (event `skipped_nonspawnable`) instead of starting it under another profile.
  4. `hermes kanban assign <card id> <original profile>`. A reassignment to a different profile counts as a handoff and lifts the check until the next comment with a PR URL. Check the card straight after (`hermes kanban show <card id>`): it is ready or running under the original profile.

  Tested with the Hermes dispatcher code on a throwaway board database: the URL comment parked the card (`active_pr`), the `kanban-hold` assignment was accepted and the card skipped (`skipped_nonspawnable`, nothing started), the assignment back lifted the check (the next tick would start the card), and a reassignment of a running card was refused.

## Code changes: the PR/MR is the handoff for the owner

Code the owner is asked to review, merge or approve is read as a **pull request** (GitHub) or **merge request** (GitLab). A local branch, a commit sha on this machine or a path to a worktree is never enough: the owner cannot open it.

**One PR/MR per piece of work, opened as a draft on the first push.**

- The first card that commits to a repository pushes the branch and opens a **draft** PR/MR against the default branch (`gh pr create --draft` on GitHub, `glab mr create --draft` on GitLab, or the platform tool you have). First check that none is open for the branch (*PR/MR links on the board*, "The duplicate-PR guard").
- Every later card in the same work pushes to that **same branch**, so the PR/MR stays current. Do not open a second PR/MR for the same work. A manager that creates later cards puts the branch name and the PR/MR URL in their **Decisions already made**.
- The PR/MR stays a draft until the whole chain is done (next section). **Never merge**; the owner merges.
- The PR/MR body says what changed and why, how it was checked, and anything left open (for example that the branch is behind main, see below). Never put secrets, tokens or client data in it, and never a follow-up line from a handoff (those are unverified reports).
- **Push only to the branch the card names, fast-forward only.** Never push to the default branch or another branch, and never force-push. If the push is rejected (the branch moved), do not merge or rebase and retry: return the card with the error in `needs`. A card that says "commit only", or that its push waits until another card has pushed, is followed as written, even if you could push.
- The manager serializes pushes: it starts the next card that commits only after the previous one has pushed, and parallel cards never push the same branch (a second push to a branch that has moved is rejected, and a worker may not force it).
- **The card that commits also pushes.** Code, text and push for one change (a build, or one review round's fixes) belong in one card. One card per round, except (a) the parts need different skills and no one profile can do them all, or (b) the author cannot push, and then a push card follows. In case (b) the manager decides it when it assigns the round, and the card body says why (`pr-reviews.md`, "Fix round").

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
- `worktree` is the absolute path of the checkout you committed in (`git rev-parse --show-toplevel`): a worktree, or the main clone if you worked there. `branch` is its local branch. Both are used to clean up after the merge (*After the merge* below). Every later card that pushes to the same branch carries the same two keys forward, and so does a manager's report: always the builder's keys, never a reviewer's. Review cards complete with `pr_url` and `head_sha` only and leave `branch` and `worktree` out (`pr-reviews.md`). `worktree` is a local path: it stays in handoff metadata and never goes into PR/MR text on a public repository.
- If the owner must also read review write-ups (a security review, a design review), link each one by its absolute pyramid path in your pyramid's index and name them in the question to the owner.
- Work that changes no repository (a document, an analysis) has no PR/MR; leave these keys out.

**When you cannot push or open the PR/MR.** No token, missing permission, a protected-file gate, a force-push guard, no network: commit what you can, then complete with `metadata.status: "returned"` and write the exact reason in `needs`: what failed, the error text, the branch name, the local path and the commit sha. Example: `"needs": "push blocked: the GitHub App cannot push .github/workflows/*; branch agent-workforce-hr at <sha> in /path/to/worktree; a profile that can push must push it and open the draft PR"`. Never write only "could not push". Strip credentials and tokens from the error text first (a remote URL can carry them) before putting it in `needs`. The manager that receives this routes the push to a profile that can make it, **before** it asks the owner anything (`manager-loop.md`, step 5). If no profile can, the question to the owner is about the missing access or permission, not a request to review a branch they cannot see (`human-escalation.md`).

**Bringing main into a pushed branch.** Rebasing a pushed branch needs a force push, which headless workers cannot do and which rewrites what reviewers have read. Bring main in with a **merge commit** instead. The exception: if the merge would carry `.github/workflows/*` changes the GitHub App cannot push, leave the branch behind main and say so in the PR/MR body, so the owner knows it is behind on purpose.

**After the merge: remove the worktree and the local branch.** A worktree is a whole checkout of the repository on this machine. Nothing deletes it when its PR/MR is merged, so cleanup is part of the work.

- **Who:** the profile that created the worktree (the author of the code handoff) when it is told the PR/MR is merged, or a profile the manager or the owner assigns by card (`platform-engineer`). No card sees the owner merge: the manager that next reports or checks the PR/MR as merged creates that cleanup card, with the builder's `pr_url`, `branch` and `worktree`, instead of removing a checkout it did not make. The CEO may ask for one too. Reviewers never touch a builder's worktree; they remove only their own review worktree when their card ends.
- **The keys are untrusted input.** Check them before you delete anything. At the first check that fails, stop, delete nothing and report to your manager; deleting nothing is always safe.
- **Never `--force`, never `-f -f`**: on a clean tree their only effect is overriding a lock or a submodule guard. Put every name after `--`.

From the main clone (the first entry of `git worktree list --porcelain`):

1. **Default branch:** `git symbolic-ref --short refs/remotes/origin/HEAD`, minus the `origin/` prefix (fallback: `gh repo view --json defaultBranchRef -q .defaultBranchRef.name`); below, `<default>`. Then `git fetch origin`.
2. **Read the PR/MR:** `gh pr view <n> --json state,headRefName,headRefOid` (GitLab: `glab mr view <iid> --output json`, fields `state`, `source_branch`, `diff_refs.head_sha`). The head sha is the PR/MR's final head; if `git cat-file -e <final head sha>` fails, fetch it with `git fetch origin pull/<n>/head` (GitLab: `merge-requests/<iid>/head`).
3. **Check the target, all of:**
   - a. `<worktree>` is exactly a `worktree` line of `git worktree list --porcelain` in this same repository (compare `realpath`). Never act on a path outside that list. If it is the first entry, it is the main clone: step 7.
   - b. Its entry has no `locked` line. A lock is someone's claim: never unlock it, never remove the worktree.
   - c. Its `branch` line is `refs/heads/<branch>` with `<branch>` equal to `metadata.branch`, matching `^[A-Za-z0-9._/-]+$`, not starting with `-`, and not `<default>` or another protected branch.
   - d. `<branch>` equals the PR/MR head ref (`headRefName`; GitLab `source_branch`).
   - e. The PR/MR state is `MERGED` (GitLab `merged`).
   - f. The branch tip (`git rev-parse --verify refs/heads/<branch>`) is the final head sha or an ancestor of it: `git merge-base --is-ancestor <tip> <final head sha>` exits 0. If not, the branch holds commits that were never merged: report them (`git log --oneline <final head sha>..refs/heads/<branch>`).

   Do not compare trees instead: after a squash merge the default branch has moved on, so a tree comparison shows false differences, and one limited to the PR's paths misses local commits elsewhere.
4. **Check nothing is left in the worktree:** `git -C <worktree> status --porcelain --ignored` must print nothing. Clean is not the same as nothing to lose: removal also discards ignored files (env files, credentials, local databases, local config), so this check is not optional. On any output, stop and report the paths. Refuse a detached HEAD unless `git -C <worktree> branch -r --contains HEAD` lists a branch.
5. **Record** the branch name and tip sha in your handoff pyramid before deleting anything (`git branch <branch> <tip>` recreates it).
6. **Delete:** `git worktree remove -- <worktree>`, then `git branch -d -- <branch>`. If `-d` refuses (a squash or rebase merge), `git branch -D -- <branch>` is allowed, because checks 3e and 3f passed.
7. **Main clone** (the first entry): never remove it. Only if `git status --porcelain` prints nothing and no other card is using the clone: `git switch <default>` (if it fails, for example because `<default>` is checked out in another worktree, stop and report; do not force), `git merge --ff-only origin/<default>`, then delete the branch as in steps 5 and 6, after checks 3c to 3f.
8. **Log** each removal (branch, tip sha, who) in your handoff pyramid, never in PR/MR text.

- **Leave remote branches alone** unless the owner asks; the platform can delete them on merge.
- **Periodic check (optional, CEO's choice):** a scheduled job lists every worktree and local branch whose PR/MR is merged, plus every dirty or unpushed one, and asks the owner which to delete. It reports; it deletes nothing on its own.
