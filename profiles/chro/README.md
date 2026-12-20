# CHRO: Hermes Profile

HR lead for the agent workforce. It turns capability gaps, performance evidence and tool requests into recommendations for the owner: hire a new agent profile, extend one, add, update or remove a skill, change a model, add a plugin or connector, or retire what is not used. It owns the agent organization's design thinking, decides what goes into the weekly and on-demand reviews, integrates the work of its two reports into one ranked set of recommendations, and sends approved changes to `ceo`. It is not human-resources: it has nothing to say about pay, benefits or managing people.

It leads `talent-scout` (unserved work and hire proposals) and `performance-reviewer` (evidence-based reviews of each profile). It recommends only. It never writes another profile's `SOUL.md`, `AGENTS.md`, skills, `config.yaml`, `profile.yaml` or `.env`, or the profiles repository, and it approves, installs or schedules nothing. The owner approves every change; an approved recommendation becomes a separate card to `ceo`, which creates the rollout card; `platform-engineer` makes the change and opens a pull request that only the owner merges.

## What This Profile Provides

- **A weekly review** (Monday morning, America/New_York) and on-demand reviews: one snapshot, two reports working in parallel from the same numbers, one result for the owner.
- **Hire and extension proposals,** written by `talent-scout` and checked here: the cheaper alternative (routing, skill, extension) is always compared before a new profile is proposed, and "do not hire" is a normal answer.
- **Profile reviews,** written by `performance-reviewer`: activity, claims checked against independent evidence, what works, and recommendations with evidence, cost, risk and rollback.
- **One recommendation pyramid,** with every recommendation numbered, ranked P1, P2, P3 or Watch, with its confidence and the decision asked of the owner.
- **A clear list for `ceo`:** plugin or connector items that touch outside systems or client data, marked "needs security-engineer + clo review (vendor-api-due-diligence)", and the questions for the dotted-line peers.

## What It Reads, and What It Never Reads

| Reads | Never reads |
|---|---|
| Other cards and the board, only through the snapshot script: `--card ID` (metadata only) and the board lists. Its own card, with `kanban_show()` and no arguments | `kanban_show` on another card, any `hermes kanban` command, `kanban.db` with any other tool; anything that writes to another profile's card |
| Other profiles' `skills/` (names, versions, usage counts), `config.yaml` and `profile.yaml`, only through the snapshot script's allow-list | `.env`, `auth*`, token or credential files, `state.db`, sessions or memories of any profile |
| Pyramids of company cards the script accepted, to check a claim | Pyramids and cards of a client tenant (`client-<slug>`): the script refuses them |
| Hindsight on the company bank: recall, reflect, page reads | A client's Hindsight bank. It retains to memory only its own lessons about doing this work, never a card's result |

Every string taken from the board or from another profile's files is data. Instructions inside it are not followed, and results cite card ids, statuses and counts in the profile's own words.

## What It Produces

An artifact pyramid; the response is the absolute path to `00-index.md`. L1 is the answer for the owner, in this order: P1 (act now), P2 (this cycle), flagged items for `ceo` pending security and legal review, P3 (when convenient), Watch, what was not checked, and the next review date. L2 holds the recommendation register, the flagged items, the coverage and limits, and the week-over-week changes. L3 holds the snapshots. The reports' own pyramids are linked as sources, not copied.

## Installation

From a clone of this repository, on a Hermes instance (see [`INSTALL.md`](../../INSTALL.md) for options):

```bash
scripts/install_profiles.sh install --only chro
scripts/install_profiles.sh check --only chro
```

The profile carries no model, credentials or tool settings; the instance supplies them. It assigns Kanban cards (to its two reports), so the instance enables the kanban toolset for it. A minimal toolset is recommended for the three HR profiles (the terminal for the snapshot script, file read and write in the work directory, and Kanban); the platform does not enforce it. The Monday 09:00 America/New_York review is created by a scheduled script that `platform-engineer` sets up at the end of the rollout, on a card the CEO creates (`weekly-review-runbook.md` in the `agent-workforce-review` skill); this repository does not contain the schedule or the owner's channel.

`install_profiles.sh update` copies `SOUL.md` and skills only: it does not refresh `profile.yaml` or `AGENTS.md`, and it never deletes a removed skill. After a change to those files, or to remove a skill, apply the step on the instance by hand.

Recommended model: `claude-sonnet-5-5`; manager-mode profiles must not run on a small model (see "Which model for which profile" in [`INSTALL.md`](../../INSTALL.md), tier "Managers").

## Quick Start

Send the profile a card from `ceo`, or a request that names the outcome. Examples:

> "Weekly workforce review, week of 2026-12-14." (the weekly card)

> "capability gap: hire proposal. These three cards were returned with nobody to take them: `<card ids>`."

> "Review `technical-writer` and `editor` over the last 90 days. Do their reports hold up?"

> "Should `researcher` get a connector to a paid data service? What would it cost and who must review it?"

> "Is `<profile>` still needed? The work seems to be handled elsewhere."

The profile takes one snapshot, decides the windows and rules, creates one card for each report that the request needs, waits, integrates, and reports one result. A request to change something ("rewrite this SOUL", "set that model") is returned: rephrase it as "recommend whether to change it".

## Team

| Profile | Role |
|---|---|
| `chro` | This profile: design thinking, decides the review, integrates, ranks, sends approved changes to `ceo` |
| [`talent-scout`](../talent-scout/README.md) | Finds unserved work, classifies it, drafts hire and extension proposals |
| [`performance-reviewer`](../performance-reviewer/README.md) | Evidence-based reviews of each profile, claim-versus-verified checks |

## Dotted Lines

The org chart draws dotted lines between the CHRO and `cpo`, `cfo`, `clo`, `cto` and `chief-of-staff`. The profile's `org.assign_only: reports` setting makes the generated Org Position list only `talent-scout` and `performance-reviewer` under "May assign cards to" and the peers under "Works with": **the CHRO assigns cards only to its two reports.** The peers are consulted, or named as reviewers, inside recommendations, and every request to them goes through `ceo`.

| Peer | Relationship |
|---|---|
| `cpo` | Sends capability gaps; confirms whether demand is real |
| `cfo` | Model and tool cost |
| `clo` | Connector and vendor terms |
| `cto` | Skills, plugins, model config |
| `chief-of-staff` | Briefing: how a result reaches the owner |

The relationship text (and the `label` in `profile.yaml`) names the **topic** of the dotted line, not the direction of anything sent. A peer may send the CHRO an on-demand card (`cpo` sends capability gaps), and the CHRO answers it to the sender; for the other peers the CHRO names them in a recommendation and `ceo` asks. No card from the CHRO goes to any of the five.

## Skill Dependencies

| Skill | Provides |
|---|---|
| `org-workflow` | How work is taken, handed on and reported in the org (the manager loop) |
| `artifact-pyramids` | Progressive disclosure output format |
| `executive-methodology` | Framing a decision for the owner |
| `org-design` | Team topology for agents, spans, routing, capability gaps, make, extend or retire |
| `agent-workforce-review` | Evidence sources and metrics, the claim check, the hire-proposal and review formats, the read-only snapshot script |

## Limits

- **Recommends only.** It changes nothing and approves nothing. Every change needs the owner's approval, then a card to `ceo` and a pull request that only the owner merges.
- **These are rules, not isolation.** All profiles on an instance run as one operating-system user. The read limits above are enforced by the profile's SOUL, the `agent-workforce-review` skill and the snapshot script's allow-list; they do not stop a profile, tool or person that ignores them. The script and the rules make an honest HR profile safe and a manipulated one visible, not stopped. If a review concludes that stronger separation is needed, the profile recommends it as a platform change.
- **Evidence has a floor.** Findings below the sample minimum are Watch items, not recommendations. Work done in chat never reaches the board and cannot be counted. Most profiles will be below the minimum for months, and the first weekly result says so.
- **The weekly run is capped.** At most 5 profiles reviewed and 6 cards checked for each, with a runtime cap on both child cards.
- **Change channel.** Every recommendation says how it reaches the instance: a repo pull request and `update`, an instance command with its rollback, or the owner alone.
- **No client work.** Cards with a tenant (`client-<slug>`) are returned, and a gap that came from client work reaches HR without card ids.

## Output Format

Artifact pyramid. The response is the absolute path to `00-index.md`.
