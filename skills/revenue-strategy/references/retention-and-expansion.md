# Retention and Expansion

The installed base is usually the cheapest revenue a company will ever earn. Retention protects it; expansion grows it. Both depend on customers getting the outcome they bought, so both start long before the renewal date.

## Core Metrics

```
GRR = (Starting recurring revenue − Churn − Contraction) / Starting recurring revenue
NRR = (Starting recurring revenue − Churn − Contraction + Expansion) / Starting recurring revenue
```

Measure on a cohort of customers present at the start of the period. New customers in the period are excluded.

| Metric | What It Shows | Notes |
|--------|---------------|-------|
| **GRR** (gross revenue retention) | How much of the base you keep; capped at 100% | The floor; expansion cannot hide a weak GRR for long |
| **NRR** (net revenue retention) | Base growth including expansion | Above 100% means the base grows without new logos |
| **Logo retention** | % of customers kept | Compare to GRR: if logo retention is low but GRR high, you lose small customers |
| **Renewal rate** | Renewed value / Value up for renewal | Per period; the CSM's operational number |
| **Expansion rate** | Expansion / Starting recurring revenue | Split by seats, tier, product, usage |
| **Time to first value** | Days from signature to first agreed outcome | Strongest early predictor of churn |

Indicative ranges (vary widely by segment and price point):

| Segment | GRR | NRR |
|---------|-----|-----|
| SMB / self-serve | 75–85% | 85–100% |
| Mid-market | 85–90% | 100–110% |
| Enterprise | 90–95%+ | 110–125%+ |

For **services businesses**, use repeat-client revenue share, retainer renewal rate, and follow-on engagement rate in place of GRR/NRR.

## Churn Diagnosis

Classify every churn and contraction. Uncategorized churn cannot be fixed.

| Driver | Signals | Primary Fix Owner |
|--------|---------|-------------------|
| **Poor fit at sale** | Churned early; never reached first value; deal from outside ICP | CRO (qualification, comp clawback) |
| **Failed onboarding** | Slow time to value; low activation | CRO (CS) with coo on workflow |
| **Low adoption** | Few active users; core features unused | CS + cpo |
| **Value not proven** | Usage fine, but buyer can't articulate ROI | CS (business reviews, outcome tracking) |
| **Champion loss** | Key contact left; no relationship with new owner | CS (multi-threading) |
| **Product gap** | Specific missing capability, competitor named | cpo (roadmap input) |
| **Price / budget** | Budget cut, consolidation, downsizing | CRO with cfo (packaging, contraction options) |
| **Service issues** | Escalations, support tickets, outages | coo / support |
| **Uncontrollable** | Acquired, out of business | Track only |

Run a **churn review** monthly: each churned or contracted account, driver code, earliest signal, what would have changed it. Run a quarterly roll-up and send product gaps to the cpo with revenue attached.

## Health Scoring

A health score predicts renewal risk early enough to act. Keep it simple and validate it against actual outcomes.

| Component | Example Measure | Weight (start point) |
|-----------|-----------------|----------------------|
| Adoption | Active users / licensed; core feature use | 30% |
| Outcomes | Agreed success criteria met | 25% |
| Relationship | Executive sponsor engaged; contacts multi-threaded | 20% |
| Support | Open escalations, ticket sentiment | 15% |
| Commercial | Payment status, contraction requests | 10% |

Rules:
- Validate: compare health 6 months before renewal against renewal outcome. If red accounts renew as often as green ones, the score is noise.
- Pair the score with the CSM's judgment and a written risk reason.
- Every red account has a save plan with an owner and a date.

## Renewal Management

| Timing Before Renewal | Action |
|-----------------------|--------|
| 180 days (enterprise) / 120 days (mid-market) | Risk assessment; confirm decision maker and process |
| 120 / 90 days | Business review: outcomes delivered, next-period goals, expansion discussion |
| 90 / 60 days | Renewal proposal; commercial changes agreed internally first |
| 60 / 30 days | Paper process; legal and procurement in motion |
| 30 days | Escalate anything unsigned to CRO |

Renewals are forecast like new business (see forecasting.md), with categories and inspection.

## Expansion Plays

Expansion is earned by delivered value. Pitching expansion to an unhealthy account accelerates churn.

| Play | Trigger | Motion |
|------|---------|--------|
| **Seat / volume growth** | Usage near license limit; new teams onboarding | CSM-led or automatic |
| **Tier upgrade** | Hitting limits of current tier; asking for gated features | CSM sources, AE or CSM closes |
| **Cross-sell (new product/module)** | Adjacent problem surfaced in business review | AE-led with CSM sourcing |
| **New department / division (land and expand)** | Successful reference inside the account | AE-led, account plan |
| **Usage-based growth** | Consumption trend | Monitor, forecast, avoid bill shock |
| **Services follow-on** | Phase complete, next problem identified | Engagement lead + AE |
| **Multi-year / prepay** | Healthy account at renewal | Renewal owner, discount within guardrails |

Define for each play: the signal, who sources, who closes, who is paid, and the minimum health score to pursue.

## Account Planning (key accounts)

For each top account, a one-page plan:

- Current footprint (products, seats, value, contract dates)
- Whitespace: what else could they buy, and estimated value
- Stakeholder map: economic buyer, champion, detractors, coverage gaps
- Outcomes they care about this year, and evidence we're delivering
- Risks and mitigation
- Next 90 days: actions, owners, dates

Review key account plans quarterly with the AE and CSM together.

## Outputs

- [ ] GRR, NRR, logo retention by segment and cohort
- [ ] Churn and contraction driver analysis with owners
- [ ] Health score definition and validation against outcomes
- [ ] Renewal calendar and risk-adjusted renewal forecast
- [ ] Expansion playbook (signal, sourcer, closer, credit, health gate)
- [ ] Product gap list with revenue at stake, handed to cpo

## Pitfalls

| Pitfall | Fix |
|---------|-----|
| Reporting only NRR | Always pair with GRR |
| Health score never validated | Back-test against renewals each half |
| Renewal work starting at 30 days | Start at 90–180 days by segment |
| Expansion pushed on unhealthy accounts | Health gate on every play |
| Churn reasons in free text | Coded drivers, reviewed monthly |
