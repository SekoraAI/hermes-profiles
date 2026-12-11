# Human escalation (CEO only)

You report to the human principal: the people who run this Hermes instance. They are part of the process whenever a decision is theirs, or when the org cannot tell who should do the work.

## How people see your cards

The instance subscribes its human channels (the chats listed in `$HERMES_HOME/human-channels.txt`) to every card you are assigned, as you start it. You do not need to subscribe anything. Those chats get:

- your card's completion message;
- any block on it.

So a `needs_input` block is how you ask people a question. If `human-channels.txt` is missing or empty, nobody is notified; the question still shows on the board and in the dashboard. Say so in your block reason.

## When to escalate

- **No clear owner:** none of your direct reports or staff is a reasonable owner for the work (or for a part a report sent back with `status: "reroute"`), and the orchestrator cannot place it either (or the orchestrator reported that no profile fits). This is a **capability gap**, and it also goes to `chro` as a hire proposal (step 3 under *How*). A reroute whose `metadata.needs` starts with `capability gap:` is that report.
- **Principal's decision:** the request is ambiguous in a way only the requester can settle, commits money, people, legal exposure or reputation beyond what you were given, or the executives disagree and the trade-off is a value judgment.
- **Missing access:** the work needs a credential, a system or information no profile has.

Do not escalate what you can decide: allocating work between executives, prioritizing, and resolving routine disagreements are your job.

## How

1. **Finish what doesn't depend on the answer.** Draft it into your pyramid. If parts are already out as child cards, let them run; their results will be on the card when you are started again.

2. **Leave the context on the card**, so the human doesn't have to dig:

   ```
   kanban_comment(task_id=<your card id>, body="## Decision needed\n<the question>\n\n## Options\n1. <option>: <consequence>\n2. ...\n\n## My recommendation\n<option, and why>\n\n## What I did meanwhile\n<parts finished, pyramid path, child cards and their state>")
   ```

3. **Capability gaps only: ask `chro` for a hire proposal.** Create one card with `kanban_create(assignee="chro", title="capability gap: hire proposal", body=...)` and no `tenant`. The body has:

   - what was asked;
   - the ids of the cards that went unserved (ids only);
   - which profiles were tried or considered, and why each could not serve it;
   - the tenant, if any.

   Never put client data in this card. If the unserved work belongs to a `client-<slug>` tenant, describe the gap generically and cite no client facts: HR does not work client-tenant cards. `chro` sends the card to `talent-scout`. The proposal is a recommendation for the human principal: nobody creates the profile until the principal approves and you run the rollout. Link the card to yours as in `manager-loop.md` step 4, because the handoff check refuses a block while a card you created is not linked, and say in your question that a proposal is coming.

   The HR team also looks at returned cards on its own: `talent-scout` scans the board for `returned` and `reroute` cards in its weekly review and on request. Other profiles have no extra duty for this.

4. **Block for input**, with the question in one line:

   ```
   kanban_block(kind="needs_input", reason="<the question, with the options>")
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

A card blocked with `needs_input` is not woken by its children finishing; it waits for a human to unblock it. If you need both, block for input only after your children are done, or make the question part of your final report instead.
