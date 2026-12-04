# Org Chart

This file shows how the 42 Hermes profiles in this repo fit together as one organization. It is a **logical** org chart. Hermes does not enforce a hierarchy, and every profile can be run on its own. The chart says:

- **who owns which domain** (solid lines: the reporting line, or who a mandate comes from), and
- **who hands work to whom** (dotted lines: handoffs, consults and quality gates, declared in each profile's `AGENTS.md`).

Use it to choose an entry point, to work out where escalations go, and to keep new profiles consistent with the existing ones.

## Design principles

1. **One human principal at the top.** Every chain ends with the person running Hermes. The CEO profile turns that person's objectives into mandates.
2. **The C-suite owns domains, not tasks.** Each of the eight executives owns a domain and the specialists who do its work. The CEO sends a mandate down; each executive answers with a pyramid.
3. **Coordination roles are staff, not line.** The Chief of Staff and the Orchestrator support the CEO and the principal. Neither manages specialists. The Orchestrator's SOUL says it plainly: *"You are not their manager."* It routes work across every division through dotted lines.
4. **Gates are independent of the work they check.** The verifier (binary pass/fail) reports to the COO, who owns compliance and audit trails, and not to the CTO or CMO whose output it judges. The reviewer and qa-engineer stay inside engineering as part of engineering's own quality work.
5. **Shared services sit centrally.** Research, lateral exploration and knowledge curation serve every division, so they report to the Chief of Staff, who owns organizational sensing and institutional memory.
6. **Divisions with many members get team leads.** The CTO org (17 profiles) is split into teams. A lead is named where a profile already acts as the upstream input for its peers: technical-architect for planning, spec-driven-development for delivery, data-architect for data and ML.

## Overview

```mermaid
flowchart TD
    P(["👤 Human principal"])
    CEO["CEO<br/><small>vision → strategy</small>"]
    COS["Chief of Staff<br/><small>triage, briefing, memory</small>"]
    ORC["Orchestrator<br/><small>decompose, route, synthesize</small>"]

    P --> CEO
    P -.->|day-to-day| COS
    P -.->|multi-specialist work| ORC
    CEO --- COS
    CEO --- ORC

    CEO --> CTO["CTO<br/><small>technology</small>"]
    CEO --> CPO["CPO<br/><small>product</small>"]
    CEO --> CMO["CMO<br/><small>go-to-market</small>"]
    CEO --> COO["COO<br/><small>operations</small>"]
    CEO --> CFO["CFO<br/><small>finance</small>"]
    CEO --> CLO["CLO<br/><small>legal</small>"]
    CEO --> CHRO["CHRO<br/><small>people</small>"]
    CEO --> CRO["CRO<br/><small>revenue</small>"]

    COS --> RK["Research & Knowledge<br/><small>3 profiles</small>"]
    CTO --> ENG["Engineering<br/><small>17 profiles in 6 teams</small>"]
    CPO --> PRD["Product & Design<br/><small>2 profiles</small>"]
    CMO --> MKT["Marketing & Content<br/><small>5 profiles</small>"]
    COO --> OPS["Operations & Assurance<br/><small>2 profiles</small>"]
    CRO --> REV["Revenue<br/><small>2 profiles</small>"]

    ORC -.->|routes to any specialist| ENG
    ORC -.-> PRD
    ORC -.-> MKT
    ORC -.-> RK
    ORC -.-> OPS
    ORC -.-> REV

    classDef human fill:#fde68a,stroke:#b45309,color:#111
    classDef exec fill:#dbeafe,stroke:#1d4ed8,color:#111
    classDef staff fill:#ede9fe,stroke:#6d28d9,color:#111
    classDef group fill:#f3f4f6,stroke:#6b7280,color:#111
    class P human
    class CEO,CTO,CPO,CMO,COO,CFO,CLO,CHRO,CRO exec
    class COS,ORC staff
    class RK,ENG,PRD,MKT,OPS,REV group
```

CFO, CLO and CHRO are single-person functions with no specialist teams. They mostly consult other executives (see [Executive cross-links](#executive-cross-links)).

## Divisions

The division charts show each team's reporting lines and its main handoffs. The [Roster](#roster) lists every dotted line.

### Office of the CEO

```mermaid
flowchart TD
    CEO["CEO"] --- COS["Chief of Staff"]
    CEO --- ORC["Orchestrator"]
    COS --> RES["researcher<br/><small>evidence, synthesis</small>"]
    COS --> WON["wonderer<br/><small>lateral exploration</small>"]
    COS --> CUR["curator<br/><small>knowledge graph, notes</small>"]
    WON -.->|leads worth digging into| RES
    RES -.->|findings to file| CUR

    classDef exec fill:#dbeafe,stroke:#1d4ed8,color:#111
    classDef staff fill:#ede9fe,stroke:#6d28d9,color:#111
    class CEO exec
    class COS,ORC staff
```

### Technology (CTO)

```mermaid
flowchart TD
    CTO["CTO"]

    subgraph ARCH["Architecture & Planning"]
        TA["technical-architect ★"] --> IP["implementation-planner"]
    end
    subgraph DEL["Delivery"]
        SDD["spec-driven-development ★"] --> BE["backend-engineer"]
        SDD --> FE["frontend-engineer"]
        SDD --> DBG["debugger"]
    end
    subgraph DATA["Data & ML"]
        DA["data-architect ★"] --> DE["data-engineer"]
        DA --> DS["data-scientist"]
        DA --> ML["ml-engineer"]
    end
    subgraph PLAT["Platform & Reliability"]
        PE["platform-engineer"]
        SRE["site-reliability-engineer"]
    end
    subgraph QUAL["Quality & Security"]
        QA["qa-engineer"]
        REV["reviewer"]
        SEC["security-engineer"]
    end
    subgraph DX["Developer Experience"]
        TW["technical-writer"]
        OSS["oss-contributor"]
    end

    CTO --> TA
    CTO --> SDD
    CTO --> DA
    CTO --> PE
    CTO --> SRE
    CTO --> QA
    CTO --> REV
    CTO --> SEC
    CTO --> TW
    CTO --> OSS

    TA -.->|architecture pyramid| IP
    IP -.->|milestone plan| SDD
    DA -.->|data constraints| TA
    TA -.-> PE
    PE -.-> SRE
    REV -.->|review| SDD
    SEC -.->|threat model| TA
    REV -.->|design-level security issues| SEC
    QA -.->|test strategy| BE
    QA -.->|test strategy| FE
    DS -.->|models to productionize| ML

    classDef exec fill:#dbeafe,stroke:#1d4ed8,color:#111
    class CTO exec
```

★ = team lead.

### Product (CPO)

```mermaid
flowchart TD
    CPO["CPO"] --> PM["product-manager"]
    CPO --> UX["ux-designer"]
    PM -.->|requirements| TA["technical-architect"]
    PM -.->|specs| SDD["spec-driven-development"]
    UX -.->|designs| FE["frontend-engineer"]

    classDef exec fill:#dbeafe,stroke:#1d4ed8,color:#111
    classDef ext fill:#fff,stroke:#9ca3af,stroke-dasharray:4 3,color:#555
    class CPO exec
    class TA,SDD,FE ext
```

### Marketing & Content (CMO)

```mermaid
flowchart TD
    CMO["CMO"] --> BD["brand-designer"]
    CMO --> SEO["seo-specialist"]
    CMO --> ED["editor ★<br/><small>managing editor</small>"]
    ED --> WR["writer"]
    ED --> CE["copy-editor"]

    WR -.->|draft| ED
    ED -.->|structurally sound| CE
    CE -.->|clean copy| VER["verifier"]
    SEO -.->|search brief| WR
    BD -.->|voice guide| WR
    BD -.->|voice guide| CE

    classDef exec fill:#dbeafe,stroke:#1d4ed8,color:#111
    classDef ext fill:#fff,stroke:#9ca3af,stroke-dasharray:4 3,color:#555
    class CMO exec
    class VER ext
```

### Operations & Assurance (COO)

```mermaid
flowchart TD
    COO["COO"] --> KAN["kanban-strategist<br/><small>flow, WIP, board design</small>"]
    COO --> VER["verifier<br/><small>independent pass/fail gate</small>"]
    VER -.->|gate| SDD["spec-driven-development"]
    VER -.->|gate| CE["copy-editor"]

    classDef exec fill:#dbeafe,stroke:#1d4ed8,color:#111
    classDef ext fill:#fff,stroke:#9ca3af,stroke-dasharray:4 3,color:#555
    class COO exec
    class SDD,CE ext
```

### Revenue (CRO)

```mermaid
flowchart TD
    CRO["CRO"] --> AE["account-executive<br/><small>new business, proposals, close</small>"]
    CRO --> CSM["customer-success-manager<br/><small>onboarding, health, renewals</small>"]

    AE -.->|closed deal handoff| CSM
    CSM -.->|expansion opportunity| AE
    CMO["CMO"] -.->|positioning, battle cards| AE
    AE -.->|feature gaps from deals| PM["product-manager"]
    CSM -.->|customer feedback| PM
    CSM -.->|onboarding, support workflows| COO["COO"]
    SRE["site-reliability-engineer"] -.->|incident status| CSM

    classDef exec fill:#dbeafe,stroke:#1d4ed8,color:#111
    classDef ext fill:#fff,stroke:#9ca3af,stroke-dasharray:4 3,color:#555
    class CRO exec
    class CMO,PM,COO,SRE ext
```

### Executive cross-links

Solid lines are the CEO's mandates; dotted lines are the handoffs the executive profiles declare between each other in their `AGENTS.md`.

```mermaid
flowchart LR
    CEO --> CTO & CPO & CMO & COO & CFO & CLO & CHRO & CRO
    CPO -.->|market analysis| CMO
    CPO -.->|opportunity sizing| CFO
    CPO -.->|roadmap bets| CTO
    CMO -.->|CAC / LTV| CFO
    CLO -.->|regulatory limits| CPO
    CLO -.->|license / IP risk| CTO
    CLO -.->|compliance costs| CFO
    CLO -.->|employment law| CHRO
    CHRO -.->|headcount, comp| CFO
    CHRO -.->|capability gaps| CPO
    COO -.->|ops costs| CFO
    COO -.->|deployment ops| CTO
    CFO -.->|tech investment ROI, TCO| CTO
    CMO -.->|pipeline targets| CRO
    CRO -.->|forecast, discount guardrails| CFO
    CRO -.->|win/loss, customer feedback| CPO
    CRO -.->|order-to-cash, onboarding| COO
    CRO -.->|contract terms| CLO
```

## Main workflows

How work moves across the chart, from mandate to shipped output.

```mermaid
flowchart LR
    subgraph Strategy
        CEO --> CPO --> PM["product-manager"]
    end
    subgraph Build
        TA["technical-architect"] --> IP["implementation-planner"] --> SDD["spec-driven-development"]
        SDD --> IMPL["backend / frontend"]
        IMPL --> REV["reviewer"] --> QA["qa-engineer"]
    end
    subgraph Content
        WR["writer"] --> ED["editor"] --> CE["copy-editor"]
    end
    subgraph Run
        PE["platform-engineer"] --> SRE["site-reliability-engineer"]
    end
    subgraph Revenue
        AE["account-executive"] --> CSM["customer-success-manager"]
    end
    CSM -->|feedback| PM
    PM --> TA
    QA --> VER{{"verifier"}}
    CE --> VER
    VER -->|pass| PE
    VER -->|pass| PUB(["publish"])
    VER -->|fail| SDD
```

## Roster

This table is the source of truth. Each profile's `AGENTS.md` ends with an **Org Position** section (division, reports to, direct reports, works with) that mirrors its row here. Dotted lines are two-way: list a link on one row and the script shows it on both profiles. After changing a row, run `python3 scripts/sync_org_positions.py` to regenerate those sections. Don't edit them by hand.

| Profile | Division | Reports to | Dotted lines (handoffs, consults) |
|---|---|---|---|
| ceo | Office of the CEO | Human principal | all executives |
| chief-of-staff | Office of the CEO | CEO (staff) | CTO, CPO, CFO, COO, CHRO, orchestrator; human principal |
| orchestrator | Office of the CEO | CEO (staff) | routes to any specialist |
| researcher | Research & Knowledge | Chief of Staff | orchestrator, wonderer, writer |
| wonderer | Research & Knowledge | Chief of Staff | researcher, debugger, writer, product-manager, editor |
| curator | Research & Knowledge | Chief of Staff | researcher, orchestrator |
| cto | Technology | CEO | CFO, COO, CLO, platform-engineer, SRE |
| technical-architect | Technology · Architecture & Planning (lead) | CTO | product-manager, data-architect, implementation-planner |
| implementation-planner | Technology · Architecture & Planning | technical-architect | spec-driven-development, data-architect, product-manager |
| spec-driven-development | Technology · Delivery (lead) | CTO | orchestrator, product-manager, verifier |
| backend-engineer | Technology · Delivery | spec-driven-development | frontend-engineer, data-engineer |
| frontend-engineer | Technology · Delivery | spec-driven-development | ux-designer, backend-engineer |
| debugger | Technology · Delivery | spec-driven-development | orchestrator, SRE |
| data-architect | Technology · Data & ML (lead) | CTO | technical-architect, implementation-planner |
| data-engineer | Technology · Data & ML | data-architect | backend-engineer, platform-engineer |
| data-scientist | Technology · Data & ML | data-architect | CPO, CFO, product-manager |
| ml-engineer | Technology · Data & ML | data-architect | platform-engineer, data-scientist |
| platform-engineer | Technology · Platform & Reliability | CTO | technical-architect, SRE, security-engineer, implementation-planner, product-manager, data-architect |
| site-reliability-engineer | Technology · Platform & Reliability | CTO | platform-engineer, debugger, COO, technical-architect, implementation-planner, product-manager, data-architect, researcher |
| qa-engineer | Technology · Quality & Security | CTO | reviewer, verifier, backend-engineer, frontend-engineer |
| reviewer | Technology · Quality & Security | CTO | spec-driven-development, verifier |
| security-engineer | Technology · Quality & Security | CTO | technical-architect, platform-engineer, CLO, reviewer |
| technical-writer | Technology · Developer Experience | CTO | writer, editor |
| oss-contributor | Technology · Developer Experience | CTO | CLO (licensing), reviewer |
| cpo | Product | CEO | CMO, CFO, CTO, technical-architect |
| product-manager | Product | CPO | technical-architect, data-architect, spec-driven-development |
| ux-designer | Product | CPO | frontend-engineer, brand-designer |
| cmo | Marketing & Content | CEO | CPO, CFO |
| brand-designer | Marketing & Content | CMO | ux-designer, writer, copy-editor |
| seo-specialist | Marketing & Content | CMO | writer, editor |
| editor | Marketing & Content · Content Studio (lead) | CMO | writer, copy-editor |
| writer | Marketing & Content · Content Studio | editor | researcher, editor |
| copy-editor | Marketing & Content · Content Studio | editor | editor, verifier, writer (author queries) |
| coo | Operations & Assurance | CEO | CTO, CFO, product-manager, SRE |
| kanban-strategist | Operations & Assurance | COO | orchestrator |
| verifier | Operations & Assurance | COO | reviewer, qa-engineer, copy-editor |
| cfo | Finance | CEO | CTO, COO, CPO, CMO, CHRO, CLO, product-manager |
| clo | Legal | CEO | CPO, CTO, CFO, CHRO |
| chro | People | CEO | CLO, CFO, CPO |
| cro | Revenue | CEO | CMO, CFO, CPO, COO, CLO |
| account-executive | Revenue | CRO | customer-success-manager, CMO, product-manager, CLO, CFO, researcher |
| customer-success-manager | Revenue | CRO | product-manager, COO, SRE, technical-writer, data-scientist |

## Where to start

| You want to… | Start with |
|---|---|
| Hand off your inbox, calendar or decision queue | chief-of-staff |
| Get a question answered that needs several specialists | orchestrator |
| Set strategy or make a cross-domain trade-off | ceo |
| Decide what to build, or for whom | cpo → product-manager |
| Build a feature from a spec | spec-driven-development |
| Design a system | technical-architect |
| Publish an article | writer → editor → copy-editor → verifier |
| Investigate something | researcher (or wonderer first, to widen the search) |
| Set revenue targets, forecast or design the sales and success model | cro |
| Qualify a deal, plan discovery or write a proposal | account-executive |
| Onboard a customer, assess account health or plan a renewal | customer-success-manager |
