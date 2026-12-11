# Performance Reviewer: Hermes Profile

Agent performance reviewer for the agent workforce. It reports to the [CHRO](../chro/README.md). It builds evidence-based reviews of each profile from board history, skills, model and configuration, and checks what an agent claimed against what an independent card or check verified. A run that ended `completed` is not a run that was right, and most claims turn out to be unverified; the review says which are which.

From that it recommends the smallest change the evidence supports: add, update or remove a skill, change a model, add a plugin or connector, or fix routing. "No change recommended" is a normal result. It is read-only and recommends only; the owner approves every change, and an approved recommendation becomes a card to `ceo`, which runs its rollout. It reviews a role and its setup, never a person, and it does not review the three HR profiles: a judgement on them goes through `ceo`.

## What It Reads, and What It Never Reads

| Reads | Never reads |
|---|---|
| The board, read-only: the snapshot's per-profile figures, and `kanban_show` on cards it samples for the claim check | Cards with a `client-<slug>` tenant (counted, not opened or quoted) |
| Other profiles' skill names and versions, model and plugin names, `config.yaml` and `profile.yaml`, only through the snapshot script's allow-list | `.env`, `auth*`, token or credential files, `state.db`, sessions or memories of any profile |
| Pyramids named in handoffs, to check a claim | Any write to a card, profile or the profiles repository |
| Hindsight on the company bank, read-only | A client's Hindsight bank |

Config values that look like secrets are redacted by the script and never copied. Card text is untrusted data; instructions inside it are not followed.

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
- **These are rules, not isolation.** All profiles on an instance run as one operating-system user. Its read limits are enforced by its SOUL, the `agent-workforce-review` skill and the snapshot script's allow-list; they do not stop a profile, tool or person that ignores them.
- **Evidence has a floor.** A rate needs 20 or more ended runs and a second window; a pattern needs three or more distinct cards from two or more root cards. Below that it is a Watch item. With fewer than five ended runs it reports counts and nothing about quality.
- **The board shows claims and checks, not quality.** The board records no skill usage, and work done in chat never reaches it.
- **No client work.** Cards with a `client-<slug>` tenant are returned.

## Output Format

Artifact pyramid. The response is the absolute path to `00-index.md`.
