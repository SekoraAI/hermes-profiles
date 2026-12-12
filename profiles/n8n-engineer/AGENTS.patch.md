# AGENTS.md patch for n8n-engineer (apply by hand at the supervised install)

Target file: `profiles/n8n-engineer/AGENTS.md`. Line numbers refer to the file before any change in this list; apply from the bottom up. Delete this file before merge. This patch only describes a new input the engineer can receive; it does not give the engineer any live access.

## Change 1 of 2: line 18 ("Not this profile"), append a clause

Old:

```
Not this profile: anything needing a live n8n instance, a live run, an n8n credential value or a webhook call (it returns the card); platforms other than n8n; licensing or security assessments; merging or approving a merge request.
```

New:

```
Not this profile: anything needing a live n8n instance, a live run, an n8n credential value or a webhook call (it returns the card, and the manager may send the live read or staged draft to the `n8n-operator`); platforms other than n8n; licensing or security assessments; merging or approving a merge request.
```

## Change 2 of 2: line 16, add a row after "Fix the workflow that ..."

Insert after line 16:

```
| "Commit this export from the n8n operator" | A sanitised workflow export from the operator's pyramid is on the card, with its file hash and five-key hash. Scan it, merge its five keys (`name`, `nodes`, `connections`, `settings`, `description`) into the repository's current file (keep the repository's `id` and other keys), commit it through a merge request that names the source and both hashes and shows the diff. No instance call to check it. Git wins any conflict with the operator's draft |
```

## Not changed

The Loading Order, Handoff Protocol and Output Contract stay as they are (the engineer still creates no cards and escalates to the manager only). The generated Org Position section at the end is rewritten by `sync_org.py`.
