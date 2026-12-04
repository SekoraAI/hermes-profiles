# Revenue Operations

Revenue operations (RevOps) is the system the revenue team runs on: the data standards, the rules for deals and discounts, the handoffs between teams, and the reporting. It is scoped to revenue. Company-wide operating workflows belong to the COO; RevOps owns the parts of them that touch pipeline, bookings, renewals and the CRM.

## RevOps Scope

| Area | RevOps Owns | Shares With |
|------|-------------|-------------|
| CRM data model and standards | Objects, required fields, stage definitions, picklists | cmo (lead and campaign fields) |
| Pipeline and forecast reporting | Dashboards, single source of truth for bookings | cfo (reconciliation to finance) |
| Deal desk | Non-standard deal review, quote structure | cfo (pricing guardrails), clo (terms) |
| Discount governance | Bands, approval routing, reporting | cfo |
| Lifecycle handoffs | Lead → AE, AE → CSM, CSM → AE definitions and SLAs | cmo, coo |
| Territory and quota administration | Assignment rules, quota letters | cfo, chro |
| Comp administration | Crediting, calculation, disputes | cfo, chro |
| Revenue tooling | CRM configuration, integrations scoped to revenue | coo (company systems) |

## CRM Hygiene Standards

The CRM is the system of record for pipeline, customers and bookings. If it's not in the CRM, it didn't happen.

### Required Data by Object

| Object | Required Fields |
|--------|-----------------|
| Account | Owner, segment, industry, size, territory, parent account (if any), customer status |
| Contact | Account, role, persona, last engaged date |
| Lead | Source, campaign, status, owner, qualification date |
| Opportunity | Owner, amount, close date, stage, forecast category, next step + date, primary contact, source, type (new / expansion / renewal) |
| Closed-lost opportunity | Loss reason code, competitor (if known) |
| Renewal | Renewal date, current value, health, risk reason, renewal owner |

### Hygiene Rules and Checks

| Rule | Check | Frequency |
|------|-------|-----------|
| No past close dates on open deals | Report of open opps with close date < today | Weekly |
| Every open opp has a future next step | Report of missing or past next-step dates | Weekly |
| Stage exit fields filled | Stage changes without required fields blocked or flagged | On change |
| No duplicate accounts | Duplicate report by domain/name | Monthly |
| Every account has one owner | Unowned account report | Monthly |
| Bookings reconcile to finance | CRM closed-won vs. finance booked revenue | Monthly, with cfo |

Publish a hygiene score per team. Inspect it in pipeline reviews. Enforce in the system where possible (validation rules), not by reminder.

## Deal Desk

The deal desk reviews non-standard deals before they reach the customer, so speed and control coexist.

**In scope:**
- Discounts beyond the rep's band
- Non-standard payment terms, billing frequency, or ramps
- Multi-year deals with price locks or caps
- Non-standard contract terms (routed to clo)
- Custom bundles, services attached to subscriptions
- Deals above a size threshold

**Service levels:** set a response SLA (e.g. same business day for standard exceptions, two days for complex). A slow deal desk becomes a reason to bypass it.

**Deal desk review checklist:**

- [ ] Is the discount within the requested approver's authority?
- [ ] What is the give-get (what does the customer give in exchange)?
- [ ] Does the deal set a precedent we can't repeat?
- [ ] Are payment terms within cfo guardrails?
- [ ] Are non-standard legal terms flagged to clo?
- [ ] Does the revenue recognition or billing structure need finance review?
- [ ] Is delivery or onboarding able to meet what's promised (coo / services)?

## Discount Governance

The CFO owns the pricing model and the overall guardrails (floor price, margin limits, payment terms). The CRO owns discount policy inside those guardrails: the bands, who can approve what, and how discounts are traded.

### Approval Matrix (example structure; set real values with cfo)

| Discount Off List | Approver | Conditions |
|-------------------|----------|------------|
| 0–10% | Rep | Standard terms only |
| 10–20% | Sales manager | Give-get documented |
| 20–30% | CRO / head of sales | Multi-year or volume commitment |
| 30%+ or below floor | CRO + cfo | Strategic rationale in writing |
| Non-standard legal terms | clo (or delegate) | Any discount level |
| Payment terms beyond standard | cfo (or delegate) | Any discount level |

### Give-Get Menu

Never give a discount without getting something back.

| Customer Gives | Discount Justified |
|----------------|--------------------|
| Multi-year commitment | Yes, scaled to term |
| Annual prepayment | Yes, roughly cost of capital |
| Larger volume / more seats | Yes, per volume tiers |
| Signature by a specific date (real, buyer-confirmed) | Small, time-boxed |
| Case study or reference rights | Small |
| Faster payment terms | Small |

### Discount Reporting

Track monthly: average discount by rep, segment, deal size and quarter week. Rising discount in the last weeks of each period means buyers have learned to wait. Report to the CFO alongside bookings.

## Lifecycle Handoffs

Each handoff has a definition, a package and a service level.

| Handoff | Definition of Ready | Package | SLA |
|---------|---------------------|---------|-----|
| Marketing → sales (lead) | Agreed qualification criteria with cmo | Lead source, activity, fit data | First touch within agreed hours |
| Sales-development → AE | Meeting held, basic qualification done | Notes, pain, stakeholders | AE accepts or rejects with reason within days |
| AE → CSM / onboarding | Closed-won | Handoff doc: goals, success criteria, stakeholders, promises, risks, contract terms | Kickoff within agreed days of signature |
| CSM → AE (expansion) | Expansion signal meets play criteria | Account context, health, opportunity | AE engages within days; credit split defined |
| Rejected lead → marketing | Lead not qualified | Reason code | Weekly feedback to cmo |

**Handoff doc (AE → CSM) minimum contents:**
- Why they bought, in their words
- Success criteria and timeline agreed during the sale
- Stakeholders and their roles
- Anything promised that is not in the contract
- Risks and open concerns
- Commercial terms that affect delivery (start date, ramps, services hours)

Promises made in the sale and unknown to customer success are a leading cause of early churn.

## Revenue Reporting Set

| Report | Audience | Frequency |
|--------|----------|-----------|
| Forecast call and change log | CEO, CFO | Weekly |
| Pipeline coverage and creation by source | Revenue leadership, cmo | Weekly / monthly |
| Funnel conversion and velocity | Revenue leadership | Monthly |
| Bookings vs. plan by stream | CEO, CFO | Monthly |
| GRR / NRR / renewals | CEO, CFO, CS leadership | Monthly / quarterly |
| Discount and deal desk report | CFO | Monthly |
| Win/loss themes | cpo, cmo | Quarterly |
| Hygiene score | Revenue managers | Weekly |

One definition per metric, written down in a metrics glossary. Two dashboards with two different "bookings" numbers will cost more leadership time than any other RevOps failure.

## Outputs

- [ ] RevOps charter (scope, shared areas, owners)
- [ ] CRM data standard and hygiene checks
- [ ] Deal desk scope, SLA and checklist
- [ ] Discount approval matrix and give-get menu (agreed with cfo)
- [ ] Handoff definitions, packages and SLAs
- [ ] Metrics glossary and reporting set

## Pitfalls

| Pitfall | Fix |
|---------|-----|
| RevOps as CRM admin only | Give it ownership of definitions, deal desk and reporting |
| Discount approvals by chat message | Route through the CRM or quote tool with audit trail |
| Handoff by meeting with no document | Required handoff doc before closed-won counts for credit |
| Every team builds its own dashboards | One glossary, one source of truth |
| Deal desk with no SLA | Publish and measure turnaround |
