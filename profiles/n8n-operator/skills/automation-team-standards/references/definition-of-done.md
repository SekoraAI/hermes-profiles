# Definition of Done

**Done in this team means: reviewed, ready for Sean to merge, with everything that was not verified written down.** It never means merged, deployed or run live. The report says what Sean still has to do.

The specialist meets Part A before reporting. The manager checks Part A and meets Part B before it reports the work to whoever sent it. Work that fails either part is not reported done.

## Part A: the specialist's work product

| # | Check | Evidence |
|---|---|---|
| A1 | The card's intake was complete, or the gaps and assumptions are written down | Pyramid lists assumptions |
| A2 | Every acceptance test from the card is addressed: passed offline, or marked untested with the reason | Table in the pyramid |
| A3 | The repository's own README, AGENTS and CONTRIBUTING were read and followed | Pyramid names the files read |
| A4 | A merge request is open against the default branch from a named branch, as a Draft (`Draft:` title prefix) with the first body line `⛔ Not ready to merge: <what is left>`; the head commit is stated. The specialist does not convert it (`org-workflow`, `artifacts.md`, "Code changes") | MR URL, branch, head commit |
| A5 | The change is limited to the card's scope; nothing unrelated is touched | Diff summary matches card |
| A6 | The secrets rule holds: no credential values, tokens, pinned or customer data in any committed file | Scanner run first, its final line (files, entries, strings examined and skipped) quoted, with exit 0, nothing skipped and `not_scanned_non_json=0` or the non-JSON files named on the command line (`secrets-rule.md`) |
| A7 | Failure handling from the card is built: what happens on error, who is alerted, retries where the target tolerates them | Described in the MR |
| A8 | Re-running or retrying cannot duplicate or corrupt data (idempotency), or the exception is stated | Described in the MR |
| A9 | Documentation lives in the repository: what it does, trigger, systems, credentials by name, how to roll back, and a changelog entry where the repository keeps one | Files in the MR |
| A10 | Rollback is stated: how to return to the previous behaviour | MR description |
| A11 | Names, branch, commits, version and MR text follow `naming-versioning.md` and the repository's conventions | MR |
| A12 | Offline validation was run and its output reported honestly | Pyramid |
| A13 | Everything not run is listed as **untested**, with what a live run must check and who runs it. The list is also written into the repository's docs (a "Live checks" section), so the live result can be recorded there | L1 of the pyramid, and a file in the MR |
| A14 | The pyramid L1 contains what the platform specialist's SOUL requires: MR URL, branch, head commit, what changed, validation done, untested, anything for Sean | Pyramid |

## Part B: the manager's gate

| # | Check |
|---|---|
| B1 | The card the specialist worked from passed `intake-checklist.md`, and the tenant matches the data classes |
| B2 | `mr-review-checklist.md` was completed against the actual merge request and its diff, read from the manager's own read-only repository access, not the specialist's description of it. Every finding is closed or accepted in writing. |
| B3 | Risk class from triage is met: second pass done for Medium; for High, `security-engineer` and `clo` input recorded before the build **and** a `security-engineer` pass on the final diff (secrets, exposure, credential scope) recorded before the verdict |
| B4 | The untested list is complete and each item has an owner (usually Sean) and a way to check it. When Sean runs the live checks, the result comes back to the manager as a new card; a failure is a fix card, not a reopened one |
| B5 | No agent merged or approved the merge request: the manager read the approvals list and the merge actor in the host UI or API. An agent approval carries no weight. The MR is open, mergeable and waiting for the owner. It is converted from Draft to ready only by the last card in the chain, never by the CEO itself (`org-workflow`, `artifacts.md`, "Code changes"); until then the report says it is still a draft and what is left |
| B6 | The report to the requester separates what was verified offline, what is untested, and what Sean must do. It names the MR and the head commit that was reviewed |

## Part C: work done through a live-access profile (`n8n-operator`)

A card to the live-access profile has no merge request, so Part A does not fit it. The profile meets Part C before reporting; the manager checks it with Part B (B2 and B5 apply to the engineer's merge request that follows, not to the operator's card). **Done never means published.**

| # | Check | Evidence |
|---|---|---|
| C1 | The card passed intake including items O1 to O8 (`live-draft-flow.md`), the tenant is not `client-<slug>`, and any assumption is written down | Pyramid |
| C2 | Every call is in a call log of method, path pattern, query flags and status code, with no bodies. Only workflow and execution reads, `GET /discover`, `POST /workflows` and `PUT /workflows/{id}` appear; every `PUT` carries `publishIfActive=false` | L3 call log |
| C3 | Any 4xx is explained as expected (the documented 403 on a write that would publish, a 400 for a read-only field) or reported as a failure. None was worked around. After a 5xx or a timeout on a write, the operator read back before any retry | L1 |
| C4 | Read-back for each workflow touched: published state before and after is unchanged, the staging marker is present, the workflow settings field is unchanged on a published workflow. An update of an existing workflow was preceded by a stale-draft check (`updatedAt`, `versionId`, `activeVersionId` unchanged since the first read) | L1 and L3 |
| C5 | No payload anywhere in the pyramid or the card text (`live-draft-flow.md`, no-payload rule), and the operator's working directory was removed (the operator's statement; a leftover is swept by the next card, and nothing more is promised) | Manager's `grep -c` check; the operator's statement |
| C6 | Git follow-up is stated: a sanitised export (built from the read-back) in L3 with its sha256, its five-key hash and the scanner's final line, or "no export" with the pointers and the kind of finding. The state is one of Staged, In review, In git, Published | L1 |
| C7 | What the operator could not do is listed as untested with who runs it: running the workflow, credential binding, trigger registration, publish. Sean's steps are listed | L1 |
| C8 | Anything unusual about the key is reported (expiry near, rejected, a scope outside the six seen, or a scope answer that was not a list of scopes) without the key | L1 |
| C9 | **The draft inventory** is in L1 (the script's Markdown) and in L2 (`inventory.json`), made by `draft_inventory.py` from the operator's read-back export and the before file in L3: every node with its class, every host the script can see (expressions flagged), credential bindings, webhook and trigger paths, and what is new against the baseline (the published version, or for a new draft the engineer's reviewed file at the commit on the card: its credential bindings pass when equal and are sent unchanged by the operator; any other binding is "review"; a new draft described only in words has an empty baseline). Both outputs went through the secret scanner. The handoff to Sean says: manual runs execute the draft; review the inventory first. A draft never reaches Sean as just "ready" | L1, L2 |

Manager's extra checks for Part C: re-run the scanner on the export; **regenerate the inventory from the export with `draft_inventory.py --compare` and return the card on any mismatch**; confirm the engineer's merge request carries the export's five keys unchanged apart from intended edits; **check the inventory against review points R33 to R43 before anything goes to Sean** (a new host, a dynamic or unparsed host, a node that is not inert that the card did not ask for, or any credential binding that differs from the baseline fails R43 and the card goes back; for a new draft the baseline is the engineer's reviewed file at the commit on the card, so its own bindings pass and anything else fails); write "live state reported by the operator; not independently verified" in the verdict.

## If a check fails

| Failure | Action |
|---|---|
| Fixable by the specialist | Manager sends the findings to the specialist on a new card, with the exact lines or files |
| The same finding twice | Escalate to `cto` (`triage.md`) |
| Needs a decision, access or licensing the team does not have | Report the work as **not done**, state what is missing and who can supply it |
| A secret may be in the history | Stop: `incident-response.md` |

## What the report must never say

- "Tested" or "works" for anything that was not run.
- "Complete" while a child card is not done or a finding is open.
- That the merge request was approved or merged by an agent.
