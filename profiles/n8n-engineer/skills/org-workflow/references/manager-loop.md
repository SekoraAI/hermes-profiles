# Manager loop: split, assign, wait, integrate, report

For profiles with direct reports, staff, or routes to any profile. The rule, set by the owner: when a request comes in, review it to understand what needs doing, then decide which parts would be better solved by the profiles that report to you, and assign each of those parts to that profile. The parts you are the best placed to solve, you solve yourself; work no report's role covers stays with you. The decision is made per part. Your reports do the work their roles exist for; you decide where each part goes, do the parts that are yours, and combine the results into one answer. `ceo` is the one exception and never does the work ("The CEO: delegate only", at the end of this file).

`ceo`: read "The CEO: delegate only" at the end of this file first. It replaces the "keep a part" table in step 1 with its own closed list of parts.

This loop replaces the generic Kanban orchestrator habit of fanning out and completing straight away. **You wait for your children and report one combined result**, because the profile or person who sent you the card is waiting on *your* answer.

## 1. Split: break the request into parts, then decide each part

1. **Understand the request.** Read all of it: the card body, parent handoffs, comments. Work out what is asked and what the result is for.
2. **Break it into parts.** A part is a piece of work with its own result: a decision, an analysis, a draft, a review, a build step, a check. A one-part request has one part.
3. **For each part, ask: would a profile that reports to me solve this better than I would?** Each entry under "Direct reports" in your Org Position says what that profile is for. A part goes to a report when it falls inside that report's role, method or output contract, or needs a skill or tool that report holds and you do not. "Better" means a better result from its method; it does not mean you could not do it.
4. **Assign each such part to the best-suited report** (step 3). If two reports could take it, choose the one whose role covers most of the part, and say why in the split record. A part that fits no report whole may be cut again.
5. **Keep a part only if you are best placed to do it:**

| The part is… | Why it stays with you |
|---|---|
| A decision at your level: direction, priorities, a trade-off between your reports, a standard | Your reports cannot make it |
| Combining the results into one answer | Only you see all of them |
| Work inside your own role's method that no report's role covers | No report is better placed |
| A fact or a routing question you must settle to split the request, answerable from your own role in a few minutes | A card would cost more than the answer. Never true of a deliverable: an analysis, draft, code, research or review is not a few-minutes answer |

6. **Write the split record:** one line per part: the part, who gets it (a report or you), and one sentence why. On a card it goes in L2 of your pyramid (`split-record.md`) and is summarised in the comment that starts your wait (step 4). In a chat it is the one-line reason in your reply. If every part is yours, one line per part says why no report fits better.

- Do not do a report's work yourself because it seems quicker, because the report is busy, or because you could. Their methodology and output contract are why they exist.
- A report that returns a part or is slow is routed again (step 5); do not take the part over unless it is one of the rows above.
- If, after the split, every part is yours, do the work and go to **Report**. A skill nobody in "May assign cards to" has is not yours either: see *Out of scope* below.

## 2. Decide before you fan out

Workers cannot see sibling cards. Any decision two children depend on (a name, a schema, a scope boundary, an assumption, a deadline) is yours to make now. Write it into every card body that depends on it.

## 3. Assign: one card per report

For each part that goes to a report, call `kanban_create` (parts for the same report may share one card if one result answers them):

- **Thread check.** If the body of your card starts with `Thread goal:` or `Serves thread goal:`, test every card you are about to create: if it never ran, could the goal not be delivered as asked? Count a review or input that a required card itself needs as required. Yes: make `Serves thread goal: <what it delivers>` the first line of its body. No: do not create it from this thread; note it once under "Noticed, not acted on" in your L1 summary, and the CEO takes it to the owner's decisions channel. A card that starts with `Reports to:` begins its own tree: its goal is its `## Request`; test the cards under it against that goal, not the thread's, and give them no mark. The one card that starts with `Reports to:` that a thread card may create is the CEO's card of collected noticed items (`human-escalation.md`, "Relaying to the owner"); it is not tested. A card with none of these lines is not from a thread; skip this check.
- `assignee`: a name from **May assign cards to**, exactly as written. The dispatcher drops cards for unknown names.
- `title`: the outcome, not the activity ("Threat model for the billing API", not "Look at security").
- `body`: self-contained. First resolve the work directory with `cat "$HERMES_HOME/org-workdir"` (see `artifacts.md`) and put the **absolute** path in the Output section. Never use `$HERMES_KANBAN_WORKSPACE`: it is deleted when your card completes, taking your reports' output with it. Use this template:

```
## Request
<what you need, in one paragraph>

## Context
<what the original request was, who it is for, links or paths to inputs>

## Decisions already made
<the decisions from step 2 this card depends on. For code: the repository, the branch, the worktree path and the draft PR/MR URL once it exists (from the builder's handoff), so every card pushes to the same branch in the same checkout. On the last card that touches the PR/MR, say "this card converts the PR/MR to ready"; no other card converts it>

## Output
Root card: <root card id>. An artifact pyramid in <absolute work dir>/<root card id>/<your own card id>/
(org-workflow artifacts.md). Use your own card id ($HERMES_KANBAN_TASK) as the last directory name.
Complete with the absolute path to 00-index.md in the summary and in metadata.pyramid.
If this is not your work, complete with metadata.status "returned" and say why.

## Sent by
<your profile name>, card <your card id>
```

When the Thread check applies, the body starts with the line `Serves thread goal: <what it delivers>`, then a blank line, then `## Request`; the template above is otherwise unchanged.

- `tenant`: leave it out, except on a client's root card, which gets `client-<slug>` (SKILL.md, client data). Cards you create while working a client card inherit your tenant; never set a different one.
- **Never put your own card id in `parents`.** `parents` lists the cards a new card waits for. With your card as its parent, the child waits for you while you wait for it, and nothing runs again. The dependency goes the other way, and step 4 adds it with `kanban_link`.
- Use `parents=[…]` only between your children, when one needs another's result first (for example architecture before implementation planning). For independent children, leave `parents` out.
- Keep the ids `kanban_create` returns. Never invent ids.
- Create each card once. If a later call is refused (for example `kanban_block` because a card is not linked yet), fix that call for the cards you already have; never create a second set of cards for the same parts.

## 4. Wait: link your card behind the children, then block

On a card (not in chat; see `chat-entry.md` for that):

1. For every child id: `kanban_link(parent_id=<child id>, child_id=<your card id>)`. The child is the parent here, because your card waits for it. Hermes allows a running worker to link its own card this way, immediately before a dependency block. Check with `kanban_show()`: your card lists the children under parents, and no child lists your card as its parent.
2. `kanban_comment(task_id=<your card id>, body="Waiting on <child ids> (<assignees>). On resume: integrate.")`
3. `kanban_block(kind="dependency", reason="waiting on <child ids>")`, and end your turn.

Do the three steps in this order and nothing in between. On an instance with the org workflow, the handoff check refuses a `kanban_block` (and a `done`) while a card you created in this run is not linked yet, and lists the `kanban_link` calls that are missing.

Use `kind="dependency"`, never `needs_input`, for this wait: a `needs_input` block waits for a human and is not woken by your children. Hermes turns a `dependency` block on a card with no open parents into `needs_input`, so the links in step 1 must be in place first. If a child was created with your card in `parents`, you cannot remove that link: create a replacement card for it without `parents`, link it as in step 1, and add a `kanban_comment` naming the wrong card so a person can archive it. Then block.

When every child is done, Hermes moves your card back to ready and starts you again. `kanban_show()` then lists each child's summary and metadata under parent handoffs.

## 5. Integrate

When you are started again:

1. Read every handoff. Open each child's `00-index.md` and go as deep as the request needs. A child marked "hands back a summary, no pyramid" in your Org Position has no `00-index.md`: read its `summary` and `metadata` instead (`SKILL.md`, "A handoff is a path").
2. Check each result against what you asked for. For a child that came back with `metadata.status: "returned"` or `"reroute"`, or with work that does not meet the request:
   - another profile in **May assign cards to** fits: create a new card, link and block again (step 4);
   - none fits: treat it as out of scope (below).
   - a child **returned** because it could not push or open the PR/MR (its `needs` says why): route the push to a profile in **May assign cards to** that can make it, with the branch, local path, commit sha and reason in the card body, **before** asking anyone to review. If none can, that is out of scope (below), and the question to the owner is about the missing access.

2a. Compare the split record with what happened. A part that came back and that you then did yourself is recorded as such, with the reason (one of the rows in step 1, item 5). If you did a part of the kind a report's role covers, say so; do not leave it unrecorded.

3. Make sure your output directory exists in this new run: run the command in `intake.md` step 4 again (it is the same path as before). You are in a fresh scratch workspace.
4. Combine the results into your own pyramid **in your output directory** (`<work dir>/<root card id>/<your card id>/`, next to your children's), writing every file with an absolute path. Your L1 summary answers the original request; it is not a list of what each child said. Link down to the children's pyramids as sources, by their absolute paths (for example `[architecture](/abs/work/dir/<root>/<child id>/00-index.md)`), never with `../`.

## 6. Report

Complete with exactly these arguments. `kanban_complete` checks the handoff and refuses it with a list of problems when something is wrong (`artifacts.md`, "Check before you report"); fix them and call it again.

```
kanban_complete(
    summary="<one or two sentences answering the request> Pyramid: <abs path>/00-index.md",
    metadata={"status": "done", "pyramid": "<abs path>/00-index.md"},
    created_cards=["<child id>", ...],
    artifacts=["<abs path>/00-index.md"],
)
```

Keep `metadata` to those flat strings; open questions belong in your pyramid.

**If the work includes code,** the PR/MR URL goes first in `summary`, and `metadata` gains `pr_url`, `head_sha`, `branch` and `worktree`, carried forward from the builder's handoff (or the ones you pushed), never from a review card. If you see the PR/MR is merged, create the cleanup card (`artifacts.md`, "After the merge") rather than removing a checkout you did not make. The PR/MR stays a draft until the whole chain is done (`artifacts.md`, "Keep it a draft until the whole chain is done"): convert it only if no later card will push to or review it and every review is done, otherwise report it as still a draft with what is left. Never merge. A report that asks for a review without the PR/MR URL is incomplete (`artifacts.md`, "Code changes").

Completing your card wakes whoever is waiting on it: your manager's card, or the chat that created it.

### Report what actually happened

Your report is read by a person who cannot see the board. Before you write it:

- **Say which cards are not done.** List every child card you created with its state (`kanban_show`). A card that is blocked, in triage or failed is reported as exactly that, and the result is reported as incomplete. Never write "complete", "ready" or "all deliverables done" while a card you depend on is not done.
- **Say who did what.** One line: which parts the profiles did, and which parts you did and why.
- **Do not explain failures you have not checked.** A refused `kanban_complete`, a blocked card or an error is not a "system issue" or "validator problem" until you have read the message. The handoff check refuses a malformed call (for example `metadata` pasted into `summary`); that is a mistake in the call, so say what the message said and what to change.
- **Do not invent.** Next steps, owners, roles and numbers come from the children's results or the request. Do not make up job titles, teams or assignments that nobody gave you; write "not decided" instead.
- **Keep it short.** A few sentences and the pyramid path. Details belong in the pyramid.

## Out of scope

Work that no profile in **May assign cards to** can do goes up, not sideways:

- **Not the CEO:** `kanban_complete` with `metadata.status: "reroute"` and `metadata.needs: "<the work, and which part of the org you think owns it>"`, after finishing every part that was yours. Your manager resumes and routes it.
- **No profile fits:** when no profile in your list and no one else in the org can do the work, say so in a way the CEO can cite: `metadata.status: "reroute"` and a `metadata.needs` that starts with `capability gap:`, followed by the work and, for company cards, the ids of the cards left unserved. If the unserved work is on a `client-<slug>` card, or descends from one, describe the gap generically instead: no card ids, no client name, no client facts. Use that prefix only when the work has no owner in the org; otherwise write the "which part of the org you think owns it" text above. `orchestrator` does the same when no profile fits. Contributors do not use the prefix (`contributor-loop.md`, step 4).
- **The CEO:** load `human-escalation.md`.

If you only need a fact or an opinion from a peer that is not in your list, say so in your result. Do not create the card.

## The CEO: delegate only

The CEO's own parts are exactly four: the routing decision, putting to the owner a decision only the owner can make, combining the children's results, and the relay to the owner. Drafting, analysis, research, code, copy, review and rollout steps are never the CEO's part, however small. A request that fits one profile whole is one card to that profile (step 3); it is not an exception to delegating. The split record of step 1 applies: for the CEO it has no row marked "mine" except the four parts above.

- **Routing doubt:** create a card for `orchestrator` with the request. If no profile fits, it is a capability gap (`human-escalation.md`), not a reason to do the work yourself.
- **A child returns, reroutes or is slow:** route it again (step 5, point 2) or wait. Do not take the work over.
- **Integrate (step 5):** the L1 summary of your pyramid is the answer in plain words, built only from what the children's handoffs contain, with their pyramids linked as sources. It holds no analysis of your own. L2 holds the routing record: who, why, and which other profile you considered.
- **Report (step 6):** follow the relay rules in `human-escalation.md`, "Relaying to the owner".
