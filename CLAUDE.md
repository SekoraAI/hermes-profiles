# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

A library of Hermes Agent **profiles** (role identities) and a shared pool of **skills** (methodology packages). It is content-only (Markdown + YAML); the only code is `scripts/validate_profiles.py` and `scripts/sync_org.py`. The content is adapted from the upstream `magnus919/hermes-profiles` (README and the `.github/` files still name that GitHub repo), and `origin` is the Sekora AI fork (`github.com/SekoraAI/hermes-profiles`). GitHub Actions is enabled on the fork: the Profile Checks workflow runs on pushes to `main` and on pull requests. Run the checks locally before pushing.

This repo holds profile and skill content only. Installing profiles into a running Hermes deployment (for example a Docker container), and configuring per-profile gateway keys, belong to that deployment's own setup docs, not here.

## Commands

```sh
# Validate all profiles and skills (needs PyYAML; there is no project venv)
uv run --with pyyaml python scripts/validate_profiles.py

# Regenerate ORG-CHART.md (generated regions) and every AGENTS.md "Org Position" from the org: blocks in profile.yaml
uv run --with pyyaml python scripts/sync_org.py          # add --check to only verify

# Once per clone: run the org sync check before every commit
git config core.hooksPath .githooks

# The README check from .github/workflows/profile-checks.yml, run by hand:
ls profiles | wc -l; grep -cE "├── [a-z].*/.*←|└── [a-z].*/.*←" README.md   # must match
ls skills   | wc -l; grep -cE "^│   [├└]── [a-z]" README.md                  # must match
```

The validator rejects: duplicate YAML keys; a profile missing any of `SOUL.md`, `profile.yaml`, `README.md`, `AGENTS.md` or `CLAUDE.md`; `skills` in `profile.yaml` that are not a mapping of `required`/`recommended` string lists; declared skills missing from the shared `skills/` pool or not reachable from the profile's own `skills/` dir; `SKILL.md` without frontmatter `name`/`description` (description ≤ 1024 chars) or without a body; absolute or broken symlinks under `profiles/`; and a missing or invalid `org:` block in `profile.yaml`, or an `ORG-CHART.md` / Org Position section that is out of date.

## Structure

- `skills/<name>/`: shared pool. `SKILL.md` is a thin index (frontmatter + triggers), and the detailed method lives in `references/`, which the agent loads on demand with `skill_view(name, file_path=...)`. Some skills also have `scripts/`, `templates/`, `assets/` or nested sub-skills (e.g. `researcher-workflow/skills/`). `skills/architecture/` is a **category** directory holding several skills (`adr-authoring`, `arc42-context`, `architect-pyramid`, `c4-diagramming`); profiles declare and link it as `architecture`.
- `profiles/<name>/`: `SOUL.md` (identity, first principles, output contract), `profile.yaml` (`description` plus `skills.required` / `skills.recommended`), `README.md` (for humans), `AGENTS.md` (triggers, loading order, handoffs), `CLAUDE.md` (a pointer that imports `AGENTS.md` with `@AGENTS.md`; put profile guidance in `AGENTS.md`, not here), and a `skills/` dir.
- A skill name declared in `profile.yaml` matches the frontmatter `name` of a `SKILL.md` (or a directory name, for categories).

## Gotcha: profile skills are copies, not symlinks

`README.md` says profiles symlink to the shared `skills/` directory, and `AGENTS.md` still carries rules for symlinks. In this repo they are **committed as real copies** (`git ls-files -s` shows no mode-120000 entries). At the time of writing they were byte-identical to the shared pool. When you edit a skill in `skills/`, update every profile copy as well. Find drift with:

```sh
for p in profiles/*/skills/*; do diff -rq "$p" "skills/$(basename "$p")" >/dev/null || echo "DRIFT $p"; done
```

Before you change the copy/symlink approach, ask the user. Copies may be deliberate, because profiles are copied into the Hermes container's volume.

## Conventions

- Profile output follows the artifact-pyramid format (`skills/artifact-pyramids`): the agent's reply is the absolute path to the pyramid's `00-index.md`, not a summary.
- Profiles and skills must work on a vanilla Hermes install. They must not depend on agent-specific infrastructure (e.g. council, cashew).
- When you add or remove a profile or a skill, update the trees in `README.md`, or the README count check fails. Also keep `profile.yaml` declarations and the profile's `skills/` contents in step.
