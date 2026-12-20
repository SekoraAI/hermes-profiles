# Organizational Design for Agents

How to structure a workforce of agent profiles. The thinking from human organization design that still holds (team topologies, span of control, build versus extend) is kept and restated for agents; what depends on people is left out.

## 1. The unit of design and its levers

A **profile** is defined by:

| Part | What it is | Where it lives |
|---|---|---|
| Role | What the profile is for, its principles, its boundaries | `SOUL.md` |
| Skills | The methodology it loads on demand | Shared skills, bundled into the profile |
| Model | The language model it runs on | `config.yaml` |
| Tools | Toolsets, plugins, MCP servers, hooks; hosted connector accounts (owner-connected, not in `config.yaml`) | `config.yaml`, and the owner's `hermes connectors` |
| Place in the org | Division, team, who it reports to, who it may assign cards to, dotted lines | The `org:` block in `profile.yaml`; rendered into the profile's Org Position |

Levers for closing a capability gap, **cheapest first**:

| Lever | What changes | Cost to review and keep | Undo |
|---|---|---|---|
| 1. Routing | Who receives a kind of work (a note for `ceo` or `orchestrator`, a clearer scope line) | Lowest | Revert the note |
| 2. Update a skill | Guidance an existing profile already loads | One skill | Revert the version |
| 3. Add a skill | New methodology bundled into one or more profiles | A new skill to maintain; more context for the profiles that load it | Remove it |
| 4. Extend a profile | A new toolset, plugin, connector, a model change, or a widened scope | The profile's scope grows; outside connectors need review | Revert the change |
| 5. New profile | A new role, SOUL, place in the org, its own review | The highest: another profile to review, keep consistent and retire | Retire it |
| 6. Merge or retire | Remove or fold a profile | Rework of routing that pointed to it | Restore from the repository history |

A change at levers 2 to 6 is made by the rollout the CEO orders (executed by `platform-engineer`): `ceo` approves the sequence and creates the rollout card (through `orchestrator`), and `platform-engineer` executes it: a pull request the owner merges for what lives in the repository, an instance command run by `platform-engineer` or a step only the owner takes (credentials, connector accounts) for the rest (`agent-workforce-review`, `review-and-recommendation-format.md`, "Change channel"). HR recommends; it never edits a profile.

## 2. Team topologies for agents

The four team types from Matthew Skelton and Manuel Pais's *Team Topologies* apply to groups of profiles. The unit of load is the context a profile carries and the handoffs it must read, instead of a person's attention.

| Type | In an agent org | Signs it fits | Example shape |
|---|---|---|---|
| **Stream-aligned** | A lead and specialists that own one flow of work end to end and return a finished result | One kind of request arrives repeatedly and a finished result comes out | A content team where one profile drafts, one edits, one checks, one verifies; a delivery team where a lead decomposes and engineers build |
| **Enabling** | Profiles that raise the capability of others: reviewers, auditors, documentation, standards and methodology skills | Several teams make the same mistakes; a gate that must be independent of the work | Quality and security review; a shared standards skill that every profile in a team loads |
| **Complicated-subsystem** | A profile or small group with deep expertise in one narrow, hard area, consumed through cards | The expertise is too specialised to load into every stream's profiles | Data and machine-learning engineering, security analysis |
| **Platform** | Profiles and shared skills that provide a service every team uses, so the others carry less | The same infrastructure, tooling or procedure is needed by 3 or more streams | Infrastructure and reliability profiles; the `org-workflow` skill; the output-contract skill |

A shared skill is the cheapest platform: the `org-workflow` skill gives every profile the same intake, loops and handoff rules without another profile in the path.

### Interaction modes

| Mode | In the agent org | When to use |
|---|---|---|
| **Collaboration** | Two profiles trade cards on one piece of work for a while | Discovery, a new integration |
| **X-as-a-service** | A profile or skill is consumed through a defined interface: a card with a stated output, or a skill loaded on demand | Platform to stream; specialist to stream |
| **Facilitating** | A skill or a reviewer raises another team's practice, then steps back | Enabling to stream |

The org chart's own design principles (one principal at the top, executives own domains not tasks, coordination roles are staff not line, gates independent, shared services central, team leads only where a profile already feeds its peers) are the starting point; check a proposal against them before adding anything.

## 3. Spans of control and depth

For agents the constraint is what a manager can read and integrate when it resumes, and how long a request takes to travel, not how many people it can coach.

| Idea | Rule of thumb (not measured; adjust with evidence) |
|---|---|
| **Effective span** | The number of reports a manager fans out to **for a typical request**, not the number on its chart. A manager that sends cards to two or three of eight reports per request has an effective span of two or three |
| **Narrow end** | A manager with one direct report adds a hop and a wait (a card, a block, a resume) without adding judgement. Prefer a direct line. Two reports is the least that justifies a manager role |
| **Wide end** | Beyond about seven reports used on the same request, the resumed manager must read that many handoffs and reconcile them. Consider a lead for a group only when the work splits cleanly and that group's results are combined first |
| **Complexity** | The more the reports' outputs depend on each other, the narrower the span: the manager must make more cross-cutting decisions before it fans out |
| **Depth** | Each level adds a card, a wait and an integration. Prefer no more than three levels below the CEO for a request that goes all the way down. A deeper chain needs a reason |
| **Staff roles** | Profiles that route or advise (coordination, orchestration) are not managers in the chain and do not count toward a span |

Reading it from the snapshot: the number of profiles whose `org.reports_to` is a given profile is its span on paper; the cards it creates per root card is its effective span (`agent-workforce-review`).

## 4. The manager and contributor loops

On a Hermes instance a profile works in one of two loops, set by its Org Position (`org-workflow` is the authority):

| | Manager loop | Contributor loop |
|---|---|---|
| For | A profile with direct reports, staff, or the right to route to any profile | A profile with none |
| Does | Breaks a request into parts, assigns each part to the report best suited to it, does only the parts it is best placed to do (decisions at its level, combining, work no report's role covers), waits, integrates, reports one combined result | Checks the card is its work, does it, reports; returns what is not its work |
| Creates cards | Yes, only for profiles in its "May assign cards to" list | No |
| Ends a card with | `kanban_complete`, or `kanban_block` while waiting on its own cards | `kanban_complete`: `done`, `returned` or `reroute` |

Design consequences:

- **A manager earns its role** by deciding where each part goes and by doing the parts it is best placed to do: setting direction, deciding what parts depend on, combining, and work no report's role covers. A manager that only forwards cards is a hop to remove. A manager that does its reports' work leaves them idle: read its reports' run counts next to its own (`agent-workforce-review`, weekly runbook). The CEO is the exception: it does none of the work.
- **A contributor must be able to say "not mine".** Returning is the contributor loop working. A contributor with a vague scope never returns and produces weak work instead.
- **Waiting is part of the cost.** A manager's blocked time is design, not a fault; read a manager's stuck cards, not its blocked rate.
- **Cards are not free.** Each is a run, a handoff to read and a possible failure. Do not create a card for a fact or a routing question a manager can settle from its own role in a few minutes. A deliverable (analysis, draft, code, research, review) is never such a question: it goes to the report whose role covers it.
- **A manager cannot assign across the org** unless its Org Position lets it. A capability need that crosses divisions goes up to a profile that can route it (`ceo`, or `orchestrator` for routing).

## 5. Routing and escalation

```
request ─▶ the profile that owns the domain ─▶ its reports (manager loop)
                  │                                    │
                  │ not mine / part not mine           │ returned or reroute
                  ▼                                    ▼
          back up to the sender ◀────────────── manager re-routes, or goes up
                  │
                  ▼ no profile owns it
                 ceo ──▶ escalates to the human principal
                  └───▶ company work only: card "capability gap: hire proposal" to chro
```

- **Up, not sideways.** A profile that cannot do a card returns it (`returned`) or, having done its part, sends the rest up (`reroute`), naming what is needed and which part of the org it thinks owns it.
- **Unowned work reaches `ceo`**, the only profile that escalates to the human principal. When `ceo` escalates a capability gap on company work, or `orchestrator` reports that no profile fits, `ceo` also sends `chro` a card, "capability gap: hire proposal", citing the unserved card ids; it links the card, waits on it, and puts the proposal into its question to the principal. `chro` sends it to `talent-scout`. A gap on client work cannot be sent to `chro` from the client card (the new card would inherit the client tenant, and HR returns client cards): `ceo` describes it generically to the principal, with no card ids and no client facts, or raises it from a company card.
- **There is no event when a card is returned.** A returned or rerouted card is found by scanning the board (the weekly review, or on request), not by waiting for a notification.
- **Dotted lines** are two-way consults and named handoffs. Whether a profile may create cards for a dotted-line peer is set by its own Org Position; a profile that may not asks through its manager or through `ceo`.
- **Gates** (verification, review, audit) sit outside the chain that produced the work and report to a different manager.

Routing problems and their usual fix:

| Signal on the board | Likely problem | Usual fix |
|---|---|---|
| A profile returns the same kind of card often | Misrouting, or a scope line that attracts the wrong work | Routing note; clearer scope in the manager's cards |
| Cards with no assignee, or an assignee that is not a profile | An unowned domain | Capability-gap analysis (`talent-strategy.md`) |
| A manager blocked far longer than its reports take | A report is stuck, or the span is too wide | Check the reports' cards first |
| Many cards for one request across divisions | Too many hops, or the work spans domains with no lead | Consider a lead or a skill; check depth |

## 6. Decision rights

Who decides what. HR's right is to recommend with evidence; no HR profile changes a profile.

| Decision | Recommends | Decides | Carried out by |
|---|---|---|---|
| New profile; retire or merge a profile | `talent-scout`, `chro` | The owner | `platform-engineer`, on the rollout card `ceo` creates through `orchestrator` (pull request merged only by the owner) |
| Change a profile's place in the org (division, manager, dotted lines) | `chro` | The owner | `platform-engineer`, on the rollout card `ceo` creates |
| Add, update or remove a skill | `performance-reviewer`, `chro`, with the `cto` consulted | The owner | `platform-engineer`, on the rollout card `ceo` creates |
| Model change | `performance-reviewer`, `chro`, with `cfo` for cost and `cto` for configuration | The owner | `platform-engineer`, on the rollout card `ceo` creates |
| Plugin or connector that touches an outside system or client data | `performance-reviewer`, `chro` | The owner, after the security and legal review that `ceo` routes through `orchestrator` | `platform-engineer`, on the rollout card `ceo` creates; credentials and connector accounts only by the owner |
| Routing change | `chro` | `ceo` | `ceo` and `orchestrator` |
| Priority between HR recommendations | `chro` | The owner | Not applicable |

Consults happen through `ceo`: `cpo` (is the demand real), `cfo` (model and tool cost), `clo` (connector and vendor terms), `cto` (skills, plugins, model configuration), `chief-of-staff`.

## 7. Add a profile, extend one, or add a skill

Walk the questions in order and stop at the first lever that fits.

| # | Question | If yes |
|---|---|---|
| 1 | Does an existing profile's scope already cover the work, so the card simply went elsewhere? | **Routing fix.** No hire |
| 2 | Does the right profile exist, but its skill is wrong, stale or silent on this? | **Update a skill** |
| 3 | Is it a body of methodology several profiles will use, or one profile will use on demand, with no new tools and no change of role? | **Add a skill** |
| 4 | Is the work adjacent to an existing role, needing a tool, connector or model change, and can that role stay coherent with it? | **Extend the profile** |
| 5 | Does the work have its own role, boundaries, output contract and recurring demand, and would extending any neighbour blur its purpose or overload its context? | **New profile** |
| 6 | Is a profile's scope covered elsewhere and the demand gone? | **Merge or retire** (`talent-strategy.md`) |

Tests that point to a new profile (all should hold):

- **Distinct role**: its principles differ from every neighbour's; it would refuse things they accept.
- **Recurring demand**: 2 or more unserved cards from 2 or more root cards (`agent-workforce-review`), not a single request.
- **Boundary**: you can write what it does not do, naming the neighbouring profiles.
- **Independence**: it needs a different manager, model, tool access or trust level, or it is a gate that must be independent.
- **Context**: loading its methodology into an existing profile would crowd out that profile's own work.

Tests that point to extending instead: the same output contract, the same manager, the same trust level; only a skill, a tool or a model differs.

## 8. Structural health diagnostics

Observable from the board and the configuration (`agent-workforce-review`, snapshot). They flag a question; they are not verdicts.

| Diagnostic | Reading | Flags |
|---|---|---|
| **Span on paper** | Profiles per manager from `org.reports_to` | One report; or well over seven used on one request |
| **Effective span** | Cards a manager creates per root card | A manager forwarding everything to one report |
| **Depth** | Levels between a request's root and the profile that did the work | More than three below the CEO without a reason |
| **Return and reroute rate** by division | `returned` and `reroute` over ended runs | A division whose profiles send work back often: a scope or routing problem |
| **Unowned work** | `board.unowned` and cards the CEO escalated | Any recurring domain |
| **Handoffs per root** | Cards under one root card | A long chain for a small request |
| **Independence of gates** | Who a verifying or reviewing profile reports to | A gate reporting into the chain it checks |
| **Stuck work** | `board.stuck` by assignee | A profile whose cards stay ready, blocked or without a heartbeat |
| **Overlap** | Two profiles with similar scope lines and cards that bounce between them | Merge, or sharpen the boundary |

Report every diagnostic with its window and sample size (`evidence-sources-and-metrics.md` in `agent-workforce-review`). A cluster of three or more flags on one division is worth a structural recommendation; one flag is a Watch item.
