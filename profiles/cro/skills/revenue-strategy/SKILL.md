---
name: revenue-strategy
description: >-
  CRO methodology for owning the revenue number across the customer lifecycle:
  acquisition, retention and expansion. Covers revenue architecture and motion
  choice (sales-led, product-led, partner-led, hybrid) for product and services
  businesses, pipeline stage definitions and exit criteria, coverage, conversion
  and velocity, forecast categories and accuracy, sales and success capacity
  planning, territories, quota setting, compensation plan design, gross and net
  revenue retention, churn drivers, expansion plays, CRM hygiene, deal desk,
  discount governance and marketing-to-sales-to-success handoffs.
version: 1.0.0
author: Hermes Agent community
license: MIT
metadata:
  hermes:
    tags:
      [
        cro,
        revenue-strategy,
        pipeline,
        forecasting,
        sales-capacity,
        compensation,
        retention,
        revenue-operations,
      ]
---

# Revenue Strategy

CRO methodology for designing how a company produces revenue and for running that system week to week. It starts where marketing hands over qualified pipeline and ends with renewed, expanded customers. These frameworks turn a revenue target into a motion, a pipeline, a capacity plan, a forecast and a retention plan that can each be inspected.

## Domain Model

| Domain | Covers | Artifact |
|--------|--------|----------|
| **Revenue Architecture** | Revenue model by stream, motion choice (sales-led, product-led, partner-led, hybrid), segment coverage, product vs. services differences | Revenue architecture map |
| **Pipeline Management** | Stage definitions and exit criteria, coverage ratios, conversion rates, sales velocity, pipeline generation targets | Stage definition sheet, pipeline review |
| **Forecasting** | Forecast categories (commit, best case, pipeline), weighted vs. judgment methods, accuracy tracking, inspection cadence | Forecast call sheet, accuracy log |
| **Capacity and Compensation** | Rep and CSM capacity models, ramp, territories and segmentation, quota setting, comp plan design | Capacity model, territory plan, comp plan |
| **Retention and Expansion** | GRR/NRR, churn and contraction drivers, health scoring, expansion plays, coverage models by segment | Retention plan, expansion playbook |
| **Revenue Operations** | CRM data standards, deal desk, discount and approval governance, lifecycle handoffs, revenue reporting | RevOps charter, approval matrix, handoff SLAs |

## When to Load

Load this skill when the task involves:

- Choosing or changing how the company sells (motion, segments, coverage model)
- Defining pipeline stages, exit criteria or the pipeline needed to hit a target
- Building, inspecting or calling a revenue forecast
- Sizing sales or customer success headcount, setting quotas, cutting territories
- Designing or auditing a sales or customer success compensation plan
- Diagnosing churn, low net revenue retention or stalled expansion
- Setting discount bands, deal approval rules or deal desk scope
- Fixing CRM data quality or broken marketing → sales → success handoffs

## Loading Order

```
skill_view('revenue-strategy')                      # This — methodology index
skill_view('executive-methodology')                  # Shared decision frameworks
skill_view('artifact-pyramids')                      # Output contract
skill_view('revenue-strategy', file_path='references/revenue-architecture.md')
skill_view('revenue-strategy', file_path='references/pipeline-management.md')
skill_view('revenue-strategy', file_path='references/forecasting.md')
skill_view('revenue-strategy', file_path='references/capacity-and-compensation.md')
skill_view('revenue-strategy', file_path='references/retention-and-expansion.md')
skill_view('revenue-strategy', file_path='references/revenue-operations.md')
```

Load only the references the task needs. A forecast review needs `forecasting.md` and `pipeline-management.md`; a planning cycle usually needs all six.

## Reference Files

| Reference | Load When | File |
|-----------|-----------|------|
| Revenue Architecture | You're choosing a go-to-market motion, mapping revenue streams, or designing segment coverage | `references/revenue-architecture.md` |
| Pipeline Management | You're defining stages and exit criteria, sizing pipeline coverage, or diagnosing conversion and velocity | `references/pipeline-management.md` |
| Forecasting | You're building, calling or auditing a revenue forecast, or setting an inspection cadence | `references/forecasting.md` |
| Capacity and Compensation | You're sizing headcount, setting quotas, cutting territories, or designing a comp plan | `references/capacity-and-compensation.md` |
| Retention and Expansion | You're diagnosing churn, improving GRR/NRR, or designing expansion plays and CSM coverage | `references/retention-and-expansion.md` |
| Revenue Operations | You're setting CRM standards, deal desk scope, discount governance, or lifecycle handoffs | `references/revenue-operations.md` |

## Design Principles

1. **One number, one owner.** The revenue target (new, renewal and expansion) has a single accountable owner. Split targets without a single owner produce finger-pointing at quarter end.
2. **Stages are defined by buyer evidence, not seller activity.** A deal moves forward when the buyer has done something verifiable, not when the rep has sent something.
3. **The forecast is a commitment, not a hope.** Commit means the owner will be held to it. Accuracy is tracked and reviewed like any other metric.
4. **Capacity before quota.** Quotas come from what ramped people can actually produce, checked against the plan. A quota set from the plan downward without a capacity check is a wish.
5. **Retention is revenue.** Gross retention is the floor every growth plan stands on. Expansion that hides poor gross retention is a warning, not a win.
6. **Discounts are a governed asset.** Every discount has a reason, a give-get and an approver. Unexplained discounting is margin given away.
7. **Comp plans get what they pay for.** Pay for exactly the behavior the strategy needs, and expect reps to optimize for the plan as written.

## Related Skills

- `executive-methodology` — shared decision frameworks and governance
- `go-to-market` — CMO-side positioning, demand generation and channel strategy
- `financial-modeling` — CFO-side pricing model, unit economics and financial model
- `operational-design` — COO-side company-wide process design
- `artifact-pyramids` — output contract specification
