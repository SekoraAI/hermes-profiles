# Hermes Profiles

Hermes Agent profiles arranged as one organization. Each profile is a role (a SOUL.md identity, the skills it needs and its place in the org), and on a Hermes instance set up with `scripts/install_profiles.sh` the profiles hand work to each other along this chart (see [How work flows on an instance](#how-work-flows-on-an-instance)). Hermes does not enforce a hierarchy, and every profile can also be run on its own. The chart says:

- **who owns which domain** (solid lines: the reporting line, or who a mandate comes from), and
- **who hands work to whom** (dotted lines: handoffs, consults and quality gates).

The charts, counts and roster are generated from the `org:` block in each profile's `profile.yaml` (see [Roster](#roster)); the principles, main workflows and where-to-start table are written by hand. AI agents should read [`ORG-CHART.yaml`](ORG-CHART.yaml), the same org in a structured form.

Use it to choose an entry point, to work out where escalations go, and to keep new profiles consistent with the existing ones. To install the profiles, see [Install](#install).

The profiles (`profiles/`) are Hermes-specific. The skills (`skills/`, one directory per skill with a `SKILL.md` and `references/`) follow the [Agent Skills open standard](https://www.agensi.io/learn/agent-skills-open-standard) and should work in other coding agents too.

## Design principles

1. **One human principal at the top.** Every chain ends with the person running Hermes. The CEO profile turns that person's objectives into mandates.
2. **The C-suite owns domains, not tasks.** Each executive owns a domain and the specialists who do its work. The CEO sends a mandate down; each executive answers with a pyramid.
3. **Coordination roles are staff, not line.** The Chief of Staff and the Orchestrator support the CEO and the principal. Neither manages specialists. The Orchestrator's SOUL says it plainly: *"You are not their manager."* It routes work across every division through dotted lines.
4. **Gates are independent of the work they check.** The verifier (binary pass/fail) reports to the COO, who owns compliance and audit trails, and not to the CTO or CMO whose output it judges. The reviewer and qa-engineer stay inside engineering as part of engineering's own quality work.
5. **Shared services sit centrally.** Research, lateral exploration and knowledge curation serve every division, so they report to the Chief of Staff, who owns organizational sensing and institutional memory.
6. **Divisions with many members get team leads.** The CTO org is split into teams. A lead is named where a profile already acts as the upstream input for its peers: technical-architect for planning, spec-driven-development for delivery, data-architect for data and ML, and automation-manager for automation, where it sets the standards and reviews the work that platform specialists such as n8n-engineer build.

## Overview

<!-- BEGIN GENERATED: overview -->

```mermaid
flowchart TD
    P(["👤 Human principal"])
    ceo["CEO<br/><small>vision → strategy</small>"]
    chief_of_staff["chief-of-staff<br/><small>triage, briefing, memory</small>"]
    orchestrator["orchestrator<br/><small>decompose, route, synthesize</small>"]

    P --> ceo
    P -.->|day-to-day| chief_of_staff
    P -.->|multi-specialist work| orchestrator
    ceo --- chief_of_staff
    ceo --- orchestrator

    ceo --> cfo["CFO<br/><small>finance</small>"]
    ceo --> chro["CHRO<br/><small>agent workforce HR</small>"]
    ceo --> clo["CLO<br/><small>legal</small>"]
    ceo --> cmo["CMO<br/><small>go-to-market</small>"]
    ceo --> coo["COO<br/><small>operations</small>"]
    ceo --> cpo["CPO<br/><small>product</small>"]
    ceo --> cro["CRO<br/><small>revenue</small>"]
    ceo --> cto["CTO<br/><small>technology</small>"]

    chief_of_staff --> G_chief_of_staff["Research & Knowledge<br/><small>4 profiles</small>"]
    chro --> G_chro["People<br/><small>2 profiles</small>"]
    cmo --> G_cmo["Marketing & Content<br/><small>5 profiles in 1 team</small>"]
    coo --> G_coo["Operations & Assurance<br/><small>2 profiles</small>"]
    cpo --> G_cpo["Product<br/><small>2 profiles</small>"]
    cro --> G_cro["Revenue<br/><small>2 profiles</small>"]
    cto --> G_cto["Technology<br/><small>20 profiles in 7 teams</small>"]

    orchestrator -.->|routes to any specialist| G_chief_of_staff
    orchestrator -.-> G_chro
    orchestrator -.-> G_cmo
    orchestrator -.-> G_coo
    orchestrator -.-> G_cpo
    orchestrator -.-> G_cro
    orchestrator -.-> G_cto

    classDef human fill:#fde68a,stroke:#b45309,color:#111
    classDef exec fill:#dbeafe,stroke:#1d4ed8,color:#111
    classDef staff fill:#ede9fe,stroke:#6d28d9,color:#111
    classDef group fill:#f3f4f6,stroke:#6b7280,color:#111
    class P human
    class ceo,cfo,chro,clo,cmo,coo,cpo,cro,cto exec
    class chief_of_staff,orchestrator staff
    class G_chief_of_staff,G_chro,G_cmo,G_coo,G_cpo,G_cro,G_cto group
```

**48 profiles** across 10 divisions. CFO and CLO are single-person functions with no specialist teams; they mostly consult other executives (see [Executive cross-links](#executive-cross-links)).

<!-- END GENERATED: overview -->

## Full org chart

<!-- BEGIN GENERATED: full -->

Every profile and its reporting line; ★ marks a team lead. Dotted lines are left out here: see the division charts below, the [Roster](#roster), or `ORG-CHART.yaml`.

```mermaid
flowchart LR
    P(["👤 Human principal"])
    ceo["CEO"]
    chief_of_staff["chief-of-staff"]
    orchestrator["orchestrator"]
    subgraph D_chief_of_staff["Research & Knowledge"]
        curator["curator"]
        email_assistant["email-assistant"]
        researcher["researcher"]
        wonderer["wonderer"]
    end
    orchestrator["orchestrator"]
    cfo["CFO"]
    subgraph D_chro["People"]
        chro["CHRO"]
        performance_reviewer["performance-reviewer"]
        talent_scout["talent-scout"]
    end
    clo["CLO"]
    subgraph D_cmo["Marketing & Content"]
        cmo["CMO"]
        subgraph T_cmo_Content_Studio["Content Studio"]
            editor["editor ★"]
            copy_editor["copy-editor"]
            writer["writer"]
        end
        brand_designer["brand-designer"]
        seo_specialist["seo-specialist"]
    end
    subgraph D_coo["Operations & Assurance"]
        coo["COO"]
        kanban_strategist["kanban-strategist"]
        verifier["verifier"]
    end
    subgraph D_cpo["Product"]
        cpo["CPO"]
        product_manager["product-manager"]
        ux_designer["ux-designer"]
    end
    subgraph D_cro["Revenue"]
        cro["CRO"]
        account_executive["account-executive"]
        customer_success_manager["customer-success-manager"]
    end
    subgraph D_cto["Technology"]
        cto["CTO"]
        subgraph T_cto_Architecture___Planning["Architecture & Planning"]
            technical_architect["technical-architect ★"]
            implementation_planner["implementation-planner"]
        end
        subgraph T_cto_Automation["Automation"]
            automation_manager["automation-manager ★"]
            n8n_engineer["n8n-engineer"]
            n8n_operator["n8n-operator"]
        end
        subgraph T_cto_Data___ML["Data & ML"]
            data_architect["data-architect ★"]
            data_engineer["data-engineer"]
            data_scientist["data-scientist"]
            ml_engineer["ml-engineer"]
        end
        subgraph T_cto_Delivery["Delivery"]
            spec_driven_development["spec-driven-development ★"]
            backend_engineer["backend-engineer"]
            debugger["debugger"]
            frontend_engineer["frontend-engineer"]
        end
        subgraph T_cto_Developer_Experience["Developer Experience"]
            oss_contributor["oss-contributor"]
            technical_writer["technical-writer"]
        end
        subgraph T_cto_Platform___Reliability["Platform & Reliability"]
            platform_engineer["platform-engineer"]
            site_reliability_engineer["site-reliability-engineer"]
        end
        subgraph T_cto_Quality___Security["Quality & Security"]
            qa_engineer["qa-engineer"]
            reviewer["reviewer"]
            security_engineer["security-engineer"]
        end
    end

    P --> ceo
    ceo --- chief_of_staff
    ceo --- orchestrator
    chief_of_staff --> curator
    chief_of_staff --> email_assistant
    chief_of_staff --> researcher
    chief_of_staff --> wonderer
    ceo --> cfo
    ceo --> chro
    chro --> performance_reviewer
    chro --> talent_scout
    ceo --> clo
    ceo --> cmo
    cmo --> brand_designer
    cmo --> seo_specialist
    cmo --> editor
    editor --> copy_editor
    editor --> writer
    ceo --> coo
    coo --> kanban_strategist
    coo --> verifier
    ceo --> cpo
    cpo --> product_manager
    cpo --> ux_designer
    ceo --> cro
    cro --> account_executive
    cro --> customer_success_manager
    ceo --> cto
    cto --> technical_architect
    technical_architect --> implementation_planner
    cto --> automation_manager
    automation_manager --> n8n_engineer
    automation_manager --> n8n_operator
    cto --> data_architect
    data_architect --> data_engineer
    data_architect --> data_scientist
    data_architect --> ml_engineer
    cto --> spec_driven_development
    spec_driven_development --> backend_engineer
    spec_driven_development --> debugger
    spec_driven_development --> frontend_engineer
    cto --> oss_contributor
    cto --> technical_writer
    cto --> platform_engineer
    cto --> site_reliability_engineer
    cto --> qa_engineer
    cto --> reviewer
    cto --> security_engineer

    classDef human fill:#fde68a,stroke:#b45309,color:#111
    classDef exec fill:#dbeafe,stroke:#1d4ed8,color:#111
    classDef staff fill:#ede9fe,stroke:#6d28d9,color:#111
    class P human
    class ceo,cfo,chro,clo,cmo,coo,cpo,cro,cto exec
    class chief_of_staff,orchestrator staff
```

<!-- END GENERATED: full -->

## Divisions

The division charts show each team's reporting lines and its main handoffs. The [Roster](#roster) lists every dotted line.

<!-- BEGIN GENERATED: divisions -->

### Office of the CEO

```mermaid
flowchart TD
    ceo["CEO"]
    chief_of_staff["chief-of-staff"]
    orchestrator["orchestrator"]
    curator["curator<br/><small>knowledge graph, notes</small>"]
    email_assistant["email-assistant<br/><small>mailbox: read, summarize, draft</small>"]
    researcher["researcher<br/><small>evidence, synthesis</small>"]
    wonderer["wonderer<br/><small>lateral exploration</small>"]

    ceo --- chief_of_staff
    ceo --- orchestrator
    chief_of_staff --> curator
    chief_of_staff --> email_assistant
    chief_of_staff --> researcher
    chief_of_staff --> wonderer

    account_executive["account-executive"]
    customer_success_manager["customer-success-manager"]

    account_executive -.->|reply text for prospect emails| chief_of_staff
    customer_success_manager -.->|reply text for client emails| chief_of_staff
    researcher -.->|findings to file| curator
    wonderer -.->|leads worth digging into| researcher

    classDef exec fill:#dbeafe,stroke:#1d4ed8,color:#111
    classDef staff fill:#ede9fe,stroke:#6d28d9,color:#111
    classDef ext fill:#fff,stroke:#9ca3af,stroke-dasharray:4 3,color:#555
    class ceo exec
    class chief_of_staff,orchestrator staff
    class account_executive,customer_success_manager ext
```

### People (CHRO)

```mermaid
flowchart TD
    chro["CHRO"]
    performance_reviewer["performance-reviewer<br/><small>agent performance reviews</small>"]
    talent_scout["talent-scout<br/><small>capability gaps, hire proposals</small>"]

    chro --> performance_reviewer
    chro --> talent_scout

    classDef exec fill:#dbeafe,stroke:#1d4ed8,color:#111
    class chro exec
```

### Marketing & Content (CMO)

```mermaid
flowchart TD
    cmo["CMO"]
    subgraph T_Content_Studio["Content Studio"]
        editor["editor ★<br/><small>managing editor</small>"]
        copy_editor["copy-editor"]
        writer["writer"]
    end
    brand_designer["brand-designer"]
    seo_specialist["seo-specialist"]

    cmo --> brand_designer
    cmo --> editor
    editor --> copy_editor
    editor --> writer
    cmo --> seo_specialist

    verifier["verifier"]

    brand_designer -.->|voice guide| writer
    brand_designer -.->|voice guide| copy_editor
    copy_editor -.->|clean copy| verifier
    editor -.->|structurally sound| copy_editor
    seo_specialist -.->|search brief| writer
    writer -.->|draft| editor

    classDef exec fill:#dbeafe,stroke:#1d4ed8,color:#111
    classDef ext fill:#fff,stroke:#9ca3af,stroke-dasharray:4 3,color:#555
    class cmo exec
    class verifier ext
```

★ = team lead.

### Operations & Assurance (COO)

```mermaid
flowchart TD
    coo["COO"]
    kanban_strategist["kanban-strategist<br/><small>flow, WIP, board design</small>"]
    verifier["verifier<br/><small>independent pass/fail gate</small>"]

    coo --> kanban_strategist
    coo --> verifier

    copy_editor["copy-editor"]
    spec_driven_development["spec-driven-development"]

    verifier -.->|gate| copy_editor
    verifier -.->|gate| spec_driven_development

    classDef exec fill:#dbeafe,stroke:#1d4ed8,color:#111
    classDef ext fill:#fff,stroke:#9ca3af,stroke-dasharray:4 3,color:#555
    class coo exec
    class copy_editor,spec_driven_development ext
```

### Product (CPO)

```mermaid
flowchart TD
    cpo["CPO"]
    product_manager["product-manager"]
    ux_designer["ux-designer"]

    cpo --> product_manager
    cpo --> ux_designer

    technical_architect["technical-architect"]
    spec_driven_development["spec-driven-development"]
    frontend_engineer["frontend-engineer"]

    product_manager -.->|requirements| technical_architect
    product_manager -.->|specs| spec_driven_development
    ux_designer -.->|designs| frontend_engineer

    classDef exec fill:#dbeafe,stroke:#1d4ed8,color:#111
    classDef ext fill:#fff,stroke:#9ca3af,stroke-dasharray:4 3,color:#555
    class cpo exec
    class technical_architect,spec_driven_development,frontend_engineer ext
```

### Revenue (CRO)

```mermaid
flowchart TD
    cro["CRO"]
    account_executive["account-executive<br/><small>new business, proposals, close</small>"]
    customer_success_manager["customer-success-manager<br/><small>onboarding, health, renewals</small>"]

    cro --> account_executive
    cro --> customer_success_manager

    cmo["CMO"]
    product_manager["product-manager"]
    coo["COO"]
    site_reliability_engineer["site-reliability-engineer"]

    account_executive -.->|closed deal handoff| customer_success_manager
    cmo -.->|positioning, battle cards| account_executive
    account_executive -.->|feature gaps from deals| product_manager
    customer_success_manager -.->|customer feedback| product_manager
    customer_success_manager -.->|onboarding, support workflows| coo
    site_reliability_engineer -.->|incident status| customer_success_manager
    customer_success_manager -.->|expansion opportunity| account_executive

    classDef exec fill:#dbeafe,stroke:#1d4ed8,color:#111
    classDef ext fill:#fff,stroke:#9ca3af,stroke-dasharray:4 3,color:#555
    class cro exec
    class cmo,product_manager,coo,site_reliability_engineer ext
```

### Technology (CTO)

```mermaid
flowchart TD
    cto["CTO"]
    subgraph T_Architecture___Planning["Architecture & Planning"]
        technical_architect["technical-architect ★"]
        implementation_planner["implementation-planner"]
    end
    subgraph T_Automation["Automation"]
        automation_manager["automation-manager ★<br/><small>automation standards, intake, review</small>"]
        n8n_engineer["n8n-engineer<br/><small>n8n workflows, git-only</small>"]
        n8n_operator["n8n-operator<br/><small>n8n workflows, live REST API, draft-only</small>"]
    end
    subgraph T_Data___ML["Data & ML"]
        data_architect["data-architect ★"]
        data_engineer["data-engineer"]
        data_scientist["data-scientist"]
        ml_engineer["ml-engineer"]
    end
    subgraph T_Delivery["Delivery"]
        spec_driven_development["spec-driven-development ★"]
        backend_engineer["backend-engineer"]
        debugger["debugger"]
        frontend_engineer["frontend-engineer"]
    end
    subgraph T_Developer_Experience["Developer Experience"]
        oss_contributor["oss-contributor"]
        technical_writer["technical-writer"]
    end
    subgraph T_Platform___Reliability["Platform & Reliability"]
        platform_engineer["platform-engineer"]
        site_reliability_engineer["site-reliability-engineer"]
    end
    subgraph T_Quality___Security["Quality & Security"]
        qa_engineer["qa-engineer"]
        reviewer["reviewer"]
        security_engineer["security-engineer"]
    end

    cto --> automation_manager
    automation_manager --> n8n_engineer
    automation_manager --> n8n_operator
    cto --> data_architect
    data_architect --> data_engineer
    data_architect --> data_scientist
    data_architect --> ml_engineer
    cto --> oss_contributor
    cto --> platform_engineer
    cto --> qa_engineer
    cto --> reviewer
    cto --> security_engineer
    cto --> site_reliability_engineer
    cto --> spec_driven_development
    spec_driven_development --> backend_engineer
    spec_driven_development --> debugger
    spec_driven_development --> frontend_engineer
    cto --> technical_architect
    technical_architect --> implementation_planner
    cto --> technical_writer

    data_architect -.->|data constraints| technical_architect
    data_scientist -.->|models to productionize| ml_engineer
    implementation_planner -.->|milestone plan| spec_driven_development
    n8n_operator -.->|live checks of git-built workflows| n8n_engineer
    platform_engineer -.-> site_reliability_engineer
    qa_engineer -.->|test strategy| backend_engineer
    qa_engineer -.->|test strategy| frontend_engineer
    reviewer -.->|review| spec_driven_development
    reviewer -.->|design-level security issues| security_engineer
    security_engineer -.->|threat model| technical_architect
    automation_manager -.->|high-risk automation review requests| security_engineer
    technical_architect -.->|architecture pyramid| implementation_planner
    technical_architect -.-> platform_engineer

    classDef exec fill:#dbeafe,stroke:#1d4ed8,color:#111
    class cto exec
```

★ = team lead.

### Executive cross-links

Solid lines are the CEO's mandates; dotted lines are the labelled handoffs the executives declare between each other.

```mermaid
flowchart LR
    ceo["CEO"] --> cfo["CFO"] & chro["CHRO"] & clo["CLO"] & cmo["CMO"] & coo["COO"] & cpo["CPO"] & cro["CRO"] & cto["CTO"]
    cfo -.->|tech investment ROI, TCO| cto
    cpo -.->|capability gaps| chro
    chro -.->|model and tool cost| cfo
    chro -.->|connector and vendor terms| clo
    chro -.->|skills, plugins, model config| cto
    clo -.->|regulatory limits| cpo
    clo -.->|license / IP risk| cto
    clo -.->|compliance costs| cfo
    cmo -.->|CAC / LTV| cfo
    cmo -.->|pipeline targets| cro
    coo -.->|deployment ops| cto
    coo -.->|ops costs| cfo
    cpo -.->|market analysis| cmo
    cpo -.->|opportunity sizing| cfo
    cpo -.->|roadmap bets| cto
    cro -.->|forecast, discount guardrails| cfo
    cro -.->|win/loss, customer feedback| cpo
    cro -.->|order-to-cash, onboarding| coo
    cro -.->|contract terms| clo
```

<!-- END GENERATED: divisions -->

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

## How work flows on an instance

On an instance set up with `scripts/install_profiles.sh` (see [INSTALL.md](INSTALL.md#org-workflow)), the chart becomes the routing rule for Hermes Kanban cards:

- **Each profile knows its position.** Every `SOUL.md` ends with a generated **Org Position** section: who the profile reports to, its escalation path, its direct reports and the profiles it may assign cards to.
- **Managers split, wait and combine.** A profile with reports (the CEO, the executives, the team leads, the chief of staff and the orchestrator) follows the manager loop of the `org-workflow` skill:
  - it does the parts only its role can do;
  - it assigns the rest as cards to its reports or dotted-line peers (except a profile with `assign_only: reports`, such as `chro`, which assigns only to its own reports);
  - it waits for their results, combines them and completes its own card.
- **Contributors do the work.** A profile without reports does its own work and completes the card with its pyramid path. Work that is not its own goes back to the sender.
- **Results flow back up.** Completing a card wakes the card that waits on it, all the way up to the root card. A chat that created the root card is sent the result.
- **Unclear work goes to the CEO, then to people.** Unassigned cards go to the CEO. When no profile clearly owns the work, or the decision belongs to the principal, the CEO asks the people who run Hermes through the human channels set at install time. A gap on company work (work no profile could serve) also goes to `chro` as a hire proposal, from the CEO or from `cpo`.

```mermaid
sequenceDiagram
    participant H as Human or chat
    participant CEO as ceo
    participant CTO as cto
    participant TA as technical-architect
    participant SE as security-engineer
    H->>CEO: card (or unassigned card)
    CEO->>CTO: card: technical part
    Note over CEO: links own card behind the child, blocks on dependency
    CTO->>TA: card
    CTO->>SE: card
    Note over CTO: waits on both
    TA-->>CTO: complete: pyramid path
    SE-->>CTO: complete: pyramid path
    CTO-->>CEO: complete: combined pyramid
    CEO-->>H: complete: answer (chat and human channels notified)
    CEO--)H: if unclear: block needs_input, ask on human channels
```

## Roster

<!-- BEGIN GENERATED: roster -->

Generated from the `org:` block in each `profiles/<name>/profile.yaml`. Dotted lines are two-way: a link declared on one profile shows on both. To change the org, edit those blocks and run `uv run --with pyyaml python scripts/sync_org.py`, which also rewrites the **Org Position** section at the end of every profile's `AGENTS.md`. Don't edit generated regions by hand.

| Profile | Division | Reports to | Dotted lines (handoffs, consults) |
|---|---|---|---|
| ceo | Office of the CEO | Human principal | mandates to every executive |
| chief-of-staff | Office of the CEO | CEO (staff) | cto, cpo, cfo, coo, chro, orchestrator, account-executive, customer-success-manager, the human principal |
| orchestrator | Office of the CEO | CEO (staff) | routes to any profile |
| curator | Research & Knowledge | chief-of-staff | orchestrator, researcher |
| email-assistant | Research & Knowledge | chief-of-staff |  |
| researcher | Research & Knowledge | chief-of-staff | orchestrator, wonderer, writer, curator, account-executive, site-reliability-engineer |
| wonderer | Research & Knowledge | chief-of-staff | researcher, debugger, writer, product-manager, editor |
| cfo | Finance | CEO | cto, coo, cpo, cmo, chro, clo, product-manager, account-executive, chief-of-staff, cro, data-scientist |
| chro | People | CEO | cpo, cfo, clo, cto, chief-of-staff |
| performance-reviewer | People | CHRO |  |
| talent-scout | People | CHRO |  |
| clo | Legal | CEO | cpo, cto, cfo, account-executive, automation-manager (licensing, client work), chro, cro, oss-contributor (licensing), security-engineer |
| cmo | Marketing & Content | CEO | cpo, cfo, cro, account-executive |
| brand-designer | Marketing & Content | CMO | ux-designer, writer, copy-editor |
| seo-specialist | Marketing & Content | CMO | writer, editor |
| editor | Marketing & Content · Content Studio (lead) | CMO | seo-specialist, technical-writer, wonderer |
| copy-editor | Marketing & Content · Content Studio | editor | verifier, writer (author queries), brand-designer |
| writer | Marketing & Content · Content Studio | editor | brand-designer, copy-editor (author queries), researcher, seo-specialist, technical-writer, wonderer |
| coo | Operations & Assurance | CEO | cto, cfo, product-manager, site-reliability-engineer, chief-of-staff, cro, customer-success-manager |
| kanban-strategist | Operations & Assurance | COO | orchestrator |
| verifier | Operations & Assurance | COO | copy-editor, spec-driven-development, qa-engineer, reviewer |
| cpo | Product | CEO | cmo, cfo, cto, technical-architect, chief-of-staff, chro, clo, cro, data-scientist |
| product-manager | Product | CPO | technical-architect, data-architect, spec-driven-development, account-executive, cfo, coo, customer-success-manager, data-scientist, implementation-planner, platform-engineer, site-reliability-engineer, wonderer |
| ux-designer | Product | CPO | frontend-engineer, brand-designer |
| cro | Revenue | CEO | cfo, cpo, coo, clo, cmo |
| account-executive | Revenue | CRO | customer-success-manager, cmo, product-manager, clo, cfo, researcher, chief-of-staff |
| customer-success-manager | Revenue | CRO | product-manager, coo, site-reliability-engineer, technical-writer, data-scientist, account-executive, chief-of-staff |
| cto | Technology | CEO | cfo, chief-of-staff, chro, clo, coo, cpo |
| technical-architect | Technology · Architecture & Planning (lead) | CTO | platform-engineer, cpo, data-architect, product-manager, security-engineer, site-reliability-engineer |
| implementation-planner | Technology · Architecture & Planning | technical-architect | spec-driven-development, product-manager, data-architect, platform-engineer, site-reliability-engineer |
| automation-manager | Technology · Automation (lead) | CTO | security-engineer (secrets, exposure), clo (licensing, client work) |
| n8n-engineer | Technology · Automation | automation-manager | n8n-operator |
| n8n-operator | Technology · Automation | automation-manager | n8n-engineer |
| data-architect | Technology · Data & ML (lead) | CTO | technical-architect, implementation-planner, platform-engineer, product-manager, site-reliability-engineer |
| data-engineer | Technology · Data & ML | data-architect | platform-engineer, backend-engineer |
| data-scientist | Technology · Data & ML | data-architect | cpo, cfo, product-manager, ml-engineer, customer-success-manager |
| ml-engineer | Technology · Data & ML | data-architect | platform-engineer, data-scientist |
| spec-driven-development | Technology · Delivery (lead) | CTO | orchestrator, implementation-planner, product-manager, reviewer, verifier |
| backend-engineer | Technology · Delivery | spec-driven-development | frontend-engineer, data-engineer, qa-engineer |
| debugger | Technology · Delivery | spec-driven-development | orchestrator, site-reliability-engineer, wonderer |
| frontend-engineer | Technology · Delivery | spec-driven-development | ux-designer, backend-engineer, qa-engineer |
| oss-contributor | Technology · Developer Experience | CTO | clo (licensing), reviewer |
| technical-writer | Technology · Developer Experience | CTO | writer, editor, customer-success-manager |
| platform-engineer | Technology · Platform & Reliability | CTO | site-reliability-engineer, security-engineer, implementation-planner, product-manager, data-architect, data-engineer, ml-engineer, technical-architect |
| site-reliability-engineer | Technology · Platform & Reliability | CTO | technical-architect, implementation-planner, product-manager, data-architect, researcher, coo, customer-success-manager, debugger, platform-engineer |
| qa-engineer | Technology · Quality & Security | CTO | reviewer, verifier, backend-engineer, frontend-engineer |
| reviewer | Technology · Quality & Security | CTO | spec-driven-development, verifier, security-engineer, oss-contributor, qa-engineer |
| security-engineer | Technology · Quality & Security | CTO | technical-architect, clo, automation-manager, platform-engineer, reviewer |

Exceptions to the org rules:

- **Summary handoff.** Every handoff is the absolute path to an artifact pyramid's 00-index.md, except from a profile with `handoff: summary`: it writes no pyramid and completes its cards with a summary and metadata, which the sending profile reads from the board. Profiles: `email-assistant`.
- **Excluded from routing.** A profile with `exclude_from_routing: true` takes cards only from its manager: it is in no other profile's "May assign cards to" list, including the router's. Profiles: `email-assistant` (manager: `chief-of-staff`).

<!-- END GENERATED: roster -->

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
| Propose a new agent, review agents' performance, or recommend skill, model or plugin changes | chro |

## Install

Run the installer on the machine, or inside the container, where Hermes runs:

```bash
git clone https://github.com/SekoraAI/hermes-profiles.git
cd hermes-profiles

# Install one profile and try it
scripts/install_profiles.sh install --only researcher
hermes -p researcher chat -q "In one line, what is your role?"

# Install all of them
scripts/install_profiles.sh install
```

Each new profile gets the model of the instance's default profile and the skills it bundles. [INSTALL.md](INSTALL.md) covers what is installed, containers, model and credential options, the org workflow, updating and removing.

## Repository layout

- `profiles/<name>/`: one profile: `SOUL.md`, `profile.yaml`, `README.md`, `AGENTS.md`, `CLAUDE.md` and a copy of every skill it declares under `skills/`.
- `skills/`: the shared skill pool, the canonical version of every skill.
- `plugins/`: the Hermes plugins the installer's org setup adds.
- `scripts/`: the validator, `sync_org.py` (generates this file's charts and roster, `ORG-CHART.yaml` and each profile's Org Position), `sync_skill_copies.py` and the installer.

For the full lists, run `ls profiles` and `ls skills`, or read the [Roster](#roster).

## Contributing

Open an issue or a pull request; [CONTRIBUTING.md](CONTRIBUTING.md) covers the checks and how to add a profile or a skill. Profiles should have a single clear responsibility, a SOUL.md with first principles and an output contract, explicitly listed skills and an `org:` block, and should work on a vanilla Hermes install.

## License

MIT
