# Performance Reviewer: Hermes Profile

Agent performance reviewer for the agent workforce. It reports to the CHRO. It builds evidence-based reviews of each profile from board history, skills, model and config, checks what an agent claimed against what was verified, and recommends skill, model, plugin and connector changes with evidence and risk. It is read-only and recommends only; the owner approves every change.

TODO: usage guide (placeholder; written in a later change).

## Installation

From a clone of this repository, on a Hermes instance (see [`INSTALL.md`](../../INSTALL.md) for options):

```bash
scripts/install_profiles.sh install --only performance-reviewer
scripts/install_profiles.sh check --only performance-reviewer
```

The profile carries no model, credentials or tool settings; the instance supplies them. Recommended model: `claude-sonnet-5-5` (instance configuration, not recorded in the profile).

## Skill Dependencies

| Skill | Provides |
|---|---|
| `org-workflow` | How work is taken, handed on and reported in the org |
| `artifact-pyramids` | Progressive disclosure output format |
| `agent-workforce-review` | Agent-workforce evidence, hire-proposal and review formats (placeholder) |

## Output Format

Artifact pyramid. The response is the absolute path to `00-index.md`.
