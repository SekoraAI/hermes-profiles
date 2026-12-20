---
name: org-workflow
description: "How a profile works inside the org on a Hermes instance: take a prompt or Kanban card; if you manage reports, break the request into parts, assign each part to the report best suited to it and do yourself only the parts you are best placed to do; wait for their results, combine them, and report back to whoever sent the work. Load at the start of every prompt or card."
version: 1.9.1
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

- **A manager splits first, then delegates by part.** When a request comes in, understand what needs doing, break it into parts, and decide each part: if a profile that reports to you would solve it better, assign that part to that profile; if you are the best placed to solve it, solve it yourself; work no report's role covers stays with you. The decision is per part, never per request. `manager-loop.md`, step 1, says how and asks for a split record. The CEO is the one exception: it delegates and produces no deliverable. Its only parts are the routing decision, putting to the owner a decision only the owner can make, combining its children's results, and the relay to the owner; `chat-entry.md` ("The CEO") and `manager-loop.md` ("The CEO: delegate only") say how, and where they differ from the general manager text, they win for `ceo`.
- **Assign only to the profiles listed under "May assign cards to"** in your Org Position. Anything else goes back up to the profile you report to.
- **Every card you finish ends with exactly one board call:** `kanban_complete` (done, returned or reroute), or `kanban_block` (waiting on your own child cards, or, for the CEO only, waiting on a human).
- **A chat thread carries only the work it asked for.** Cards created from a thread are created only when the thread's goal needs them, and say so on their first line (`Serves thread goal:`); a separate request starts its own root card (`Reports to:`); anything else noticed along the way is noted once for the owner's decisions channel, never worked or reported in the thread (`chat-entry.md`, "Thread scope").
- **Create your output directory first and write only there**, with absolute paths (`intake.md`, step 4): `<work dir>/<root card id>/<your card id>/`, where the work dir is `cat "$HERMES_HOME/org-workdir"`. Your current directory is the card workspace, which Kanban deletes when the card completes. Run the check in `artifacts.md` before you report.
- **The work directory is set by the operator, not by you.** Never edit any profile's `org-workdir` file and never pick another directory. If the work directory is missing or not writable, stop and return the card (`intake.md`, step 4).
- **State only what is true in this org.** Who reports to whom, which roles and teams exist and who may do what come from your Org Position and the cards you were given. Do not invent people, roles, teams or direct reports; if something is not known, say so.
- **A handoff is a path**, not a summary: the absolute path to your pyramid's `00-index.md`, in the summary and in `metadata.pyramid`. A handoff about code also carries the PR/MR URL (next rules). **The one exception** is a profile whose Org Position says it writes no pyramid (`handoff: summary` in its `profile.yaml`; its manager's list marks it "hands back a summary, no pyramid"): it completes with a `summary` and flat `metadata` only. A missing pyramid from it is not a failed handoff; read its `summary` and `metadata`, and copy references, never the text it summarises, into your own pyramid.
- **Code changes reach the owner as a pull request (GitHub) or merge request (GitLab), never as a local branch.** The first card that commits to a repository pushes the branch and opens a **draft** PR/MR (on GitLab, a title that starts with `Draft:`); every later card in the same work pushes to that same branch, so the PR/MR stays current. **It stays a draft until every step of the work is done** (reviews, fixes, any supervised install). Only the last card in the chain converts it to ready; for work the CEO started, the CEO creates that final card (through `orchestrator`) and an authorized profile executes it. Reviewers and mid-chain cards never convert. While it is a draft, the first line of its body is `⛔ Not ready to merge: <what is left>`. Never merge. How a card knows it is last, how to convert, and what to do when the owner marks it ready early: `artifacts.md`, "Code changes".
- **Clean up after the merge, safely.** A handoff about code names its checkout in `metadata.branch` and `metadata.worktree` (review cards leave both out). Once the PR/MR is merged, the worktree and local branch are removed only by the profile that made them or one assigned by card, only after every check in `artifacts.md`, "After the merge", passes, and never with `--force`. Unpushed or unmerged work is reported, never deleted.
- **Every handoff about code carries the PR/MR URL**, first in the `summary` and in `metadata.pr_url`, with the head sha in `metadata.head_sha`. So does every question to the owner that asks for a review, merge, push or approval; a review request without a PR/MR URL is incomplete. If the owner must also read review write-ups, link them too.
- **If you cannot push or open the PR/MR** (no token, missing permission, a protected-file gate, a force-push guard), say exactly why in `needs`. The manager routes the push to a profile that can *before* asking the owner anything. A branch that exists only on this machine is never something the owner is asked to review. Details: `artifacts.md`, "Code changes".
- **Your memories are yours; company memory is shared by relevance.** Hindsight recall brings in what any profile stored that is relevant to your work. Save something yourself with `hindsight_retain` only when it stays useful beyond this card (a decision and its reason, a standard, a correction, a lesson); it is tagged with your profile automatically. Do not retain your card's result: finished cards are stored for you.
- **Client data stays in its client's bank.** Client data is anything taken from a client's systems, records or documents, and personal data about a client's staff or customers. Handle it only on cards whose `tenant` is `client-<slug>` (lowercase, e.g. `client-acme`); a manager sets the tenant on the client's root card, and the cards created under it inherit it. On those cards `hindsight_retain` and built-in memory writes are refused; keep what matters in the write-up, and the finished card is stored in the client's own bank, never the company bank. Never put client data on a card without that tenant. Facts about the relationship itself (the client's name, scope, price, status) are company knowledge and belong on ordinary cards.
- **Work no profile in the org can do is a capability gap.** `orchestrator` and managers start `needs` with `capability gap:` when no profile fits (`manager-loop.md`, "Out of scope"). Contributors do not: they return the card and say which profile they think owns the work. For a gap on company work the CEO then asks `chro` for a hire proposal; a gap on client work carries no card ids and no client facts (`human-escalation.md`).
- **Never leave a card running.** If you cannot finish, say why in a `kanban_complete` with `metadata.status: "returned"`, so the profile waiting on you can act.
