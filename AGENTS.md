# Hermes Profiles — Agent Guide

This repository packages specialist Hermes Agent profiles (role identities and skill dependencies) and a shared pool of reusable Markdown/YAML skills. It is content-only; the only code is the two scripts in `scripts/`. `origin` is the Sekora AI fork (`github.com/SekoraAI/hermes-profiles`) of `magnus919/hermes-profiles`, and `README.md` still names the upstream repo in its clone command.

## Repository Structure

```
hermes-profiles/
├── skills/                          ← Shared skill pool (canonical files), one directory per skill or category
├── profiles/                        ← One directory per profile, each with bundled skill copies
├── scripts/
│   ├── validate_profiles.py         ← Profile and skill validator
│   └── sync_org.py                  ← Builds ORG-CHART.md and each AGENTS.md "Org Position" from profile.yaml
├── .githooks/pre-commit             ← Regenerates the org chart when it is stale
├── .github/                         ← Issue templates and the profile-checks workflow
├── CLAUDE.md                        ← Pointer for Claude Code: imports this file with @AGENTS.md
├── CONTRIBUTING.md
├── LICENSE
├── ORG-CHART.md                     ← Org chart; generated regions come from each profile's org: block
└── README.md                        ← Full profile and skill trees, count-checked by the workflow
```

For the current list, run `ls profiles` and `ls skills`, or read the trees in `README.md`. `skills/architecture/` is a category directory that holds several skills.

## Setup and Local Checks

No root build or separate repo-wide test/lint runner. From the repo root, use `uv` to run the Python validator with PyYAML (no project venv). Run the checks from `.github/workflows/profile-checks.yml` locally before pushing (GitHub Actions is enabled on the fork and runs them on pushes to `main` and on pull requests):

```sh
uv run --with pyyaml python scripts/validate_profiles.py
ls profiles | wc -l; grep -cE "├── [a-z].*/.*←|└── [a-z].*/.*←" README.md
ls skills   | wc -l; grep -cE "^│   [├└]── [a-z]" README.md
```

Each README count pair must match; the skills tree counts top-level entries, not nested skills. For local Hermes usage see `README.md` → Using a Profile (symlink the whole profile, not its skills); installing into a containerized Hermes deployment is covered by that deployment's own setup docs.

The validator rejects: duplicate YAML keys; a profile missing any of `SOUL.md`, `profile.yaml`, `README.md`, `AGENTS.md` or `CLAUDE.md`; `skills` in `profile.yaml` that are not a mapping of `required`/`recommended` string lists; declared skills missing from the shared `skills/` pool or not reachable from the profile's own `skills/` dir; `SKILL.md` without frontmatter `name`/`description` (description ≤ 1024 chars) or without a body; absolute or broken symlinks under `profiles/`; and a missing or invalid `org:` block in `profile.yaml`, or an `ORG-CHART.md` / Org Position section that is out of date.

## How Profiles Work

Each profile is a directory containing:

| File | Purpose |
|---|---|
| `SOUL.md` | Identity document — first principles, methodology, output contract |
| `profile.yaml` | Metadata — description, required/recommended skills, and the `org:` block (place in the org chart) |
| `README.md` | Human-facing usage guide |
| `AGENTS.md` | Agent-facing trigger patterns and handoff protocol, ending with a generated **Org Position** section |
| `CLAUDE.md` | Pointer for Claude Code: imports the profile's `AGENTS.md` with `@AGENTS.md` and has no content of its own |

Keep `skills.required` and `skills.recommended` lists aligned with the shared pool and the profile's own `skills/` directory. Entries use the `SKILL.md` frontmatter name or a category name such as `architecture`.

Profile output follows the artifact-pyramid format (`skills/artifact-pyramids`): the agent's reply is the absolute path to the pyramid's `00-index.md`, not a summary.

## Org Chart and Org Position

Each profile's place in the organization lives in the `org:` block of its `profile.yaml`: division, optional team and `lead`, `reports_to` (a profile, or `principal` for the CEO), optional `staff` and `tagline`, and `works_with` dotted lines. A `works_with` entry is a profile name, or a mapping with `to` plus an optional `label` (draws the link in that profile's chart), `note`, `direction: in` or `draw: true`. Dotted lines are two-way: declare a link on one profile and it shows on both. The full schema is in the docstring of `scripts/sync_org.py`.

`uv run --with pyyaml python scripts/sync_org.py` validates the blocks and regenerates:
- the overview, division and executive cross-link charts and the roster in `ORG-CHART.md` (the regions between `<!-- BEGIN GENERATED -->` / `<!-- END GENERATED -->` markers), and
- the `## Org Position` section at the end of every profile's `AGENTS.md`.

Never edit generated regions or Org Position sections by hand; the next run overwrites them. The hand-written parts of `ORG-CHART.md` (design principles, main workflows, where to start) are not generated, so update them when a change affects them. Three things catch a forgotten run: `scripts/validate_profiles.py` fails on stale output, the `.githooks/pre-commit` hook regenerates and stops the commit (enable once per clone with `git config core.hooksPath .githooks`), and the Profile Checks workflow runs `sync_org.py --check`.

## Skill Conventions

Skills in the shared pool follow progressive disclosure:
- `SKILL.md` is a thin index with trigger conditions and loading instructions
- Methodology detail lives in `references/` loaded on demand via `skill_view(name, file_path=path)`
- Some skills also have `scripts/`, `templates/`, `assets/` or nested sub-skills (e.g. `researcher-workflow/skills/`)
- Skills should work on a vanilla Hermes install — no dependencies on council, cashew, or agent-specific infrastructure

## Skill Copies and Symlink Rules

This checkout commits copies under `profiles/<name>/skills/`, despite the upstream symlink instructions in `README.md`. Edit the shared skill first, then update every bundled copy. Do not convert the copies to symlinks without approval; ask the user first, because copies may be deliberate (profiles are copied into the Hermes container's volume). The validator does not check copy drift; use:

```sh
for p in profiles/*/skills/*; do diff -rq "$p" "skills/$(basename "$p")" >/dev/null || echo "DRIFT $p"; done
```

- All symlinks must be **relative**, not absolute
- From `profiles/<name>/skills/`, target is `../../../skills/<skill-name>`
- From `profiles/<name>/skills/<category>/`, target is `../../../../skills/<category>/<skill-name>` (or make the category itself a symlink)
- Symlinks are tracked by git (mode 120000). They recreate correctly on `git clone` (macOS/Linux).

## Contribution Workflow

1. Branch from `main`
2. Add or modify profile files
3. If adding a new skill, place the skill directory in `skills/` first, then bundle it in each profile that declares it. Update the `README.md` trees when adding or removing profiles or shared skills.
4. Give a new profile an `org:` block in its `profile.yaml` (or edit the block when moving one), then run `uv run --with pyyaml python scripts/sync_org.py`
5. Ensure any symlinks resolve — check with `test -e`
6. Open a PR with a clear description of what the profile does and what skills it needs

## Verifying a Profile

Before submitting a PR, run the local checks above and verify:

- [ ] `SOUL.md` exists — first principles, output contract
- [ ] `profile.yaml` exists — valid YAML, required skills listed
- [ ] `README.md` exists — installation, quick start, skill reference
- [ ] `AGENTS.md` exists — trigger patterns, loading order, handoff
- [ ] `CLAUDE.md` exists — the pointer that imports `AGENTS.md` (copy it from any profile)
- [ ] `profile.yaml` has a valid `org:` block, and `uv run --with pyyaml python scripts/sync_org.py --check` passes
- [ ] Any symlinks in `skills/` resolve to real files in the shared pool
- [ ] No absolute paths in symlinks
- [ ] No drift between bundled skills and their canonical copies in the shared pool

## Related Repositories

- https://github.com/magnus919/hermes-profiles — upstream repo
- https://github.com/groktopus/artifact-pyramids — artifact pyramid specification
- https://github.com/architecture-decision-record/architecture-decision-record — ADR community standards
