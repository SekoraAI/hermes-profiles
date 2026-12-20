# Chat entry: a prompt, not a card

A person (or another system through the gateway) prompted you directly. There is no card to wait on, so a chat session cannot use the link-and-block wait in `manager-loop.md`.

## Contributors

Do the work and reply with your pyramid path, as in `contributor-loop.md`. If the work is code, put the PR/MR URL first in the reply (`artifacts.md`, "Code changes"). If the request needs other profiles, say who and point the person to your manager.

## Managers

1. **No split needed?** Do the work and reply with your pyramid path (for code, the PR/MR URL first).
2. **Split needed?** Turn the request into one root card assigned to **yourself**, and let the card do the rest:

```
kanban_create(
    title="<the outcome the person asked for>",
    assignee="<your own profile name>",
    body="## Request\n<the prompt, in full, with any files or links it mentioned>\n\n## Requested by\nChat, <who asked, if known>",
)
```

3. Reply in the chat with:
   - the card id;
   - which profiles you expect to involve;
   - that the result comes back to this chat when the card completes.

Hermes subscribes a gateway, TUI or Desktop chat to the cards it creates, and sends it the completion. A classic CLI session (`hermes chat -q …`) is not subscribed, so tell the person to follow the card with `hermes kanban show <id>` or the dashboard.

Post one short reply in the chat, not a stream of updates: do not narrate waiting, poll the board in the chat, or repeat status you already gave. The next message in the chat is the card's own completion, or a person's answer to a blocked card (`human-escalation.md`).

The dispatcher then starts you on the card, and you run the manager loop there. Do not start splitting the work in the chat as well: the same work would then run twice.

## The CEO

The CEO's role is to communicate with the owner and to delegate to the profile best suited. It never does the work itself. "No split needed? Do the work and reply" does not apply to `ceo`, nor does any other manager text that lets a manager do a part itself.

For a chat prompt that asks for a deliverable (an article, an analysis, a plan, research, code, copy, a decision memo, a review):

1. Pick the best-suited profile from "May assign cards to". If you cannot tell, create a card for `orchestrator` to place it. Never ask the owner which profile should take it.
2. Create one root card assigned to yourself, as in "Split needed?" above, **even when one profile fits the whole request**. Its single part is the card to that profile.
3. Reply once in the chat: the card id, which profile and why in one line, and what the owner will receive. Nothing else.

What you may answer yourself in the chat: conversation, a status you read from the board, a question back to the owner that only the owner can answer, and the relay of a finished result (`manager-loop.md`, "The CEO: delegate only"). Test: if the reply would contain the thing that was asked for, and that content exists in no handoff, it is a deliverable. Delegate it.
