# Capacity and Compensation

Capacity planning answers: how many sellers and customer success managers do we need, when, and where? Quotas, territories and comp plans then turn that capacity into individual targets and incentives. The order matters: capacity first, then quota, then comp.

## Seller Capacity Model

```
Productive capacity (period) = Σ over reps (Ramped quota × Ramp factor × Attainment assumption)

Ramped reps needed = New business target / (Ramped productivity per rep)
Hires needed       = Ramped reps needed − Current ramped reps − Ramping reps' effective capacity + Expected attrition
```

| Input | How to Set It | Source |
|-------|---------------|--------|
| Ramped productivity | Median bookings of fully ramped reps over the last 4 periods (not the top performer) | CRM history |
| Ramp schedule | Months to full productivity, from tenure cohorts | CRM + hire dates |
| Attainment assumption | Historical median attainment (often 60–80% of quota) | Comp records |
| Attrition | Annual rep turnover rate; assume backfills ramp from zero | HR data via CHRO |
| Hiring lead time | Months from requisition to start | Recruiting data |

Example ramp schedule (replace with your own):

| Months Since Start | Productivity vs. Ramped |
|--------------------|-------------------------|
| 1–2 | 0% |
| 3 | 25% |
| 4–5 | 50% |
| 6 | 75% |
| 7+ | 100% |

**Timing rule:** a rep hired this quarter contributes little until two quarters out. Hiring plans for next year's target must start this year.

**Support ratios** (check they scale with reps):

| Role | Typical Ratio to Reps |
|------|-----------------------|
| Front-line manager | 1 : 6–8 |
| Sales development (if used) | 1 : 2–4 |
| Solutions / pre-sales | 1 : 3–6 (complex sales) |
| Revenue operations | 1 : 15–25 |

## Customer Success Capacity Model

Size by book of business and by account count; whichever constrains first wins.

```
CSMs needed = max( Recurring revenue under management / Revenue per CSM,
                   Accounts / Accounts per CSM )
```

| Segment | Coverage | Indicative Accounts per CSM | Indicative Revenue per CSM |
|---------|----------|-----------------------------|-----------------------------|
| Enterprise | Named, high-touch | 5–15 | Highest |
| Mid-market | Named or pooled | 25–75 | Mid |
| SMB / long tail | Pooled, digital-led | 100s+ | Lowest per account |

Calibrate ratios from workload: count recurring activities per account (reviews, check-ins, escalations, renewals) × time each, against available hours.

## Territories and Segmentation

Good territories give each rep a fair chance at quota and give every account an owner.

1. **Score accounts** by potential (whitespace estimate, fit, propensity to buy).
2. **Group by segment** (see revenue-architecture.md); each segment has its own motion and quota.
3. **Balance** territories on total potential and workload (account count, travel, existing customers), not on account count alone.
4. **Assign named accounts** for enterprise; use geographic or round-robin rules for velocity segments.
5. **Write rules of engagement**: who owns a new account in a known parent's family, what happens when a rep leaves, how inbound is routed.
6. **Freeze** territories for the plan period; change mid-period only for documented exceptions.

Balance check: the spread between the highest and lowest territory potential within a segment should be small enough that quota can be set at a similar share of potential for each rep.

## Quota Setting

Quotas are set from both directions and reconciled.

| Direction | Method |
|-----------|--------|
| Top-down | Company bookings target × over-assignment factor, split by segment |
| Bottom-up | Ramped productivity × ramp factor per rep, adjusted for territory potential |

```
Sum of rep quotas = Target × Over-assignment (typically 1.1–1.25)
```

Over-assignment covers attrition, ramp shortfalls and uneven attainment. Too much (above ~1.3) means the plan relies on outperformance.

**Quota health checks:**

| Metric | Healthy Signal |
|--------|----------------|
| % of ramped reps at or above quota | Roughly 50–70% |
| Attainment distribution | Bell-shaped, not bimodal |
| Quota as share of territory potential | Similar across reps in a segment |
| Quota to on-target earnings ratio | Consistent within a role; checked by cfo for cost of sale |

If fewer than ~40% of ramped reps hit quota, the quota or the territories are wrong, not the whole team.

## Compensation Plan Design

Comp plans are designed by the CRO, costed and approved with the CFO, and checked against market and pay equity with the CHRO.

### Design Steps

1. **State the behavior** the plan must drive this period (e.g. new logos, multi-year, a new product, retention).
2. **Set on-target earnings (OTE)** and the pay mix by role.
3. **Pick measures**: no more than three per plan. More dilutes focus.
4. **Set the payout curve**: thresholds, accelerators, decelerators, caps (if any).
5. **Model the cost** at several attainment distributions with the CFO.
6. **Write the rules**: crediting, splits, clawbacks, timing, disputes.
7. **Test with edge cases** before rollout (huge deal, split deal, rep leaves mid-period, deal cancelled).

### Pay Mix by Role (indicative)

| Role | Base : Variable | Main Measure |
|------|-----------------|--------------|
| Account executive (new business) | 50:50 – 60:40 | New bookings (ACV or first-year value) |
| Account manager (expansion) | 60:40 – 70:30 | Expansion bookings, NRR |
| Customer success manager | 75:25 – 90:10 | GRR / renewal rate, plus adoption or expansion sourced |
| Sales development | 60:40 – 70:30 | Qualified meetings or pipeline accepted |
| Sales manager | 60:40 – 70:30 | Team bookings |

### Payout Mechanics

| Element | Purpose | Guidance |
|---------|---------|----------|
| Threshold | No payout below minimum performance | Often 40–50% of quota |
| Base rate | Commission rate to 100% | OTE variable / quota |
| Accelerators | Reward over-performance | 1.5–2x rate above 100%; tiered |
| Decelerators | Reduce payout on outlier windfalls | Only for documented reasons |
| Caps | Limit cost | Avoid; they stop effort once hit |
| SPIFFs | Short-term push | Time-boxed, small, rare |
| Clawback | Protect against early churn or non-payment | Define window (e.g. customer cancels within first months) |

### Crediting Rules to Write Down

- What counts as a booking (signature, payment, go-live) and when credit is paid
- Multi-year deals: first-year value only, or a defined uplift
- Split deals between reps or between AE and CSM on expansion
- Services and one-time fees: excluded, reduced rate or separate measure
- Discounted deals: credit on net value; consider a rate reduction past a discount threshold
- Partner-sourced and inbound vs. outbound: same rate or different

## Outputs

- [ ] Capacity model with ramp, attrition and hiring timeline
- [ ] CSM coverage model by segment
- [ ] Territory plan with balance check and rules of engagement
- [ ] Quota sheet with over-assignment factor and health checks
- [ ] Comp plan per role with modeled cost at several attainment levels (with cfo)
- [ ] Edge-case test results and crediting rules

## Pitfalls

| Pitfall | Fix |
|---------|-----|
| Quota from target only | Reconcile against bottom-up capacity |
| Hiring to the plan without ramp | Model ramp and lead time; hire earlier |
| Five measures in one plan | Three max; one primary |
| Paying AE and CSM fully for the same expansion | Define source vs. close credit explicitly |
| Changing comp mid-period | Only with clear notice; it destroys trust |
| No clawback on early churn | Reps sell to poor-fit customers |
