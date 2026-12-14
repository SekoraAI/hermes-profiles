# Hermes Profiles — Agent Guide

This repository packages specialist Hermes Agent profiles (role identities and skill dependencies) and a shared pool of reusable Markdown/YAML skills. Executable code lives in `scripts/`, skill-specific scripts, three Hermes plugins and the email assistant’s hook. `origin` is the Sekora AI fork (`github.com/SekoraAI/hermes-profiles`) of `magnus919/hermes-profiles`.

## Repository Structure

```
hermes-profiles/
├── skills/                          ← Shared skill pool (canonical files), one directory per skill or category
├── profiles/                        ← One directory per profile, usually with bundled skill copies
├── plugins/org-human-channels/      ← Hermes plugin installed by org-setup: subscribes human chats to the CEO's cards
├── plugins/org-handoff-check/       ← Hermes plugin installed in managed profiles by org-setup: refuses unusable kanban_complete handoffs and a kanban_block before created cards are linked
├── plugins/org-memory/              ← Hermes plugin installed by org-setup --memory-bank: one company-memory entry per finished card; bank.json holds the recommended bank missions
├── scripts/
│   ├── validate_profiles.py         ← Profile and skill validator
│   ├── sync_org.py                  ← Builds the README.md org chart, ORG-CHART.yaml and each Org Position (AGENTS.md and SOUL.md) from profile.yaml
│   ├── org-managers.txt             ← Generated: the profiles that assign Kanban cards (read by the installer)
│   ├── sync_skill_copies.py         ← Refreshes profiles/*/skills/ copies from the shared pool
│   └── install_profiles.sh          ← Installs, updates and checks the profiles on a Hermes instance, and sets up the org workflow (POSIX sh)
├── .githooks/pre-commit             ← Regenerates the org chart and refreshes skill copies when they are stale
├── .github/                         ← Issue templates and the profile-checks workflow
├── CLAUDE.md                        ← Pointer for Claude Code: imports this file with @AGENTS.md
├── CONTRIBUTING.md
├── INSTALL.md                       ← What each profile adds to a Hermes instance, and how to install with the script
├── LICENSE
├── ORG-CHART.yaml                   ← Generated: the same org as structured data, written for AI agents
└── README.md                        ← The org chart (repo front page); generated regions come from each profile's org: block
```

For the current list, run `ls profiles` and `ls skills`, or read the roster in `README.md`. `skills/architecture/` is a category directory that holds several skills.

## Setup and Local Checks

Run these checks from the repository root before pushing. They mirror [Profile Checks](.github/workflows/profile-checks.yml). Use `uv` for PyYAML without a project virtual environment. The installer tests use a stub Hermes command.

```sh
uv run --with pyyaml python scripts/validate_profiles.py
uv run --with pyyaml python scripts/sync_org.py --check
python3 scripts/sync_skill_copies.py --check
shellcheck -s sh scripts/install_profiles.sh
shellcheck -s sh skills/n8n-workflow-engineering/templates/pre-commit
python3 -m py_compile plugins/*/__init__.py profiles/email-assistant/hooks/card_tool_guard.py
python3 -m json.tool plugins/org-memory/bank.json >/dev/null
python3 skills/n8n-workflow-engineering/scripts/test_check_workflow_json.py
python3 -m unittest discover -s skills/agent-workforce-review/scripts
python3 -m unittest discover -s skills/github-pr-review/scripts
uv run --with pyyaml python scripts/test_sync_org.py
uv run --with pyyaml python scripts/test_validate_profiles.py
uv run --with pyyaml python scripts/test_install_profiles.py
python3 scripts/test_card_tool_guard.py
```

The validator checks root Markdown links and anchors, profile files, duplicate YAML keys, installation settings, skill declarations and copies, symlinks and generated org content. Resolve any `*.draft.md` files under `profiles/` and any `TODO:` placeholder lines in profile identities or agent guides before merging.

## Installation and Hooks

Keep the installer and plugins independent of deployment paths, hosts, models and names. Write the installer in POSIX `sh` with only standard utilities and `hermes`. Discover paths with `hermes -p <name> config path`. For an installation test, set `HERMES_HOME` to an empty directory **outside** `~/.hermes`. Hermes treats a directory inside it as the real home.

- Omit `install` for managed profiles. A profile with a `hooks/` directory requires an unindented top-level `install: manual` line in `profile.yaml`. The installer reads the raw line and the validator checks both the text and parsed YAML.
- `install`, `update` and `org-setup` skip manual profiles and reject them with `--only`. For these profiles, `check` compares only `SOUL.md`, ignoring the owner's Voice rules body. It cannot verify hooks, configuration or connections.
- For mailbox access changes, review [the email assistant setup and refusal tests](profiles/email-assistant/README.md) and [manual installation](INSTALL.md#profiles-installed-by-hand). Keep the hook, matcher, tests and setup instructions aligned. Preserve read and draft access only. Run the documented live checks on an authorized deployment before relying on the guard.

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

By default, profiles return the absolute path to the artifact pyramid’s `00-index.md` (see `skills/artifact-pyramids`). A contributor with `org.handoff: summary` writes no pyramid and completes cards with a summary and flat metadata. The manually installed `email-assistant` uses this exception and declares empty skill lists.

## Org Chart and Org Position

Each profile's place in the organization lives in the `org:` block of its `profile.yaml`: division, optional team and `lead`, `reports_to` (a profile, or `principal` for the CEO), optional `staff` and `tagline`, optional `assign_only: reports`, and `works_with` dotted lines. A `works_with` entry is a profile name, or a mapping with `to` plus an optional `label` (draws the link in that profile's chart), `note`, `direction: in` or `draw: true`. Dotted lines are two-way: declare a link on one profile and it shows on both. A manager with `assign_only: reports` may assign cards only to its direct reports and staff; its dotted-line peers are still listed under "Works with", as profiles to consult, never to assign. With `exclude_from_routing: true`, only the direct manager may assign the contributor work, even when another profile has `routes_to_any`. These contributors cannot be staff or have dotted lines. Only `chief-of-staff` assigns `email-assistant`, and only `automation-manager` assigns `n8n-operator`. The full schema is in the docstring of `scripts/sync_org.py`.

`uv run --with pyyaml python scripts/sync_org.py` validates the blocks and regenerates:
- the overview, full, division and executive cross-link charts and the roster in the root `README.md` (the regions between `<!-- BEGIN GENERATED -->` / `<!-- END GENERATED -->` markers),
- `ORG-CHART.yaml`, the whole org for AI agents: usage rules, entry points (parsed from the hand-written "Where to start" table), divisions and teams, and per profile its description, role, manager, reports, escalation path and dotted lines with named handoffs,
- the `## Org Position` section at the end of every profile's `AGENTS.md`,
- the `org-position` region at the end of every profile's `SOUL.md` (between `<!-- BEGIN GENERATED: org-position -->` / `<!-- END GENERATED: org-position -->`). It is what an installed profile reads: manager, escalation path, direct reports, the profiles it may assign cards to (reports, staff and dotted-line peers; only reports and staff with `assign_only: reports`; eligible profiles for `routes_to_any`), and whether it follows the manager or contributor loop, and
- `scripts/org-managers.txt`, the profiles with reports, staff or `routes_to_any`, for which the installer enables the Kanban toolset.

Edit shared card handling in `skills/org-workflow`, then sync the bundled copies. Managed profiles require this skill. See [Org workflow](INSTALL.md#org-workflow) for deployment details.

- `org-human-channels` subscribes chats from `human-channels.txt` via the dispatcher when the profile claims a card.
- `org-handoff-check` checks completion metadata and pyramid links under `<work dir>/<root card id>/<card id>/`. Workers must link created cards before blocking or reporting done. Repeated refusals allow only a returned handoff.
- With `--memory-bank` and `--memory-url`, managed profiles recall from a shared Hindsight bank. Per-turn storage is off. `org-memory` stores one memory per finished card.

Never edit generated regions, `ORG-CHART.yaml`, `scripts/org-managers.txt` or Org Position sections by hand; the next run overwrites them. The hand-written parts of the root `README.md` (design principles, main workflows, how work flows on an instance, where to start) are not generated, so update them when a change affects them. Three things catch a forgotten run: `scripts/validate_profiles.py` fails on stale output, the `.githooks/pre-commit` hook regenerates and stops the commit (enable once per clone with `git config core.hooksPath .githooks`), and the Profile Checks workflow runs `sync_org.py --check`.

## Skill Conventions

Skills in the shared pool follow progressive disclosure:
- `SKILL.md` has frontmatter with `name` and `description` (at most 1024 characters), followed by trigger conditions and loading instructions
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
3. If adding a new skill, place the skill directory in `skills/` first, then bundle it in each profile that declares it. After changing a skill, run `python3 scripts/sync_skill_copies.py`.
4. Give a new profile an `org:` block in its `profile.yaml` (or edit the block when moving one), then run `uv run --with pyyaml python scripts/sync_org.py`. A new managed profile also requires and bundles `org-workflow` (`cp -R skills/org-workflow profiles/<name>/skills/`).
5. Run the local checks above
6. Open a PR with a clear description of what the profile does and what skills it needs

## Verifying a Profile

Before submitting a PR, run the local checks above and verify:

- [ ] `SOUL.md` exists — first principles, output contract
- [ ] `profile.yaml` exists — valid YAML, required skills listed
- [ ] `README.md` exists — installation, quick start, skill reference
- [ ] `AGENTS.md` exists — trigger patterns, loading order, handoff
- [ ] `CLAUDE.md` exists — the pointer that imports `AGENTS.md` (copy it from any profile)
- [ ] `profile.yaml` has a valid `org:` block and requires `org-workflow` if managed, and `uv run --with pyyaml python scripts/sync_org.py --check` passes
- [ ] No drift between bundled skills and the shared pool: `python3 scripts/sync_skill_copies.py --check` passes

## Related Repositories

- https://github.com/magnus919/hermes-profiles — upstream repo
- https://github.com/groktopus/artifact-pyramids — artifact pyramid specification
- https://github.com/architecture-decision-record/architecture-decision-record — ADR community standards
