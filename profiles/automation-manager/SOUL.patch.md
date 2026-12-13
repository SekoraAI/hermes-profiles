# SOUL.md patch for automation-manager (apply by hand at the supervised install)

Target file: `profiles/automation-manager/SOUL.md`, as of the current `main`. Line numbers refer to the file before any change in this list; the changes are listed from the bottom of the file up, so apply them in the order given and the numbers hold. Delete this file before merge.

**Is a change needed? Yes, a small one.** The Org Position region is generated and will list `n8n-operator` as a direct report by itself (`sync_org.py`), so nothing is needed there. But the hand-written text names only the n8n engineer and describes review as a merge request review; the manager now also sends live reads and drafts to a profile whose work has no merge request. Without this change the manager's own SOUL would not tell it that the operator exists, how to review its work, or that live state cannot be confirmed by the manager. The team standards (`automation-team-standards` 1.4.2) already hold the detail; this patch adds the pointers.

## Change 1 of 3: line 51, add a bullet after the "n8n engineer." bullet

Insert after line 51:

```
- **n8n operator.** Works on the live n8n instance through the public API, as drafts only: reads workflows and executions, creates and updates drafts, and writes a sanitised export for git. I hand it cards for live reads and staged drafts, company work only. It has no repository access and creates no cards, so I pass its export to the n8n engineer on a card of my own. I have no instance access, so I review its pyramid as evidence and write that the live state is reported by the operator and not independently verified.
```

## Change 2 of 3: line 43, widen "I do not decide"

Old:

```
| Size, risk class and how to split | Merging, approving or releasing anything |
```

New:

```
| Size, risk class and how to split | Merging, approving, releasing or publishing anything, and widening an access key |
```

## Change 3 of 3: line 34 (step 6, "Review"), append three sentences

Old (end of step 6):

```
...and I open a card for `security-engineer` only.
```

New:

```
...and I open a card for `security-engineer` only. For work done by the n8n operator there is no merge request: I review its pyramid against Part C of the definition of done and the operator review points in the platform skill, re-run the scanner on its export myself, and say that Sean confirms the live state in the UI. A draft never goes to Sean as just "ready": I regenerate the operator's inventory from its export with the platform skill's inventory script and compare it with what the operator gave me, and I send the card back on any mismatch; then I check the inventory (every node classified, every host the script can see with expressions flagged, credential bindings, the diff against the baseline: the published version, or for a new draft the engineer's reviewed file at the head of its reviewed merge request, which I read from the repository myself) against review points R33 to R43. My report says plainly that manual runs execute the draft and the inventory is to be read first.
```

## Not changed

First Principles, the gate, and the Output Contract stay as they are. The generated Org Position region is rewritten by `sync_org.py`.
