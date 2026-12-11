# Talent Scout: Hermes Profile

Capability-gap scout and hire-proposal writer for the agent workforce. It reports to the CHRO. It finds work the org could not serve (returned, rerouted and escalated cards, requests with no owner), checks whether an existing profile or a skill could cover it, and drafts a hire proposal (a new profile, or an extension of an existing one) for the CHRO. It is read-only and recommends only; the owner approves every change.

TODO: usage guide (placeholder; written in a later change).

## Installation

From a clone of this repository, on a Hermes instance (see [`INSTALL.md`](../../INSTALL.md) for options):

```bash
scripts/install_profiles.sh install --only talent-scout
scripts/install_profiles.sh check --only talent-scout
```

The profile carries no model, credentials or tool settings; the instance supplies them. Recommended model: `claude-sonnet-5-5` (instance configuration, not recorded in the profile).

## Skill Dependencies

| Skill | Provides |
|---|---|
| `org-workflow` | How work is taken, handed on and reported in the org |
| `artifact-pyramids` | Progressive disclosure output format |
| `org-design` | Org design: team topology, spans, routing |
| `agent-workforce-review` | Agent-workforce evidence, hire-proposal and review formats (placeholder) |

## Output Format

Artifact pyramid. The response is the absolute path to `00-index.md`.
