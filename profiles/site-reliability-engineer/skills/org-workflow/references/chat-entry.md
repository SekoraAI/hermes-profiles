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
