# Intake Checklist

A request is ready to build only when every item below is stated or explicitly marked "not applicable, because ...". The manager runs this checklist on the request before any card for a specialist is created. A specialist runs it again on the card it receives, because a card is the only context it has.

## The checklist

| # | Item | What a good answer looks like |
|---|---|---|
| 1 | **Goal** | One sentence: what changes in the world when this works. Not "build a workflow". |
| 2 | **Trigger** | What starts it: a schedule, an event in a named system, a manual start, a call from another automation. How often, in what shape. |
| 3 | **Systems and owners** | Every system read or written, and who owns each (Sean, a named person, a client). Owner decides who can grant access and who is told when it fails. |
| 4 | **Data classes** | For each data flow: public, internal, personal data, client data, financial, or credentials. Say plainly if any is personal data or belongs to a client. |
| 5 | **Credentials** | Which credentials the automation needs, by name or id as they exist in the target system, and who holds them. The build never needs the value (see `secrets-rule.md`). |
| 6 | **Environments** | Where it runs and where it is tried first (for example a test target and a production target), and which one this card covers. |
| 7 | **Failure handling** | What counts as failure, what happens to the data in flight, who is alerted, how, and who may retry or stop it. |
| 8 | **Volumes and rate limits** | Expected items per run and runs per day, peak, and the limits of each external system touched. |
| 9 | **Acceptance test** | A check a person can run and see pass or fail: given this input, this result appears here. Say which part can be checked without running the automation, and which part needs a live run. |
| 10 | **Tenant** | The card's tenant: none (Sekora's own work) or `client-<slug>`. If any data class in item 4 belongs to a client, the tenant must be `client-<slug>` (`client-tenant-rule.md`). |
| 11 | **Platform and version** | The platform and, for the manager's card, why it was chosen (`triage.md`). Item 11 is decided in triage, so it is completed after triage and before the card is sent. For a platform whose parameters depend on a version (n8n), the target platform version too, or "unknown" and who can supply it: node and step shapes depend on a version a git-only specialist cannot look up. |
| 12 | **Done means** | Which items of `definition-of-done.md` need more than the default (for example a runbook, a staged rollout). |
| 13 | **Who operates it after merge** | The person or organisation that imports, publishes and watches it, and who is told when it fails. Decides who performs the "For Sean" steps and the live checks. |
| 14 | **Run cost and hosting** | Where it runs, who pays hosting and any AI keys, and a rough running cost. For client work the client pays. |
| 15 | **Repository and path** | The repository, the target path inside it if the repository says so, and whether it is the first change to it. |
| 16 | **Priority or deadline** | When it is needed and what it is competing with. |

**A card for the live-access profile** (`n8n-operator`) adds items O1 to O8 from `live-draft-flow.md`: instance and version, the workflow, mode (read only, new draft, change as a copy or in place), executions needed, the source of the change, the git follow-up, what Sean does after, and credentials by name. In item 13, "operator" always means the person who runs the instance, never the profile.

## What to do with gaps

On a card there is no way to ask a question and wait. In chat, ask directly. On a card, the manager asks the requester through its own channel before creating the specialist's card; a specialist **returns** the card (`metadata.status` `returned`) with the missing numbers in `needs`.

| Gap | Manager | Specialist |
|---|---|---|
| Missing item the requester can supply | Get it from the requester (one message); do not create the card yet | Return the card to the manager, naming the missing numbers in `needs` |
| Item that is truly unknown (for example volumes) | Record an assumption and say so on the card, or ask | Build to the stated assumption; list it under "assumptions" in the pyramid |
| Item 4 or 5 unclear, or personal data suspected | Stop and ask `security-engineer` (see `triage.md`) | Stop; return the card |
| Item 10 missing or inconsistent with item 4 | Stop. Do not create the card (`client-tenant-rule.md`) | Stop; return the card |

Never fill a gap by guessing a credential, a system or a data class.

## Card template for a specialist

The manager's card body is self-contained: the specialist cannot see the request, the manager's notes or sibling cards.

```
## Request
<the goal, item 1, in one paragraph>

## Context
<who asked, why, links or absolute paths to inputs; the repository and its path>

## Intake
Trigger: ...
Systems and owners: ...
Data classes: ... (client or personal data: yes/no)
Credentials (names or ids only, never values): ...
Environments: ...
Failure handling and alerts: ...
Volumes and rate limits: ...
Acceptance test: ... (offline part / live part)
Tenant: none | client-<slug>
Platform: ... (reason; target version: ...)
Operator after merge: ...
Run cost and hosting: ...
Priority or deadline: ...

## Decisions already made
<scope boundaries, naming, version bump size, anything two cards depend on>

## Standards
automation-team-standards 1.4.1. Read the repository's README, AGENTS and CONTRIBUTING first.
Merge request only. Do not merge or approve. List what is untested.

## Output
Root card: <root card id>. An artifact pyramid in <absolute work dir>/<root card id>/<your own card id>/
Complete with the absolute path to 00-index.md in the summary and in metadata.pyramid.
If this is not your work, complete with metadata.status "returned" and say why.

## Sent by
<profile>, card <card id>
```

## Worked example: a request that fails intake

Request: "Make a workflow that sends me the new leads every morning."

Checklist result: goal is clear in part (a daily lead summary), but items 2 (what time, in which time zone), 3 (which system holds "leads", who owns it), 4 (do leads include personal data: almost certainly yes), 5 (which credential reads the lead system), 7 (who is told when the morning send fails) and 9 (what "correct" looks like) are missing. Item 10 is unknown: if the leads belong to a client, this work needs a `client-<slug>` card.

The manager asks the requester for items 2, 3, 4, 5, 7, 9 and 10 in one message and creates no card until they are answered.
