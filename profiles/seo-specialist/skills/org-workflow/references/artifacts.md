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
- `summary` contains the text of other arguments;
- what the gateway would deliver to people is not safe in a chat: an attachment other than your own `00-brief.txt`, a `done` that does not attach it, a brief that breaks its rules, or a `summary` or `result` with a link, a URL off github.com or gitlab.com, a file or host name, or a local path outside backticks (*The brief for people* below). The same delivery rules apply to `kanban_request_review`, and to a `returned` after repeated refusals.

A refusal leaves your card unchanged and still yours. Fix what it lists and call `kanban_complete` again:

- **Not in the work directory, or wrong directory name:** your pyramid is somewhere else, usually the workspace (`pwd`). Move it to your output directory (`mv`).
- **Broken link:** correct the path. Link to another profile's pyramid by its **absolute** path; relative links between pyramids are easy to get wrong by a directory level. A path that contains spaces must be written as `[text](</path with spaces/00-index.md>)` or with each space as `%20`; a bare path stops at the first space.
- **Attachment, brief or summary refused:** attach only `00-brief.txt` (in `artifacts`, and nothing in `metadata.artifacts`), fix the brief or the summary as below, and call again. Do not change the links in your pyramid: they are right for agents.
- **Refused three times:** only `returned` is accepted, and it must still be safe for people. With no artifacts, a summary of plain words and the problem in `needs`, it always passes.

Never report a path outside the work directory.

## The brief for people: `00-brief.txt`

The gateway delivers a completion to the chats that follow the card, such as a Slack channel: it uploads every file in `artifacts` and `metadata.artifacts`, uploads any existing file whose bare path appears in `summary` or `result`, and shows the first line of `summary` (cut at 200 characters). Slack turns Markdown links, `<...>`, URLs and words that look like host names (`00-index.md`, `notes.example`) into links, and a local target resolves against Slack's host: it opens "Not Found". Agents read your pyramid by path, so it keeps its local links; people get a short plain-text brief instead. Write it last, in your output directory, as `00-brief.txt`:

- **What it says:** the result and the decisions from your L1 summary, in plain sentences, and what is left. A screen at most (16 KiB). It adds nothing the pyramid does not say.
- **No link syntax:** no `[text](target)`, `[text][ref]`, `[ref]: target`, `<...>` or HTML. A URL stands on its own.
- **Only links a reader can open:** an `https://` URL on github.com or gitlab.com, written with exactly that host (no `user@`, port or backslash), such as the PR/MR. Nothing else: no synced-drive URL, no self-hosted host, no `file:`, `mailto:` or other scheme. There is no exception for `metadata.pr_url`; a PR/MR on another host stays in `metadata.pr_url` for agents.
- **No file or host names:** a word with a dot and a letter ending (`00-index.md`, `artifacts.md`, `example.org`, an email address) or an IP address is refused, because a chat may make it a link. Say "the index" or "the artifacts guide".
- **Local paths are labelled text:** start each line that names a local path with `Local path (on the Hermes host, not a link): `, and name the directory, ending in `/`, not a file in it. If the path itself contains such a word, leave it out.
- **Attach only the brief:** `artifacts` is `["<abs path>/00-brief.txt"]`, and nothing goes in `metadata.artifacts`. No other file is accepted: not `00-index.md`, Markdown, HTML, a PDF, a spreadsheet or an image, because the check cannot prove they carry no local link. Name such a deliverable in the brief on a `Local path` line, or put it in the PR/MR. `metadata.pyramid` and the `Pyramid:` line in `summary` still name `00-index.md`: that is the handoff for agents.

```
<what was asked, in a few words>

Result: <one or two sentences>
Decisions: <one line each>
Left to do: <what is left, or nothing>

Pull request (draft): https://github.com/<org>/<repo>/pull/<n>
Local path (on the Hermes host, not a link): <abs path of your pyramid directory>/
```

**The summary is delivered too.** Its first line is the chat message, so the same rules hold for `summary` and `result`, with one difference: they are Markdown, so a local path, a file name or a host name may stand inside backticks (a code span, opened and closed on the same line), where the chat neither links nor uploads it. Write the first line as plain words (the PR/MR URL first when there is one) and put the pyramid path on its own line, in backticks:

```
summary="https://github.com/<org>/<repo>/pull/<n> <one or two sentences>\nPyramid: `<abs path>/00-index.md`"
```

The chat cuts the first line at 200 characters; a cut inside a URL or a code span is refused, so keep both early or on a later line. Never name your card workspace in `summary` or `result`: `kanban_complete` attaches every file it names there.

A `returned` or `reroute` handoff needs no brief; it may attach its own brief and nothing else. A profile that writes no pyramid (`handoff: summary`) writes no brief and attaches nothing.

## What to pass on

Call `kanban_complete` with exactly these arguments:

- `summary`: one or two sentences of answer, then, on its own line, ``Pyramid: `<abs path>/00-index.md` `` (in backticks: *The brief for people* above). When the work is code, the PR/MR URL comes first (see *Code changes* below). Plain text only: no JSON, lists of files or other arguments.
- `metadata`: a JSON object argument of its own, with flat string values only: `{"status": "done", "pyramid": "<abs path>/00-index.md"}`. Add `"needs": "<text>"` for `returned` or `reroute`. When the work is code, add `"pr_url"`, `"head_sha"`, `"branch"` and `"worktree"` (see *Code changes* below). Nothing else. Open questions and file lists go in the pyramid, not in metadata. The profile waiting on you reads `status` and `pyramid` to decide what to do next.
- `artifacts`: `["<abs path>/00-brief.txt"]` and nothing else. Never `00-index.md` or another file; name other deliverables in the brief (*The brief for people* above).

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

- `summary`: the PR/MR URL first, then the one or two sentences of answer, then on its own line ``Pyramid: `<abs path>/00-index.md` ``.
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
