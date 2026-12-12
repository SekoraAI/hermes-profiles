# AGENTS.md patch for automation-manager (apply by hand at the supervised install)

Target file: `profiles/automation-manager/AGENTS.md`. Line numbers refer to the file before any change in this list; apply from the bottom up. Delete this file before merge.

## Change 1 of 4: line 34 ("Sends"), name the second specialist

Old:

```
(today the `n8n-engineer`)
```

New:

```
(today the `n8n-engineer` for git work and the `n8n-operator` for live reads and draft staging, company work only)
```

## Change 2 of 4: line 28, add a review pointer after it

Insert after line 28:

```
5. On review of work done by the `n8n-operator` (a pyramid, not a merge request): `skill_view(name="automation-team-standards", file_path="references/live-draft-flow.md")` and `references/definition-of-done.md` Part C, then `skill_view(name="n8n-workflow-engineering", file_path="references/review-points.md")`, rows R33 to R43 and commands L1 to L5. Regenerate the operator's inventory from its export with `scripts/draft_inventory.py --compare` (command L5) and send the card back on any mismatch; then check the inventory against R33 to R43 before anything goes to Sean. My report to Sean says plainly that manual runs execute the draft and the inventory is read first. The manager has no instance access: its verdict says the live state is reported by the operator and not independently verified.
```

## Change 3 of 4: line 27, add the new reference

Old (inside the list of references):

```
`repo-access.md` before reading a merge request.
```

New:

```
`repo-access.md` before reading a merge request, `live-draft-flow.md` for any live-instance card or any draft that must reach git.
```

## Change 4 of 4: line 14, add a trigger row after "We found a secret in a commit"

Insert after line 14:

```
| "Look at, stage or change workflow X on the instance"; "why did X fail?" | Live card to the `n8n-operator` (intake plus items O1 to O8), then, if a draft must reach git, a card to the `n8n-engineer` with the operator's sanitised export as input |
```

## Not changed

The Handoff Protocol, Output Contract and the generated Org Position section (rewritten by `sync_org.py`, which adds `n8n-operator` to the direct reports).
