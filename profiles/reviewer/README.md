# Reviewer — Hermes Profile

Code and architecture reviewer — reviews PRs, runs quality gates, audits for regressions, and verifies against standards.

## Installation

```bash
git clone https://github.com/magnus919/hermes-profiles.git ~/hermes-profiles
ln -s ~/hermes-profiles/profiles/reviewer ~/.hermes/profiles/
hermes --profile reviewer
```

## Skill Dependencies

| Skill | Provides |
|---|---|
| `artifact-pyramids` | Progressive disclosure output format |
| `github-pr-review` | Posting the verdict on a GitHub PR: formal review plus the `agent-review/reviewer` check run, through the profile's own GitHub App |

## Output Format

Artifact pyramid. Response is the absolute path to `00-index.md`.
