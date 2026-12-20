---
name: org-design
description: "Use when designing or changing the structure of an agent workforce: where a profile sits, who it reports to, how work is routed and escalated, whether a capability gap needs a new profile, an extension of one, or only a skill, and when a profile should be merged or retired. Covers team topology for agents, spans of control and the Kanban manager and contributor loops, decision rights, capability inventory, skill taxonomy and workforce planning from demand evidence."
version: 2.0.1
author: Hermes Agent community
license: MIT
metadata:
  hermes:
    tags: [org-design, chro, agent-workforce, team-topology, routing, capability-gaps, skills, workforce-planning]
---

# Org Design for an Agent Workforce

Methodology for designing the structure of a workforce of agent profiles: what each profile is for, how work reaches it, who it reports to, and how the structure changes when the work changes. It is used by `chro` and `talent-scout`, and by any profile asked to judge where a new capability belongs.

A profile is a role (its SOUL), a set of skills, a model, tools (toolsets, plugins, connectors) and a place in the org (its Org Position). Designing the workforce means choosing what goes in which profile, and the cheapest change that closes a gap.

This skill is methodology only. Whoever uses it **recommends**: a structural change reaches the profiles repo through the rollout the CEO orders (executed by `platform-engineer`), as a pull request that only the owner merges. Evidence for a recommendation comes from `agent-workforce-review`.

## When to load

| Trigger | Load |
|---|---|
| Place a profile in the org, choose a manager or a team, set spans of control, decide whether a profile manages or contributes | `references/organizational-design.md` |
| Work is being returned, rerouted or has no owner; decide how it should be routed or escalated | `references/organizational-design.md` (routing and escalation) |
| Decide whether a gap needs a new profile, an extended profile or a skill | `references/organizational-design.md` (add, extend or skill), then `references/talent-strategy.md` (capability-gap analysis, make, extend or retire) |
| Take stock of what the workforce can do, check skill coverage, or plan from demand | `references/talent-strategy.md` |
| Judge whether a profile should be kept, merged or retired | `references/talent-strategy.md` (lifecycle and retirement) |

Load with `skill_view(name="org-design", file_path="references/<file>")`.

## References

| File | Content |
|---|---|
| `references/organizational-design.md` | The unit of design and the levers, ordered by cost; team topologies for agents (stream-aligned, enabling, complicated-subsystem, platform) and interaction modes; spans of control and depth; the manager and contributor loops; routing and escalation; decision rights; when to add a profile, extend one or add a skill; structural health diagnostics |
| `references/talent-strategy.md` | Capability inventory; skill taxonomy for agent profiles; capability-gap analysis with its four classes; make, extend or retire; profile lifecycle and retirement criteria; workforce planning from demand evidence |

## Principles

1. **Use the cheapest change that closes the gap.** A routing fix costs less than a skill change, a skill change less than extending a profile, extending a profile less than a new profile. Each step up adds something to review, maintain and keep consistent.
2. **Structure follows observed work.** Design from cards that were returned, rerouted, blocked or never owned, not from a picture of what an organization of this kind usually has.
3. **A profile exists for a reason that can be stated and checked.** Role, boundaries and an output contract. If its scope cannot be told apart from a neighbour's, it is a routing problem waiting to happen.
4. **Work goes up, not sideways.** A profile that cannot do a card returns it or sends it to its manager; unowned work reaches `ceo`. Dotted lines are for consults and handoffs the Org Position allows.
5. **Gates stay independent of the work they check.** A verifier, reviewer or auditor does not report to the profile whose output it judges.
6. **Say what is not known.** Roles, teams and reports come from the org chart and the cards, not from memory. Where the evidence is thin, write "not decided" or "role scope not verified".

## Output contract

The profile using this skill produces artifact pyramids. The reply is the absolute path to `00-index.md` (`artifact-pyramids`).

## Related skills

- `agent-workforce-review`: evidence sources, metrics, the hire-proposal and review formats, the read-only snapshot script.
- `org-workflow`: how cards, loops and escalation work on an instance.
- `executive-methodology`: shared decision frameworks for C-suite profiles, loaded by `chro`.
- `operational-design`: COO methodology for process design, scaling and team topology.
- `orchestration-methodology`: decomposing and routing multi-specialist work.
- `artifact-pyramids`: output contract.
