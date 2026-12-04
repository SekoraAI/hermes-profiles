# Pipeline Management

Pipeline is the inventory of future revenue. Managing it means defining what counts, knowing how much is needed, and knowing how fast and how reliably it converts. A pipeline that isn't defined by evidence is just a list of hopes.

## Stage Definitions and Exit Criteria

Every stage is defined by **buyer-verifiable evidence**. A deal exits a stage only when all exit criteria are met. Seller activity ("sent proposal") is never an exit criterion on its own.

Generic B2B stage model (adapt names, keep the evidence):

| Stage | Purpose | Exit Criteria (all required) | Default Probability |
|-------|---------|------------------------------|---------------------|
| 0. Sales-accepted | Seller agrees it's worth working | Matches ideal customer profile; contact reached; meeting held | Not in pipeline |
| 1. Discovery | Understand the problem | Problem stated by buyer in their words; impact quantified or estimated; current alternative known | 10% |
| 2. Qualified | Confirm a real opportunity | Budget source identified; decision process and date known; economic buyer identified; compelling event or reason to act now | 20% |
| 3. Solution / evaluation | Prove fit | Requirements confirmed; demo/pilot/workshop done; success criteria agreed with buyer | 40% |
| 4. Proposal | Agree on commercial shape | Proposal delivered **and reviewed with** the decision maker; pricing within approved bands or exception requested | 60% |
| 5. Negotiation / commit | Close terms | Verbal selection; legal and procurement path known and started; signature date agreed by buyer | 80% |
| Closed-won | Booked | Signed order form / contract in hand | 100% |
| Closed-lost | Learn | Loss reason coded; competitor recorded | 0% |

Calibrate default probabilities against your own historical stage-to-close rates every two quarters. Generic percentages are placeholders.

### Qualification Frameworks

Use one, consistently. Mixing frameworks across the team destroys comparability.

| Framework | Elements | Fits |
|-----------|----------|------|
| BANT | Budget, Authority, Need, Timeline | Transactional, short cycles |
| MEDDIC / MEDDPICC | Metrics, Economic buyer, Decision criteria, Decision process, (Paper process), Identify pain, Champion, (Competition) | Complex, multi-stakeholder deals |
| Problem–impact–urgency | Is there a problem, what does it cost, why now | Services and consultative sales |

## Coverage Ratios

Coverage = open pipeline expected to close in the period / remaining target for the period.

```
Required coverage = 1 / Historical win rate (by value, for pipeline of that age and stage)
```

| Win Rate (by value) | Required Coverage |
|---------------------|-------------------|
| 50% | 2.0x |
| 33% | 3.0x |
| 25% | 4.0x |
| 20% | 5.0x |

Rules:
- Measure coverage **at the start of the period** and at fixed points (e.g. week 4, week 8). Coverage at week 11 of a quarter tells you nothing you can act on.
- Use stage-weighted coverage when early-stage pipeline dominates; raw coverage overstates it.
- Track coverage for **next** period too. Next quarter's problem is visible now.
- Coverage by rep and segment, not just total. A healthy total can hide reps with none.

## Pipeline Generation Targets

Work backwards from the bookings target.

```
Pipeline needed      = New business target / Win rate
Pipeline per month   = Pipeline needed / Months of lead time available
Opportunities needed = Pipeline needed / Average deal size
Meetings needed      = Opportunities needed / (Meeting → opportunity rate)
```

Split the pipeline target by source so each owner knows their number:

| Source | Owner | Typical Share (varies widely) |
|--------|-------|------------------------------|
| Marketing-sourced (inbound) | cmo | Set jointly with cmo |
| Seller-sourced (outbound) | AEs | Set by CRO |
| Customer success-sourced (expansion) | CSMs | Set by CRO |
| Partner-sourced | Partner owner | Set by CRO |

The sourcing split is agreed with the CMO each planning cycle. The CRO owns the total.

## Conversion and Velocity

### Funnel Conversion

Track stage-to-stage conversion by count and by value, per segment, per source.

| Metric | Formula | What It Tells You |
|--------|---------|-------------------|
| Stage conversion | Deals exiting stage N to N+1 / Deals entering stage N | Where deals die |
| Win rate (count) | Won / (Won + Lost) | Sales effectiveness on volume |
| Win rate (value) | Won value / (Won + Lost value) | Effectiveness on big deals |
| Stage age | Days in current stage | Stalls; compare to median |
| Slip rate | Deals whose close date moved out / Deals forecast to close | Forecast discipline |

### Sales Velocity

```
Velocity ($/day) = (Qualified opportunities × Win rate × Average deal size) / Sales cycle length (days)
```

Four levers; improving any one raises velocity. Diagnose which one moved before acting:

| Lever Down | Likely Causes | First Check |
|------------|---------------|-------------|
| Opportunities | Lead flow, outbound effort, qualification too strict | Pipeline created by source vs. target |
| Win rate | Competition, poor fit leads, weak discovery | Loss reasons, stage where losses occur |
| Deal size | Discounting, smaller segment mix, unbundling | Discount depth, mix by segment |
| Cycle length (up) | More stakeholders, procurement, no urgency | Stage age by stage, compelling event rate |

## Pipeline Hygiene Rules

- Every open opportunity has a next step with a date in the future.
- Close dates in the past are not allowed; they are updated or the deal is closed-lost.
- Deals older than 2× median cycle length are reviewed and justified or closed.
- Amount reflects the current proposal, not the hoped-for number.
- Stage changes require the exit criteria fields to be filled in.
- Closed-lost requires a reason code and, where known, the competitor.

## Pipeline Review Cadence

| Review | Frequency | Focus | Not For |
|--------|-----------|-------|---------|
| Rep 1:1 deal review | Weekly | Next steps, exit criteria, risks on top deals | Forecast roll-up |
| Team pipeline review | Weekly or biweekly | Coverage, creation vs. target, stalled deals | Individual coaching |
| Pipeline generation review (with cmo) | Monthly | Sourced pipeline vs. target, lead quality feedback | Blame |
| Win/loss review | Quarterly | Patterns in wins and losses, feed to cpo and cmo | Single-deal post-mortems |

## Pitfalls

| Pitfall | Symptom | Fix |
|---------|---------|-----|
| Activity-based stages | Stage 4 full, win rate low | Rewrite exits as buyer evidence |
| Happy ears | Many deals at 60%+ with no economic buyer | Require economic buyer field to exit Qualified |
| Coverage theater | 4x coverage, quarter missed | Weight by stage and age; purge stale deals |
| Sandbagging | Deals appear at stage 5 the week they close | Track average stage at first entry; coach |
| Single-threaded deals | Champion leaves, deal dies | Require 2+ engaged contacts before Proposal |
