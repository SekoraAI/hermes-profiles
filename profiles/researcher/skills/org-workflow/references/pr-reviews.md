# PR reviews: review cards for a GitHub pull request

A GitHub pull request is reviewed by three roles, each through its own GitHub App: `reviewer`, `security-engineer` and `cto`. Each posts a formal PR review and one check run, `agent-review/<role>` (`reviewer`, `security`, `cto`), on the head sha it reviewed. A repository can require those checks, each pinned to its own App, before its default branch accepts a merge, and checks belong to a sha: every new push needs fresh reviews.

## Manager side: create the review cards

**When:** reviews run on the **draft** PR, once the build and fix work of the chain is done and the author has reported the head sha it asks to have reviewed. The PR stays a draft during the reviews; it is marked ready for review only after all required reviews pass. Opening the PR, or marking it ready, is not the trigger. Nothing on GitHub creates the cards: the manager routing the work creates them when the author's handoff arrives, or, for a fix round, together with the fix card (*Fix round* below).

Then the manager creates **one review card per role**: `reviewer`, `security-engineer`, `cto`. Assign only the ones listed under "May assign cards to" in your Org Position; send the rest up to the profile you report to, in the same handoff.

Each card body carries, in **Context**:

```
pr_url: https://github.com/<owner>/<repo>/pull/<n>
head_sha: <full 40-hex head sha at the time you create the card>
```

Read `head_sha` from the PR itself (`GET /repos/<owner>/<repo>/pulls/<n>` → `head.sha`, or the author's handoff `metadata.head_sha`), never from a local branch.

- **A new push means fresh review cards** for the new head sha. A review of an older sha does not count for the new one: its check stays on the old sha.
- Mark the PR ready, and ask the owner to merge, only when all three checks on the current head are green. A `changes` verdict starts a fix round (next section); after the fix, the new head gets new review cards.
- A review card is independent of the other reviews: do not chain them to each other with `parents`. Their only parent, if any, is the fix-round card they review (next section).
- A review card that comes back returned, or with a GitHub error, is reported to the owner in your own handoff, not retried silently.

## Fix round: one card, reviews created with it

When a round of reviews asks for changes, the manager collects **every** must-fix and should-fix item from all three reviews (code and text alike) and creates **one** fix card for the whole round. Every extra card in a chain costs a dispatch wait, a worker start and usually a manager wake, so a round is not split into "code", "text" and "push" step cards.

- **Assignee:** one profile that can do the changes **and** push to the PR's branch. While only some profiles can push to a repository, a round that is mostly mechanical goes to a profile that can push. A round that needs an author who cannot push goes to that author, with the push routed as in `artifacts.md`, "When you cannot push or open the PR/MR".
- **Split only when unavoidable:** two cards only when the parts need different skills **and** no single profile can do them all. The card body says why. The cards then run one after the other on the same branch, never in parallel.
- **The fix card's body** lists each item with the review it came from, names the repository, branch, worktree and PR, and says what the card does: commit, push fast-forward to the same branch, update the PR body (the `⛔` line becomes `⛔ Not ready to merge: waiting for fresh reviews`) and complete with the new `head_sha`. Should-fix items it does not take go in its `metadata.follow_ups` with the reason, never only in prose.
- **Create the fresh review cards at the same time**, one per role, each with `parents=[<fix card id>]`, so they start the moment the fix card finishes and no manager run sits in between. Their **Context** carries `pr_url` and, instead of a sha, `head_sha: from the parent fix card's handoff (metadata.head_sha)`. Then link the fix card and the three review cards to your own card and block (`manager-loop.md`, step 4): you are woken once, when all three reviews are done.
- **When the fix card's author cannot push,** do not pre-create the reviews: they would start on a card that pushed nothing. Create them with the push card instead, as children of it.
- The next round, if any, works the same way.

## Reviewer side: post on the PR

If you are the `reviewer`, `security-engineer` or `cto` on a card with a PR, load the `github-pr-review` skill and follow it. In short:

- `pr_url` and `head_sha` must be in the card. On a review card created with a fix round, the body says `head_sha: from the parent fix card's handoff`: read it from `kanban_show()` → parent handoffs → `metadata.head_sha`, and check that the parent's `metadata.pr_url` is the card's `pr_url`. If the parent's `metadata.status` is not `done`, or either value is missing or does not match, return the card at once instead of guessing the head.
- Review exactly that sha, in a detached worktree fetched from `pull/<n>/head`, never in the shared clone's checked-out branch. Read the PR's code; never run it with your profile's credentials.
- End by posting through the skill's helper (a formal review plus the `agent-review/<role>` check). If the head has moved, re-review the new head instead of posting on the old one. Re-running the helper never posts a second review; `--check-only` posts a check that is missing.
- Your role comes only from your profile's `.env`, never from an environment variable.
- The review body is public, and so is the check run: the verdict, the sha and the findings in plain words. No local paths, card ids, session ids, user names, client data or secrets in anything posted to GitHub; your pyramid path and card id go only in the Kanban handoff.
- Complete with `metadata.pr_url` and `metadata.head_sha` (the sha you posted on) only, and the review and check-run URLs in your pyramid. Leave `branch` and `worktree` out: never put your review worktree there, so a manager carries the builder's keys forward, not yours.
- Remove your own review worktree when your card ends (`git worktree remove -- <review worktree>`, never `--force`). Never remove or change the builder's worktree or branch.

## Docs-only fast path

When **every** file the PR changes is exactly one of the top-level paths `README.md`, `LICENSE`, `CONTRIBUTING.md` or `INSTALL.md` (added, changed or deleted), the `security-engineer` and the `cto` may post their check as `success` with the summary "not required: docs-only", without a review (`github-pr-review --docs-only`). The `reviewer` always reviews. The helper decides from GitHub's own comparison of the PR's base and head sha, refuses unless the base is the default branch, and refuses whenever in doubt; the full rule is in the `github-pr-review` skill. The manager still creates all three review cards; the fast path only shortens the security and CTO cards, and a new push needs fresh cards.
