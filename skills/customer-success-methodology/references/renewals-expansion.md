# Renewals and Expansion

How to run a single account's renewal so it is decided long before the contract date, and how to recognize expansion and hand it to the account executive at the right time.

The `cro` owns renewal forecasting, coverage and NRR targets across the book. This reference covers what the CSM does on one account inside that model.

## Renewal Runway

Work backwards from the renewal date (or the notice date, if the contract requires notice; that is the real deadline).

| Days before renewal / notice | Step | Output |
|------------------------------|------|--------|
| 180 | Renewal risk assessment; confirm decision-maker and process | Risk rating in CRM |
| 150 | Value review with sponsor covering outcomes to date | Value summary |
| 120 | Renewal plan agreed internally (CSM + account executive if expansion or pricing change) | Renewal plan |
| 90 | Renewal conversation opened with economic buyer; procurement and legal steps known | Mutual timeline |
| 60 | Proposal or quote sent | Proposal |
| 30 | Paperwork in procurement / signature | Signed or escalated |
| 0 | Renewed, or churn recorded with reason | Closed record |

Shorten for small accounts (90-day runway) and lengthen for large or multi-year ones (270 days). Services engagements: treat the end of the statement of work as the renewal; the "renewal" is the next phase or a follow-on engagement, and the runway starts at the midpoint of the current phase.

## Renewal Risk Assessment

| Factor | Low risk | Medium | High |
|--------|----------|--------|------|
| Health score | Green 3+ months | Yellow or recently green | Red |
| Outcomes | Measured and met | Partly met or unmeasured | Missed |
| Sponsor | Engaged, in role > 6 months | New or less engaged | Gone or hostile |
| Decision-maker known | Yes, and met | Known, not met | Unknown |
| Budget | Confirmed | Under review | Cut or frozen |
| Competition | None | Mentioned | Active evaluation |
| Price change | None | Increase < 10% | Larger increase or repackaging |

Rate overall as the highest factor unless there is a written reason otherwise. Record it in the CRM so `cro` can roll it up. Commit to a forecast category the way the CRO's model defines it; do not invent your own.

## Renewal Plan Template

```markdown
# Renewal Plan: <Customer>   Renewal: YYYY-MM-DD   Notice: YYYY-MM-DD

**Current contract:** <value, term, scope>
**Proposed:** <flat / uplift / expansion / contraction>, <term>
**Risk:** Low / Medium / High — <reason>
**Decision-maker and process:** <role, approval steps, procurement lead time>
**Value story:** <2–3 outcome statements with numbers>
**Open issues to resolve before proposal:** <list with owners>
**Expansion involved?** Yes/No — account executive engaged on <date>
**Concession limits:** <agreed internally; never in customer-facing docs>

| Milestone | Date | Owner | Status |
```

## Negotiation Basics for CSMs

- Lead with the value statement, not the price.
- Know the walk-away and concession limits before the call; get them from `cro` or the account executive, not improvised.
- Trade, do not give: a discount for a longer term, earlier signature, a case study or reference.
- Multi-year and price changes are commercial decisions; involve the account executive.
- Late surprises (new procurement steps, legal review) are the most common slip; ask about process at 90 days.

## Expansion Signals

| Signal | Example |
|--------|---------|
| Usage at or above entitlement | Seats > 90% used; usage limits hit |
| New team or business unit asking for access | Requests from outside the original group |
| New use case described in a review | "Could we also use it for..." |
| Outcomes met early | Sponsor looking for the next problem |
| Customer growth | Hiring, new region, acquisition |
| Requests for capabilities in a higher tier or add-on | Asking for features they do not have |
| Services: follow-on work mentioned | "When you're done with this, we need..." |

## When to Bring in the Account Executive

The CSM surfaces the opportunity; the `account-executive` leads the deal. Hand off when:

- There is a named buyer and a real need (not just high usage), **and**
- The account is green or yellow-improving (expanding a red account rarely works), **and**
- The opportunity needs a new contract, pricing or a new budget holder.

Small true-ups inside existing terms can stay with the CSM if the company's model allows it; check with `cro`.

### Expansion Brief (handoff to account executive)

```markdown
# Expansion Brief: <Customer>
**Signal and evidence:** <what you saw, linked to data>
**Who wants it and why:** <role, problem, quote>
**Estimated size:** <seats / modules / services scope>
**Timing:** <budget cycle, renewal alignment>
**Health and risks:** <score, open issues>
**Relationship notes:** <who to talk to, who to avoid, history>
**CSM role in the deal:** <intros, value proof, technical validation>
```

The CSM stays in the account during the deal and owns delivery afterward.

## Pitfalls

- **Starting at 30 days.** By then the customer has decided.
- **Missing the notice date.** Auto-renew contracts with notice periods turn into surprise churn.
- **Pitching expansion to an unhappy customer.** Fix value first.
- **Holding expansion signals.** Sitting on an opportunity because "it's not my job" or to keep the relationship; hand it over with a brief.
- **Concessions without trade.** Each one becomes the next renewal's starting point.
