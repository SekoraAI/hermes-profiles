# Onboarding and Success Plans

How to take a customer from signed contract to first measurable value, and write the plan that the rest of the relationship is measured against.

## The Sales-to-CS Handoff

Onboarding fails most often before kickoff, because what was sold never reached the people delivering it. Do not accept an account without these answers. If the account executive cannot answer, that is a finding: record it as a risk.

| Question | Why it matters |
|----------|----------------|
| What business outcome did the customer buy? In their words. | The success plan is built on this. "They bought the product" is not an answer. |
| How will they measure it? Baseline today? | Without a baseline there is no value review later. |
| Who signed, who sponsors, who will use it? | Three different people, usually. All go on the stakeholder map. |
| What was promised beyond the contract? (timelines, features, integrations, people) | Unwritten promises become escalations. |
| What alternatives did they consider, and why us? | Tells you what they will compare you against. |
| Known risks: politics, budget, competing projects, a skeptical team? | So you do not discover them in week 6. |
| Contract facts: term, renewal date, seats/usage limits, services hours, notice period | Sets the renewal runway from day one. |

Record the handoff as an L3 dossier. Hold a 30-minute internal handoff call; the account executive introduces the CSM to the sponsor before kickoff.

## Kickoff

**Goal:** agree the outcome, the plan to get there, and who does what. Not a product demo.

Agenda (60–90 minutes):

1. Introductions and roles (both sides)
2. Their words: what success looks like in 90 days and at renewal
3. Confirm the success measures and baseline
4. Walk the milestone plan; adjust dates with them
5. Customer-side commitments: data, access, people, decisions
6. Communication cadence and escalation path
7. Risks and open questions
8. Next steps with owners and dates

Send the written recap within 24 hours. The recap is the first version of the success plan.

## Success Plan Template

```markdown
# Success Plan: <Customer>

**Last updated:** YYYY-MM-DD   **Renewal / engagement end:** YYYY-MM-DD

## Outcomes
| # | Outcome (customer's words) | Measure | Baseline | Target | By when |
|---|----------------------------|---------|----------|--------|---------|
| 1 | | | | | |

## Milestones
| Milestone | Definition of done | Owner (us / them) | Target date | Status |
|-----------|--------------------|-------------------|-------------|--------|

## Stakeholders
(see stakeholder map)

## Customer commitments
- Data / access / people / decisions they owe, with dates

## Risks
| Risk | Likelihood | Impact | Mitigation | Owner |

## Cadence
- Working session: weekly during onboarding
- Sponsor check-in: monthly
- Business review: quarterly or at milestone
```

Rules:
- Two or three outcomes. More than that and none get attention.
- Every outcome has a number and a date. "Improve efficiency" fails; "cut month-end close from 8 days to 5 by end of Q2" passes.
- The customer reviews and agrees it. A success plan they have not seen is a forecast, not a plan.

## Time-to-Value Milestones

Define value stages and measure days from contract signature to each.

| Stage | SaaS example | Services example |
|-------|--------------|------------------|
| Access | Tenant live, SSO configured, admins trained | Team staffed, access granted, kickoff held |
| First value | First real workflow run on production data | First deliverable accepted |
| Adopted | Target user group active weekly | Customer team using the deliverable in their process |
| Outcome | Success measure moves against baseline | Engagement objective met and signed off |

Set a target day count per stage by segment (e.g. first value in 30 days for mid-market). Track actuals per account. An account that misses first value by more than 50% of target is a health-score input, not just a delay.

## Stakeholder Map

| Name / role | Influence (H/M/L) | Stance (champion / supporter / neutral / skeptic / blocker) | What they care about | Our contact owner | Last contact |
|-------------|-------------------|-------------------------------------------------------------|----------------------|-------------------|--------------|

Minimum roles to fill: economic buyer, executive sponsor, day-to-day champion, admin or project lead, end-user representative, and (for services) the person who accepts deliverables. Single-threaded accounts (one real contact) are a risk; aim for at least three active contacts, one of them at sponsor level.

## Onboarding Checklist

**Before kickoff**
- [ ] Handoff questions answered and recorded
- [ ] Contract facts in the CRM (term, renewal date, entitlements)
- [ ] Sponsor introduced by the account executive
- [ ] Kickoff agenda and draft milestone plan sent

**Weeks 1–2**
- [ ] Kickoff held, recap sent within 24h
- [ ] Access / environment / team in place
- [ ] Admin or project lead trained
- [ ] Success measures and baseline confirmed in writing

**By first-value target**
- [ ] First real use on production data (or first deliverable accepted)
- [ ] Support desk path explained; customer knows how to raise a ticket and what severity means
- [ ] Help docs and onboarding guides shared (request gaps from `technical-writer`)

**Exit onboarding**
- [ ] Adoption at agreed level for two consecutive weeks
- [ ] Success plan updated with actuals
- [ ] Moved to steady-state cadence; health score active

## Pitfalls

- **Kickoff as a demo.** They already bought. Spend the time on outcomes and commitments.
- **Accepting vague outcomes.** If they cannot name a measure, propose one and get agreement. Do not leave it blank.
- **Ignoring customer-side commitments.** Most onboarding slips are the customer's missing data or people. Track them as visibly as your own.
- **Onboarding that never ends.** Define exit criteria; otherwise the account sits in onboarding for a year and nobody measures value.
- **Process design from scratch per account.** The onboarding workflow itself is owned by `coo`; run it, and send improvements back rather than forking it per customer.
