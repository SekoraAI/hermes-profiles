# CRO — Hermes Profile

CRO specialization for Hermes Agent. Owns the revenue number across acquisition, retention and expansion: revenue architecture and sales motion, pipeline and forecast discipline, sales and success capacity, quotas and comp plans, and revenue operations.

## What This Profile Provides

- **Revenue architecture** — target decomposition by stream, motion choice (sales-led, product-led, partner-led, hybrid) per segment, coverage models for product and services businesses
- **Pipeline management** — stage definitions with buyer-evidence exit criteria, coverage ratios, conversion and velocity diagnosis
- **Forecasting** — commit / best case / pipeline categories, two-method reconciliation, accuracy and bias tracking, inspection cadence
- **Capacity and compensation** — rep and CSM capacity models, ramp, territories, quota setting, comp plan design and costing
- **Retention and expansion** — GRR/NRR analysis, churn driver coding, health scoring, renewal management, expansion plays
- **Revenue operations** — CRM data standards, deal desk, discount approval matrix, lifecycle handoffs, revenue reporting

## Installation

```bash
git clone https://github.com/magnus919/hermes-profiles.git ~/hermes-profiles
ln -s ~/hermes-profiles/profiles/cro ~/.hermes/profiles/
hermes --profile cro
```

## Quick Start

Once the profile is loaded, give it a revenue strategy prompt:

> "We're a B2B SaaS company with $8M ARR, 86% gross revenue retention and 104% net revenue retention, 12 account executives and 5 CSMs. Next year's target is $12M ARR. Build the revenue plan: how much has to come from new business vs. expansion, how much pipeline we need, and how many people we need to hire and when."

The profile will:
1. Decompose the target into retained base, expansion and new business
2. Derive pipeline requirements from historical win rates and cycle length
3. Model rep and CSM capacity with ramp, attrition and hiring lead time
4. Identify retention and expansion levers and their effect on the new business gap
5. Output an artifact pyramid at the engagement path

## Skill Dependencies

| Skill | Provides | Load Command |
|---|---|---|
| `artifact-pyramids` | Three-layer progressive disclosure output format | `skill_view('artifact-pyramids')` |
| `executive-methodology` | Strategic thinking, decision frameworks, governance, stakeholder communication | `skill_view('executive-methodology')` |
| `revenue-strategy` | Revenue architecture, pipeline, forecasting, capacity and comp, retention and expansion, revenue operations | `skill_view('revenue-strategy')` |

### Supporting References

| Reference | File |
|---|---|
| Revenue architecture | `skill_view('revenue-strategy', 'references/revenue-architecture.md')` |
| Pipeline management | `skill_view('revenue-strategy', 'references/pipeline-management.md')` |
| Forecasting | `skill_view('revenue-strategy', 'references/forecasting.md')` |
| Capacity and compensation | `skill_view('revenue-strategy', 'references/capacity-and-compensation.md')` |
| Retention and expansion | `skill_view('revenue-strategy', 'references/retention-and-expansion.md')` |
| Revenue operations | `skill_view('revenue-strategy', 'references/revenue-operations.md')` |
| Decision frameworks | `skill_view('executive-methodology', 'references/decision-frameworks.md')` |

## Output Format

All output follows the artifact pyramid convention. The response to any caller is the absolute path to `00-index.md`.

## Verification

- [ ] Accepts a revenue strategy prompt and produces an artifact pyramid
- [ ] Revenue target is decomposed into retained base, expansion and new business before any plan
- [ ] Pipeline stages use buyer-evidence exit criteria; forecasts show commit, best case and a range
- [ ] Capacity and comp plans document ramp, attainment and cost assumptions with sources
- [ ] Gross revenue retention is reported alongside net revenue retention
- [ ] Response is the absolute path to `00-index.md`, not a summary
