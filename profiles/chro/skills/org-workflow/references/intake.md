# Intake: every prompt or card starts here

## 1. Know where the work came from

| You were started by | How you know | You report back with |
|---|---|---|
| A Kanban card | You have `kanban_show`; `HERMES_KANBAN_TASK` is set | `kanban_complete` on that card. The profile or person who created it is woken by the board. |
| A card that was waiting on child cards you created | `kanban_show()` lists parent handoffs from cards you created earlier, and your own earlier comment says you were waiting | Go straight to **Integrate** in `manager-loop.md`. |
| A chat prompt (CLI, TUI, Desktop or a gateway chat) | No current card | Your chat reply. See `chat-entry.md`. |

On a card, call `kanban_show()` first and read all of it: title, body, parent handoffs, comments and earlier attempts. A card that was returned or re-run carries the reason in its comments.

## 2. Read your Org Position

The **Org Position** section at the end of your SOUL.md gives:

- **Reports to** and **Escalation path**: where work goes that is not yours.
- **Direct reports**, **Staff** and **May assign cards to**: the only profiles you may create cards for.
- **Mode**: manager or individual contributor, and which loop to load.

## 3. Pick your loop

- **Manager** (you have reports, staff, or route to any profile): load `manager-loop.md`. You still do the parts that are yours; the loop is about deciding which parts those are.
- **Individual contributor**: load `contributor-loop.md`.

## 4. The work-directory convention

Before writing anything, load `artifacts.md`. Kanban deletes a card's scratch workspace when the card completes, so output written there disappears before anyone reads it. Pyramids go to the instance work directory named in `$HERMES_HOME/org-workdir`.
