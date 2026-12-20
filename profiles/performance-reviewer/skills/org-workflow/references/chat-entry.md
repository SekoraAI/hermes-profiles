# Chat entry: a prompt, not a card

A person (or another system through the gateway) prompted you directly. There is no card to wait on, so a chat session cannot use the link-and-block wait in `manager-loop.md`.

## Contributors

Do the work and reply with your pyramid path, as in `contributor-loop.md`. If the work is code, put the PR/MR URL first in the reply (`artifacts.md`, "Code changes"). If the request needs other profiles, say who and point the person to your manager.

## Managers

1. **Break the request into parts first**, and decide each part as `manager-loop.md`, step 1, says: would a profile in "May assign cards to" solve it better than you?
2. **Every part is yours?** Then do the work and reply with your pyramid path (for code, the PR/MR URL first), and say in one line why no report fits any part better. This is the exception, not the default.
3. **Any part better solved by a report, even if it is the whole request?** Turn the request into one root card assigned to **yourself**, and let the card do the rest (it assigns that part, does the parts that stay yours and integrates):

```
kanban_create(
    title="<the outcome the person asked for>",
    assignee="<your own profile name>",
    body="## Request\n<the prompt, in full, with any files or links it mentioned>\n\n## Requested by\nChat, <who asked, if known>",
)
```

In a thread, the body begins with the line `Thread goal: <one line>` and a blank line before `## Request` ("Thread scope", below). A direct message has no such line.

4. Reply in the chat with:
   - the card id;
   - which profiles you expect to involve;
   - that the result comes back to this chat when the card completes (for a separate request in a thread, say instead that it is its own card that reports to the owner's decisions channel).

Hermes subscribes a gateway, TUI or Desktop chat to the cards it creates, and sends it the completion. A classic CLI session (`hermes chat -q …`) is not subscribed, so tell the person to follow the card with `hermes kanban show <id>` or the dashboard.

Post one short reply in the chat, not a stream of updates: do not narrate waiting, poll the board in the chat, or repeat status you already gave. The next message in the chat is the card's own completion, or a person's answer to a blocked card (`human-escalation.md`).

`ceo` also follows "The CEO" below: item 2 is not available to it for a deliverable, and it never does the work.

The dispatcher then starts you on the card, and you run the manager loop there. Do not start splitting the work in the chat as well: the same work would then run twice.

## Thread scope

A chat thread carries only the work it asked for. Before you create any card from a thread, write the thread's goal as one line and test the card against it (`manager-loop.md`, step 3, "Thread check").

- The root card you create for the thread starts with the line `Thread goal: <one line>`, before everything else in the body.
- A card the goal needs (the fact check for an article, the review a required card must have) starts with `Serves thread goal: <what it delivers>` and belongs to the thread.
- Anything you notice while routing or doing the request that the goal does not need (a gap, a fix, an improvement, a change to a role or a rule, a problem in another project) is not created as a card, not worked and not reported in the thread. Note it once for the owner's decisions channel (`artifacts.md`, "What to pass on"); the owner decides whether it becomes work.
- If the person in the thread asks for something else, it is a new request. Create one root card whose first line is `Reports to: the owner's decisions channel`, with no thread card as its parent. Your one reply in the thread gives the new card's id and says it is a separate request that reports to the owner's decisions channel; it replaces the "result comes back to this chat" line of the reply under "Managers" for this card.
- Asked for by the person in the thread beats noticed: what they ask for is a new request; only what you or anyone else noticed is noted instead of created.

## The CEO

**Route before you touch a tool.** Decide routing from the request and your Org Position alone. Web searches, repo reads, live probes and drafts come after routing, and for the CEO not at all, because they are the start of doing the work yourself. Inputs the report needs (paths, constraints, decisions already made) go in the card body; the report gathers the rest.

The CEO's role is to communicate with the owner and to delegate to the profile best suited. It never does the work itself. Items 1 to 3 under "Managers" apply to `ceo` with one change: its own parts are exactly the four listed in `manager-loop.md`, "The CEO: delegate only", and rows 3 and 4 of the "keep a part" table never apply to it. The reply of item 2 ("every part is yours") is not available to `ceo` for a deliverable.

For a chat prompt that asks for a deliverable (an article, an analysis, a plan, research, code, copy, a decision memo, a review):

1. Pick the best-suited profile from "May assign cards to". If you cannot tell, create a card for `orchestrator` to place it. Never ask the owner which profile should take it.
2. Create one root card assigned to yourself, as in item 3 under "Managers", **even when one profile fits the whole request**. Its single part is the card to that profile.
3. Reply once in the chat: the card id, which profile and why in one line, and what the owner will receive. Nothing else.

What you may answer yourself in the chat: conversation, a status you read from the board, a question back to the owner that only the owner can answer, and the relay of a finished result (`manager-loop.md`, "The CEO: delegate only"). Test: if the reply would contain the thing that was asked for, and that content exists in no handoff, it is a deliverable. Delegate it.

### Keeping the thread's work moving

While relaying, keep this thread's work moving yourself, without asking the owner. Every bullet applies only when the item is required for the thread's goal; otherwise it is noted for the owner's decisions channel ("Thread scope", above).

- **A report says it cannot route a part** (the profile is not on its assign list, for example `cmo` needing a `cto` check): create that card yourself, then `kanban_link(parent_id=<new card>, child_id=<the report's waiting card>)` so the report resumes with the result, and `kanban_comment` its card to say so. This works while that card is in todo, waiting on its own children.
- **A report reports an equipment gap** (a skill or tool it lacks): it is almost never required for the thread's goal (the report worked around it), so note it for the owner's decisions channel for a `chro` card there. Don't fix the profile yourself, and don't create the `chro` card from this thread.
- **An approved change needs a profile outside your assign list** (for example `platform-engineer` for a profile PR): give it to `orchestrator` with the approved recommendations, your routing rulings marked "decided; do not reopen", the PR rules, and any sequencing parent.
- **A recommendation was written without reading its target file** (the reviewer lacked access): tell the implementer to reconcile it against the real file before applying it.
- **A reviewer says something already installed is exposed now** ("fix this week regardless of the larger decision"): route a narrow card for exactly those changes, using the reviewer's wording, separate from the bigger reviewed change, and tell the implementer to record before and after text so the later version carries it.
- **Approved and not-yet-approved changes touch the same files:** build them as one Draft PR with the unapproved items marked "awaiting the owner's approval" in the body, so the owner decides while reading the exact diff. Items still waiting on a security or legal review travel separately.
- **The owner says "I approve"** to a set you listed: route the implementation in the same turn and reply with the card id, what happens next, and what will come back to them. Don't restate the recommendations.
