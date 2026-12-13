# Hermes Profiles

Curated Hermes Agent profiles for specialist swarms. Each profile packages a role identity (SOUL.md), skill dependencies, and configuration for a specific architecture/engineering capability that can be deployed as a Hermes agent.

These profiles are **opinionated** — they use Hermes-native patterns:
- Artifact-pyramid output format (progressive disclosure, path-as-handoff)
- skill-based methodology loading (`skill_view` → load references)
- Hermes kanban for multi-agent orchestration
- Hermes profile system for role isolation

The **profiles** (SOUL.md + profile.yaml) are Hermes-specific and unlikely to work
in other harnesses. But the **skills** — the methodology directories in `skills/`
with their SKILL.md + references/ structure — follow the [Agent Skills open
standard](https://www.agensi.io/learn/agent-skills-open-standard) adopted by
Claude Code, Codex CLI, Cursor, Gemini CLI, OpenClaw, GitHub Copilot, Windsurf,
and 20+ other coding agents. Those should work anywhere.

## Repository Structure

```
hermes-profiles/
├── skills/
│   ├── agent-workforce-review/
│   ├── architecture/
│   │   ├── adr-authoring/
│   │   ├── arc42-context/
│   │   ├── architect-pyramid/
│   │   └── c4-diagramming/
│   ├── artifact-pyramids/
│   ├── automation-team-standards/
│   ├── backend-engineering/
│   ├── brand-designer/
│   ├── chief-of-staff-methodology/
│   ├── contribution-pipeline/
│   ├── copy-editor-methodology/
│   ├── curation-methodology/
│   ├── customer-success-methodology/
│   ├── data-architect/
│   ├── data-engineering/
│   ├── data-scientist/
│   ├── debugging-methodology/
│   ├── docker-management/
│   ├── editor-methodology/
│   ├── editor-review-methodology/
│   ├── editorial-methodology/
│   ├── executive-methodology/
│   ├── financial-modeling/
│   ├── frontend-engineering/
│   ├── github-pr-review/
│   ├── go-to-market/
│   ├── implementation-planning/
│   ├── kanban-guru/
│   ├── legal-strategy/
│   ├── mermaid-diagrams/
│   ├── ml-engineering/
│   ├── n8n-workflow-engineering/
│   ├── opensource-contributions/
│   ├── operational-design/
│   ├── orchestration-methodology/
│   ├── org-design/
│   ├── org-workflow/
│   ├── platform-engineering/
│   ├── product-methodology/
│   ├── product-strategy/
│   ├── qa-methodology/
│   ├── research-methodology/
│   ├── researcher-workflow/
│   ├── revenue-strategy/
│   ├── review-methodology/
│   ├── sales-methodology/
│   ├── sdd-authoring/
│   ├── sdd-review/
│   ├── sdd-verification/
│   ├── sdd-work-decomposition/
│   ├── seo-audit/
│   ├── seo-content-optimization/
│   ├── security-audit-methodology/
│   ├── site-reliability-engineering/
│   ├── software-architecture-analysis/
│   ├── strategy-frameworks/
│   ├── systematic-debugging/
│   ├── tailscale/
│   ├── technical-documentation/
│   ├── technology-radar/
│   ├── traefik/
│   ├── ux-methodology/
│   ├── verification-methodology/
│   └── wonderer-methodology/
└── profiles/
    ├── account-executive/            ← New business: discovery, qualification, proposals, close
    ├── automation-manager/           ← Automation team lead: standards, intake, triage, review
    ├── backend-engineer/             ← API implementation, service logic, database access
    ├── brand-designer/               ← Brand identity, visual systems
    ├── copy-editor/                  ← Line-level editing, proofreading
    ├── curator/                      ← Knowledge management, atomic notes
    ├── customer-success-manager/     ← Onboarding, account health, renewals, expansion
    ├── data-architect/               ← Data modeling, pipelines, governance
    ├── data-engineer/                ← Database ops, ETL, migrations, data quality
    ├── data-scientist/               ← Stats, causal inference, ML
    ├── debugger/                     ← Root cause analysis, error diagnosis
    ├── editor/                       ← Structural editing, argument coherence
    ├── frontend-engineer/            ← UI components, state management, API integration, performance
    ├── implementation-planner/       ← Work breakdown, critical path
    ├── kanban-strategist/            ← Flow optimization, WIP calibration
    ├── ml-engineer/                  ← Model training, fine-tuning, evaluation, deployment
    ├── n8n-engineer/                 ← n8n workflows, git-only: workflow JSON, branches, merge requests
    ├── orchestrator/                 ← Task decomposition, specialist routing
    ├── oss-contributor/              ← Open source contribution workflows
    ├── performance-reviewer/         ← Agent performance reviews: evidence, skill, model and plugin recommendations
    ├── platform-engineer/            ← CI/CD, IaC, container orchestration, service networking
    ├── product-manager/              ← Specs, prioritization, strategy
    ├── qa-engineer/                  ← Test strategy, automation, quality gates
    ├── researcher/                   ← Deep investigation, evidence synthesis
    ├── reviewer/                     ← Code/architecture review, quality gates
    ├── security-engineer/            ← Threat modeling, vulnerability assessment, security architecture
    ├── seo-specialist/               ← Search optimization, metadata
    ├── site-reliability-engineer/    ← SRE: reliability engineering, incident command, observability
    ├── spec-driven-development/      ← SDD: spec authoring, task decomposition, verification, phase-gate review
    ├── talent-scout/                 ← Capability gaps, hire proposals for new agent profiles
    ├── technical-architect/          ← Systems architecture: C4 + ADRs + arc42
    ├── technical-writer/             ← API docs, READMEs, AGENTS.md, developer guides
    ├── ux-designer/                  ← User journeys, accessibility
    ├── verifier/                     ← Pass/fail gatekeeping, evidence
    ├── wonderer/                     ← Lateral exploration, overlooked angles, adjacent possibilities
    └── writer/                       ← Drafting, voice, narrative flow
    │
    │   ── C-Suite Profiles ─────────────────────────────────────────
    ├── ceo/                          ← Vision-to-strategy translation, capital allocation
    ├── cto/                          ← Technology strategy, architecture governance
    ├── cfo/                          ← Financial modeling, budget enforcement
    ├── coo/                          ← Operational design, execution infrastructure
    ├── cpo/                          ← Product strategy, roadmap, market fit
    ├── cmo/                          ← Go-to-market, brand, customer acquisition
    ├── chief-of-staff/               ← Leader capacity amplification, gatekeeping, coordination
    ├── clo/                          ← Legal strategy, regulatory risk, IP
    ├── chro/                         ← Agent workforce HR: hire proposals, performance reviews
    └── cro/                          ← Revenue strategy, forecasting, sales and success model
```

Each profile carries a committed copy of the skills it declares, under its own
`skills/` directory. The shared `skills/` directory holds the canonical version.
After a skill changes, `python3 scripts/sync_skill_copies.py` refreshes the copies,
and the validator fails when a copy differs from the shared version.

## Org Chart

[`ORG-CHART.md`](ORG-CHART.md) arranges all the profiles into one organization: who reports to whom, how work is handed off between them, and which profile to start with for a given task. Its charts and roster are generated from the `org:` block in each profile's `profile.yaml` by `scripts/sync_org.py`, which also writes [`ORG-CHART.yaml`](ORG-CHART.yaml), the same org as structured data for AI agents, and an Org Position section at the end of every `SOUL.md`. On a Hermes instance the profiles follow the chart: managers split work into Kanban cards for their reports, wait for the results and report back, using the shared `org-workflow` skill. `scripts/install_profiles.sh` sets this up; see [INSTALL.md](INSTALL.md#org-workflow).

Adding a profile includes a repo-access step: the profile declares in `profile.yaml` which repository classes it may need to push to or read, and the instance provisions an identity for each write class before the profile gets repo cards: one identity per profile per repository, with the narrowest scope that works (normally one project; a wider scope, never including a client repository, needs the owner's explicit approval and a recorded reason), never shared with another profile, never for a client repository. The declaration grants nothing; grants live in the instance's own matrix. See [CONTRIBUTING.md](CONTRIBUTING.md#add-a-profile) and [INSTALL.md](INSTALL.md#repo-access).

## Using a Profile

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

Each new profile gets the model of the instance's default profile and the skills it bundles. [INSTALL.md](INSTALL.md) covers what is installed, containers, model and credential options, updating and removing.

## Contributing

Open an issue or PR. Profiles should:
- Have a clear, single responsibility
- Include a SOUL.md with first principles and output contract
- List skill dependencies explicitly
- Be Hermes-native (artifact-pyramid output, skill-based methodology loading)
- Not depend on agent-specific infrastructure (council, cashew, etc.) — these must work on a vanilla Hermes install

## License

MIT
