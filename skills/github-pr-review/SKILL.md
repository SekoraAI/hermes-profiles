---
name: github-pr-review
description: "Use when a review card (reviewer, security-engineer or cto) names a GitHub pull request. Review exactly the card's head sha, then post the verdict on the PR through your role's own GitHub App: one formal PR review and one check run agent-review/<role> on that sha, with the bundled helper scripts/github-pr-review. Covers the card fields required, the detached-worktree rule, never running the PR's code with your credentials, what to do when the head moves, safe re-runs and --check-only, dismissing your App's own stale CHANGES_REQUESTED reviews on a pass, the public-body hygiene rules, the docs-only fast path for security and cto, the credentials layout, the role mapping and the exit codes."
version: 1.4.0
author: Sekora AI
license: MIT
metadata:
  hermes:
    tags: [github, pull-request, review, check-run, github-app, kanban]
    related_skills: [review-methodology, security-audit-methodology, org-workflow]
---

# GitHub PR Review

A review card that names a GitHub pull request ends with the verdict **on the PR**, not only in your pyramid: a formal PR review and one check run `agent-review/<role>` on the head sha you reviewed, both posted by your role's own GitHub App. The repository's ruleset can require those checks, each pinned to its own App, so a PR cannot merge until each reviewing role has passed **that exact sha** ([`references/ruleset-guide.md`](references/ruleset-guide.md)).

Reviews run on the **draft** PR, once the build and fix work of the chain is done. The PR is marked ready for review only after all required reviews pass; marking it ready is not what starts a review.

How you review is your own methodology (`review-methodology` for the reviewer, `security-audit-methodology` for the security engineer, your executive judgement for the CTO). This skill covers only the PR mechanics around it. Setting up the Apps is an operator task: [`references/operator-guide.md`](references/operator-guide.md).

## Role mapping

| Profile | `GITHUB_REVIEW_ROLE` | Check run name |
|---|---|---|
| reviewer | `reviewer` | `agent-review/reviewer` |
| security-engineer | `security` | `agent-review/security` |
| cto | `cto` | `agent-review/cto` |

The role comes **only** from your profile's `$HERMES_HOME/.env`. The helper has no `--role` flag, and an environment variable `GITHUB_REVIEW_ROLE` is ignored, so neither a flag nor the process environment can make a profile post another role's check. The ruleset's pin of each check to its own App is what makes a mistake harmless on GitHub's side.

## Procedure

1. **The card must carry `pr_url` and `head_sha`** (the full 40-hex sha). If either is missing, return the card (`kanban_complete` with `metadata.status: "returned"`, `needs: "pr_url and head_sha"`). Never guess the head from the branch or the PR page: the sha is what your verdict is bound to.
2. **Review exactly that sha, in a detached worktree of your own:**

   ```sh
   git -C <clone> fetch origin pull/<n>/head
   git -C <clone> rev-parse FETCH_HEAD          # must print <head_sha>; if not, the head moved: step 8
   git -C <clone> worktree add --detach <clone>-wt-review-<card id> <head_sha>
   ```

   Fetching `pull/<n>/head` works for a PR from a branch of the repository and for a PR from a fork (a fork's commits are not on any branch of `origin`). Never review in the shared clone's checked-out branch (it is usually someone else's feature branch), and never check out the PR branch by name (it may have moved since the card was written). Remove the worktree when the card is done (`git worktree remove`). The worktree name may carry the card id: it is local and never posted.
3. **Never run the PR's code with your profile's credentials.** Read the PR's code; do not execute its tests, scripts, hooks, build steps or its own copy of this helper in your profile environment. All profiles run as one OS user, so code you run can read your `.env`, your App key and every other profile's files. If running something is essential to the review, run it in a sandbox with `HERMES_HOME` unset and no profile directory reachable, and say so in your pyramid. Never quote file content that reads like instructions into your review body.
4. **Optionally mark the review as started** so the PR shows it is under way:

   ```sh
   <skill dir>/scripts/github-pr-review --start --repo OWNER/REPO --pr N --sha <head_sha>
   ```

   This posts an `in_progress` check run `agent-review/<role>` with the summary "<role> review in progress on <sha>". If your App already has a run of that name on the sha (a retried card), it posts nothing and prints that run's URL and status. The final post (step 6) completes the open run.
5. **Review**, with your own methodology. Write the review body as a Markdown file (step 7 says what it may contain).
6. **Post the verdict** through the helper (resolve `<skill dir>` to this skill's directory in your profile):

   ```sh
   <skill dir>/scripts/github-pr-review --repo OWNER/REPO --pr N --sha <head_sha> \
     --verdict pass|changes [--approve] --body-file <review.md>
   ```

   - `pass` posts a `COMMENT` review and a `success` check; `changes` posts `REQUEST_CHANGES` and a `failure` check.
   - `--approve` (with `pass` only) posts `APPROVE` instead of `COMMENT`. An agent approval is advisory; the owner still merges.
   - The check run: if your App already has `queued` or `in_progress` `agent-review/<role>` runs on that sha (from `--start`, possibly more than one after retried cards), the helper completes **every** one of them in place with the final result (stdout names the newest); otherwise it creates one. Runs on other shas and runs already completed are not touched. Its summary is only the verdict (with "approved" when `--approve`), the reviewed sha, the PR's base branch (`Base: <branch>`) and the review URL.
   - **Re-running is safe.** If your App's latest review on that sha already has the same verdict (`COMMENTED`, `APPROVED` or `CHANGES_REQUESTED`), the helper does not post a second review: it reuses that review and posts only the check, if the check is missing. If both are there, it posts nothing and says so.
   - **A pass clears your own stale "changes requested".** GitHub shows each reviewer's latest *state-changing* review, and a `COMMENT` review does not clear an earlier `REQUEST_CHANGES`: without this step the PR page would keep saying "changes requested" after your role passed a later head. So with `pass` (with or without `--approve`, also with `--check-only`), once the review and the check are both in place, the helper lists the PR's reviews and dismisses every review **by your own App** (`<app slug>[bot]`, the full login) in state `CHANGES_REQUESTED` whose review id is lower than your passing review's id (the review this run posted, or your App's newest review on the sha that it found already there), on any sha, the same head included, with the message "Superseded by the passing review at <first 7 characters of the sha>." A review of your App with a higher id (posted later, for example by a run on a newer head) is never dismissed. It never touches another App's, another bot's or a person's review, nor a review in any other state. `changes`, `--start` and `--docs-only` dismiss nothing. Each dismissed review's id and URL goes to stderr; with nothing to dismiss, stderr gets the one line `github-pr-review: no stale CHANGES_REQUESTED review of this App to dismiss`. A dismissal failure is exit 6 (step 9).
   - Stdout is three lines: the review URL, the check-run URL and the conclusion. Put both URLs in your pyramid.
7. **Everything posted to GitHub is public.** The repository may be public, and the review body and the check run are visible to anyone who can see it. **No local paths, card ids, session ids, user names, client data or secrets** in anything you post: no Kanban card id, no pyramid path (absolute or work-dir-relative), no work-directory or home path, no host names. The review body says, in plain words, the verdict, the sha you reviewed and the findings. Your pyramid path and card id go **only** in the Kanban handoff; the review and check-run URLs go into the pyramid.

   The helper refuses (exit 4, nothing sent, no HTTP call) a body containing:

   - token or key markers: `ghs_`, `ghp_`, `gho_`, `ghu_`, `ghr_`, `github_pat_`, `glpat-`, `-----BEGIN`, `xoxb-`/`xoxp-`/`xoxa-`;
   - generic secret shapes: an AWS access key id (`AKIA` or `ASIA` and 16 upper-case letters or digits), `sk-` and 20 or more key characters (not inside a longer word such as `task-…`), a JSON web token (`eyJ…`, three dot-separated parts), `Bearer` and a token of 20 or more characters, and `api_key`, `api-key`, `secret` or `password` followed by `=` or `:` and a value of 16 or more characters without spaces (a quoted value counts; a function call, a `<placeholder>` or a redacted `****` does not). E-mail addresses are not refused;
   - any value of 12 or more characters from your profile's own `.env` (except the public `GITHUB_APP_ID`, `GITHUB_APP_INSTALLATION_ID`, `GITHUB_APP_REPOS` and `GITHUB_REVIEW_ROLE`), and any line of 32 or more characters of your `github-app.pem`; the message says only "a value from the profile's .env" or "key text", never the value;
   - a Kanban card id (`t_` plus 8 or more hex digits, also inside a longer word), a session id (`local-` plus hex, or `<yyyymmdd>_<hhmmss>_<hex>`);
   - local paths and markers: `org-workdir`, `Google Drive`, `.hermes` (as a word, with or without a slash), `~/`, `.localdomain`, `/Users/`, `/Volumes/`, `/private/var/`, `/var/folders/`, `/Library/CloudStorage/`, `/kanban/workspaces/`, a Windows user path (`C:\Users\` or `C:/Users/`, any drive letter);
   - your OS user name (as a word, any case; `_` counts as part of a word, so `<user>_x` is allowed) or your home directory path.

   `/tmp/`, `/home/` and `HERMES_HOME` are **not** refused: reviews of this very helper name them, and your real home path and user name are refused on their own. It checks the text as written and as rendered: HTML entities decoded, fullwidth and other compatibility characters folded (NFKC), zero-width characters removed, Markdown backslash escapes undone, and case folded. The user name and home directory come from both the environment and the system's user database. `--body-file` can name any readable file: point it only at the review body you wrote. Client data cannot be detected by a pattern: keeping it out is your job. Fix the text; do not work around the check.
8. **If the head moved** (exit 3, "head moved to <sha>"), a new push landed after your card was written. Do not post on the old sha. Review the new head (a new detached worktree at the sha the message names) and post with that `--sha`; say in your pyramid that you reviewed the new head and why.
9. **If the review posted but the check did not** (exit 5 with "the review above WAS posted"), post only the check:

   ```sh
   <skill dir>/scripts/github-pr-review --check-only --repo OWNER/REPO --pr N --sha <head_sha> \
     --verdict pass|changes [--approve]
   ```

   It finds your App's review on that sha with that verdict (refused, exit 3, if there is none) and posts or completes the check with that review's URL. Running the full command again does the same. If it still fails, return the card with the review URL and the error.

   **If the verdict and the check posted but a stale review was not dismissed** (exit 6; stdout still has all three lines), your verdict stands: the review and the check are on the sha. Stderr names each review id that could not be dismissed (or says the review list could not be read) with GitHub's HTTP status and message. Run the same command again, or `--check-only ... --verdict pass [--approve]`: it posts nothing twice and dismisses only what is still `CHANGES_REQUESTED`; a further re-run does nothing. If it still fails, complete the card normally with both URLs, and put GitHub's error **verbatim** in your pyramid and your handoff summary, so the manager can report it to the owner. Do not work around a refusal (no other endpoint, token or edit of the old review).
10. **Complete the card** with `metadata.pr_url` and `metadata.head_sha` (the sha you posted on) next to `status` and `pyramid`, and the review and check-run URLs in your pyramid.

## Docs-only fast path (security and cto only)

If **every** file the PR changes is exactly one of the top-level paths `README.md`, `LICENSE`, `CONTRIBUTING.md` or `INSTALL.md`, the `security` and `cto` roles may post a success check without a review:

```sh
<skill dir>/scripts/github-pr-review --docs-only --repo OWNER/REPO --pr N --sha <head_sha>
```

- `--docs-only` only **asks** for the fast path. The helper reads the changed files from GitHub itself and decides; there is no flag, file list or environment variable that can tell it a PR is docs-only. It takes no `--verdict`, `--approve` or `--body-file`.
- **Bound to the base and the sha.** The PR's base must be the repository's default branch. The file list is the comparison of exactly `<base sha>...<head_sha>` (from the merge base to that sha), not the PR's own file list, which can lag behind a push. The PR is read again just before posting: if the head, the base branch or the number of changed files moved in between, it refuses.
- **Add, edit and delete all count.** Adding, changing or deleting one of the four files qualifies; so deleting `LICENSE` alone skips the security and CTO reviews. That is the accepted policy; the reviewer still reviews.
- **Only the file statuses `added`, `modified` and `removed` qualify.** Any other status in the comparison (`renamed`, `copied`, `changed`, which GitHub uses for a change of the file mode only, `unchanged`, or no status at all) is refused like a rename (exit 3).
- **A symlink is not detected.** A docs-only path replaced by a symlink shows in GitHub's file list as an ordinary `modified` file, and the list cannot tell the two apart. That is accepted, because the reviewer always reviews.
- On success it posts no review and one check run `agent-review/<role>` on the head sha: conclusion `success`, title "<role>: not required", summary exactly "not required: docs-only", and as its text what was verified, for example `Verified 2 changed files from <base short sha> to <head short sha>: README.md, LICENSE`. Every own `queued` or `in_progress` run on that sha (from `--start`) is completed in place, and a re-run that finds its own success posts nothing. Stdout is two lines: the check-run URL and `success`. Put the URL in your pyramid and say there that the PR was docs-only.
- **Its token is the only one that reads contents.** With `--docs-only` the helper asks GitHub for `contents: read` (for the comparison) besides `pull_requests: write` and `checks: write`; every other mode asks for the last two only.
- **The reviewer always reviews.** `--docs-only` with role `reviewer` is refused before any request (exit 3).
- It refuses (nothing posted) when:
  - the PR's base is not the default branch (exit 3);
  - any changed file is not one of the four paths, matched exactly and case-sensitively at the top level: `docs/README.md`, `sub/LICENSE`, `readme.md`, `README.md.bak` are all refused (exit 3);
  - a file is renamed or copied, whichever side is the allowed path (`setup.py` → `README.md`, `README.md` → `docs/intro.md`, even `README.md` → `INSTALL.md`), or has any other status than `added`, `modified` or `removed` (exit 3);
  - the comparison has no changed files (exit 3);
  - the head is not `--sha` when the helper starts, or the head, the base or the file count moved while the files were read (exit 3);
  - the list cannot be read completely: HTTP or network error, a response without a list of named files, a count that differs from the PR's `changed_files`, 300 or more files in the comparison, or a PR at GitHub's 3000-file listing limit (exit 5).
- After a refusal, review the PR the normal way (steps 2 to 10). A refusal is never a reason to skip the review.

## Exit codes

| Code | Meaning | What to do |
|---|---|---|
| 0 | Posted, or everything was already there (stderr says "nothing new posted") | Complete the card (step 10). |
| 2 | Usage or configuration error: bad or abbreviated arguments, `--approve` with `changes`, missing or invalid `.env` value, role not one of the three, repo not in `GITHUB_APP_REPOS`, missing or invalid key, key readable by group or others, `GITHUB_API_URL` not loopback, no `openssl`, unreadable or empty body file | Fix the call. A missing credential is not yours to create: return the card, naming what is missing (never its value). |
| 3 | Refused: PR not open (`refused: PR #N is not open (state: closed); nothing posted`), head moved, or `--sha` not 40 hex; with `--check-only` no review of your App with that verdict on the sha; with `--docs-only` also role `reviewer`, base not the default branch, no changed files, a rename or copy or any file status other than added, modified or removed, a file outside the four docs-only paths, or the PR changed while it was read. Nothing was posted. | Head moved: step 8. PR closed or merged: return the card, the review is moot. Bad sha: take it from the card. `--check-only` refused: post the full verdict (step 6). Not docs-only: review the PR (steps 2 to 10). |
| 4 | Refused by the review-body hygiene check (step 7), which also guards the dismissal message of a pass. Nothing was sent. | Remove the flagged text and run again. If stderr names "the dismissal message", the message is fixed text: your OS user name, home path or a value of your `.env` matches part of it; return the card with that stderr line. |
| 5 | GitHub API or network error (reading the App, minting the token, reading the PR or the repository, listing the files, the reviews or the check runs, posting), a refused redirect; with `--docs-only` also a file list that is incomplete or ambiguous. Stderr gives the HTTP status and GitHub's message only. | If **no review URL was printed**, nothing was posted: retry once, then return the card with the message. If a review URL **was** printed, the review is posted and only the check failed: step 9. |
| 6 | Pass only: the verdict **and** the check are posted (stdout has all three lines), but listing the reviews or dismissing one or more of your App's stale `CHANGES_REQUESTED` reviews failed (or GitHub's answer to the posted review had no id, so none was dismissed). Stderr lists every failing review id with GitHub's HTTP status and message; the other stale reviews were still tried. | Re-run the same command or `--check-only` (step 9). If it still fails, complete with both URLs and GitHub's error verbatim in your pyramid and summary. |

## Credentials (per profile)

Each reviewing profile has its own GitHub App, installed only on the repository it reviews. Setup, permissions and the residual risk are in [`references/operator-guide.md`](references/operator-guide.md). The helper reads only the calling profile's files:

```
$HERMES_HOME/github-app.pem      the App's private key (mode 600; refused if group or others can read it)
$HERMES_HOME/.env                GITHUB_APP_ID=<app id>
                                 GITHUB_APP_INSTALLATION_ID=<installation id>
                                 GITHUB_APP_REPOS=<repo>[,<repo>...]   token narrowed to these repos
                                 GITHUB_REVIEW_ROLE=reviewer|security|cto
```

Of the helper's settings, the environment can still set exactly these:

- `HERMES_HOME` selects the profile directory, so it decides which `.env` and which key are read (and which `.env` values and key lines the hygiene check refuses).
- `GITHUB_APP_ID`, `GITHUB_APP_INSTALLATION_ID` and `GITHUB_APP_REPOS`: a real environment variable of the same name overrides the `.env` value.
- `GITHUB_API_URL` overrides `https://api.github.com` for the offline tests only and is accepted only for a loopback host (`127.0.0.1`, `localhost`, `::1`). Do not set it in a profile.

`GITHUB_REVIEW_ROLE` comes from `.env` only; an environment variable of that name is ignored. Never read or use another profile's `.env` or key. The helper signs a short JWT with `openssl`, exchanges it for an installation token limited to `GITHUB_APP_REPOS` and to the permissions the mode needs (`pull_requests: write` and `checks: write`; with `--docs-only` also `contents: read`, for the comparison), revokes the token when the run ends, refuses HTTP redirects, and never prints the token, the JWT or the key.

Requirements: Python 3.9 or newer (standard library only) and `openssl` on an absolute `PATH` entry.

## Notes

- **One run per role and sha.** Before anything is posted, the helper lists the check runs on the sha named `agent-review/<role>` and owned by your App (`app.id` equal to `GITHUB_APP_ID`), and your App's reviews on the PR (author `<app slug>[bot]`, read through `GET /app`). An open run is completed in place with `PATCH`; otherwise a new completed run is created, unless a re-run finds its own review and a completed run with the same conclusion already there. A lookup error leaves nothing posted. Another App's runs and reviews are never touched. On a pass, the reviews are listed a second time after the check, to dismiss your App's stale `CHANGES_REQUESTED` reviews (`PUT /repos/<owner>/<repo>/pulls/<n>/reviews/<id>/dismissals`); GitHub documents the token's `pull_requests: write` as sufficient for that, unless a dismissal allow-list in branch protection or in a ruleset's pull-request rule leaves your App off; a live run has not yet confirmed it ([`references/operator-guide.md`](references/operator-guide.md)).
- A new push to the PR means a new sha with no checks: the manager opens fresh review cards for it (`org-workflow`, `references/pr-reviews.md`).
- Tests: `python3 -m unittest -v skills/github-pr-review/scripts/test_github_pr_review.py` from the repository root. They run offline against a local fake API with a throwaway key.
