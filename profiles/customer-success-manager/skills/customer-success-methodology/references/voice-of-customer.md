# Voice of the Customer

How to turn what customers say into evidence that product and leadership can act on, follow up surveys so they change something, and learn from customers who leave.

The `product-manager` owns prioritization. The CSM's job is to bring clean, quantified evidence, then report the decision back to the customer.

## Feature Request Intake

Capture requests as problems, not solutions. Customers propose solutions; the problem underneath is what product needs.

```markdown
# Request: <short problem statement>
**Customer(s):** <account(s)>   **Segment / tier:** <>   **Date:** YYYY-MM-DD
**Problem (their words):** "<quote>"
**Job they are trying to do:** <>
**Current workaround and cost:** <time, manual steps, other tools>
**Impact if unsolved:** blocks adoption / renewal risk / expansion blocker / nice to have
**Revenue linked:** <ARR at risk or in expansion, if any>
**Their proposed solution (for reference):** <>
**Evidence:** <ticket ids, call notes, usage data — linked>
```

Rules:
- One problem per request. Split compound asks.
- Search for an existing request first and add the account to it; counts matter.
- Never promise delivery or a date. Say "I've logged it with the problem and your impact; I'll tell you what product decides."

## Aggregating for Product

Bring themes, not one-off asks. Monthly or quarterly:

| Theme (problem) | # accounts | ARR represented | Impact mix (block / risk / expand / nice) | Representative quotes | Workaround |
|-----------------|-----------|-----------------|-------------------------------------------|----------------------|------------|

- Rank by revenue impact and breadth, but show both; one large account and twenty small ones are different stories.
- Separate **bugs** (route through support) from **gaps** (product decisions).
- Mark which requests are tied to a renewal date.
- Hand over as evidence for `product-manager`'s own prioritization. Do not pre-score features; that is product's call.

## Closing the Loop on Requests

| Product decision | What to tell the customer |
|------------------|---------------------------|
| Building, with a date | What, roughly when, and invitation to beta if available |
| Building, no date | "It's planned; I'll update you when there's a date" |
| Not now | Honest answer, the reason if shareable, and the best workaround |
| Won't build | Direct no, and an alternative (workaround, integration, partner) |

A clear no keeps more trust than a vague maybe that never arrives.

## NPS and CSAT Follow-Up

| Survey | Measures | Use |
|--------|----------|-----|
| NPS (0–10, relationship) | Likelihood to recommend | Relationship health; trend per account and segment |
| CSAT (1–5, transactional) | Satisfaction with a specific interaction | Support tickets, onboarding, deliverables |

Follow-up rules:

| Response | Within | Action |
|----------|--------|--------|
| Detractor (0–6) or CSAT 1–2 | 2 business days | Personal outreach by CSM; understand, fix or explain; health-score input |
| Passive (7–8) or CSAT 3 | 1 week | Ask what would make it a 9 or 10 |
| Promoter (9–10) or CSAT 4–5 | 2 weeks | Thank; ask about reference, case study or review where appropriate |
| Non-response from a key contact | Next touchpoint | Ask directly; silence from a sponsor is a signal |

- Read the comment before the score. A 7 with a specific complaint matters more than a silent 3.
- Small samples: for an account with 3 responses, report verbatims, not a score.
- Log every follow-up and its outcome. A survey nobody follows up teaches customers not to answer.
- Services engagements: run CSAT at each phase gate and NPS at engagement end and 6 months after.

## Churn Analysis

Every lost account gets a churn record within two weeks.

```markdown
# Churn Record: <Customer>
**Date:** YYYY-MM-DD   **Value lost:** <>   **Tenure:** <months>
**Stated reason (customer):** <>
**Primary root cause (our assessment):** <one category>
**Contributing causes:** <>
**Health history:** <score over the last 12 months; when it turned>
**Warning signals and when we saw them:** <>
**What we did:** <save plan actions>
**What would have changed the outcome:** <>
**Where they went:** <competitor / in-house / nothing / unknown>
**Win-back potential:** High / Medium / Low — <why>
```

Root cause categories (pick one primary):

| Category | Examples |
|----------|----------|
| Value not achieved | Outcomes missed, never adopted |
| Product gap | Missing capability, competitor better fit |
| Quality / reliability | Outages, bugs, support experience |
| Relationship | Sponsor lost, single-threaded |
| Commercial | Price, budget cut, consolidation |
| Business change | Acquired, out of business, strategy shift |
| Bad fit at sale | Wrong segment or use case from the start |

The stated reason is usually price or budget. Look for what made the product easy to cut. "Bad fit at sale" findings go back to `account-executive` and `cro`.

Quarterly, roll records up: churn by root cause, by segment, by tenure, and by how early the health score caught it. Hand the dataset to `data-scientist` for anything beyond counts.

## Win-Back

- Wait until the reason for leaving could have changed (new capability, new leadership, end of competitor's first term).
- Lead with what is different, tied to their stated reason.
- Target the person who championed you, or the person who felt the pain after you left.
- Track win-back attempts and results in the churn record. New deals go to `account-executive`.

## Exit Interview Questions

1. What were you hoping to achieve when you bought?
2. Where did it fall short, and when did you first notice?
3. What would have had to be true for you to stay?
4. What are you using instead, and what does it do better?
5. Is there anything we could do to work together again later?

## Pitfalls

- **Request counting without revenue context.** Twenty asks from trial users are not twenty from top accounts.
- **Advocacy instead of evidence.** "Customers really want this" persuades nobody; numbers and quotes do.
- **Promising features to save a renewal.** Unless product has committed, this creates the next escalation.
- **Accepting "price" as the churn reason.** It is almost always value relative to price.
- **No follow-up on detractors.** The survey's value is the conversation after it.
