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

- **Manager** (you have reports, staff, or route to any profile): load `manager-loop.md`. Break every request into parts first. Each part goes to the report best suited to it; you do only the parts you are best placed to do, and work no report's role covers stays with you. `ceo` does none of the work: read "The CEO: delegate only" in `manager-loop.md` as well.
- **Individual contributor**: load `contributor-loop.md`.

## 4. Create your output directory now, before any other work

Your current directory on a card is the card's scratch workspace, which Kanban **deletes when the card completes**. Anything written there with a relative path is lost, and every path you hand on breaks. So, as your first terminal command on every card (also when you are started again on a card you were waiting on):

```sh
work=$(cat "$HERMES_HOME/org-workdir") && [ -d "$work" ] && [ -w "$work" ] \
  && out="$work/<root card id>/<your card id>" && mkdir -p "$out" && echo "$out" \
  || echo "WORK DIRECTORY UNUSABLE: ${work:-no org-workdir file}"
```

If it prints `WORK DIRECTORY UNUSABLE`, do no other work. Do not write to another directory, do not create the directory somewhere else and do not edit `org-workdir` (yours or any other profile's): that file belongs to the operator, and every profile and check reads it. Return the card instead:

```
kanban_complete(
    summary="Returned: the org work directory <path> is missing or not writable.",
    metadata={"status": "returned", "needs": "an operator must fix the org work directory (<path>, <the error>)"},
)
```

In a chat, tell the person the same thing instead.

- `<your card id>` is `$HERMES_KANBAN_TASK`. `<root card id>` is the one named in the card body's **Output** section; if the card has none (a person or a chat created it), it is your own card id too. For such a root card the directory is therefore `<work dir>/<your card id>/<your card id>/`, the same id twice, and `00-index.md` goes inside the second one.
- The printed absolute path is **your output directory**. Write every file with an absolute path that starts with it, and never with a relative path.
- In chat (no card), use `$work/chat/<yyyy-mm-dd>-<short slug>` instead.

`artifacts.md` has the rest: what goes in the directory and the check to run before you report.
