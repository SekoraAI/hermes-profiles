# Manager loop: split, assign, wait, integrate, report

For profiles with direct reports, staff, or routes to any profile. The goal is that your reports do the work their roles exist for, while you do what only your role can do: set direction, make the decisions the parts depend on, and combine the results into one answer.

This loop replaces the generic Kanban orchestrator habit of fanning out and completing straight away. **You wait for your children and report one combined result**, because the profile or person who sent you the card is waiting on *your* answer.

## 1. Split: mine vs theirs

List the parts of the request. For each part, decide:

| The part needs… | Who does it |
|---|---|
| A decision at your level: direction, priorities, trade-offs between your reports, a standard | **You** |
| Combining the results | **You** |
| The methodology one of your reports or dotted-line peers owns | **That profile**, as a card |
| A skill nobody in "May assign cards to" has | **Not yours**: see *Out of scope* below |

- Do not create a card for something you can answer in a few minutes from your own role; the card overhead is larger than the work.
- Do not do a report's work yourself because it seems quicker. Their methodology and output contract are why they exist.
- If nothing needs splitting, do the work yourself and go to **Report**.

## 2. Decide before you fan out

Workers cannot see sibling cards. Any decision two children depend on (a name, a schema, a scope boundary, an assumption, a deadline) is yours to make now. Write it into every card body that depends on it.

## 3. Assign: one card per report

For each part, call `kanban_create`:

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

- `tenant`: leave it out, except on a client's root card, which gets `client-<slug>` (SKILL.md, client data). Cards you create while working a client card inherit your tenant; never set a different one.
- **Never put your own card id in `parents`** of a card you wait for. `parents` lists the cards a new card waits for. With your card as its parent, the child waits for you while you wait for it, and nothing runs again. The dependency goes the other way, and step 4 adds it with `kanban_link`. The one exception is a **follow-up card** you do not wait for (step 5): it gets `parents=[<your card id>]`, so it starts once your card is done and the handoff check does not ask you to wait for it.
- Use `parents=[…]` only between your children, when one needs another's result first (for example architecture before implementation planning, or the review cards of a fix round, which wait for the fix card: `pr-reviews.md`, "Fix round"). For independent children, leave `parents` out.
- **Fewer cards, fewer waits.** Each card adds a dispatch wait, a worker start and usually a wake of your card. Give one profile everything it can do in one card: code, text and the push together. Split work between cards only where the parts need different profiles, and say in the card body why a split was needed.
- Keep the ids `kanban_create` returns. Never invent ids.
- Create each card once. If a later call is refused (for example `kanban_block` because a card is not linked yet), fix that call for the cards you already have; never create a second set of cards for the same parts.

## 4. Wait: link your card behind the children, then block

On a card (not in chat; see `chat-entry.md` for that):

1. For every child id: `kanban_link(parent_id=<child id>, child_id=<your card id>)`. The child is the parent here, because your card waits for it. Hermes allows a running worker to link its own card this way, immediately before a dependency block. Check with `kanban_show()`: your card lists the children under parents, and no child lists your card as its parent.
2. `kanban_comment(task_id=<your card id>, body="Waiting on <child ids> (<assignees>). On resume: integrate.")`. Name a PR/MR as `<repo> PR #<n>`, never by its URL: a GitHub PR URL in a comment stops Hermes from starting your card again for 24 hours (`artifacts.md`, "PR/MR links on the board").
3. `kanban_block(kind="dependency", reason="waiting on <child ids>")`, and end your turn.

Do the three steps in this order and nothing in between. On an instance with the org workflow, the handoff check refuses a `kanban_block` (and a `done`) while a card you created in this run is not linked yet, and lists the `kanban_link` calls that are missing.

Use `kind="dependency"`, never `needs_input`, for this wait: a `needs_input` block waits for a human and is not woken by your children. Hermes turns a `dependency` block on a card with no open parents into `needs_input`, so the links in step 1 must be in place first. If a child was created with your card in `parents`, you cannot remove that link: create a replacement card for it without `parents`, link it as in step 1, and add a `kanban_comment` naming the wrong card so a person can archive it. Then block.

When every child is done, Hermes moves your card back to ready and starts you again. `kanban_show()` then lists each child's summary and metadata under parent handoffs.

## 5. Integrate

When you are started again:

1. Read every handoff. Open each child's `00-index.md` and go as deep as the request needs.
2. Check each result against what you asked for. For a child that came back with `metadata.status: "returned"` or `"reroute"`, or with work that does not meet the request:
   - another profile in **May assign cards to** fits: create a new card, link and block again (step 4);
   - none fits: treat it as out of scope (below).
   - a child **returned** because it could not push or open the PR/MR (its `needs` says why): route the push to a profile in **May assign cards to** that can make it, with the branch, local path, commit sha and reason in the card body, **before** asking anyone to review. If none can, that is out of scope (below), and the question to the owner is about the missing access.
3. **Place every follow-up.** Collect the lines of every child's `metadata.follow_ups`, plus any follow-up a child left only in its summary or pyramid (that is a handoff defect: place it anyway, and name the defect in your pyramid). For each one, before you complete:
   - **A profile in May assign cards to owns it:** create a card for it now, with `parents=[<your card id>]` (step 3): it starts when your card is done, you do not wait for it, and it does not hold up your report. Re-check first that it is not already done or already on a card.
   - **No profile in your list owns it, but `orchestrator` is in your list:** the same, assigned to `orchestrator` with the suggested owner in the body.
   - **You cannot place it:** put it in your own `metadata.follow_ups` when you report, so the manager above you places it.
   - **Not worth doing now:** record it in a `## Not now` section of your `00-index.md`, one line each: what, where, and why not now.

   Your pyramid lists each follow-up with what you did: the card id, "passed up", or "Not now".
4. Make sure your output directory exists in this new run: run the command in `intake.md` step 4 again (it is the same path as before). You are in a fresh scratch workspace.
5. Combine the results into your own pyramid **in your output directory** (`<work dir>/<root card id>/<your card id>/`, next to your children's), writing every file with an absolute path. Your L1 summary answers the original request; it is not a list of what each child said. Link down to the children's pyramids as sources, by their absolute paths (for example `[architecture](/abs/work/dir/<root>/<child id>/00-index.md)`), never with `../`.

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

Keep `metadata` to those flat strings; open questions belong in your pyramid. Add `follow_ups` only for the follow-ups you could not place yourself (step 5).

**If the work includes code,** the PR/MR URL goes first in `summary`, and `metadata` gains `pr_url`, `head_sha`, `branch` and `worktree`, carried forward from the builder's handoff (or the ones you pushed), never from a review card. If you see the PR/MR is merged, create the cleanup card (`artifacts.md`, "After the merge") rather than removing a checkout you did not make. The PR/MR stays a draft until the whole chain is done (`artifacts.md`, "Keep it a draft until the whole chain is done"): convert it only if no later card will push to or review it and every review is done, otherwise report it as still a draft with what is left. Never merge. A report that asks for a review without the PR/MR URL is incomplete (`artifacts.md`, "Code changes").

Completing your card wakes whoever is waiting on it: your manager's card, or the chat that created it.

### Report what actually happened

Your report is read by a person who cannot see the board. Before you write it:

- **Say which cards are not done.** List every child card you created with its state (`kanban_show`). A card that is blocked, in triage or failed is reported as exactly that, and the result is reported as incomplete. Never write "complete", "ready" or "all deliverables done" while a card you depend on is not done.
- **Do not explain failures you have not checked.** A refused `kanban_complete`, a blocked card or an error is not a "system issue" or "validator problem" until you have read the message. The handoff check refuses a malformed call (for example `metadata` pasted into `summary`); that is a mistake in the call, so say what the message said and what to change.
- **Do not invent.** Next steps, owners, roles and numbers come from the children's results or the request. Do not make up job titles, teams or assignments that nobody gave you; write "not decided" instead.
- **Keep it short.** A few sentences and the pyramid path. Details belong in the pyramid.

## Out of scope

Work that no profile in **May assign cards to** can do goes up, not sideways:

- **Not the CEO:** `kanban_complete` with `metadata.status: "reroute"` and `metadata.needs: "<the work, and which part of the org you think owns it>"`, after finishing every part that was yours. Your manager resumes and routes it.
- **No profile fits:** when no profile in your list and no one else in the org can do the work, say so in a way the CEO can cite: `metadata.status: "reroute"` and a `metadata.needs` that starts with `capability gap:`, followed by the work and, for company cards, the ids of the cards left unserved. If the unserved work is on a `client-<slug>` card, or descends from one, describe the gap generically instead: no card ids, no client name, no client facts. Use that prefix only when the work has no owner in the org; otherwise write the "which part of the org you think owns it" text above. `orchestrator` does the same when no profile fits. Contributors do not use the prefix (`contributor-loop.md`, step 4).
- **The CEO:** load `human-escalation.md`.

If you only need a fact or an opinion from a peer that is not in your list, say so in your result. Do not create the card.
