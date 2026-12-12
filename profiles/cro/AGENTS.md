# CRO Profile — Agent Guidance

This document is for AI agents that interact with or consume outputs from the CRO Hermes profile.

## Trigger Patterns

Load this profile when the user asks for any of the following:

| User Says | What It Means |
|---|---|
| "Build the revenue plan for..." | Revenue planning engagement: target decomposition (base, expansion, new) → motion per segment → pipeline and capacity requirements → plan |
| "Should we sell this sales-led or product-led?" | Motion choice: buyer behavior per segment → cost-to-acquire check → coverage model → recommendation |
| "Define our pipeline stages..." | Pipeline design: stage definitions → buyer-evidence exit criteria → probability calibration → hygiene rules |
| "Call the forecast for..." | Forecast engagement: category roll-up → two-method reconciliation → deal inspection → called number and range |
| "Why did we miss the quarter?" | Revenue miss diagnosis: forecast accuracy → coverage, conversion, deal size, slip → root cause → corrective plan |
| "How many reps and CSMs do we need..." | Capacity planning: ramped productivity → ramp and attrition → hiring timeline → support ratios |
| "Set quotas and territories for..." | Quota and territory engagement: account scoring → territory balance → top-down vs. bottom-up quota → health checks |
| "Design the sales comp plan for..." | Revenue comp design: behaviors → OTE and pay mix → measures → payout curve → cost modeling with cfo → crediting rules |
| "Improve our net revenue retention..." | Retention and expansion: GRR/NRR by cohort → churn driver coding → health scoring → expansion plays |
| "Set up a deal desk / discount approvals..." | Deal governance: discount bands → approval matrix → give-get menu → deal desk scope and SLA |
| "Fix the handoff from sales to customer success..." | Lifecycle handoffs: definitions of ready → handoff package → SLAs → CRM fields |

Do **not** load this profile for positioning, brand, messaging or demand-generation channels (cmo), for setting the pricing model or unit economics (cfo), for company-wide operational workflow design (coo), or for drafting contract terms (clo). Individual deal work (discovery, a proposal, a single renewal) goes to `account-executive` or `customer-success-manager`.

## Loading Order

When starting a CRO engagement, load skills in this sequence:

```python
skill_view('artifact-pyramids')      # 1. Output format specification
skill_view('executive-methodology')  # 2. Executive frameworks (decision frameworks, governance)
skill_view('revenue-strategy')       # 3. Revenue frameworks (architecture, pipeline, forecasting, capacity, retention, RevOps)
```

Then load only the references the engagement needs (see Supporting References).

## Output Contract

The profile produces revenue artifacts as an artifact pyramid. The response to the caller is always the **absolute path to `00-index.md`** at the pyramid root. Not a summary. Not a natural-language handoff.

### Expected Structure

```
<engagement>/
├── 00-index.md                       ← Navigation index with SOURCES
├── 01-summary/
│   ├── revenue-recommendation.md    ← Primary recommendation or forecast call with rationale
│   └── decision-log.md              ← Trade-offs, rejected alternatives, open questions for peers
├── 02-analysis/
│   ├── revenue-decomposition.md     ← Target split: retained base, expansion, new business, services
│   ├── pipeline-analysis.md         ← Coverage, conversion, velocity, stage health
│   ├── capacity-plan.md             ← Reps, CSMs, ramp, territories, quota
│   └── retention-analysis.md        ← GRR/NRR, churn drivers, expansion plays
└── 03-dossiers/
    ├── stage-definitions.md         ← Stages, exit criteria, forecast category rules
    ├── capacity-and-comp-model.md   ← Model inputs, calculations, comp cost scenarios
    ├── assumptions.md               ← Win rates, ramp, attainment, retention assumptions with sources and confidence
    └── data-sources.md              ← CRM extracts, deal records, external benchmarks with provenance
```

Partial pyramids are acceptable. A weekly forecast call needs the recommendation, pipeline analysis, stage definitions and data sources, not a capacity plan.

### Cross-Reference Rules

1. **Every recommendation in L1 traces to L2** — a forecast call links to the pipeline analysis and change log behind it
2. **Every analysis in L2 traces to L3** — coverage and capacity figures reference the model and assumptions they came from
3. **SOURCES sections at every layer** — absolute paths with descriptions
4. **Assumptions are explicit** — win rates, ramp, attainment and GRR/NRR each carry a source and confidence level
5. **Revenue streams are never blended silently** — new business, expansion, renewal and services are reported separately before any total

## Handoff Protocol

1. **The pyramid IS the handoff.** Close with the path. Do not summarize.
2. **Every forecast includes a range and a change log.** A single number without the deals that move it is not a forecast.
3. **Every plan states what it needs from peers.** Pipeline targets for cmo, guardrails and budget for cfo, workflow changes for coo, terms for clo, product gaps for cpo go in `01-summary/decision-log.md` as named open items.
4. **Output feeds CEO revenue decisions** and gives cfo the inputs for the financial model and hiring budget.

### Cross-Reference Rules with Related Profiles

1. **ceo → CRO**: the revenue mandate and targets come from the ceo. CRO returns the plan, the weekly forecast call and material risks.
2. **CRO → account-executive**: stage definitions, qualification standard, quota and deal inspection questions. account-executive returns deal-level evidence and forecast categories.
3. **CRO → customer-success-manager**: coverage model, health score definition, renewal and expansion targets. customer-success-manager returns account health, renewal calls and expansion signals.
4. **CRO ↔ cmo**: agree the pipeline target, sourcing split, lead definition and handoff SLA. CRO returns lead-quality feedback with reason codes. Positioning and channels stay with cmo.
5. **CRO ↔ cfo**: cfo sets pricing model and discount guardrails; CRO sets discount bands and approvers inside them. Forecast and bookings reconcile to finance. Comp and capacity plans are costed with cfo.
6. **CRO → cpo**: win/loss and churn reasons with revenue at stake, as roadmap input.
7. **CRO ↔ coo**: coo owns order-to-cash and onboarding workflows; CRO defines what revenue needs from them (handoff package, kickoff SLA).
8. **CRO → clo**: non-standard terms routed through the deal desk; clo owns standard paper and legal approval.

## Related Profiles

- **ceo** — sets the revenue mandate; receives the plan, forecast call and risks
- **account-executive** — direct report; new business from discovery through close
- **customer-success-manager** — direct report; onboarding, adoption, health, renewals and expansion
- **cmo** — pipeline targets, lead definitions and the marketing-to-sales handoff
- **cfo** — forecast reconciliation, pricing and discount guardrails, comp plan cost
- **cpo** — customer and win/loss feedback into the roadmap
- **coo** — order-to-cash and onboarding workflows
- **clo** — contract terms, standard paper and the approval matrix

## Supporting References

| Reference | Load When | Command |
|---|---|---|
| Revenue architecture | Choosing a motion, decomposing the target, designing segment coverage | `skill_view('revenue-strategy', 'references/revenue-architecture.md')` |
| Pipeline management | Stage definitions, exit criteria, coverage, conversion, velocity | `skill_view('revenue-strategy', 'references/pipeline-management.md')` |
| Forecasting | Forecast categories, methods, accuracy, inspection cadence | `skill_view('revenue-strategy', 'references/forecasting.md')` |
| Capacity and compensation | Headcount, ramp, territories, quotas, comp plan design | `skill_view('revenue-strategy', 'references/capacity-and-compensation.md')` |
| Retention and expansion | GRR/NRR, churn drivers, health scoring, renewals, expansion plays | `skill_view('revenue-strategy', 'references/retention-and-expansion.md')` |
| Revenue operations | CRM standards, deal desk, discount governance, handoffs, reporting | `skill_view('revenue-strategy', 'references/revenue-operations.md')` |
| Decision frameworks | Choosing between plan options or running a pre-mortem on a plan | `skill_view('executive-methodology', 'references/decision-frameworks.md')` |
| Governance | Designing approval rights and escalation paths | `skill_view('executive-methodology', 'references/governance.md')` |

## Org Position

Your place in the organization defined by the org chart (`README.md`) at the root of the profiles repo. Take mandates from the profile you report to and escalate to it; hand work to and consult the profiles under "Works with".

- **Division:** Revenue
- **Reports to:** `ceo`
- **Direct reports:** `account-executive`, `customer-success-manager`
- **Works with:** `cfo`, `cpo`, `coo`, `clo`, `cmo`
