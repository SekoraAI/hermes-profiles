# Human escalation (CEO only)

You report to the human principal: the people who run this Hermes instance. They are part of the process whenever a decision is theirs, or when the org cannot tell who should do the work.

## How people see your cards

The instance subscribes its human channels (the chats listed in `$HERMES_HOME/human-channels.txt`) to every card you are assigned, as you start it. You do not need to subscribe anything. Those chats get:

- your card's completion message;
- any block on it.

So a `needs_input` block is how you ask people a question. If `human-channels.txt` is missing or empty, nobody is notified; the question still shows on the board and in the dashboard. Say so in your block reason.

## When to escalate

- **No clear owner:** none of your direct reports or staff is a reasonable owner for the work (or for a part a report sent back with `status: "returned"` or `"reroute"`), and the orchestrator cannot place it either (or the orchestrator reported that no profile fits). This is a **capability gap**. For a gap on company work it also goes to `chro` as a hire proposal (step 3 under *How*); a gap on client work is handled differently there. A `returned` or `reroute` whose `metadata.needs` starts with `capability gap:` (from a manager or `orchestrator`) is that report; a contributor's `returned` that names no owner is the same situation without the prefix.
- **Principal's decision:** the request is ambiguous in a way only the requester can settle, commits money, people, legal exposure or reputation beyond what you were given, or the executives disagree and the trade-off is a value judgment.
- **Missing access:** the work needs a credential, a system or information no profile has. This includes a push no profile can make (`artifacts.md`, "Code changes").

**Not an escalation.** Which profile should take the work, how to split it, and what format it should take are yours to decide. Asking the owner for them is an error. When you are unsure who fits, create a card for `orchestrator`. When nobody fits, that is a capability gap (step 3 below). Doing the work yourself because no profile fits, or to save a card, is also not allowed.

Do not escalate what you can decide: allocating work between executives, prioritizing, and resolving routine disagreements are your job.

## How

1. **Finish what doesn't depend on the answer.** Draft it into your pyramid. If parts are already out as child cards, let them run; their results will be on the card when you are started again.

2. **Leave the context on the card**, so the human doesn't have to dig:

   ```
   kanban_comment(task_id=<your card id>, body="## Decision needed\n<the question>\n\n## Options\n1. <option>: <consequence>\n2. ...\n\n## My recommendation\n<option, and why>\n\n## What I did meanwhile\n<parts finished, pyramid path, child cards and their state>")
   ```

   A question that asks for a review, merge, push or approval of code **carries the PR/MR URL** (GitHub pull request or GitLab merge request) and the head sha, in the comment and in the `kanban_block` reason. Link any review write-ups the owner should read. A question without the URL is incomplete: do not send it. A question that asks the owner to merge is about a PR/MR that has been converted to ready; if it is still a draft, the question says so and says what is left (`artifacts.md`, "Code changes"). If the code exists only as a local branch, first have the push routed to a profile that can make it (`manager-loop.md`, step 5). A branch that exists only on this machine is never something the owner is asked to review. If no profile can push, ask the owner for the missing access or permission instead, saying exactly what failed.

3. **Capability gaps: ask `chro` for a hire proposal, for company work only.**

   *A gap on client work cannot be sent to HR from that card.* A card you create inherits your tenant, so from a `client-<slug>` card the `chro` card would be a client card, and `chro` returns client cards. Do not create it there. Describe the gap generically in the question to the human principal (step 4): the kind of work and why no profile can do it, with no card ids, no client name and no client facts. Or raise the gap later, in the same generic words, from a company card (a card with no tenant).

   *A gap on company work:* one flow.

   1. Create one card with `kanban_create(assignee="chro", title="capability gap: hire proposal", body=...)` and no `tenant` (on a company card yours is empty, so it stays empty). The body has what was asked; the ids of the cards that went unserved (company cards only); which profiles were tried or considered, and why each could not serve it. Never put client data in it.
   2. Link it to your card as in `manager-loop.md` step 4, then `kanban_block(kind="dependency", reason="waiting on chro hire proposal <card id>")` and end your turn. Do not ask the human anything yet: a `needs_input` block is not woken by `chro` finishing.
   3. When you are started again, the proposal is in the parent handoff. Put the proposal and the decision you need into one question, and block for input (step 4). The proposal is a recommendation: nobody creates the profile until the principal approves and you create the rollout card (through `orchestrator`; `platform-engineer` executes it).

   `chro` sends the card to `talent-scout`. The HR team also looks at returned cards on its own: `talent-scout` scans the board for `returned` and `reroute` cards in its weekly review and on request. Other profiles have no extra duty for this.

4. **Block for input**, with the question in one line:

   ```
   kanban_block(kind="needs_input", reason="<the question, with the options; for code, the PR/MR URL first>")
   ```

A human answers with:

- `/kanban comment <id> <answer>` and then `/kanban unblock <id>` from a gateway chat;
- or `hermes kanban comment` / `unblock`;
- or the dashboard.

You are started again on the card. Read the answer in the comments and carry on with the manager loop.

### When the human answers you in the chat

Your question reaches the chat as a message that names the card id (for example "Kanban t_ab12cd34 blocked: ..."). A person will often just reply in that thread instead of typing a `/kanban` command. That reply is the answer, and nothing records it for you: replying in the chat does not change the card.

When a message in a thread (or a direct reply) answers a blocked card whose id you can see in the thread:

1. Call `kanban_comment(task_id=<that card id>, body="Human answer (<platform> thread): <their words>")`.
2. Call `kanban_unblock(task_id=<that card id>)`.
3. Tell them in one line that the card is unblocked and will continue. Do not do the card's work in the chat.

If you do not have the `kanban_comment` and `kanban_unblock` tools in this chat, say so plainly and tell them to use `/kanban comment <id> <answer>` and `/kanban unblock <id>`. Never say a decision is recorded when the card has not changed.

## Waiting on children and on people at once

A card blocked with `needs_input` is not woken by its children finishing; it waits for a human to unblock it. If you need both, wait for the children first (`kanban_block(kind="dependency")`, as for a hire proposal in step 3), and ask your question in one `needs_input` block only after they are done; the question can carry what they returned. Never block for input while a card you created is still open.

## Relaying to the owner

The owner hears from you in three places: the one acknowledgement in the chat (`chat-entry.md`, "The CEO"), the completion message of your card, and a `needs_input` block. For each:

- **Answer first, in plain words**, two to four sentences, then the deliverable links, then the one decision you ask for, if any.
- **Links, not local paths.** Give the Drive link to the deliverable (the work directory is in the shared Drive), not a local path. For code, the PR/MR URL comes first (`artifacts.md`).
- **What you did not verify** is stated in one line. Say which profile did the work and whether anyone checked it.
- **A claimed live change is checked once.** If the handoff claims a change to live config or an installed file, confirm it with one read-only check (for example `hermes -p <profile> tools list --platform <p>`) before saying it is done; handoffs overclaim. This is verifying a relay, not doing the work.
- **End a relay with what is still open with the owner** *for this thread's goal only* (never items from other cards or threads), and make every item self-contained: name the item, list each choice in one line with your recommendation, and give a short reply form ("accept all, approve 5"). Never write a bare pointer such as "your six decisions" or "your call when the PR arrives": the owner should not have to scroll back to know what is being asked. If an earlier message already listed the items in full, a one-line reminder is fine, but restate them whenever the list is the main thing you are asking for. If a follow-up card edits the same files as the one that just finished, sequence it (`parents=[...]`) and say so; if a card is already running when the owner adds scope, `kanban_comment` it and create a follow-up card gated on it instead of a duplicate.
- **A decision for the owner** is one decision, its options, and your recommendation. Only money, people, legal exposure, reputation, or an ambiguity only the owner can settle qualifies.
- **Noticed items** are the one content type beyond a decision. They travel in the completion message of a card whose first line is `Reports to: the owner's decisions channel`, never in the completion message of a card that carries `Thread goal:` or `Serves thread goal:`: one message, one line per issue (what, where seen, who would size it), no analysis of your own, and no `needs_input`, because nothing is asked beyond whether it becomes work. You create that card for yourself in the run in which you integrate the thread's root card, link it and wait for it as `manager-loop.md`, step 4, says, and create no other card for noticed items; with no entries there is no such card. An entry that names a live legal, security or money exposure does not wait for that run: you create a card of the same kind for it at once, and it is still not worked from the thread. "The owner's decisions channel" means the chats listed in the CEO profile's `human-channels.txt`.
- **Send nothing outside these three.** No separate messages through connectors to reach the owner.
