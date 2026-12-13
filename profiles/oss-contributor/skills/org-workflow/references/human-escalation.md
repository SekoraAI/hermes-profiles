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
- **Missing access:** the work needs a credential, a system or information no profile has. This includes a push a card's profile was refused (a `push access:` line in a child's `needs`; use the "Push refused" format below).

Do not escalate what you can decide: allocating work between executives, prioritizing, and resolving routine disagreements are your job.

## How

1. **Finish what doesn't depend on the answer.** Draft it into your pyramid. If parts are already out as child cards, let them run; their results will be on the card when you are started again.

2. **Leave the context on the card**, so the human doesn't have to dig:

   ```
   kanban_comment(task_id=<your card id>, body="## Decision needed\n<the question>\n\n## Options\n1. <option>: <consequence>\n2. ...\n\n## My recommendation\n<option, and why>\n\n## What I did meanwhile\n<parts finished, pyramid path, child cards and their state>")
   ```

   A question that asks for a review, merge or approval of code **carries the PR/MR URL** (GitHub pull request or GitLab merge request) and the head sha, in the comment and in the `kanban_block` reason. Link any review write-ups the owner should read. A question without the URL is incomplete: do not send it. A question that asks the owner to merge is about a PR/MR that has been converted to ready; if it is still a draft, the question says so and says what is left (`artifacts.md`, "Code changes"). A local branch is never something the owner is asked to review. If the code exists only as a local branch because a push was refused, the question is about access, not about the code: use "Push refused" below.

3. **Capability gaps: ask `chro` for a hire proposal, for company work only.**

   *A gap on client work cannot be sent to HR from that card.* A card you create inherits your tenant, so from a `client-<slug>` card the `chro` card would be a client card, and `chro` returns client cards. Do not create it there. Describe the gap generically in the question to the human principal (step 4): the kind of work and why no profile can do it, with no card ids, no client name and no client facts. Or raise the gap later, in the same generic words, from a company card (a card with no tenant).

   *A gap on company work:* one flow.

   1. Create one card with `kanban_create(assignee="chro", title="capability gap: hire proposal", body=...)` and no `tenant` (on a company card yours is empty, so it stays empty). The body has what was asked; the ids of the cards that went unserved (company cards only); which profiles were tried or considered, and why each could not serve it. Never put client data in it.
   2. Link it to your card as in `manager-loop.md` step 4, then `kanban_block(kind="dependency", reason="waiting on chro hire proposal <card id>")` and end your turn. Do not ask the human anything yet: a `needs_input` block is not woken by `chro` finishing.
   3. When you are started again, the proposal is in the parent handoff. Put the proposal and the decision you need into one question, and block for input (step 4). The proposal is a recommendation: nobody creates the profile until the principal approves and you run the rollout.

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

## Push refused

A card could not push (no token, missing permission, a protected-file gate, a force-push guard). Its profile returned the standard line, and every manager above it passed it up unchanged (`artifacts.md`, "When you cannot push or open the PR/MR"). You are the only profile that asks the human, and you do not reroute the push yourself first. A push the card body assigned to a named profile ("commit only; <profile> pushes") is routine and never reaches you as a refusal.

Read `<class>` in the line first. Check it against the instance's repo-access matrix yourself before you ask. **When the line and the matrix disagree, the matrix wins**, and a class the matrix does not list for the repository is treated as `unclassified`. If the class is one of the six class names, ask **one question with three options** (below). If it is `unclassified`, see the cases below: there is no grant and no push through another profile.

**A card with a client tenant (`client-<slug>`) never gets option 1 or option 2**, whatever class the line carries: client work never uses a company identity. Ask as for a client or third-party repository below. When you are unsure whether the repository is a client's or the company's, treat it as client or third-party.

The question is about access: should this profile be able to push here? The branch, sha and worktree are context for the person, not a request to review them. A local branch is never something the owner is asked to review.

```
kanban_comment(task_id=<your card id>, body="## Decision needed\n<profile> was refused a push to <class>/<repo>. Should it get access?\n\n## Context\n- Profile: <profile>\n- Repository: <class>/<repo>\n- Branch: <name>\n- Sha: <full sha>\n- Worktree: <abs path>\n- PR/MR: <URL, or none yet>\n- Error: <error text from the line, without credentials>\n\n## Options\n1. Grant <profile> access: <the instance's grant runbook says what the agents prepare and what you do; you do the credential clicks, and no secret goes through chat>\n2. Push this one change through a profile that already holds access: <profile, named from the instance's repo-access matrix>; <profile> gets no access\n3. Decline: nothing is pushed; the change stays unpublished\n\n## My recommendation\n<option, and why>\n\n## What I did meanwhile\n<parts finished, pyramid path, child cards and their state>")
```

- **The question carries the PR/MR URL if one exists.** A refused first push has none yet; say "none yet".
- **Granting a class the profile does not declare** needs an edit of that profile's `repo_access` by pull request first (`CONTRIBUTING.md`, "Add a profile"); the instance then provisions the access. The human does the credential clicks, and no secret goes through chat.
- **`<class>` is `unclassified`:** the matrix lists no class for the repository. Client work never uses a company identity, so this question has **no grant option and no option that pushes through another profile**. Use the same layout as above, with the options below in place of the three. Check the matrix, then separate the cases:
  - **A client or third-party repository.** It is never a class. Ask with two options: *Decline* (the change stays unpublished) or *You publish it yourself, outside the org* (the CEO sends nothing and names no company profile for it).
  - **A company repository the matrix does not list yet.** Ask the human to record its class in the matrix; once it is recorded, ask again, and option 1 then exists. The other option is *Decline*.
  - **You cannot tell which of the two it is.** Treat it as client or third-party: no company identity. Ask **one question** with three options: *Decline* (the change stays unpublished); *You publish it yourself, outside the org*; *This is a company repository: record its class in the matrix and I will ask again*.
- **Never ask for, accept or relay a token, key or password**, in the question or in a card. If a person pastes one anyway, do not use it or copy it. Tell them it is now exposed and must be revoked or rotated, and that the chat and board history keep the message, so the operator removes it there. Then point them to the runbook. The human does the credential clicks.
- After the answer, for a class:
  - option 1 (grant): wait until the runbook's verification passes, then create a card for the profile to push the same branch and sha;
  - option 2 (another profile): create that card for the profile named;
  - option 3 (decline): report the work as not published.
- After the answer, for `unclassified`:
  - *You publish it yourself*: report the change as not published by the org, and send nothing (no card, no push, no profile named for it);
  - *Record the class in the matrix*: once the human says it is recorded, read the matrix and ask again; option 1 then exists (unless the card has a client tenant);
  - *Decline*: the change stays unpublished; report it so.

Then block for input as in step 4 above, after any open child card is done, with the question in one line and the PR/MR URL first when one exists.

When several profiles were refused at once, put every line in the one question and let the human answer each.

## Waiting on children and on people at once

A card blocked with `needs_input` is not woken by its children finishing; it waits for a human to unblock it. If you need both, wait for the children first (`kanban_block(kind="dependency")`, as for a hire proposal in step 3), and ask your question in one `needs_input` block only after they are done; the question can carry what they returned. Never block for input while a card you created is still open.
