# Forecasting

A revenue forecast is a commitment about what will close in a period, made by the people who own the deals and checked by the people who own the number. The goal is not optimism or caution; it is accuracy, so the CEO and CFO can make spending and hiring decisions on it.

## Forecast Categories

Categories describe the owner's judgment. Stages describe buyer evidence. Keep them separate fields; a stage 5 deal can still be best case.

| Category | Meaning | Test the Owner Must Pass |
|----------|---------|--------------------------|
| **Closed** | Signed and booked | Contract in hand |
| **Commit** | Will close this period; owner is accountable if it doesn't | "If this slips, I will be surprised and can explain exactly why" |
| **Best case** | Can close this period if named things go right | Owner can name the one or two conditions still open |
| **Pipeline** | Open, expected this period, not yet likely | Has a close date in period; not yet best case |
| **Omitted** | Not expected this period | Kept out of all roll-ups |

Roll-up the forecast call as:

```
Commit call     = Closed + Commit
Best-case call  = Closed + Commit + Best case
Range           = Commit call → Best-case call
```

The CRO calls a single number to the CEO and CFO, usually between commit and best case, and states which deals make up the difference.

## Forecast Methods

Use at least two methods and reconcile them. When they disagree, the gap is the conversation.

| Method | How | Strength | Weakness |
|--------|-----|----------|----------|
| **Judgment roll-up** | Sum of rep and manager categories | Uses deal knowledge | Bias (optimism or sandbagging) |
| **Stage-weighted** | Σ (deal value × stage probability) | Simple, mechanical | Ignores deal specifics; probabilities must be calibrated |
| **Historical conversion** | Pipeline in period at week N × historical % that closed from week N | Captures timing patterns | Needs several periods of clean history |
| **Run-rate / cohort (recurring)** | Renewals due × GRR + expansion trend | Good for base and renewals | Misses large one-off events |

### Separate Forecasts by Stream

| Stream | Primary Method | Key Input |
|--------|----------------|-----------|
| New business | Judgment roll-up checked against stage-weighted | Open opportunities |
| Expansion | Judgment roll-up for named deals + trend for usage-based | Expansion pipeline, usage data |
| Renewals | Renewals due × risk-adjusted rate per account | Health score, renewal date, CSM call |
| Services | Signed backlog scheduled by delivery + pipeline weighted | Staffing plan |

A combined forecast that hides churn inside new business growth is not acceptable.

## Forecast Accuracy

Track it. Publish it. Review it every period.

```
Forecast accuracy (%) = 1 − |Actual − Forecast| / Actual
Bias (%)              = (Forecast − Actual) / Actual      (positive = over-forecast)
```

Measure at fixed points (e.g. start of period, mid-period, two weeks out) so you can see when the forecast becomes reliable.

| Accuracy at Mid-Period | Assessment |
|------------------------|------------|
| Within ±5% | Strong |
| ±5–10% | Acceptable |
| ±10–20% | Weak; inspect method and categories |
| Beyond ±20% | Broken; the forecast isn't informing decisions |

Also track **commit conversion**: % of deals in Commit at mid-period that closed in period. Commit should convert at a high rate (aim for 90%+). If it doesn't, Commit is being used as Best case.

Track bias per rep and per manager over several periods. Persistent positive bias = coaching on qualification. Persistent negative bias = sandbagging; adjust their call and say so.

## Inspection Cadence

| When | Who | What |
|------|-----|------|
| Weekly (early week) | Rep → manager | Update categories, close dates, next steps on all in-period deals |
| Weekly | Manager → CRO | Team call (commit, best case), changes since last week, top risks |
| Weekly | CRO → CEO, CFO | Company call, range, deals that move the number, changes and why |
| Mid-period | CRO + managers | Deep inspection of every Commit and top Best case deal |
| Period end + 1 week | CRO + CFO | Accuracy review, bias, what we learned |

### Deal Inspection Questions

Ask these about every Commit deal over a material threshold:

1. Who is the economic buyer, and when did we last speak with them directly?
2. What is the buyer's compelling event, and what happens to them if they don't sign by the date?
3. What is the remaining paper process (legal, security, procurement), and who owns each step on their side?
4. Has the buyer confirmed the signature date, or did we propose it?
5. What is the final price, and is any discount already approved?
6. What would make this slip? What are we doing about it this week?

A deal where the answer to question 4 is "we proposed it" is Best case, not Commit.

## Week-over-Week Change Log

Every forecast call lists what changed since the last call. This is where the truth shows.

| Change Type | Record |
|-------------|--------|
| Pulled in | Deal, from period, reason |
| Pushed out | Deal, to period, reason, whether it was in Commit |
| Category up / down | Deal, old → new, evidence |
| Amount change | Deal, old → new, reason (discount, scope) |
| New in period | Deal, source, stage |
| Lost | Deal, reason, competitor |

## Handling a Miss

When the forecast shows a gap to target:

1. Size the gap honestly (commit call vs. target), and tell the CEO and CFO now, not at period end.
2. List the gap-closers: best case deals that can be pulled into commit, and what each needs.
3. Do not pull in deals by heavy discounting without CFO-agreed guardrails; it borrows from next period and trains buyers to wait.
4. Check next period's coverage: a miss this period often reveals a pipeline gap that will repeat.
5. After the period, record the root cause (pipeline, conversion, deal size, slip) in the accuracy log.

## Outputs

- [ ] Forecast call: closed, commit, best case, pipeline, single called number, range
- [ ] Forecast by stream (new, expansion, renewal, services)
- [ ] Two-method reconciliation with the gap explained
- [ ] Change log since the last call
- [ ] Top risks and upside deals with owners and next actions
- [ ] Accuracy and bias history

## Pitfalls

| Pitfall | Fix |
|---------|-----|
| Using stage as category | Separate fields; owner judgment is explicit |
| Forecast set to equal target | Ask for the honest call; reward accuracy, not optimism |
| No accuracy tracking | Log forecast at fixed points; compare every period |
| Renewals assumed at 100% | Risk-adjust per account from health and CSM call |
| End-of-period discount push as standard practice | Discount guardrails with CFO; inspect pull-ins |
