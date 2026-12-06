# Artifacts: where to write so handoff paths stay valid

Every handoff passes the absolute path to a pyramid's `00-index.md`. That path must still exist when the next profile reads it, which may be hours later and after your card has completed.

## Where: the instance work directory, never the card workspace

Kanban gives each card a workspace (`$HERMES_KANBAN_WORKSPACE`). By default that is a scratch directory, **deleted when the card completes**. Use it for temporary files only.

Write every pyramid under the instance work directory. The installer writes its absolute path into `$HERMES_HOME/org-workdir`:

```sh
work=$(cat "$HERMES_HOME/org-workdir" 2>/dev/null || echo "$HERMES_HOME/work")
```

| You are working on | Write the pyramid to |
|---|---|
| A card | `$work/<root card id>/<your card id>/` |
| A chat prompt (no card) | `$work/chat/<yyyy-mm-dd>-<short slug>/` |

The **root card** is the first card in the chain: the one a person or a chat created.

- A card from another profile names it in the body's **Output** section.
- If you are the root (no "Sent by" section and no parent), use your own card id.
- When you create cards, pass the root id on in their **Output** section.

Create the directory first (`mkdir -p`).

## What to pass on

- In `summary`: one or two sentences of answer, then `Pyramid: <abs path>/00-index.md`.
- In `metadata.pyramid`: the same absolute path.
- In `artifacts`: `00-index.md`, plus any file (chart, PDF, spreadsheet) a person should get with the completion message.

## Reading other profiles' output

A child's pyramid path comes from its handoff (`kanban_show` → parent handoffs → summary or metadata). Read `00-index.md` and the L1 summary first, and go deeper only when the request needs it. Never copy a child's files into your pyramid; link to them as sources.
