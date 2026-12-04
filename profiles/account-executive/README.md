# Account Executive — Hermes Profile

B2B sales specialization for Hermes Agent. Works individual new-business deals, product or services, from qualified opportunity to signed contract and a clean handoff to customer success.

## What This Profile Provides

- **Account research and discovery** — account briefs, trigger events, discovery call plans, question design, structured discovery notes
- **Qualification** — MEDDICC scoring with evidence, BANT triage, deal risk registers, honest disqualification
- **Close planning** — stakeholder maps, multithreading, mutual action plans dated backward from the buyer's goal
- **Deal documents** — proposals, statements of work, ROI business cases, demo storylines
- **Objections, competition, negotiation** — objection handling, deal-level competitive strategy, give/get concession plans within guardrails
- **Pipeline hygiene and handoff** — stage exit criteria, forecast categories, win/loss notes, customer success handoff documents

## Installation

```bash
git clone https://github.com/magnus919/hermes-profiles.git ~/hermes-profiles
ln -s ~/hermes-profiles/profiles/account-executive ~/.hermes/profiles/
hermes --profile account-executive
```

## Quick Start

Once the profile is loaded, give it a deal prompt:

> "Qualify this deal. Mid-size logistics company, operations director wants to automate shipment exception handling. We've had one discovery call (notes attached). They mentioned a peak season deadline and that IT will need to review. Close date in the CRM is end of quarter."

The profile will:
1. Structure the discovery notes as an L3 dossier
2. Score MEDDICC criteria against the evidence and flag unknowns
3. Build a deal risk register and the questions for the next call
4. Check the close date against a backward-dated mutual action plan
5. Recommend a stage and forecast category, or disqualification
6. Output an artifact pyramid at `/tmp/ae-workflow/<deal>/00-index.md`

## Skill Dependencies

| Skill | Provides | Load Command |
|---|---|---|
| `artifact-pyramids` | Three-layer progressive disclosure output format | `skill_view('artifact-pyramids')` |
| `sales-methodology` | Account research, discovery, MEDDICC qualification, stakeholder maps, mutual action plans, proposals, SOWs, business cases, objection handling, negotiation, forecast categories, win/loss, handoff | `skill_view('sales-methodology')` |

### Supporting References

| Reference | File |
|---|---|
| Account research and discovery | `skill_view('sales-methodology', 'references/account-research-and-discovery.md')` |
| Qualification and deal risk | `skill_view('sales-methodology', 'references/qualification-and-deal-risk.md')` |
| Stakeholders and mutual action plans | `skill_view('sales-methodology', 'references/stakeholders-and-mutual-action-plans.md')` |
| Proposals, SOWs and business cases | `skill_view('sales-methodology', 'references/proposals-sows-and-business-cases.md')` |
| Objections, competition and negotiation | `skill_view('sales-methodology', 'references/objections-competition-and-negotiation.md')` |
| Pipeline hygiene and handoff | `skill_view('sales-methodology', 'references/pipeline-hygiene-and-handoff.md')` |

## Output Format

All output follows the artifact pyramid convention. The response to any caller is the absolute path to `00-index.md`.

## Verification

- [ ] Accepts a deal prompt and produces an artifact pyramid
- [ ] Qualification scores cite buyer evidence; unknowns are scored as unknown
- [ ] Forecast category matches the stage exit criteria actually met
- [ ] Business case uses buyer-supplied inputs and labels assumptions
- [ ] No invented urgency, capability or competitor claims
- [ ] Response is the absolute path to `00-index.md`, not a summary
- [ ] Each methodology reference is independently loadable via skill_view()
