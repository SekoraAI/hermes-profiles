# Hermes Profiles — Agent Guide

This repository packages specialist Hermes Agent profiles (role identities and skill dependencies) and a shared pool of reusable Markdown/YAML skills.

## Repository Structure

```
hermes-profiles/
├── skills/                          ← Shared skill pool (canonical files)
│   ├── artifact-pyramids/
│   ├── architecture/
│   │   ├── adr-authoring/
│   │   ├── arc42-context/
│   │   ├── architect-pyramid/
│   │   └── c4-diagramming/
│   ├── chief-of-staff-methodology/
│   ├── mermaid-diagrams/
│   └── product-methodology/
├── profiles/                        ← Agent profiles with bundled skill copies
│   ├── chief-of-staff/
│   ├── technical-architect/
│   ├── product-manager/
│   └── site-reliability-engineer/
├── .github/ISSUE_TEMPLATE/
├── CONTRIBUTING.md
├── LICENSE
└── README.md
```

## Setup and Local Checks

No root build or separate repo-wide test/lint runner. From the repo root, use `uv` to run the Python validator with PyYAML (no project venv). Run the checks from `.github/workflows/profile-checks.yml` locally (the fork's workflows only run once GitHub Actions is enabled for it):

```sh
uv run --with pyyaml python scripts/validate_profiles.py
ls profiles | wc -l; grep -cE "├── [a-z].*/.*←|└── [a-z].*/.*←" README.md
ls skills   | wc -l; grep -cE "^│   [├└]── [a-z]" README.md
```

Each README count pair must match; the skills tree counts top-level entries, not nested skills. For local Hermes usage see `README.md` → Using a Profile (symlink the whole profile, not its skills); installing into a containerized Hermes deployment is covered by that deployment's own setup docs.

## How Profiles Work

Each profile is a directory containing:

| File | Purpose |
|---|---|
| `SOUL.md` | Identity document — first principles, methodology, output contract |
| `profile.yaml` | Metadata — description, required/recommended skills |
| `README.md` | Human-facing usage guide |
| `AGENTS.md` | Agent-facing trigger patterns and handoff protocol |

Keep `skills.required` and `skills.recommended` lists aligned with the shared pool and the profile's own `skills/` directory. Entries use the `SKILL.md` frontmatter name or a category name such as `architecture`.

## Skill Conventions

Skills in the shared pool follow progressive disclosure:
- `SKILL.md` is a thin index with trigger conditions and loading instructions
- Methodology detail lives in `references/` loaded on demand via `skill_view(name, file_path=path)`
- Skills should work on a vanilla Hermes install — no dependencies on council, cashew, or agent-specific infrastructure

## Skill Copies and Symlink Rules

This checkout commits copies under `profiles/<name>/skills/`, despite the upstream symlink instructions in `README.md` and `CONTRIBUTING.md`. Edit the shared skill first, then update every bundled copy. Do not convert the copies to symlinks without approval. The validator does not check copy drift; use:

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
4. Ensure any symlinks resolve — check with `test -e`
5. Open a PR with a clear description of what the profile does and what skills it needs

## Verifying a Profile

Before submitting a PR, run the local checks above and verify:

- [ ] `SOUL.md` exists — first principles, output contract
- [ ] `profile.yaml` exists — valid YAML, required skills listed
- [ ] `README.md` exists — installation, quick start, skill reference
- [ ] `AGENTS.md` exists — trigger patterns, loading order, handoff
- [ ] Any symlinks in `skills/` resolve to real files in the shared pool
- [ ] No absolute paths in symlinks
- [ ] No drift between bundled skills and their canonical copies in the shared pool

## Related Repositories

- https://github.com/magnus919/hermes-profiles — upstream repo
- https://github.com/groktopus/artifact-pyramids — artifact pyramid specification
- https://github.com/architecture-decision-record/architecture-decision-record — ADR community standards
