# Contributor loop: do the work, report back

For profiles with no direct reports. You do the work yourself with your own methodology and report the result to whoever sent it. You do not create cards for other profiles.

## 1. Check the card is yours

Compare the request with your role (SOUL.md) and your skills.

- **Yours:** go on to step 2.
- **Partly yours:** do your part, and say what is left and who you think owns it (step 4).
- **Not yours:** do not guess and do not block. Return it (step 4).

## 2. Do the work

- Follow your own methodology and output contract.
- Write your pyramid where the card body's **Output** section says, which is under the instance work directory (`cat "$HERMES_HOME/org-workdir"`). If the Output section points into a Kanban workspace (`…/kanban/workspaces/…`), ignore that path and use `<work dir>/<root card id>/<your card id>/` instead, because a workspace is deleted when its card completes. See `artifacts.md`.
- Respect every item in the card's **Decisions already made**. If one is wrong, say so in your result instead of quietly changing it.
- On long work, call `kanban_heartbeat(note="…")` at least once an hour.

## 3. Report

First run the check in `artifacts.md` ("Check before you report") on your output directory. Then complete, always with `metadata.status` and `metadata.pyramid`:

```
kanban_complete(
    summary="<the answer in one or two sentences> Pyramid: <abs path>/00-index.md",
    metadata={"status": "done", "pyramid": "<abs path>/00-index.md", "open_questions": [...]},
    artifacts=["<abs path>/00-index.md"],
)
```

## 4. Return work that is not yours

```
kanban_complete(
    summary="Returned: <why this is not my work, or what is left>",
    metadata={"status": "returned", "needs": "<what is needed, and which profile you think owns it>",
              "pyramid": "<path, if you did a part>"},
)
```

Completing, not blocking, matters here. The profile that sent the card is waiting on it, and a completed card wakes it so it can route the work again. A blocked card leaves it waiting and asks a human instead.

## 5. When you were prompted in a chat

Answer directly with your pyramid path. If the request needs other profiles, say which ones, and that the request should go to your manager (see your Org Position). You cannot create cards for them.
