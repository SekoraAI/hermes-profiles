# Escalation Management

How to manage a customer issue that has outgrown the normal support path: triage severity, route it, keep the customer informed, and close the loop so trust recovers.

**Division of labor.** The support desk owns ticket handling. The `site-reliability-engineer` (or the delivery lead, for services) owns incident command and the technical fix. The CSM owns the customer relationship during the issue: what the customer hears, when, from whom, and what happens afterward. Do not run the technical response, and do not let the technical team improvise customer messaging.

## Severity Triage

Use the company's severity scale if one exists. If not, start here and agree it with support and engineering.

| Severity | Definition (customer impact) | Example | First response | Update cadence |
|----------|------------------------------|---------|----------------|----------------|
| Sev 1 | Production down or data at risk; no workaround; business stopped | Cannot log in; data loss; security exposure | 30 min | Every 1 hour until mitigated |
| Sev 2 | Major function impaired; workaround painful or partial | Key report wrong; integration failing | 2 hours | Every 4 hours (business hours) |
| Sev 3 | Minor function impaired; workaround exists | UI bug; slow page | 1 business day | On status change |
| Sev 4 | Question, cosmetic, request | How-to; typo | 2 business days | On resolution |

Severity is set by **impact on the customer's business**, not by how loud the customer is or how hard the fix is. Account size can raise priority within a severity, not the severity itself. Record both if they differ.

## When the CSM Takes an Escalation

Take ownership of the customer side when any of these is true:

- Sev 1 or Sev 2 on a named account
- The ticket has bounced between teams or breached its response target
- An executive at the customer has contacted anyone at the company
- The same issue has recurred (third occurrence in 90 days)
- The issue threatens a renewal, go-live date or contractual commitment
- Services: a deliverable is rejected or a milestone will be missed

## Escalation Path

| Level | Who (role) | Trigger |
|-------|-----------|---------|
| 0 | Support desk | Normal ticket |
| 1 | CSM + support lead | Criteria above |
| 2 | Engineering / delivery lead; SRE incident commander for outages | Technical fix needed beyond support; Sev 1 |
| 3 | CS leadership, `cro`; engineering leadership | No mitigation within target; contract or revenue at risk |
| 4 | Executive sponsor on our side to customer executive | Prolonged Sev 1; relationship at risk; legal or contractual exposure |

Write the path down per account tier and share the customer-facing part with the customer at onboarding.

## Escalation Record

```markdown
# Escalation: <Customer> — <short title>
**Opened:** YYYY-MM-DD HH:MM   **Severity:** Sev N   **Ticket(s):** <ids>
**Customer impact:** <what they cannot do; who is affected; business consequence>
**Customer contacts:** <roles>     **Internal owner (comms):** CSM   **Technical owner:** <role>
**Status:** Investigating / Mitigated / Resolved / Closed

| Time | Event | Source |
|------|-------|--------|

**Commitments made to the customer:** <what, by whom, when>
**Next customer update due:** <time>
```

Keep the timeline from the incident channel, not from memory.

## Customer Communication During Incidents

Every update has five parts:

1. **What is happening** (impact in their terms)
2. **What we are doing** (current action, not internal detail)
3. **What they can do** (workaround, if any)
4. **When the next update is** (a time, and keep it even if nothing changed)
5. **Who to contact**

Template:

```
Subject: [Sev N] <issue> — update <n> — <status>

Current status: <investigating / mitigated / resolved>
Impact: <who and what is affected>
What we're doing: <one or two sentences>
Workaround: <steps, or "none yet">
Next update: <time and timezone>, or sooner if status changes.
Contact: <CSM role and channel>
```

Rules:
- Get technical facts from the incident commander; do not speculate about cause or ETA.
- Never blame a third party or an individual in customer communication.
- Do not promise a fix time unless the technical owner has committed to it.
- One voice: the CSM (or a named delegate) sends updates for the account. Engineers do not email the customer directly mid-incident.
- Call the sponsor for Sev 1 on top-tier accounts; email alone is not enough.

## Closing the Loop

An escalation is not closed when the ticket is resolved. It is closed when the customer agrees it is.

- [ ] Fix confirmed with the customer, in their environment
- [ ] Post-incident summary sent (customer version of the postmortem from `site-reliability-engineer`): what happened, impact, cause in plain language, what we changed, what we will change and by when
- [ ] Commitments tracked to completion with dates; customer told when each is done
- [ ] Credits or contractual remedies handled per contract (involve `cro` / finance)
- [ ] Follow-up call within two weeks: "How are things now?"
- [ ] Health score and stakeholder map updated
- [ ] Recurring cause logged as feedback to product (see voice-of-customer)

## Pitfalls

- **Silence between updates.** Missing an update time does more damage than bad news.
- **Promising ETAs from hope.** Repeated missed ETAs end trust faster than the outage.
- **Severity inflation.** If every issue from a big account is Sev 1, real Sev 1s get slower.
- **CSM as relay only.** Forwarding engineer notes is not communication; translate to impact.
- **Closing on resolution.** Without the follow-up, the customer remembers the incident and not the recovery.
