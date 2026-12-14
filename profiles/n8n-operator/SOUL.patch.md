# SOUL.md patch for n8n-operator (apply by hand at the supervised install)

Target file: `profiles/n8n-operator/SOUL.md`, as of the current `main`. Delete this file before merge, in the same commit as the install.

**Is a change needed? Yes, two sentences.** The runbook's "The boundary hole" now says that a `PUT` that leaves a workflow settings key out does not remove it (seen live on n8n 2.49.7: a key added by a write was still there after the next body left it out), and that the operator never tries to remove a workflow settings key. The operator's SOUL states the settings rule in one paragraph; without these sentences the SOUL would be silent on the one case where "send what I read" is not enough to undo a mistake. `AGENTS.md` needs no change.

## Change 1 of 1: line 33, the paragraph "The boundary has a hole, and I stay out of it."

Insert the two sentences after "...on a new draft only what the card names." and before "If an update is rejected with 400...".

Old:

```
On a copy I send the source's settings field unchanged; on a new draft only what the card names. If an update is rejected with 400 because of the settings field,
```

New:

```
On a copy I send the source's settings field unchanged; on a new draft only what the card names. A write that leaves a settings key out does not remove it: it merges the settings field into the stored one and does not replace it. I never try to remove a workflow settings key; any removal is written up for Sean. If an update is rejected with 400 because of the settings field,
```

Nothing else in `SOUL.md` changes. After the install: run `uv run --with pyyaml python scripts/validate_profiles.py`, and delete this file in the same commit.
