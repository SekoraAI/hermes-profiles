---
name: github-pr-review
description: "Use when a review card (reviewer, security-engineer or cto) names a GitHub pull request. Review exactly the card's head sha, then post the verdict on the PR through your role's own GitHub App: one formal PR review and one check run agent-review/<role> on that sha, with the bundled helper scripts/github-pr-review. Covers the card fields required, the detached-worktree rule, what to do when the head moves, the public-body hygiene rules, the docs-only fast path for security and cto, the credentials layout, the role mapping and the exit codes."
version: 1.1.0
author: Sekora AI
license: MIT
metadata:
  hermes:
    tags: [github, pull-request, review, check-run, github-app, kanban]
    related_skills: [review-methodology, security-audit-methodology, org-workflow]
---

# GitHub PR Review

A review card that names a GitHub pull request ends with the verdict **on the PR**, not only in your pyramid: a formal PR review and one check run `agent-review/<role>` on the head sha you reviewed, both posted by your role's own GitHub App. The checks can be required in the repository's ruleset, so a PR cannot merge until each reviewing role has passed **that exact sha**.

How you review is your own methodology (`review-methodology` for the reviewer, `security-audit-methodology` for the security engineer, your executive judgement for the CTO). This skill covers only the PR mechanics around it.

## Role mapping

| Profile | `GITHUB_REVIEW_ROLE` | Check run name |
|---|---|---|
| reviewer | `reviewer` | `agent-review/reviewer` |
| security-engineer | `security` | `agent-review/security` |
| cto | `cto` | `agent-review/cto` |

The role comes only from your profile's `.env`; the helper has no `--role` flag, so a profile cannot post another role's check by mistake.

## Procedure

1. **The card must carry `pr_url` and `head_sha`** (the full 40-hex sha). If either is missing, return the card (`kanban_complete` with `metadata.status: "returned"`, `needs: "pr_url and head_sha"`). Never guess the head from the branch or the PR page: the sha is what your verdict is bound to.
2. **Review exactly that sha, in a detached worktree of your own:**

   ```sh
   git -C <clone> fetch origin
   git -C <clone> worktree add --detach <clone>-wt-review-<card id> <head_sha>
   ```

   Never review in the shared clone's checked-out branch (it is usually someone else's feature branch), and never check out the PR branch by name (it may have moved since the card was written). Remove the worktree when the card is done (`git worktree remove`). The worktree name may carry the card id: it is local and never posted.
3. **Optionally mark the review as started** so the PR shows it is under way:

   ```sh
   <skill dir>/scripts/github-pr-review --start --repo OWNER/REPO --pr N --sha <head_sha>
   ```

   This posts an `in_progress` check run `agent-review/<role>` with the summary "<role> review in progress on <sha>". The final post (step 5) completes that same run.
4. **Review**, with your own methodology. Write the review body as a Markdown file (step 6 says what it may contain).
5. **Post the verdict** through the helper (resolve `<skill dir>` to this skill's directory in your profile):

   ```sh
   <skill dir>/scripts/github-pr-review --repo OWNER/REPO --pr N --sha <head_sha> \
     --verdict pass|changes [--approve] --body-file <review.md>
   ```

   - `pass` posts a `COMMENT` review and a `success` check; `changes` posts `REQUEST_CHANGES` and a `failure` check.
   - `--approve` (with `pass` only) posts `APPROVE` instead of `COMMENT`. An agent approval is advisory; the owner still merges.
   - The check run: if your App already has a `queued` or `in_progress` `agent-review/<role>` run on that sha (from `--start`), the helper completes it in place; otherwise it creates one. Either way the sha carries one run of your role. Its summary is only the verdict (with "approved" when `--approve`), the reviewed sha and the review URL.
   - Stdout is three lines: the review URL, the check-run URL and the conclusion. Put both URLs in your pyramid.
6. **Everything posted to GitHub is public.** The repository may be public, and the review body and the check run are visible to anyone who can see it. **No local paths, card ids, user names, client data or secrets** in anything you post: no Kanban card id, no pyramid path (absolute or work-dir-relative), no work-directory or home path, no host names. The review body says, in plain words, the verdict, the sha you reviewed and the findings. Your pyramid path and card id go **only** in the Kanban handoff; the review and check-run URLs go into the pyramid.

   The helper refuses (exit 4, nothing sent, no HTTP call) a body containing token or key markers (`ghs_`, `ghp_`, `gho_`, `ghu_`, `ghr_`, `github_pat_`, `glpat-`, `-----BEGIN`, `xoxb-`/`xoxp-`/`xoxa-`), a Kanban card id (`t_` plus 8 hex digits), `org-workdir`, `Google Drive`, `.hermes/`, `~/`, `.localdomain`, `/Users/`, your OS user name (as a word, any case) or your home directory path. Client data cannot be detected by a pattern: keeping it out is your job. Fix the text; do not work around the check.
7. **If the head moved** (exit 3, "head moved to <sha>"), a new push landed after your card was written. Do not post on the old sha. Review the new head (a new detached worktree at the sha the message names) and post with that `--sha`; say in your pyramid that you reviewed the new head and why.
8. **Complete the card** with `metadata.pr_url` and `metadata.head_sha` (the sha you posted on) next to `status` and `pyramid`, and the review and check-run URLs in your pyramid.

## Docs-only fast path (security and cto only)

If **every** file the PR changes is exactly one of the top-level paths `README.md`, `LICENSE`, `CONTRIBUTING.md` or `INSTALL.md`, the `security` and `cto` roles may post a success check without a review:

```sh
<skill dir>/scripts/github-pr-review --docs-only --repo OWNER/REPO --pr N --sha <head_sha>
```

- `--docs-only` only **asks** for the fast path. The helper fetches the PR's changed-file list itself from GitHub (every page) and decides; there is no flag, file list or environment variable that can tell it a PR is docs-only. It takes no `--verdict`, `--approve` or `--body-file`.
- On success it posts no review and one check run `agent-review/<role>` on the head sha: conclusion `success`, title "<role>: not required", summary "not required: docs-only" (an own `--start` run on that sha is completed in place). Stdout is two lines: the check-run URL and `success`. Put the URL in your pyramid and say there that the PR was docs-only.
- **The reviewer always reviews.** `--docs-only` with role `reviewer` is refused before any request (exit 3).
- It refuses (nothing posted) when:
  - any changed file is not one of the four paths, matched exactly and case-sensitively at the top level: `docs/README.md`, `sub/LICENSE`, `readme.md`, `README.md.bak` are all refused (exit 3);
  - a file is renamed or copied, whichever side is the allowed path (`setup.py` → `README.md`, `README.md` → `docs/intro.md`, even `README.md` → `INSTALL.md`) (exit 3);
  - the PR has no changed files (exit 3);
  - the head is not `--sha` when the helper starts, or moved while the files were listed: the head is re-read just before posting (exit 3);
  - the list cannot be read completely: HTTP or network error, a response that is not a JSON list of files, a total that differs from the PR's `changed_files`, or a PR at GitHub's 3000-file listing limit (exit 5).
- After a refusal, review the PR the normal way (steps 2 to 8). A refusal is never a reason to skip the review.

## Exit codes

| Code | Meaning | What to do |
|---|---|---|
| 0 | Posted | Complete the card (step 8). |
| 2 | Usage or configuration error: bad arguments, `--approve` with `changes`, missing or invalid `.env` value, role not one of the three, repo not in `GITHUB_APP_REPOS`, missing or invalid key, unreadable or empty body file | Fix the call. A missing credential is not yours to create: return the card, naming what is missing (never its value). |
| 3 | Refused: PR not open, head moved, or `--sha` not 40 hex; with `--docs-only` also role `reviewer`, no changed files, a rename or copy, or a file outside the four docs-only paths. Nothing was posted. | Head moved: step 7. PR closed or merged: return the card, the review is moot. Bad sha: take it from the card. Not docs-only: review the PR (steps 2 to 8). |
| 4 | Refused by the review-body hygiene check (step 6). Nothing was sent. | Remove the flagged text and run again. |
| 5 | GitHub API or network error (minting the token, reading the PR, listing the PR's files or the check runs, posting); with `--docs-only` also a file list that is incomplete or ambiguous. Stderr gives the HTTP status and GitHub's message only. | If **no review URL was printed**, nothing was posted: retry once, then return the card with the message. If a review URL **was** printed, the review is posted and only the check failed: **do not re-run** (that would post a second review). Report the review URL and the missing check in your handoff so the check can be posted separately. |

## Credentials (per profile)

Each reviewing profile has its own GitHub App, installed only on the repositories it reviews, with Contents read, Pull requests read/write, Checks read/write and Metadata read. The helper reads only the calling profile's files:

```
$HERMES_HOME/github-app.pem      the App's private key (chmod 600; never printed, never copied)
$HERMES_HOME/.env                GITHUB_APP_ID=<app id>
                                 GITHUB_APP_INSTALLATION_ID=<installation id>
                                 GITHUB_APP_REPOS=<repo>[,<repo>...]   token narrowed to these repos
                                 GITHUB_REVIEW_ROLE=reviewer|security|cto
```

Real environment variables of the same names override the `.env` values. Never read or use another profile's `.env` or key. The helper signs a short JWT with `openssl`, exchanges it for a one-hour installation token limited to `GITHUB_APP_REPOS`, and never prints the token, the JWT or the key.

`GITHUB_API_URL` overrides `https://api.github.com`. It exists for the offline tests; do not set it in a profile (plain `http` is accepted only for `127.0.0.1`/`localhost`).

## Notes

- **One run per role and sha.** The final post looks up the check runs on the sha named `agent-review/<role>` and owned by your App (`app.id` equal to `GITHUB_APP_ID`); a `queued` or `in_progress` one (your `--start`) is completed in place with `PATCH`, otherwise a new completed run is created. The lookup happens before the review is posted, so a lookup error leaves nothing posted. Another App's run of the same name is never touched.
- A new push to the PR means a new sha with no checks: the manager opens fresh review cards for it (`org-workflow`, `references/pr-reviews.md`).
- Tests: `python3 -m unittest -v skills/github-pr-review/scripts/test_github_pr_review.py` from the repository root. They run offline against a local fake API with a throwaway key.
