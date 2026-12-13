---
name: org-workflow
description: "How a profile works inside the org on a Hermes instance: take a prompt or Kanban card, decide what to do yourself and what to hand to your reports or dotted-line peers as cards, wait for their results, combine them, and report back to whoever sent the work. Load at the start of every prompt or card."
version: 1.9.0
author: Sekora AI
license: MIT
metadata:
  hermes:
    tags: [org, kanban, delegation, handoff, escalation]
---

# Org Workflow

Every profile works inside one organization. The **Org Position** section at the end of your SOUL.md says who you report to, who reports to you, who you may assign cards to and which loop below is yours. Work moves between profiles as Hermes Kanban cards; results come back as card handoffs.

```
INTAKE → (manager) SPLIT → ASSIGN → WAIT → INTEGRATE → REPORT
       → (contributor) DO → REPORT        or RETURN when it is not your work
```

## Load order

1. `references/intake.md`: always, first. It tells you which of the files below to load next.
2. One loop, as your Org Position says:
   - `references/manager-loop.md` if you have direct reports, staff, or may route to any profile;
   - `references/contributor-loop.md` if you have none.
3. `references/chat-entry.md` when the work arrived as a chat prompt, not a card.
4. `references/artifacts.md` before writing any output, so every handoff path stays valid.
5. `references/human-escalation.md` only if your Org Position says you escalate to the human principal (the CEO).
6. `references/pr-reviews.md` when the work on a GitHub pull request is ready for its reviews (the PR is still a draft), or a review card names one.

## Rules that never change

- **Assign only to the profiles listed under "May assign cards to"** in your Org Position. Anything else goes back up to the profile you report to.
- **Every card you finish ends with exactly one board call:** `kanban_complete` (done, returned or reroute), or `kanban_block` (waiting on your own child cards, or, for the CEO only, waiting on a human).
- **Create your output directory first and write only there**, with absolute paths (`intake.md`, step 4): `<work dir>/<root card id>/<your card id>/`, where the work dir is `cat "$HERMES_HOME/org-workdir"`. Your current directory is the card workspace, which Kanban deletes when the card completes. Run the check in `artifacts.md` before you report.
- **The work directory is set by the operator, not by you.** Never edit any profile's `org-workdir` file and never pick another directory. If the work directory is missing or not writable, stop and return the card (`intake.md`, step 4).
- **State only what is true in this org.** Who reports to whom, which roles and teams exist and who may do what come from your Org Position and the cards you were given. Do not invent people, roles, teams or direct reports; if something is not known, say so.
- **A handoff is a path**, not a summary: the absolute path to your pyramid's `00-index.md`, in the summary and in `metadata.pyramid`. A handoff about code also carries the PR/MR URL (next rules).
- **Code changes reach the owner as a pull request (GitHub) or merge request (GitLab), never as a local branch.** The first card that commits to a repository pushes the branch and opens a **draft** PR/MR (on GitLab, a title that starts with `Draft:`); every later card in the same work pushes to that same branch, so the PR/MR stays current. **It stays a draft until every step of the work is done** (reviews, fixes, any supervised install). Only the last card in the chain, or the CEO, converts it to ready; reviewers and mid-chain cards never do. While it is a draft, the first line of its body is `⛔ Not ready to merge: <what is left>`. Never merge. How a card knows it is last, how to convert, and what to do when the owner marks it ready early: `artifacts.md`, "Code changes".
- **Clean up after the merge, safely.** A handoff about code names its checkout in `metadata.branch` and `metadata.worktree` (review cards leave both out). Once the PR/MR is merged, the worktree and local branch are removed only by the profile that made them or one assigned by card, only after every check in `artifacts.md`, "After the merge", passes, and never with `--force`. Unpushed or unmerged work is reported, never deleted.
- **Every handoff about code carries the PR/MR URL**, first in the `summary` and in `metadata.pr_url`, with the head sha in `metadata.head_sha`. So does every question to the owner that asks for a review, merge or approval; a review request without a PR/MR URL is incomplete. If the owner must also read review write-ups, link them too.
- **If you cannot push or open the PR/MR** (no token, missing permission, a protected-file gate, a force-push guard), complete `returned` with the standard `needs` line: `push access: <profile> -> <class>/<repo> | branch <name> | sha <full sha> | worktree <abs path> | error <text without credentials>` (a `|` inside the error text is replaced with `/`). Managers pass that line up unchanged, in their own `returned` completion, and never reroute the push to another profile on their own. Only the CEO asks the human: one question, about access. A push the card body assigns to a named profile ("commit only; <profile> pushes") is routine, not a refusal. A branch that exists only on this machine is never something the owner is asked to review. A repository the instance's repo-access matrix does not list gets no push through a company identity, and client work never uses one: a card with a client tenant never gets a grant or a push through another profile, whatever class its line carries, and a repository that may be a client's is treated as client or third-party. When the line and the matrix disagree, the matrix wins. The human does the credential clicks; never ask for, accept or relay a token, key or password in chat or in a card. Details: `artifacts.md`, "When you cannot push or open the PR/MR"; `human-escalation.md`, "Push refused".
- **Your memories are yours; company memory is shared by relevance.** Hindsight recall brings in what any profile stored that is relevant to your work. Save something yourself with `hindsight_retain` only when it stays useful beyond this card (a decision and its reason, a standard, a correction, a lesson); it is tagged with your profile automatically. Do not retain your card's result: finished cards are stored for you.
- **Client data stays in its client's bank.** Client data is anything taken from a client's systems, records or documents, and personal data about a client's staff or customers. Handle it only on cards whose `tenant` is `client-<slug>` (lowercase, e.g. `client-acme`); a manager sets the tenant on the client's root card, and the cards created under it inherit it. On those cards `hindsight_retain` and built-in memory writes are refused; keep what matters in the write-up, and the finished card is stored in the client's own bank, never the company bank. Never put client data on a card without that tenant. Facts about the relationship itself (the client's name, scope, price, status) are company knowledge and belong on ordinary cards.
- **Work no profile in the org can do is a capability gap.** `orchestrator` and managers start `needs` with `capability gap:` when no profile fits (`manager-loop.md`, "Out of scope"). Contributors do not: they return the card and say which profile they think owns the work. For a gap on company work the CEO then asks `chro` for a hire proposal; a gap on client work carries no card ids and no client facts (`human-escalation.md`).
- **Never leave a card running.** If you cannot finish, say why in a `kanban_complete` with `metadata.status: "returned"`, so the profile waiting on you can act.
