# Talent Strategy for an Agent Workforce

How to know what the workforce can do, find where it falls short, choose the cheapest way to close the gap, manage a profile over its life, and plan from what the board shows. "Talent" here means capability: skills, tools, models and roles of agent profiles.

## 1. Capability inventory

The inventory answers "what can this workforce do, and who does it?". Keep one row per profile and one view per capability.

### Per profile

| Field | Source |
|---|---|
| Role in one line, division, team, manager, dotted lines | The org chart the instance provides; the profile's Org Position; snapshot `untrusted_profile.org` |
| Model and provider | Snapshot `untrusted_config.model` |
| Toolsets, plugins, MCP servers, hooks | Snapshot (names only; hosted connector accounts are not in profile files) |
| Skills with versions; declared but not installed | Snapshot `untrusted_skills`, `untrusted_declared_skills_not_installed` |
| Demand | Snapshot `kanban`: runs, cards, returned (an upper bound), reroute, blocked for a person |
| Output contract | The profile's handoffs; "not verified" when it has not been established |

### Per capability: the coverage map

List the capabilities the org's requests need (from the cards, not from a wish list), and for each: which profiles cover it, with which skill and version. Then read it for:

| Pattern | Meaning | Next step |
|---|---|---|
| **Orphan**: a capability no profile covers | A gap | Capability-gap analysis (section 3) |
| **Single point**: one profile covers a critical capability | Fragile: if it is wrong or retired, the work stops | Watch; consider a second profile only if demand is high |
| **Overlap**: two profiles cover the same capability | Routing confusion, divergent skill copies | Sharpen the boundary, align versions, or merge |
| **Drift**: the same skill at different versions in different profiles | One copy is stale or being edited alone | Update recommendation for the `cto` to consult |
| **Dead declaration**: declared but not installed | The profile believes it has a skill it does not | Update recommendation |

State the limit: an inventory built from the snapshot shows what is installed and configured, not what a profile can actually do, and the board records no skill usage.

## 2. Skill taxonomy for agent profiles

Skills sit in layers; each layer is loaded for a different reason. Placing a skill in the right layer tells you who should bundle it and how often it changes.

| Layer | What | Bundled by | Changes |
|---|---|---|---|
| **0. Organization** | How any profile works here: cards, loops, escalation, output contract, memory | Every profile | Rarely; a change touches the whole org and goes through the full review |
| **1. Role methodology** | The way of thinking for a kind of role (executive decisions, review, research, this skill) | Profiles of that kind | Occasionally |
| **2. Domain** | Knowledge and procedure for a field or tool (a workflow platform, a data stack, a documentation form) | Profiles that work in the field | When the field changes |
| **3. Team standards** | What a team agrees on for intake, definition of done, review, secrets, naming | Every profile in the team | When the team's practice changes; exceptions are written down |
| **4. Tool-bound** | A skill with scripts or tied to a plugin or connector | The profiles that run the tool | With the tool; reviewed as code |

Good skill form, which also makes a skill cheap to maintain:

- A thin `SKILL.md` index with a description that starts "Use when …" and names its triggers; detail in `references/`, one topic per file, loaded on demand.
- A version in the frontmatter, bumped for changes: patch for wording and fixes, minor for added guidance, major when the method changes and users must adapt.
- Works on a vanilla Hermes install; no dependence on infrastructure that only one deployment has.
- No secrets, no client data, no paths or names that belong to one installation.

Smells that justify an update or merge recommendation: two skills with the same trigger; a reference longer than the profile can use in one load; guidance contradicting a team standard; a script without tests; a skill that references a file that does not exist.

## 3. Capability-gap analysis

A gap is work the org needed done and did not get done. Start from the cards, not from the profile list.

### Find the evidence

- Returned and rerouted cards (the profile said "not mine" or "the rest is not mine").
- Cards with no assignee or an assignee that is not a profile.
- Cards stuck in triage or blocked with no one able to move them.
- Cards the CEO escalated as having no owner, and "capability gap: hire proposal" cards.
- Repeated workarounds in handoffs (a profile did something outside its scope because no one else would).

### Classify each unserved card

| Class | Question that decides it | Usual fix |
|---|---|---|
| **Misrouted** | Does an existing profile's scope cover it? | Routing |
| **Under-equipped** | Does the owner of the scope lack a skill, tool, connector or model for it? | Update a skill, add a skill, extend the profile |
| **Unserved** | Does no profile's scope cover it, even adjacent to one? | Extend a profile whose scope is adjacent, or a new profile |
| **Not a recurring need** | Is it a one-off? | Nothing; a one-off card to an existing profile |

### Size the gap

- Count distinct cards and distinct root cards, over a stated window. Demand is a count and a trend, not a forecast.
- Name the nearest profiles and what stopped each (`agent-workforce-review`, `hire-proposal-template.md`).
- Check the minimum evidence before recommending (`agent-workforce-review`, `evidence-sources-and-metrics.md`): below it, it is a Watch item with its trigger.

## 4. Make, extend or retire

The human "make or buy" choice becomes a ladder for an agent workforce. "Buy" is what you take from outside the instance (a plugin, an MCP server, a connector, a model from another provider). "Make" is what you write (a skill, a profile).

| Option | Use when | Watch for |
|---|---|---|
| **Fix routing** | The scope exists | Hidden demand: if the fix does not hold, the scope is not what you thought |
| **Update a skill** | The owner of the scope exists and its guidance is wrong or silent | Version drift across profiles |
| **Add a skill** | A body of methodology is missing | Context load in every profile that bundles it |
| **Extend a profile** | Adjacent scope, same trust level and manager | Scope creep: a profile that does two jobs does both worse |
| **Adopt an outside tool** (plugin, connector, MCP server) | The capability is a commodity that someone else runs well | It touches an outside system or data: needs the security and legal review; ongoing cost; a dependency you do not control |
| **Switch or add a model** | Failures trace to capability, not to skills or unclear requests | Cost (`cfo`); a model change affects every card the profile gets |
| **New profile** | The tests in `organizational-design.md`, section 7, all hold | Overlap, routing confusion, review burden |
| **Retire or merge** | The scope is covered and demand is gone | Work that still arrives and now has no owner |

| Factor | Make (skill, profile) | Adopt (tool, connector, model) |
|---|---|---|
| Time to value | A rollout cycle | Faster to try, slower to clear for review if it touches outside systems |
| Fit | Fits the org's standards and output contract | Fits the vendor's view of the work |
| Cost | Authoring and maintenance | Ongoing, set by the vendor; ask `cfo` |
| Risk | Quality of the writing | Data leaving the instance, vendor terms (`clo`), security (`security-engineer`) |
| Reversibility | Revert in the repository | Depends on the contract and the data sent |

## 5. Profile lifecycle

| Stage | What happens | Who |
|---|---|---|
| **Proposed** | A hire or extension proposal with evidence | `talent-scout`, checked by `chro` |
| **Approved** | The owner decides | The owner |
| **Rolled out** | The profile's files, org block and skills are added and checked; a pull request is opened | `platform-engineer`, on the rollout card `ceo` creates through `orchestrator`; the owner merges |
| **Probation** | The first review after 30 days and at least 20 ended runs: do the cards that prompted it get served? | `talent-scout` (served?), with `performance-reviewer` for the quality of the profile's runs |
| **Steady** | Reviewed on the weekly screen and in depth when flagged or on a rotation | `performance-reviewer` |
| **Under review for retirement** | A recommendation to retire or merge, with the evidence below | `chro`, decided by the owner |
| **Retired** | Removed or merged; routing updated; history stays in the repository | `platform-engineer`, on the rollout card `ceo` creates; the owner merges |

### Retirement and merge criteria

Recommend retirement or a merge only when the evidence covers each of these. Not every one applies to every profile; say which do.

| Criterion | Evidence |
|---|---|
| **No demand** | No cards routed to the profile in 90 days (snapshot `kanban.cards`, `runs`), and no unserved cards that it should have received |
| **Scope covered elsewhere** | Another profile's scope and skills cover it (the capability map), named |
| **Superseded** | A newer profile or skill replaces it, with a pointer |
| **Value not shown** | Its work is not confirmed by checks, or repeatedly contradicted, and an update did not fix it (`claim-vs-verified.md`) |
| **Cost exceeds value** | `cfo`'s cost input against what the profile serves |
| **Risk** | Access to systems it no longer needs, or a security finding |

Idle is not enough by itself: a standby specialist (incident response, an annual task) has little demand by design. Check whether the work still happens and who does it. A retirement recommendation names who will receive the work that still arrives, the routing change, the skills that move, and how to restore the profile (a revert in the repository).

## 6. Workforce planning from demand evidence

Planning here means deciding, from what the board shows, whether the roster fits the work. It does not mean forecasting.

### Signals

| Signal | Source | Reads as |
|---|---|---|
| Cards per profile per week | Snapshot `kanban.cards`, `runs` | Load; idle profiles |
| Returned and rerouted cards by kind | Snapshot `board` | Misrouting or unserved demand |
| Unowned and stuck cards | Snapshot `board` | Demand with no supply |
| `ceo` escalations and "capability gap" cards | Board scan | Demand the org could not place |
| Skill drift and declared skills not installed | Snapshot `untrusted_skills`, `untrusted_declared_skills_not_installed` | Maintenance debt, or an install gap |
| Cost and vendor terms | `cfo`, `clo` through `ceo` | The price of the supply |

### Rules

1. **Plan from three or more windows**, not one. A week's spike is a Watch item; the same demand across three weeks and two root cards is a trend.
2. **Do not extrapolate beyond a quarter.** Say what the evidence supports for the next review and no further.
3. **No headcount targets.** The question is whether a named piece of demand has an owner, not how many profiles the org should have.
4. **Every profile has a reason that can be checked**: the demand it serves and the evidence. A roster review lists, for each profile, that reason and the date it was last confirmed.
5. **Record what you did not see.** Work done in chat leaves no card; a plan is based on the board's view and says so.

### Cadence

| Frequency | Activity | Who |
|---|---|---|
| Weekly | The workforce review: board scan, profile screen, recommendations (`agent-workforce-review`, `weekly-review-runbook.md`) | `chro` with `talent-scout` and `performance-reviewer` |
| On demand | A "capability gap: hire proposal" card from `ceo`; a review of a named profile; a tool, model or connector question | `chro` and the reports |
| Quarterly (suggested) | A roster review: for each profile, its reason, its demand, any retirement candidates, and the skill coverage map | `chro`, requested through `ceo` |
