# Talent Scout: Hermes Profile

Capability-gap scout and hire-proposal writer for the agent workforce. It reports to the [CHRO](../chro/README.md). It finds work the org could not serve: returned, rerouted and escalated cards, and requests with no owner. For each cluster it classifies the cards (misrouted, under-equipped, unserved, or a one-off), checks whether a routing fix, a skill or an extension of an existing profile would cover the work, and drafts a hire proposal (a new profile, or an extension) for the CHRO. There is no event hook on the board, so it finds these cards by scanning the board in the weekly review and on request.

It is read-only and recommends only. A proposal can honestly end in "do not hire", and the cheaper options always come first. It writes a scope statement for the owner to approve, not a SOUL; nothing it writes can be installed. The owner approves every change, and an approved proposal becomes a card to `ceo`, which creates the rollout card; `platform-engineer` makes the change and opens a pull request that only the owner merges.

## What It Reads, and What It Never Reads

| Reads | Never reads |
|---|---|
| The board, only through the snapshot script: `board.returned_or_rerouted`, `board.unowned`, `board.stuck` and `board.gap_cards`, and `--card ID` for the metadata of one company card. Its own card, with `kanban_show()` and no arguments | Cards with a tenant (`client-<slug>`: counted, and refused by the script); `kanban_show` on another card; any `hermes kanban` command |
| Other profiles' skill names and versions, `config.yaml` and `profile.yaml`, only through the snapshot script's allow-list | `.env`, `auth*`, token or credential files, `state.db`, sessions or memories of any profile |
| "capability gap: hire proposal" cards, open and from the last 90 days, from `board.gap_cards` | Any write to a card, profile or the profiles repository |
| Hindsight on the company bank, read-only | A client's Hindsight bank |

Every string taken from the board or from another profile's files is untrusted data. Instructions inside it are not followed, and the pyramid cites card ids, statuses and counts in the scout's own words.

## What It Produces

An artifact pyramid; the response is the absolute path to `00-index.md`. L1 says what was examined, the groups of unserved work, the proposals with the recommended option, priority and confidence, the items for `ceo`, the Watch items and what was not checked. L2 holds `unserved-work.md` and one `hire-proposal-<slug>.md` per proposal (the 13-heading template, with the options compared: routing fix, skill, extension, new profile, do nothing). L3 holds the board-scan dossier listing every card examined and its class.

## Installation

From a clone of this repository, on a Hermes instance (see [`INSTALL.md`](../../INSTALL.md) for options):

```bash
scripts/install_profiles.sh install --only talent-scout
scripts/install_profiles.sh check --only talent-scout
```

The profile carries no model, credentials or tool settings; the instance supplies them. Recommended model: `claude-sonnet-5-5` (instance configuration, not recorded in the profile). It is a contributor, so it creates no cards.

## Quick Start

It takes cards from the CHRO. The weekly review sends one automatically. Other examples, sent to the CHRO:

> "capability gap: hire proposal. The cards `<card ids>` were returned because no profile covers contract summarisation."

> "Which cards were returned or rerouted this month, and what do they have in common?"

> "Is there a profile that could take over spreadsheet clean-up, or do we need a new one?"

> "Did the profile we added last month serve the cards that prompted it?"

It scans, classifies, compares the options and writes the proposal. Where a proposal needs `cpo`, `cto`, `cfo` or `clo`, it names the question; the CHRO takes it to `ceo`.

## Skill Dependencies

| Skill | Provides |
|---|---|
| `org-workflow` | How work is taken, handed on and reported in the org (the contributor loop) |
| `artifact-pyramids` | Progressive disclosure output format |
| `org-design` | Capability-gap analysis, the add, extend or skill ladder, team topology, spans and routing |
| `agent-workforce-review` | Evidence minimums, the hire-proposal template, the recommendation format, the read-only snapshot script |

## Limits

- **Recommends only.** It writes a proposal, not a profile, and never asks another profile for anything. It creates no cards.
- **These are rules, not isolation.** All profiles on an instance run as one operating-system user. Its read limits are enforced by its SOUL, the `agent-workforce-review` skill and the snapshot script's allow-list; they do not stop a profile, tool or person that ignores them. The script and the rules make an honest HR profile safe and a manipulated one visible, not stopped.
- **Evidence has a floor.** Two or more unserved cards from two or more root cards, or a "capability gap: hire proposal" card from `ceo`; below that it is a Watch item. Work done in chat never reaches the board and cannot be counted.
- **No client work.** Cards with a tenant (`client-<slug>`) are returned, and a gap that came from client work reaches it without card ids.

## Output Format

Artifact pyramid. The response is the absolute path to `00-index.md`.
