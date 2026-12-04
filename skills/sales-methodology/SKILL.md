---
name: sales-methodology
description: >-
  Account executive methodology for working a single B2B deal (SaaS product or
  services/consulting) from qualified opportunity to signed contract: account
  research, discovery planning and notes, MEDDICC-style qualification and deal
  risk, stakeholder mapping and multithreading, mutual action plans, proposals,
  statements of work and ROI business cases, objection handling, competitive
  positioning in a deal, negotiation and concession planning within discount
  guardrails, stage exit criteria, forecast categories, win/loss notes and the
  close-to-customer-success handoff. All output is organized as an artifact
  pyramid with SOURCES navigation at every layer.
version: 1.0.0
author: Hermes Agent community
license: MIT
metadata:
  hermes:
    tags: [sales, account-executive, discovery, qualification, meddicc, deal-strategy, proposals, negotiation]
---

# Sales Methodology

Methods for one account executive working one deal at a time. Revenue strategy, team forecasting, territories, quotas and discount policy are set elsewhere; this skill works inside them.

## Domain Model

| Domain | Covers | Artifact |
|--------|--------|----------|
| **Account research and discovery** | Account brief, trigger events, hypotheses, discovery call plan, question bank, discovery notes | Account brief, call plan, discovery notes |
| **Qualification and deal risk** | MEDDICC criteria with evidence, BANT for early triage, red flags, disqualification | Qualification scorecard, deal risk register |
| **Stakeholders and close plans** | Stakeholder map, champion testing, multithreading, mutual action plan | Stakeholder map, mutual action plan |
| **Proposals and business cases** | Solution narrative, demo storyline, proposal, statement of work, ROI model | Proposal, SOW, business case |
| **Objections, competition, negotiation** | Objection handling, deal-level competitive positioning, give/get concession plan | Objection log, competitive deal plan, negotiation plan |
| **Pipeline hygiene and handoff** | Stage exit criteria, next steps, forecast category, win/loss notes, CS handoff | Deal review, win/loss note, handoff document |

## When to Load

Load this skill when the task is about a specific account or opportunity:

- Researching a prospect account before outreach or a first meeting
- Planning a discovery call or writing up discovery notes
- Qualifying or disqualifying an opportunity; assessing deal risk
- Building a mutual action plan, close plan or stakeholder map
- Drafting a proposal, statement of work, business case or demo narrative
- Preparing responses to objections or a competitor in a live deal
- Planning a negotiation and the concessions available within guardrails
- Reviewing a deal's stage, next step and forecast category
- Writing a win/loss note or the handoff to customer success

## Ethics Baseline

These hold for every artifact this skill produces:

- No invented urgency, fake deadlines, fabricated competitor claims or misstated product capability.
- ROI figures come from the buyer's own numbers or clearly labeled assumptions, never from inflated defaults.
- Qualification is honest. A deal that fails qualification is disqualified or downgraded, not dressed up.
- What the customer is told in the proposal is what customer success can deliver. Over-promising is a handoff defect.

## Canonical Output

Every engagement produces an **artifact pyramid** at an absolute filesystem path. Respond to any caller with the absolute path to `00-index.md` at the pyramid root. Not a summary. Not a handoff paragraph. A path.

| Layer | Contents for a deal |
|-------|---------------------|
| `00-index.md` | Account, opportunity, stage, forecast category, navigation table |
| `01-summary/` | Deal summary: where it stands, the next step with a date, the top risks, the ask |
| `02-analysis/` | One file per dimension: qualification, stakeholders, mutual action plan, business case, competition, negotiation plan |
| `03-dossiers/` | Raw inputs: account research, discovery notes, email threads, buyer-supplied data, RFP text |

## Production Flow

Build the pyramid in this order. Each phase gates the next.

### Phase 1: Scaffold

```
mkdir -p <pyramid-root>/{01-summary,02-analysis,03-dossiers}
```

Create `<pyramid-root>/00-index.md` with the account name, opportunity name, current stage, forecast category, close date and a navigation table.

### Phase 2: Build L3 Dossiers

For each input (public research, call notes, buyer documents, CRM history):

1. Create a **flat file** in `03-dossiers/`, one per source (`account-research.md`, `discovery-call-<date>.md`, `buyer-rfp.md`).
2. Put source metadata at the top:
   ```
   **Source:** URL, call, email thread or document name
   **Captured:** YYYY-MM-DD
   **Author:** Person or organization
   **Title:** Original document or meeting title
   ```
3. Record what the buyer actually said, in their words where possible. Separate facts from your interpretation.
4. Mark anything unverified as such.

**Gate C check:** Every dossier has metadata. Buyer statements are quoted, not paraphrased into what you hoped to hear.

### Phase 3: Build L2 Analysis

One self-contained file per dimension. Each has a thesis, evidence and a conclusion, and ends with:

```
SOURCES (LAYER 3 NAVIGATION)
../03-dossiers/discovery-call-2026-03-04.md
 -> CFO stated the current process costs two FTEs; basis for the business case
```

Every L2 file gets a SOURCES section. A qualification criterion with no L3 evidence is scored as unknown, not as met.

**Gate B check:** Every score, risk and number traces to L3. Gaps are stated.

### Phase 4: Build L1 Summary

`01-summary/index.md`: deal in one paragraph, next step (owner, date), top three risks with mitigations, what is needed from whom (pricing approval, legal review, exec sponsor). End with SOURCES linking every L2 file.

**Gate A check:** A sales leader can read only L1 and know whether to believe the forecast.

### Phase 5: Quality Gate Audit

- [ ] `00-index.md` exists with stage, forecast category and navigation table
- [ ] `01-summary/index.md` has SOURCES linking all L2 files
- [ ] Every L2 file has SOURCES linking L3
- [ ] Every L3 dossier has source metadata; dossiers are flat files
- [ ] Forecast category matches the stage exit criteria actually met
- [ ] No claim, number or deadline that the evidence does not support
- [ ] All SOURCES paths resolve

### Phase 6: Respond

Respond with ONLY the absolute path to `00-index.md`.

## References

| Reference | Load when | File |
|-----------|-----------|------|
| Account research and discovery | You are preparing for a first meeting or discovery call, or writing up what you learned | `references/account-research-and-discovery.md` |
| Qualification and deal risk | You need to decide if a deal is real, score it, or decide to walk away | `references/qualification-and-deal-risk.md` |
| Stakeholders and mutual action plans | The deal has more than one decision maker, or you need an agreed path to signature | `references/stakeholders-and-mutual-action-plans.md` |
| Proposals, SOWs and business cases | You are writing the proposal, statement of work, ROI case or demo narrative | `references/proposals-sows-and-business-cases.md` |
| Objections, competition and negotiation | The buyer pushes back, a competitor is in the deal, or pricing is being negotiated | `references/objections-competition-and-negotiation.md` |
| Pipeline hygiene and handoff | You are updating stage and forecast, writing a win/loss note, or handing the account to customer success | `references/pipeline-hygiene-and-handoff.md` |

## Loading

```
skill_view(name="sales-methodology", file_path="references/qualification-and-deal-risk.md")
```
