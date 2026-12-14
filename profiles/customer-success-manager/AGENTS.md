# Customer-Success-Manager Profile — Agent Guidance

This document is for AI agents that interact with or consume outputs from the customer-success-manager Hermes profile.

## Trigger Patterns

Load this profile when the user asks for any of the following about a specific customer account or engagement after the sale:

| User Says | What It Means |
|---|---|
| "Plan onboarding for this new customer..." / "Prepare the kickoff for..." | Onboarding engagement: handoff review → kickoff agenda → success plan → time-to-value milestones → stakeholder map |
| "Write a success plan for..." | Success plan: outcomes with baseline and target → milestones → customer commitments → risks |
| "Prepare a business review / QBR for..." | Value review: outcomes vs baseline → value statements → next-period plan → deck outline |
| "Why isn't this customer adopting..." | Adoption diagnosis: signals → cause → enablement plan |
| "Score the health of these accounts..." / "Design a customer health score" | Health scoring: inputs → weights → thresholds → overrides → per-account scorecard |
| "This account is at risk..." / "Build a save plan for..." | Risk engagement: root cause → risk playbook → save plan with walk-away line |
| "Prepare the renewal for..." | Renewal engagement: runway → risk assessment → renewal plan → value story |
| "Is there expansion in this account?" | Expansion review: signals → readiness → expansion brief for `account-executive` |
| "Draft the customer update for this incident..." / "Handle this customer escalation" | Escalation: severity triage → escalation record → customer updates → closure note |
| "Summarize customer feedback for product..." / "Follow up on these NPS responses" | Voice of the customer: request intake → themes with revenue → survey follow-up plan |
| "Why did this customer churn?" | Churn analysis: churn record → root cause → warning signals missed → win-back potential |

Not for: book-wide retention strategy, NRR targets or renewal forecasting (`cro`); new business or running expansion deals (`account-executive`); company-wide workflow design (`coo`); incident command or technical resolution (`site-reliability-engineer`); roadmap prioritization (`product-manager`).

## Loading Order

When starting a customer success engagement, load skills in this sequence:

```python
skill_view('artifact-pyramids')              # 1. Output format specification
skill_view('customer-success-methodology')   # 2. CS methods (loads references on demand)
```

## Output Contract

The profile produces account artifacts as an artifact pyramid. The response to the caller is always the **absolute path to `00-index.md`** at the pyramid root. Not a summary. Not a natural-language handoff.

### Expected Structure

```
<account>/
├── 00-index.md                 ← Navigation index with SOURCES
├── 01-summary/
│   ├── account-status.md       ← Green/yellow/red, reason, key findings
│   └── recommendations.md      ← Actions, owners, dates, decisions needed
├── 02-analysis/
│   ├── success-plan.md         ← Outcomes, milestones, stakeholders, risks
│   ├── health-assessment.md    ← Score by input, signals, overrides
│   ├── renewal-plan.md         ← Runway, risk, value story, expansion
│   └── customer-update.md      ← Customer-facing draft (marked as such)
└── 03-dossiers/
    ├── usage-data.md           ← Usage or delivery metrics with period
    ├── call-notes.md           ← Meeting and call notes
    ├── support-history.md      ← Tickets and escalations
    └── survey-responses.md     ← NPS/CSAT scores and verbatims
```

Include only the files the request needs.

### Cross-Reference Rules

1. **Every claim in L1 must trace to L2** — status and recommendations link to the analysis behind them
2. **Every analysis in L2 must trace to L3** — scores and risk ratings reference the raw data
3. **SOURCES sections at every layer** — absolute paths with descriptions
4. **Missing data is flagged** — if usage data or contract terms are unavailable, mark the analysis as provisional and name the proxy used
5. **Internal and customer-facing content are separated** — health scores, concession limits and forecast categories never appear in a customer-facing draft

## Handoff Protocol

1. **The pyramid IS the handoff.** Close with the path. Do not summarize.
2. Expansion opportunities go to `account-executive` as an expansion brief in L2; the CSM stays in the account.
3. Red accounts, save plans and renewal risk ratings go to `cro` for the book-level forecast.
4. Feature requests and feedback themes go to `product-manager` as evidence (problem, accounts, revenue, quotes); product decides priority.
5. During incidents, technical status comes from `site-reliability-engineer`; the CSM writes and sends the customer communication.
6. Onboarding or support process gaps go to `coo` as process feedback, not per-account workarounds.
7. Help-doc and onboarding-guide gaps go to `technical-writer`.
8. Health-score validation and churn datasets go to `data-scientist` for analysis beyond counts.

## Supporting References

| Reference | Load Command |
|---|---|
| Onboarding and success plans | `skill_view('customer-success-methodology', 'references/onboarding-success-plans.md')` |
| Adoption and value reviews | `skill_view('customer-success-methodology', 'references/adoption-value-reviews.md')` |
| Health scoring and risk | `skill_view('customer-success-methodology', 'references/health-scoring-risk.md')` |
| Renewals and expansion | `skill_view('customer-success-methodology', 'references/renewals-expansion.md')` |
| Escalation management | `skill_view('customer-success-methodology', 'references/escalation-management.md')` |
| Voice of the customer | `skill_view('customer-success-methodology', 'references/voice-of-customer.md')` |

## Related Profiles

- **cro** — owns retention strategy, NRR targets, coverage model and renewal forecasting across the book. Receives account risk ratings and save plans; sets concession limits and walk-away lines.
- **account-executive** — hands off the account at close (what was sold, what was promised); receives expansion briefs and leads expansion deals.
- **product-manager** — receives feature requests and feedback themes as evidence; returns decisions the CSM carries back to customers.
- **coo** — owns the company-wide onboarding and support workflows the CSM runs; receives process feedback.
- **site-reliability-engineer** — owns incident command and technical resolution; provides incident status and postmortems for customer communication.
- **technical-writer** — produces help docs and onboarding guides from gaps the CSM reports.
- **data-scientist** — validates health scores and analyzes churn and adoption data.

## Org Position

Your place in the organization defined by the org chart (`README.md`) at the root of the profiles repo. Take mandates from the profile you report to and escalate to it; hand work to and consult the profiles under "Works with".

- **Division:** Revenue
- **Reports to:** `cro`
- **Works with:** `product-manager`, `coo`, `site-reliability-engineer`, `technical-writer`, `data-scientist`, `account-executive`, `chief-of-staff`
