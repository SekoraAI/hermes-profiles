# Health Scoring and Risk

How to build a customer health score that predicts something, apply it to an account, and act when it turns.

## Inputs

Choose 5–8 inputs. Each must be measurable for most accounts and plausibly linked to renewal or churn.

| Category | Input | Measure | Typical weight |
|----------|-------|---------|----------------|
| Adoption | Usage breadth and depth vs plan | % of target active users; core workflow use | 25–30% |
| Outcome | Progress on success plan outcomes | On track / behind / no measure | 15–20% |
| Relationship | Sponsor engagement, number of active contacts | Last sponsor contact (days); contacts at sponsor level | 15–20% |
| Support | Ticket volume trend, open high-severity issues, escalations | Count, age, trend vs 90-day average | 10–15% |
| Sentiment | NPS/CSAT, tone of recent conversations | Latest score; CSM judgment, with reason | 10–15% |
| Commercial | Payment status, contraction requests, procurement noise | On time / late; any downgrade talk | 5–10% |

Services engagements: replace usage with delivery health (milestones on time, deliverables accepted first time, change requests) and add utilization of contracted hours.

## Building the Score

1. **Score each input 0–100** with explicit bands (write them down):

   | Input | 100 | 70 | 40 | 0 |
   |-------|-----|----|----|---|
   | Active users vs target | ≥ 90% | 70–89% | 40–69% | < 40% |
   | Days since sponsor contact | ≤ 30 | 31–60 | 61–90 | > 90 |
   | Open Sev 1–2 issues | 0 | — | 1 | ≥ 2 or any > 14 days |
   | Latest NPS response | 9–10 | 7–8 | 5–6 | 0–4 |

2. **Weight and sum** to a 0–100 total.
3. **Set thresholds:** green ≥ 75, yellow 50–74, red < 50 (starting point; tune them).
4. **Add overrides.** Some events make an account red regardless of score: sponsor or champion leaves, notice of non-renewal, acquisition of the customer, unresolved Sev 1 > 7 days, a competitor evaluation confirmed.
5. **Keep a CSM judgment field** with a required one-line reason. If the CSM overrides the score often, the score is wrong.

## Validating the Score

A health score is a hypothesis. Test it against history before trusting it; hand the analysis to `data-scientist` when there is enough data.

- Back-test: score accounts as of 6 months before their renewal date; compare to what happened.
- Check: what share of churned accounts were red or yellow 90+ days out? If under ~70%, the inputs miss something.
- Check: what share of red accounts renewed anyway? A high share means thresholds are too tight or an input is noise.
- Drop inputs that do not separate renewals from churn. Fewer, better inputs beat a long list.
- Re-validate every 6–12 months, or after a pricing or product change.

## Early-Warning Signals

Act on these even if the score has not moved yet.

| Signal | Why it matters |
|--------|---------------|
| Champion or sponsor leaves, changes role, or goes quiet | Most common single cause of churn in B2B |
| Usage drop > 20% over 4 weeks without a seasonal reason | Workflow moved elsewhere |
| Meetings declined or delegated down | Priority has dropped |
| New executive or reorganization at the customer | Every vendor gets re-evaluated |
| Requests for data export, contract copy, or termination terms | Preparing to leave |
| Repeat escalations on the same issue | Trust is wearing out |
| Budget freeze, layoffs, M&A news | Commercial risk independent of value |
| Survey detractor score with a specific complaint | Explicit dissatisfaction on record |

## Risk Playbooks

| Risk type | First 2 weeks | If not improving in 30 days |
|-----------|---------------|------------------------------|
| Low adoption | Diagnose cause (see adoption reference); rollout plan with champion | Sponsor meeting; reset success plan |
| Sponsor lost | Ask champion for intro to replacement; prepare value summary for the new person | Executive-to-executive outreach from our side |
| Product gap | Confirm gap; workaround; evidence to product with revenue at stake | Honest roadmap position; decide whether the account is winnable |
| Support / quality | Own the open issues list with dates; weekly update | Escalate internally; executive apology and plan |
| Commercial / budget | Understand the constraint; quantify value delivered | Bring in `account-executive` and `cro` on options (term, scope, timing) |
| Competitor evaluation | Learn criteria and timeline; value review | Joint plan with `account-executive`; executive involvement |

## Save Plan Template

```markdown
# Save Plan: <Customer>   Status: Red   Opened: YYYY-MM-DD

**ARR / contract value at risk:** <amount>   **Renewal date:** YYYY-MM-DD
**Root cause (evidence):** <one paragraph, linked to dossiers>
**What the customer needs to see to stay:** <in their words if possible>

| # | Action | Owner | Due | Status |
|---|--------|-------|-----|--------|

**Internal help needed:** <from whom, by when>
**Exit criteria:** <what returns this account to yellow/green>
**Walk-away line:** <when we stop investing; agreed with cro>
**Review:** weekly until exit criteria met
```

Rules: one owner for the save plan (the CSM), weekly review, and an explicit walk-away line. Not every account can be saved; the plan should say when to stop. Report red accounts and save plans to `cro`, who owns the book-level retention picture.

## Pitfalls

- **Score built from what is easy to measure** instead of what predicts churn.
- **Green until it is red.** Without trend and override rules, scores lag reality.
- **Health score shown to the customer.** It is an internal tool; share outcomes, not scores.
- **Save plans without customer input.** Ask them what would change their mind.
- **Treating every red account equally.** Prioritize by value at risk and winnability.
