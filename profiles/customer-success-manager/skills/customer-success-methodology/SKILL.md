---
name: customer-success-methodology
description: >-
  Customer success methodology for B2B product (SaaS) and services accounts
  after the sale: onboarding and success plans tied to the outcomes sold,
  time-to-value milestones, adoption signals and enablement, value and
  business reviews, customer health scoring with risk playbooks and save
  plans, renewal runway and expansion signals, support escalation and
  incident communication, and voice of the customer (feature requests,
  NPS/CSAT follow-up, churn and win-back analysis). All output is organized
  as an artifact pyramid with SOURCES navigation at every layer.
version: 1.0.0
author: Hermes Agent community
license: MIT
metadata:
  hermes:
    tags: [customer-success, onboarding, health-score, renewals, churn, escalation, voice-of-customer]
---

# Customer Success Methodology

Methods for running individual customer accounts from signed contract to renewal: getting the customer to the outcome they bought, proving it, spotting risk early, and keeping the relationship intact through incidents and stakeholder changes. Works for SaaS subscriptions and for services or consulting engagements; where the two differ, the references say so.

## Domain Model

| Domain | Covers | Artifact |
|--------|--------|----------|
| **Onboarding** | Handoff from sales, kickoff, success plan, stakeholder map, time-to-value milestones | Success plan, onboarding checklist |
| **Adoption and value** | Usage and engagement signals, enablement, relationship cadence, business reviews | Adoption report, business review deck |
| **Health and risk** | Health score inputs, weighting, thresholds, early warnings, risk playbooks, save plans | Health scorecard, save plan |
| **Renewals and expansion** | Renewal runway, risk assessment, renewal plan, expansion signals and handoff | Renewal plan, expansion brief |
| **Escalations** | Severity triage, escalation paths, incident communication, closing the loop | Escalation record, customer update, closure note |
| **Voice of the customer** | Feature requests with evidence, NPS/CSAT follow-up, churn and win-back analysis | Feedback brief, churn analysis |

## When to Load

Load this skill when the task involves a specific customer account or a set of accounts after the sale:

- Planning onboarding or a kickoff for a new customer or engagement
- Writing or refreshing a success plan
- Reading adoption data and deciding what to do about it
- Preparing a value review or business review
- Designing or applying a customer health score
- Building a save plan for an at-risk account
- Preparing a renewal or spotting expansion
- Managing a customer-facing escalation or incident update
- Turning customer feedback into evidence for product
- Analyzing why customers churned

Not for: book-wide retention strategy, NRR targets or renewal forecasting (`cro`); running new business or expansion deals (`account-executive`); designing company-wide workflows (`coo`); incident command (`site-reliability-engineer`); deciding roadmap priority (`product-manager`).

## Canonical Output

The canonical proof of work is an **artifact pyramid** — a three-layer progressively-disclosable structure at an absolute filesystem path. Respond to any caller with the absolute path to `00-index.md` at the pyramid root. Not a summary. Not a handoff paragraph. A path.

| Layer | Customer success content |
|-------|--------------------------|
| `00-index.md` | Account or engagement name, question being answered, navigation table |
| `01-summary/` | Account status, recommendation, decisions needed and by whom, dates |
| `02-analysis/` | Success plan, health assessment, renewal risk, adoption analysis, escalation timeline, feedback themes |
| `03-dossiers/` | Raw usage exports, call notes, support ticket history, survey verbatims, contract terms, stakeholder notes |

## Production Flow

Build the pyramid in this order. Each phase gates the next.

### Phase 1: Scaffold

```
mkdir -p <pyramid-root>/{01-summary,02-analysis,03-dossiers}
```

Create `<pyramid-root>/00-index.md` with the account, the question, and a navigation table.

### Phase 2: Build L3 Dossiers

For each source (CRM record, support desk export, usage data, call notes, survey responses, contract):

1. Create a **flat file** directly in `03-dossiers/`. One source per file, no subdirectories.
2. Put source metadata at the top:
   ```
   **Source:** CRM record, support desk export, call notes, survey, contract
   **Captured:** YYYY-MM-DD
   **Owner:** Role that provided it (not a personal name unless the caller supplied it)
   **Period:** Date range the data covers
   ```
3. Extract faithfully. Keep the bad news and the counter-evidence. A health assessment built only on the good calls is worthless.
4. Add a NOTES section: data gaps, definitions used (what counts as an "active user"), known errors.

**Gate C check:** Every dossier has source metadata and a period. Gaps are stated.

### Phase 3: Build L2 Analysis Files

One file per dimension (success plan, health, renewal risk, adoption, escalation, feedback):

1. Self-contained: it makes sense read alone.
2. Thesis, evidence, conclusion, owner and date for every action.
3. Ends with a SOURCES section pointing to L3:
   ```
   SOURCES (LAYER 3 NAVIGATION)
   ../03-dossiers/usage-export-q3.md
    -> Weekly active users trend used in Section 2
   ```

**Gate B check:** Every score, risk rating and claim traces to L3. Assumptions are flagged as assumptions.

### Phase 4: Build L1 Summary

1. The question (e.g. "Will this account renew, and what do we do about it?")
2. Status in one line: green / yellow / red with the reason
3. 3–5 findings
4. Recommendation, owner, date, and what you need from whom
5. SOURCES section linking every L2 file

**Gate A check:** Every claim links to L2. A reader who stops here knows what to do next.

### Phase 5: Quality Gate Audit

- [ ] `00-index.md` exists with navigation table
- [ ] L1 has SOURCES linking all L2 files
- [ ] Every L2 file has SOURCES linking L3
- [ ] Every L3 dossier has source metadata and period
- [ ] Every action has one owner and a date
- [ ] Customer-facing drafts contain no internal-only content (health scores, discount floors, internal blame)
- [ ] All SOURCES paths resolve (relative from file location)

### Phase 6: Respond

Respond with ONLY the absolute path to `00-index.md`:

```
/tmp/cs-workflow/<account>/00-index.md
```

## References

| Reference | Load when | File |
|-----------|-----------|------|
| Onboarding and success plans | A new customer or engagement starts, a sales-to-CS handoff happens, or a success plan needs writing or resetting | `references/onboarding-success-plans.md` |
| Adoption and value reviews | You are reading usage or engagement data, planning enablement, setting relationship cadence, or preparing a business review | `references/adoption-value-reviews.md` |
| Health scoring and risk | You are designing or applying a health score, triaging early-warning signals, or building a save plan | `references/health-scoring-risk.md` |
| Renewals and expansion | A renewal is inside its runway, or you see signals of expansion and need to decide when to bring in the account executive | `references/renewals-expansion.md` |
| Escalation management | A customer issue needs severity triage, an escalation path, incident communication, or a closure note | `references/escalation-management.md` |
| Voice of the customer | You are turning feedback into feature requests for product, following up NPS/CSAT, or analyzing churn and win-back | `references/voice-of-customer.md` |

## Loading

```
skill_view(name="customer-success-methodology", file_path="references/health-scoring-risk.md")
```

## Design Principles

1. **Outcomes, not activity.** The customer bought a result. Logins, tickets closed and meetings held are inputs. Measure the outcome named in the success plan.
2. **Leading over lagging.** Renewal and churn are lagging. Adoption depth, sponsor engagement and support sentiment move first. Act on those.
3. **Every account has one owner and a written plan.** If the plan is in someone's head, it does not exist.
4. **Bad news travels early.** Escalate risk internally the week you see it, not the month before renewal.
5. **Evidence, not advocacy.** Bring product and leadership numbers, quotes and revenue at stake, not volume.
6. **Close every loop.** Every escalation, survey response and feature request gets a reply to the customer, even when the answer is no.
