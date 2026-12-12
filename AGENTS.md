# Hermes Profiles — Agent Guide

This repository packages specialist Hermes Agent profiles (role identities and skill dependencies) and a shared pool of reusable Markdown/YAML skills. It is content-only; the only code is the scripts in `scripts/` and a few skills' `scripts/` directories, plus one small Hermes plugin in `plugins/`. `origin` is the Sekora AI fork (`github.com/SekoraAI/hermes-profiles`) of `magnus919/hermes-profiles`.

## Repository Structure

```
hermes-profiles/
├── skills/                          ← Shared skill pool (canonical files), one directory per skill or category
├── profiles/                        ← One directory per profile, each with bundled skill copies
├── plugins/org-human-channels/      ← Hermes plugin installed by org-setup: subscribes human chats to the CEO's cards
├── plugins/org-handoff-check/       ← Hermes plugin installed in every profile by org-setup: refuses unusable kanban_complete handoffs and a kanban_block before created cards are linked
├── plugins/org-memory/              ← Hermes plugin installed by org-setup --memory-bank: one company-memory entry per finished card; bank.json holds the recommended bank missions
├── scripts/
│   ├── validate_profiles.py         ← Profile and skill validator
│   ├── sync_org.py                  ← Builds ORG-CHART.md, ORG-CHART.yaml and each Org Position (AGENTS.md and SOUL.md) from profile.yaml
│   ├── org-managers.txt             ← Generated: the profiles that assign Kanban cards (read by the installer)
│   ├── sync_skill_copies.py         ← Refreshes profiles/*/skills/ copies from the shared pool
│   └── install_profiles.sh          ← Installs, updates and checks the profiles on a Hermes instance, and sets up the org workflow (POSIX sh)
├── .githooks/pre-commit             ← Regenerates the org chart and refreshes skill copies when they are stale
├── .github/                         ← Issue templates and the profile-checks workflow
├── CLAUDE.md                        ← Pointer for Claude Code: imports this file with @AGENTS.md
├── CONTRIBUTING.md
├── INSTALL.md                       ← What each profile adds to a Hermes instance, and how to install with the script
├── LICENSE
├── ORG-CHART.md                     ← Org chart; generated regions come from each profile's org: block
├── ORG-CHART.yaml                   ← Generated: the same org as structured data, written for AI agents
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

Each README count pair must match; the skills tree counts top-level entries, not nested skills. To install profiles into a Hermes instance, native or in a container, run `scripts/install_profiles.sh` as described in `INSTALL.md`. Gateway keys, memory and tool permissions are covered by each deployment's own setup docs.

`scripts/install_profiles.sh` must stay generic: POSIX `sh`, no dependency beyond the `hermes` command, and no paths, hosts, models or names of any one installation. It asks Hermes where a profile lives (`hermes -p <name> config path`) instead of assuming a directory. Check it with `shellcheck -s sh scripts/install_profiles.sh`. The plugins in `plugins/` (`org-human-channels`, `org-handoff-check`, `org-memory`) must also stay generic; check them with `python3 -m py_compile plugins/*/__init__.py`. To test it without touching your own Hermes, set `HERMES_HOME` to an empty directory outside `~/.hermes`; a `HERMES_HOME` inside `~/.hermes` is treated as the real home, and the profiles land there.

The validator rejects: duplicate YAML keys; a profile missing any of `SOUL.md`, `profile.yaml`, `README.md`, `AGENTS.md` or `CLAUDE.md`; `skills` in `profile.yaml` that are not a mapping of `required`/`recommended` string lists; declared skills missing from the shared `skills/` pool or not reachable from the profile's own `skills/` dir; `SKILL.md` without frontmatter `name`/`description` (description ≤ 1024 chars) or without a body; absolute or broken symlinks under `profiles/`; a bundled skill copy that differs from the shared pool; and a missing or invalid `org:` block in `profile.yaml`, or an `ORG-CHART.md` / Org Position section that is out of date; any `*.draft.md` file under `profiles/` (install it over the real file and delete it before merge); and a `TODO:` placeholder line in a profile's `SOUL.md` or `AGENTS.md`. Its tests run with `python3 scripts/test_validate_profiles.py`.

## How Profiles Work

Each profile is a directory containing:

| File | Purpose |
|---|---|
| `SOUL.md` | Identity document — first principles, methodology, output contract; ends with a generated **Org Position** region that the installed agent reads |
| `profile.yaml` | Metadata — description, required/recommended skills, and the `org:` block (place in the org chart) |
| `README.md` | Human-facing usage guide |
| `AGENTS.md` | Agent-facing trigger patterns and handoff protocol, ending with a generated **Org Position** section |
| `CLAUDE.md` | Pointer for Claude Code: imports the profile's `AGENTS.md` with `@AGENTS.md` and has no content of its own |

Keep `skills.required` and `skills.recommended` lists aligned with the shared pool and the profile's own `skills/` directory. Entries use the `SKILL.md` frontmatter name or a category name such as `architecture`.

Profile output follows the artifact-pyramid format (`skills/artifact-pyramids`): the agent's reply is the absolute path to the pyramid's `00-index.md`, not a summary.

## Org Chart and Org Position

Each profile's place in the organization lives in the `org:` block of its `profile.yaml`: division, optional team and `lead`, `reports_to` (a profile, or `principal` for the CEO), optional `staff` and `tagline`, optional `assign_only: reports`, and `works_with` dotted lines. A `works_with` entry is a profile name, or a mapping with `to` plus an optional `label` (draws the link in that profile's chart), `note`, `direction: in` or `draw: true`. Dotted lines are two-way: declare a link on one profile and it shows on both. A manager with `assign_only: reports` may assign cards only to its direct reports and staff; its dotted-line peers are still listed under "Works with", as profiles to consult, never to assign. The full schema is in the docstring of `scripts/sync_org.py`.

`uv run --with pyyaml python scripts/sync_org.py` validates the blocks and regenerates:
- the overview, full, division and executive cross-link charts and the roster in `ORG-CHART.md` (the regions between `<!-- BEGIN GENERATED -->` / `<!-- END GENERATED -->` markers),
- `ORG-CHART.yaml`, the whole org for AI agents: usage rules, entry points (parsed from the hand-written "Where to start" table), divisions and teams, and per profile its description, role, manager, reports, escalation path and dotted lines with named handoffs,
- the `## Org Position` section at the end of every profile's `AGENTS.md`,
- the `org-position` region at the end of every profile's `SOUL.md` (between `<!-- BEGIN GENERATED: org-position -->` / `<!-- END GENERATED: org-position -->`). It is what an installed profile reads: manager, escalation path, direct reports, the profiles it may assign cards to (reports, staff and dotted-line peers; only reports and staff with `assign_only: reports`; any profile for `routes_to_any`), and whether it follows the manager or contributor loop, and
- `scripts/org-managers.txt`, the profiles with reports, staff or `routes_to_any`, for which the installer enables the Kanban toolset.

How profiles take work, hand it on and report back on an instance lives in the shared `org-workflow` skill, which every profile requires and bundles. Change that behaviour there, not in individual SOUL.md files. Instance setup for it is the installer's `org-setup` command (`INSTALL.md`, "Org workflow"), which also installs the `org-human-channels` plugin: a Kanban worker cannot subscribe chats to a card itself, so the plugin does it from the dispatcher when a profile with a `human-channels.txt` claims a card. It also installs `org-handoff-check` in every profile: it refuses a worker's `kanban_complete` until `metadata` has `status` and a `pyramid` that exists under `<work dir>/<root card id>/<card id>/` with no broken links, and a `kanban_block` (or a `done`) while cards the worker created are not linked to its card (a follow-up card created with that card as its parent is exempt), because weaker models skip those instructions (tested with `claude-haiku-4-5`). It never lets a broken `done` through: after repeated refusals only `returned` is accepted. With `--memory-bank` and `--memory-url`, org-setup also gives every profile shared Hindsight memory: the catalog `hindsight` memory provider recalling from one company bank (per-turn storage off), and the `org-memory` plugin, which stores one memory per finished card because the provider never stores Kanban worker turns.

Never edit generated regions, `ORG-CHART.yaml`, `scripts/org-managers.txt` or Org Position sections by hand; the next run overwrites them. The hand-written parts of `ORG-CHART.md` (design principles, main workflows, how work flows on an instance, where to start) are not generated, so update them when a change affects them. Three things catch a forgotten run: `scripts/validate_profiles.py` fails on stale output, the `.githooks/pre-commit` hook regenerates and stops the commit (enable once per clone with `git config core.hooksPath .githooks`), and the Profile Checks workflow runs `sync_org.py --check`.

## Skill Conventions

Skills in the shared pool follow progressive disclosure:
- `SKILL.md` is a thin index with trigger conditions and loading instructions
- Methodology detail lives in `references/` loaded on demand via `skill_view(name, file_path=path)`
- Some skills also have `scripts/`, `templates/`, `assets/` or nested sub-skills (e.g. `researcher-workflow/skills/`)
- Skills should work on a vanilla Hermes install — no dependencies on council, cashew, or agent-specific infrastructure

## Skill Copies

This checkout commits copies under `profiles/<name>/skills/`; upstream uses symlinks. Edit the shared skill in `skills/` first, never only a copy, then refresh every bundled copy. Do not convert the copies to symlinks without approval; ask the user first, because copies may be deliberate (profiles are copied into the Hermes container's volume).

```sh
python3 scripts/sync_skill_copies.py          # replace copies that differ from skills/
python3 scripts/sync_skill_copies.py --check  # only report; exit 1 if any copy differs
```

- The validator fails while any copy differs, the pre-commit hook runs the sync and stops the commit, and the Profile Checks workflow runs `--check`.
- The sync refuses to replace a copy that has uncommitted changes, so an edit made in a copy is not lost. Move the edit to `skills/` and rerun; pass `--force` only when the changes come from an earlier sync. The hook never passes `--force`.
- The sync refreshes copies a profile already bundles. To bundle a skill in a profile for the first time, copy it: `cp -R skills/<skill-name> profiles/<name>/skills/`.

## Contribution Workflow

1. Branch from `main`
2. Add or modify profile files
3. If adding a new skill, place the skill directory in `skills/` first, then bundle it in each profile that declares it. After changing a skill, run `python3 scripts/sync_skill_copies.py`. Update the `README.md` trees when adding or removing profiles or shared skills.
4. Give a new profile an `org:` block in its `profile.yaml` (or edit the block when moving one), then run `uv run --with pyyaml python scripts/sync_org.py`. A new profile also requires and bundles `org-workflow` (`cp -R skills/org-workflow profiles/<name>/skills/`).
5. Run the local checks above
6. Open a PR with a clear description of what the profile does and what skills it needs

## Verifying a Profile

Before submitting a PR, run the local checks above and verify:

- [ ] `SOUL.md` exists — first principles, output contract
- [ ] `profile.yaml` exists — valid YAML, required skills listed
- [ ] `README.md` exists — installation, quick start, skill reference
- [ ] `AGENTS.md` exists — trigger patterns, loading order, handoff
- [ ] `CLAUDE.md` exists — the pointer that imports `AGENTS.md` (copy it from any profile)
- [ ] `profile.yaml` has a valid `org:` block and requires `org-workflow`, and `uv run --with pyyaml python scripts/sync_org.py --check` passes
- [ ] No drift between bundled skills and the shared pool: `python3 scripts/sync_skill_copies.py --check` passes

## Related Repositories

- https://github.com/magnus919/hermes-profiles — upstream repo
- https://github.com/groktopus/artifact-pyramids — artifact pyramid specification
- https://github.com/architecture-decision-record/architecture-decision-record — ADR community standards
