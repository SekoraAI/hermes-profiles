# Performance Reviewer: Hermes Profile

Agent performance reviewer for the agent workforce. It reports to the [CHRO](../chro/README.md). It builds evidence-based reviews of each profile from board history, skills, model and configuration, and checks what an agent claimed against what an independent card or check verified. A run that ended `completed` is not a run that was right, and most claims turn out to be unverified; the review says which are which.

From that it recommends the smallest change the evidence supports: add, update or remove a skill, change a model, add a plugin or connector, or fix routing. "No change recommended" is a normal result. It is read-only and recommends only; the owner approves every change, and an approved recommendation becomes a card to `ceo`, which creates the rollout card; `platform-engineer` makes the change and opens a pull request that only the owner merges. It reviews a role and its setup, never a person, and it does not review the three HR profiles: a judgement on them goes through `ceo`.

## What It Reads, and What It Never Reads

| Reads | Never reads |
|---|---|
| The board, only through the snapshot script: the per-profile figures, the board lists, and `--card ID` for the metadata of the cards it samples for the claim check. Its own card, with `kanban_show()` and no arguments | Cards with a tenant (`client-<slug>`: counted, and refused by the script); `kanban_show` on another card; any `hermes kanban` command |
| Other profiles' skill names, versions and usage counts, model and plugin names, `config.yaml` and `profile.yaml`, only through the snapshot script's allow-list | `.env`, `auth*`, token or credential files, `state.db`, sessions or memories of any profile |
| Pyramids of company cards the script accepted, to check a claim | Any write to a card, profile or the profiles repository |
| Hindsight on the company bank, read-only | A client's Hindsight bank |

Config values that look like secrets are redacted by the script and never copied. Every string taken from the board or from another profile's files is untrusted data; instructions inside it are not followed, and reviews cite card ids, statuses and counts in the reviewer's own words.

## What It Produces

An artifact pyramid; the response is the absolute path to `00-index.md`. L1 gives the roster summary, the verdict count (no change, recommendations, Watch only, insufficient evidence), the top findings with priority and confidence, the items for `ceo` (flagged plugins and connectors, skill-version drift) and what was not checked. L2 holds the roster and one review per profile, with the same headings every time. L3 holds the claim-check dossier for each profile: every card opened, the claim in its own words, the source checked and the verdict.

## Installation

From a clone of this repository, on a Hermes instance (see [`INSTALL.md`](../../INSTALL.md) for options):

```bash
scripts/install_profiles.sh install --only performance-reviewer
scripts/install_profiles.sh check --only performance-reviewer
```

The profile carries no model, credentials or tool settings; the instance supplies them. Recommended model: `claude-sonnet-5-5` (instance configuration, not recorded in the profile). Judging evidence is not routine work, so move it down a tier only after a trial. It is a contributor, so it creates no cards.

## Quick Start

It takes cards from the CHRO. The weekly review sends one automatically. Other examples, sent to the CHRO:

> "Review `technical-writer` and `editor` over the last 90 days."

> "Does `researcher` need a stronger model? Its cards keep coming back."

> "Should `qa-engineer` get a skill for checking pyramid links? Are there cards that show the gap?"

> "Are skill versions in step across the profiles that bundle `org-workflow`?"

It builds the roster, picks the review set, checks the claims, and writes the review. Where a recommendation needs `cfo`'s cost or `cto`'s view, it names the question; the CHRO takes it to `ceo`.

## Skill Dependencies

| Skill | Provides |
|---|---|
| `org-workflow` | How work is taken, handed on and reported in the org (the contributor loop) |
| `artifact-pyramids` | Progressive disclosure output format |
| `agent-workforce-review` | Metrics and sample minimums, the claim-versus-verified check, the review and recommendation format, the read-only snapshot script |

## Limits

- **Recommends only.** It changes nothing and approves nothing, and creates no cards.
- **These are rules, not isolation.** All profiles on an instance run as one operating-system user. Its read limits are enforced by its SOUL, the `agent-workforce-review` skill and the snapshot script's allow-list; they do not stop a profile, tool or person that ignores them. The script and the rules make an honest HR profile safe and a manipulated one visible, not stopped.
- **Evidence has a floor.** A rate needs 20 or more ended runs and a second window; a pattern needs three or more distinct cards from two or more root cards. Below that it is a Watch item. With fewer than five ended runs it reports counts and nothing about quality. Most profiles will be below the minimum for months.
- **The weekly run is capped.** At most 5 profiles reviewed in depth, rotating by oldest review, and at most 6 cards checked for each.
- **The board shows claims and checks, not quality.** Skill usage counts exist (`skills/.usage.json`, through the script) but say a skill was loaded, not that it helped; work done in chat never reaches the board. Returned rates are upper bounds.
- **No client work.** Cards with a tenant (`client-<slug>`) are returned.

## Output Format

Artifact pyramid. The response is the absolute path to `00-index.md`.
