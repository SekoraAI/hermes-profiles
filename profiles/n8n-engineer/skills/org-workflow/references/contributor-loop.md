# Contributor loop: do the work, report back

For profiles with no direct reports. You do the work yourself with your own methodology and report the result to whoever sent it. You do not create cards for other profiles.

## 1. Check the card is yours

Compare the request with your role (SOUL.md) and your skills.

- **Yours:** go on to step 2.
- **Partly yours:** do your part, and say what is left and who you think owns it (step 4).
- **Not yours:** do not guess and do not block. Return it (step 4).

## 2. Do the work

- Follow your own methodology and output contract.
- Write your pyramid where the card body's **Output** section says, which is under the instance work directory (`cat "$HERMES_HOME/org-workdir"`). Your directory is always `<work dir>/<root card id>/<your card id>/`, with your own card id (`$HERMES_KANBAN_TASK`) as its name. If the Output section names another directory (a Kanban workspace `…/kanban/workspaces/…`, or a made-up name such as `<root>_arch`), take only the root card id from it and use that directory instead. See `artifacts.md`.
- Respect every item in the card's **Decisions already made**. If one is wrong, say so in your result instead of quietly changing it.
- On long work, call `kanban_heartbeat(note="…")` at least once an hour.
- **If you change code in a repository, it reaches the owner as a PR/MR** (`artifacts.md`, "Code changes"). If the card or an earlier card names a branch and PR/MR, push to that branch. If you are the first to commit to the repository for this work, check that no PR/MR is open for the branch, then push the branch and open a **draft** PR/MR with `⛔ Not ready to merge: <what is left>` as the first line of its body. Check the PR/MR is still a draft before you push to it or report on it. Convert it to ready only if you are the last card in the chain (the card body says "this card converts", or the test in `artifacts.md`, "Keep it a draft until the whole chain is done", holds); in doubt, leave it a draft. Never merge.
- **Do the whole card in this card.** A fix-round card (`pr-reviews.md`, "Fix round") covers every item it lists, code and text, plus the commit, the push and the PR/MR body update. Do not stop at a local commit when the card asks you to push. If part of it is not yours or you cannot push, do the rest and return with the exact reason (step 4).
- **Push only to the branch the card names, fast-forward only.** If the push is rejected, return the card with the error (step 4); never merge or rebase and retry, never force. If the card says "commit only", or that your push waits for another card, do exactly that. Before you open a PR/MR, check that none is open for the branch (`artifacts.md`, "PR/MR links on the board").
- **Write down what you found but did not do.** A bug outside your card, a stale document, a should-fix the card left for later: each goes in `metadata.follow_ups`, one line each, `<what> | <where> | <suggested owner>` (`artifacts.md`, "Follow-ups"). You cannot create cards; your manager does, from that list, after checking each line. A follow-up mentioned only in your pyramid or summary gets lost. If you are a reviewer, your review findings are not follow-ups: they are in the review on the PR.
- **No PR/MR URLs in Kanban comments.** If you comment on a card, write `<repo> PR #<n>`; the URL goes in your summary and `metadata.pr_url` (`artifacts.md`, "PR/MR links on the board"). The handoff check refuses a comment with a GitHub PR URL.

## 3. Report

Complete with exactly these arguments. `kanban_complete` checks the handoff and refuses it with a list of problems when something is wrong (`artifacts.md`, "Check before you report"); fix them and call it again.

```
kanban_complete(
    summary="<the answer in one or two sentences> Pyramid: <abs path>/00-index.md",
    metadata={"status": "done", "pyramid": "<abs path>/00-index.md"},
    artifacts=["<abs path>/00-index.md"],
)
```

Keep `metadata` to those flat strings; open questions belong in your pyramid. Add `"follow_ups"` when you have any (step 2).

When the work is code, put the PR/MR URL first in `summary` and add `pr_url`, `head_sha`, `branch` and `worktree` to `metadata` (`worktree` is the absolute path of the checkout you committed in; `artifacts.md`, "What the handoff carries"). A review card adds `pr_url` and `head_sha` only.

```
kanban_complete(
    summary="<PR/MR URL> <the answer in one or two sentences> Pyramid: <abs path>/00-index.md",
    metadata={"status": "done", "pyramid": "<abs path>/00-index.md",
              "pr_url": "<PR/MR URL>", "head_sha": "<sha pushed>",
              "branch": "<branch>", "worktree": "<abs path of the checkout>"},
    artifacts=["<abs path>/00-index.md"],
)
```

## 4. Return work that is not yours

```
kanban_complete(
    summary="Returned: <why this is not my work, or what is left>",
    metadata={"status": "returned", "needs": "<what is needed, and which profile you think owns it>",
              "pyramid": "<abs path>/00-index.md, only if you did a part"},
)
```

If the work is done but you cannot push or open the PR/MR, return it the same way, with the exact reason, the branch, the local path and the commit sha in `needs` (`artifacts.md`, "Code changes"). Do not ask the owner anything yourself; the manager routes the push.

Completing, not blocking, matters here. The profile that sent the card is waiting on it, and a completed card wakes it so it can route the work again. A blocked card leaves it waiting and asks a human instead.

## 5. When you were prompted in a chat

Answer directly with your pyramid path. If the request needs other profiles, say which ones, and that the request should go to your manager (see your Org Position). You cannot create cards for them.
