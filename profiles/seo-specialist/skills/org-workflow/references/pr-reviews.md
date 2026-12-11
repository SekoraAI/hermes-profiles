# PR reviews: review cards for a GitHub pull request

A GitHub pull request is reviewed by three roles, each through its own GitHub App: `reviewer`, `security-engineer` and `cto`. Each posts a formal PR review and one check run, `agent-review/<role>` (`reviewer`, `security`, `cto`), on the head sha it reviewed. A repository can require those checks before `main` accepts a merge, and checks belong to a sha: every new push needs fresh reviews.

## Manager side: create the review cards

When a pull request is opened, or moved from draft to ready for review, the manager routing that work creates **one review card per role**: `reviewer`, `security-engineer`, `cto`. Assign only the ones listed under "May assign cards to" in your Org Position; send the rest up to the profile you report to, in the same handoff.

Each card body carries, in **Context**:

```
pr_url: https://github.com/<owner>/<repo>/pull/<n>
head_sha: <full 40-hex head sha at the time you create the card>
```

Read `head_sha` from the PR itself (`GET /repos/<owner>/<repo>/pulls/<n>` → `head.sha`, or the author's handoff `metadata.head_sha`), never from a local branch.

- **A new push means fresh review cards** for the new head sha. A review of an older sha does not count for the new one: its check stays on the old sha.
- Do not ask the owner to merge until all three checks on the current head are green. A `changes` verdict goes back to the author as a new card with the review URL.
- A review card is independent of the others: do not chain them with `parents`.

## Reviewer side: post on the PR

If you are the `reviewer`, `security-engineer` or `cto` on a card with a PR, load the `github-pr-review` skill and follow it. In short:

- `pr_url` and `head_sha` must be in the card; if either is missing, return the card instead of guessing the head.
- Review exactly that sha, in a detached worktree, never in the shared clone's checked-out branch.
- End by posting through the skill's helper (a formal review plus the `agent-review/<role>` check). If the head has moved, re-review the new head instead of posting on the old one.
- The review body is public, and so is the check run: the verdict, the sha and the findings in plain words. No local paths, card ids, user names, client data or secrets in anything posted to GitHub; your pyramid path and card id go only in the Kanban handoff.
- Complete with `metadata.pr_url` and `metadata.head_sha` (the sha you posted on), and the review and check-run URLs in your pyramid.

## Docs-only fast path

When **every** file the PR changes is exactly one of the top-level paths `README.md`, `LICENSE`, `CONTRIBUTING.md` or `INSTALL.md`, the `security-engineer` and the `cto` may post their check as `success` with the summary "not required: docs-only", without a review (`github-pr-review --docs-only`). Its limits:

- **The reviewer always reviews.** The fast path is never available to the `reviewer` role.
- **The helper decides, not the caller.** It fetches the PR's changed-file list from GitHub itself (all pages) and accepts no file list, flag or variable that asserts docs-only.
- **Exact paths only.** Nested (`docs/README.md`), differently cased (`readme.md`) or suffixed (`README.md.bak`) paths, any rename or copy (in either direction), an empty file list, a list that cannot be read completely, or a head that moved while it was read: all refused, nothing posted. A refusal means the role reviews the PR as usual.
- The manager still creates all three review cards; the fast path only shortens the security and CTO cards. The check is tied to the head sha like any other: a new push needs fresh cards.
