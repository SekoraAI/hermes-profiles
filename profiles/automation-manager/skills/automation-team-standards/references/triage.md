# Triage

Triage turns a request that passed intake into a routed plan. **Size decides how the work is split. Risk decides how closely it is reviewed and who must be consulted.** They are independent: a small change can be high risk.

## Size classes

| Class | Looks like | Handling |
|---|---|---|
| **S** | One deliverable on one platform, touching one or two systems, one acceptance test | One card to one specialist |
| **M** | One platform, a few related deliverables or three or four systems | One card if a single merge request can hold it and be reviewed in one sitting; otherwise split |
| **L** | More than one platform, a new integration with an unfamiliar system, or work that needs more than one merge request to review | Split. The manager owns the plan and the order |

## Risk classes

Take the highest class any single item reaches.

| Class | Any of | Review depth |
|---|---|---|
| **Low** | Internal data only; reads, or writes only to a test target; easy to switch off | Standard `mr-review-checklist.md` |
| **Medium** | Writes to a production system Sekora owns; sends messages to people outside Sekora; handles personal data; runs on a schedule unattended; **any card to a live-access profile** (it writes drafts to the production instance and may read executions that hold personal data) | Standard checklist plus a second pass on error handling, idempotency and rollback. For a live-access card, the evidence review in `live-draft-flow.md` |
| **High** | Client data or a client's systems (tenant `client-<slug>`); moves money; deletes or overwrites data that cannot be restored; a publicly reachable endpoint **that is unauthenticated or carries client data** (an authenticated endpoint that carries neither is not High on that ground alone); credentials with broad scope | Medium depth plus `security-engineer` input before the card is sent, a `security-engineer` pass on the final diff before the verdict, and `clo` input for the first client build (`client-tenant-rule.md`) |

When unsure between two classes, take the higher one.

## When to split

Split when any of these is true:

- the work needs more than one merge request to review properly;
- parts can be built and checked separately, or by different specialists;
- one part is High risk and the rest is not: isolate the risky part so it gets the deeper review without slowing the rest;
- a later part depends on a decision an earlier part will reveal (use `parents` between the cards).

Each resulting card passes intake on its own. Write any decision two cards share into both card bodies.

## Choosing the platform

First decide whether automation is the right answer, then choose on the manager's card, with the reason, in this order:

0. **Is automation needed?** Does an existing feature, a small script or a bought service cover it? If so say so; the request may end here.
1. The platform the requester or the existing system already uses, when that is a real constraint.
2. A platform the team has a specialist for.
3. Fit: triggers, integrations, volumes and who will operate it.
4. **Technology radar ring** of the platform: Adopt or Trial proceeds; Assess or Hold goes to `cto`.
5. **Rough running cost and who pays** (hosting, AI keys, Sean's review and live-test time counted).

Record the decision in one line (choice, reason, ring, cost owner) on the card and in the root pyramid L2, so a later reader can find it.

If the right platform has no specialist on the team, do not improvise and do not hand it to a specialist of another platform. Escalate to `cto`: the team needs a new profile or an exception.

## When to return a card

| Situation | Who returns | To |
|---|---|---|
| Intake incomplete and the card cannot be repaired by the receiver | Specialist | Automation manager, naming the missing intake numbers |
| The task cannot be finished within the specialist's access boundary (for example it needs a live run to build at all, or a publish, run, delete or credential change from the live specialist) | Specialist | Automation manager, saying exactly what access it needs |
| Not automation work, or a platform the specialist does not cover | Specialist | Automation manager |
| Request is not automation work, or no one on the team can build it | Manager | `cto`, with `metadata.status` `reroute` |
| Review failed twice on the same finding | Manager | `cto`, with both reviews attached |

A returned card says why and what is needed. It is completed (`returned`), not left blocked.

### A task that cannot be built git-only

When a specialist returns a card because the task needs a live run, an instance, a credential value or a live inspection, the manager chooses one of these, in this order:

| Option | When |
|---|---|
| (a) Get the missing information from Sean as a captured, sanitised artifact on the card | A sample payload, node parameters or a redacted export is enough. Client material only on a `client-<slug>` card |
| (b) Split off a manual live part that Sean performs, and build the rest git-only | The live part is a short, well-defined step (import, publish, one run) |
| (c) For n8n: a card to the `n8n-operator` (`live-draft-flow.md`) | The missing piece is something the operator may read or stage: a workflow's current definition, an execution's status or redacted node error, a draft copy for Sean to look at. Company work only, intake items O1 to O8. Its output is a sanitised export that the `n8n-engineer` commits, never a payload |
| (d) Report not done and `reroute` to `cto` | The need is outside the operator's boundary (publish, run, delete, credentials, a client's instance, a platform without a live specialist) and Sean will not do it manually |

Option (c) is never a way to run, publish or test a workflow: the operator cannot, so the live result still comes from Sean (option (b)).

### A request that is only live

A request that needs no new build, such as "why did workflow X fail last night" or "show me what changed on workflow Y", goes straight to the `n8n-operator`, read only. Risk is Medium at least (`live-draft-flow.md`). A fix that follows goes to the `n8n-engineer` as a normal card, with the operator's finding as input.

## When to escalate, and to whom

| Trigger | Escalate to | What to send |
|---|---|---|
| Two requests compete for the team; the platform has no specialist; an exception to these standards is wanted; scope or deadline cannot be met | `cto` | The decision needed, the options, a recommendation |
| First build for a client; a client contract or licence question; terms of a third-party service the automation depends on; legal basis for processing personal data | `clo` (manager's card only) | The question, the client slug, what is blocked |
| A secret may have been exposed; the scope of a credential is unclear or too broad; a public endpoint; doubt about whether data is personal or client data; any High risk card before it is sent | `security-engineer` (manager's card only) | The design or diff, the data classes, the question |

Escalate before the card goes to the specialist, not after the merge request exists, whenever the answer could change the design.
