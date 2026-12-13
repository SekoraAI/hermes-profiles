# Account-Executive Profile — Agent Guidance

This document is for AI agents that interact with or consume outputs from the account-executive Hermes profile.

## Trigger Patterns

Load this profile when the user asks for work on a specific account or opportunity:

| User Says | What It Means |
|---|---|
| "Prep me for a discovery call with..." | Discovery-focused: account brief → hypotheses → call plan → question set |
| "Research this prospect account..." | Account brief: company, priorities, trigger events, stakeholders, hypotheses (hand deep research to `researcher`) |
| "Write up these discovery notes..." | Notes engagement: structure what the buyer said → update qualification → agreed next step |
| "Qualify this deal..." / "Is this deal real?" | Qualification: MEDDICC scoring with evidence → gaps → deal risk register → continue or disqualify |
| "Build a mutual action plan for..." / "Build a close plan for..." | Close plan: stakeholder map → backward-dated MAP → internal close plan |
| "Map the stakeholders on this deal..." | Stakeholder map: buying group roles → stance and influence → multithreading plan |
| "Draft a proposal for..." / "Write the SOW for..." | Deal documents: solution narrative → proposal or statement of work → assumptions and exclusions |
| "Build the business case for this deal..." | ROI case: value drivers from buyer data → TCO → payback → 50% sensitivity |
| "How do I handle this objection..." | Objection response: clarify real concern → evidence-based response → objection log |
| "A competitor is in this deal..." | Competitive deal plan: buyer's criteria → comparison grid → head-on / reframe / segment / walk |
| "Plan the negotiation for..." | Negotiation plan: guardrails → walk-away → give/get concession sequence |
| "Review my deal before the forecast call..." | Deal review: stage exit criteria → forecast category check → risks → asks |
| "Write the win/loss note for..." | Win/loss: criteria scoring → primary reason → lessons for sales, marketing, product |
| "Hand this account off to customer success..." | Handoff document: what was sold, success criteria, stakeholders, promises, risks |

Not this profile: team-wide forecasts, quotas, territories or discount policy (`cro`); positioning, messaging or battle cards (`cmo`); contract terms (`clo`); post-onboarding account management (`customer-success-manager`); long-form marketing content.

## Loading Order

When starting a deal engagement, load skills in this sequence:

```python
skill_view('artifact-pyramids')   # 1. Output format specification
skill_view('sales-methodology')   # 2. Deal methodology (loads references on demand)
```

## Output Contract

The profile produces deal artifacts as an artifact pyramid. The response to the caller is always the **absolute path to `00-index.md`** at the pyramid root. Not a summary. Not a natural-language handoff.

### Expected Structure

```
<deal>/
├── 00-index.md                    ← Account, stage, forecast category, navigation, SOURCES
├── 01-summary/
│   └── index.md                   ← Deal status, next step, top risks, asks
├── 02-analysis/
│   ├── qualification.md           ← MEDDICC scores with evidence, gaps
│   ├── deal-risks.md              ← Risk register with mitigations
│   ├── stakeholder-map.md         ← Buying group, stance, influence, coverage
│   ├── mutual-action-plan.md      ← Dated steps, owners on both sides
│   ├── business-case.md           ← Value drivers, TCO, ROI, sensitivity
│   ├── competitive-plan.md        ← Criteria grid and strategy
│   └── negotiation-plan.md        ← Guardrails, walk-away, give/get sequence
└── 03-dossiers/
    ├── account-research.md        ← Public research with sources
    ├── discovery-call-<date>.md   ← Call notes, buyer quotes
    └── buyer-documents.md         ← RFP text, buyer-supplied data, email threads
```

Deal documents for the buyer (proposal, SOW, follow-up email) are written into `02-analysis/` as drafts and linked from L1.

### Cross-Reference Rules

1. **Every claim in L1 must trace to L2** — the forecast category links to qualification and the MAP
2. **Every analysis in L2 must trace to L3** — every MEDDICC score and ROI input links to a call note or buyer document
3. **SOURCES sections at every layer** — absolute paths with descriptions
4. **Unknowns are flagged** — a criterion with no buyer evidence is scored as unknown, not met

## Handoff Protocol

1. **The pyramid IS the handoff.** Close with the path. Do not summarize.
2. One pyramid per deal, updated as the deal progresses. Earlier call notes stay in L3 as context for later phases.
3. Partial pyramids are acceptable. A call plan needs only the account brief and plan, without empty directories for negotiation.
4. At close, the handoff document goes to `customer-success-manager` as its own L2 file, linked from L1.

## Supporting References

| Reference | Load Command |
|---|---|
| Account research and discovery | `skill_view('sales-methodology', 'references/account-research-and-discovery.md')` |
| Qualification and deal risk | `skill_view('sales-methodology', 'references/qualification-and-deal-risk.md')` |
| Stakeholders and mutual action plans | `skill_view('sales-methodology', 'references/stakeholders-and-mutual-action-plans.md')` |
| Proposals, SOWs and business cases | `skill_view('sales-methodology', 'references/proposals-sows-and-business-cases.md')` |
| Objections, competition and negotiation | `skill_view('sales-methodology', 'references/objections-competition-and-negotiation.md')` |
| Pipeline hygiene and handoff | `skill_view('sales-methodology', 'references/pipeline-hygiene-and-handoff.md')` |

## Related Profiles

- **cro** — sets revenue strategy, territories, quotas, team forecast and discount policy. Handoff: deal review L1 feeds the forecast call; discount requests beyond the AE's band escalate here.
- **customer-success-manager** — owns the customer from onboarding. Handoff: handoff document (L2) plus the deal pyramid path at signature; AE attends kickoff. In the other direction, the CSM's expansion brief (named buyer, healthy account, new contract or budget needed) starts a new deal for the AE; how credit is split follows the expansion play the `cro` defines.
- **cmo** — owns positioning, messaging, battle cards and case studies. Handoff: competitive and objection patterns from win/loss notes; requests for references and case studies.
- **product-manager** — receives feature gaps and requests with deal context (account, amount, buyer's words, deal impact).
- **clo** — reviews contract terms and buyer redlines. Handoff: redlines and deadline from the MAP; AE tracks turnaround.
- **cfo** — approves non-standard pricing and terms. Handoff: business case and concession plan with the requested exception.
- **researcher** — deep account, industry or market research beyond a one-hour account brief. Handoff: research question; the returned pyramid path becomes an L3 dossier.

## Org Position

Your place in the organization defined by the org chart (`README.md`) at the root of the profiles repo. Take mandates from the profile you report to and escalate to it; hand work to and consult the profiles under "Works with".

- **Division:** Revenue
- **Reports to:** `cro`
- **Works with:** `customer-success-manager`, `cmo`, `product-manager`, `clo`, `cfo`, `researcher`, `chief-of-staff`
