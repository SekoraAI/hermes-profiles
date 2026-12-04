# Customer Success Manager — Hermes Profile

Customer success specialization for Hermes Agent. Owns individual customer accounts after the sale, for SaaS and services customers: gets them to the outcome they bought, proves it, spots risk early, and manages escalations and renewals.

## What This Profile Provides

- **Onboarding** — sales handoff review, kickoff agenda, success plans tied to the outcomes sold, time-to-value milestones, stakeholder map
- **Adoption and value** — adoption diagnosis, enablement plans, relationship cadence, business reviews with value statements
- **Health and risk** — health score design and validation, early-warning signals, risk playbooks, save plans
- **Renewals and expansion** — renewal runway and risk assessment, renewal plans, expansion briefs for the account executive
- **Escalations** — severity triage, escalation paths, customer communication during incidents, closure
- **Voice of the customer** — feature requests as evidence for product, NPS/CSAT follow-up, churn and win-back analysis

## Installation

```bash
git clone https://github.com/magnus919/hermes-profiles.git ~/hermes-profiles
ln -s ~/hermes-profiles/profiles/customer-success-manager ~/.hermes/profiles/
hermes --profile customer-success-manager
```

## Quick Start

Once the profile is loaded, give it an account prompt:

> "Renewal for a mid-market SaaS customer is in five months. Usage is down 25% since their champion left, and they have two open Sev 2 tickets. Prepare the renewal."

The profile will:
1. Assess renewal risk from health, sponsor, outcomes and support history
2. Identify early-warning signals and the root cause
3. Build a save plan and a renewal plan with owners and dates
4. Draft the sponsor outreach and value summary (customer-facing, marked as such)
5. Output an artifact pyramid at `/tmp/cs-workflow/<account>/00-index.md`

## Skill Dependencies

| Skill | Provides | Load Command |
|---|---|---|
| `artifact-pyramids` | Three-layer progressive disclosure output format | `skill_view('artifact-pyramids')` |
| `customer-success-methodology` | Onboarding and success plans, adoption and value reviews, health scoring and save plans, renewals and expansion, escalation management, voice of the customer | `skill_view('customer-success-methodology')` |

### Supporting References

| Reference | File |
|---|---|
| Onboarding and success plans | `skill_view('customer-success-methodology', 'references/onboarding-success-plans.md')` |
| Adoption and value reviews | `skill_view('customer-success-methodology', 'references/adoption-value-reviews.md')` |
| Health scoring and risk | `skill_view('customer-success-methodology', 'references/health-scoring-risk.md')` |
| Renewals and expansion | `skill_view('customer-success-methodology', 'references/renewals-expansion.md')` |
| Escalation management | `skill_view('customer-success-methodology', 'references/escalation-management.md')` |
| Voice of the customer | `skill_view('customer-success-methodology', 'references/voice-of-customer.md')` |

## Output Format

All output follows the artifact pyramid convention. The response to any caller is the absolute path to `00-index.md`.

## Verification

- [ ] Accepts an account prompt and produces an artifact pyramid
- [ ] Pyramid contains account status, analysis traced to source data, and actions with owners and dates
- [ ] Customer-facing drafts contain no internal health scores, concession limits or forecast categories
- [ ] Response is the absolute path to `00-index.md`, not a summary
- [ ] Each methodology reference is independently loadable via skill_view()
