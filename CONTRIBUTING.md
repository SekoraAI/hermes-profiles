# Contributing to Hermes Profiles

This repository holds Hermes Agent profiles (role identities) and a shared pool of skills (methodology packages). It is Sekora AI's fork of [`magnus919/hermes-profiles`](https://github.com/magnus919/hermes-profiles). Changes go to `main` of [`SekoraAI/hermes-profiles`](https://github.com/SekoraAI/hermes-profiles) through a pull request.

The content is Markdown and YAML. The only code is in `scripts/`: three Python scripts and the installer, `install_profiles.sh`.

## Setup

You need `git`, [`uv`](https://docs.astral.sh/uv/) and, for pull requests, the GitHub CLI (`gh`). There is no build step and no project virtualenv; `uv` supplies PyYAML when it runs the scripts.

```sh
git clone git@github.com:SekoraAI/hermes-profiles.git
cd hermes-profiles

# Once per clone: check the org chart and the skill copies before every commit
git config core.hooksPath .githooks
```

## Checks

Run these from the repo root before you commit. The Profile Checks workflow (`.github/workflows/profile-checks.yml`) runs the same checks, and more, but not yet `sh scripts/test_install_profiles.sh` or `shellcheck -s sh` on that test file: adding them is a workflow change that the repository owner has to make. Until then, run both yourself when you change the installer.

```sh
# 1. Profile metadata, skill wiring, org blocks, stale generated output, and skill copies
uv run --with pyyaml python scripts/validate_profiles.py

# 2. README trees list every profile and every top-level skill entry
ls profiles | wc -l; grep -cE "├── [a-z].*/.*←|└── [a-z].*/.*←" README.md
ls skills   | wc -l; grep -cE "^│   [├└]── [a-z]" README.md
```

- Check 1 must end with `Profile validation passed`.
- In check 2, the two numbers in each pair must be equal.
- If you change `scripts/install_profiles.sh`, also run `sh scripts/test_install_profiles.sh`; it must end with `all installer repo_access tests passed`. The Profile Checks workflow does not run it yet.

## What a profile contains

Each profile is a directory under `profiles/` with these files:

| File | Purpose |
|---|---|
| `SOUL.md` | Identity: first principles, methodology, output contract |
| `profile.yaml` | Metadata: `description`, `skills.required` / `skills.recommended`, the `org:` block and the `repo_access:` block |
| `README.md` | Usage guide for people: installation, quick start, skill reference |
| `AGENTS.md` | Guidance for agents: trigger patterns, loading order, handoff protocol. It ends with a generated `## Org Position` section |
| `CLAUDE.md` | Pointer for Claude Code. It imports `AGENTS.md` with the line `@AGENTS.md` and is identical in every profile. Put guidance in `AGENTS.md`, not here |
| `skills/` | A copy of every skill the profile declares |

The validator fails if any of the five files is missing, if a profile carries a `*.draft.md` file, or if its `SOUL.md` or `AGENTS.md` has a `TODO:` placeholder line. Install a draft over the real file and delete it before merge.

## How skills are shared

`skills/` at the repo root is the shared pool and holds the canonical version of every skill. Each profile's `skills/` directory holds **committed copies** of the skills it declares. They are not symlinks.

```
skills/                          ← Shared pool (canonical)
└── some-skill/
    ├── SKILL.md
    └── references/
profiles/some-profile/skills/    ← Copies of the pool entries this profile declares
└── some-skill/
```

Rules:

- Edit a skill in `skills/` first, never only in a profile's copy.
- After editing a pool skill, refresh every copy of it:

  ```sh
  python3 scripts/sync_skill_copies.py          # add --check to only report
  ```

  The validator (check 1) fails while any copy differs from the pool.
- The script refuses to replace a copy that has uncommitted changes, so an edit made in a copy by mistake is not lost. Move the edit to `skills/` and run it again. If the changes are only the result of an earlier run, pass `--force`.

- Do not convert the copies to symlinks without approval from the maintainer.
- `skills/architecture/` is a category directory that holds several skills. Profiles bundle the whole directory as `skills/architecture/` and declare the individual skill names (`c4-diagramming`, `adr-authoring`, and so on) in `profile.yaml`.

## Add a profile

1. Create a branch from `main`.

   ```sh
   git checkout -b add-your-profile main
   ```

2. Create the directory and the five files. Copying an existing profile gives you the structure to edit.

   ```sh
   mkdir -p profiles/your-profile/skills
   cp profiles/qa-engineer/{SOUL.md,profile.yaml,README.md,AGENTS.md,CLAUDE.md} profiles/your-profile/
   ```

   Leave the `## Org Position` section at the end of the copied `AGENTS.md` alone; step 6 replaces it. Use the copied `CLAUDE.md` as it is.

3. Declare the skills in `profile.yaml` and bundle a copy of each. Entries under `skills.required` and `skills.recommended` use the `name` from the skill's `SKILL.md` frontmatter.

   ```sh
   cp -R skills/artifact-pyramids profiles/your-profile/skills/
   ```

   If the profile needs a skill that is not in the pool, add it to `skills/` first (see [Add or change a skill](#add-or-change-a-skill)).

4. Write the `org:` block in `profile.yaml`. It places the profile in the org chart.

   ```yaml
   org:
     division: "Technology"        # required
     team: "Quality & Security"    # optional
     reports_to: cto               # required: a profile name
     works_with:                   # optional dotted lines; each shows on both profiles
       - reviewer
       - to: backend-engineer
         label: "test strategy"
   ```

   The full schema is in the docstring of `scripts/sync_org.py`.

5. **Repo-access step.** Declare in `profile.yaml` which repositories the role may need, as the last block of the file. A copied `profile.yaml` carries the other profile's block; replace it.

   ```yaml
   repo_access:
     write: [profiles, plugins]   # classes the role may need to push to; [] when none
     read: [application, website] # classes it only reads or reviews; [] when none
     review_only: false           # true for a review role
   ```

   - The vocabulary is six repo classes: `profiles` (the org's profiles and skills repository), `plugins` (its own Hermes plugins), `website`, `workflows` (automation workflow definitions), `infrastructure` (infrastructure and deploy configuration) and `application` (product code). A class is a name, never a repository path, host or user.
   - `read` lists only classes that are not in `write`, because write access includes read.
   - A review role sets `review_only: true` and `write: []`.
   - Write the block as three lines, with each list on one line and unquoted. A trailing `# comment` after a value or after `repo_access:` is fine; the installer ignores it.
   - The declaration says what the role may need. It grants nothing, and nothing in this repository grants access.

   `scripts/validate_profiles.py` fails when the block is missing or is not a mapping with exactly `write`, `read` and `review_only`; when `write` or `read` is not a list of strings; when `review_only` is not `true` or `false`; when a value is not one of the six classes; when a value contains `/`, `.`, `@` or `:`; when `review_only` is `true` but `write` is not `[]`; when a class is listed twice or is in both `write` and `read`; when `write` or `read` has a class above the ceiling for the role's team (a table in `scripts/validate_profiles.py`; going above it needs the owner's explicit approval); and when `reviewer`, `security-engineer`, `qa-engineer`, `verifier` or `cto` does not have `review_only: true`. It does not check the layout or the order of the classes.

   Before the new profile gets cards that change a repository, the instance provisions the access. For each class in `write` it creates an identity for this profile under this rule: one identity per profile per repository, with the narrowest scope that works (normally one project; a wider scope, never including a client repository, needs the owner's explicit approval and a recorded reason), never shared with another profile, never for a client repository. It then verifies the identity, or records that none is needed. These grants live in the instance's own repo-access matrix, not in this repository. `scripts/install_profiles.sh install` prints the profile's declaration and a reminder of this step; it never refuses a profile because of it. See [Repo access](INSTALL.md#repo-access) in `INSTALL.md` for the output.

6. Regenerate the org chart and the Org Position sections.

   ```sh
   uv run --with pyyaml python scripts/sync_org.py
   ```

   This rewrites the generated regions of `ORG-CHART.md` and the `## Org Position` section of every affected `AGENTS.md`, including those of profiles the new one works with. Commit all of the files it changes.

7. Add the profile to the `profiles/` tree in the root `README.md`. The line needs the directory name with a trailing `/` and a `←` description, or check 2 does not count it:

   ```
       ├── your-profile/                 ← One-line description
   ```

8. If the profile changes a design principle, a main workflow or the where-to-start table in `ORG-CHART.md`, update those sections by hand. They are not generated.

9. Run the [checks](#checks).

## Change a profile

- Edits to `SOUL.md`, `README.md` and the hand-written part of `AGENTS.md` need no regeneration.
- After any change to an `org:` block, run `scripts/sync_org.py` and commit the regenerated files.
- When a role starts to need a repository class it did not declare, edit its `repo_access` block by pull request (step 5 of [Add a profile](#add-a-profile)) before anyone grants the class. The instance still has to provision the access.
- When you add or remove a skill in `profile.yaml`, add or remove its copy in the profile's `skills/` directory in the same change.
- When you remove a profile, delete its directory, remove its line from the README tree, remove references to it from other profiles' `org:` blocks, and run `scripts/sync_org.py`.

## Add or change a skill

1. Create or edit the skill in `skills/<skill-name>/`. `SKILL.md` needs YAML frontmatter with a non-empty `name` and a `description` of at most 1024 characters, followed by a body.
2. For a new top-level entry in `skills/`, add a line to the `skills/` tree in the root `README.md`. Nested skills inside a category directory are not counted.
3. Copy the skill into each profile that newly declares it (`cp -R skills/<skill-name> profiles/<profile>/skills/`), and refresh the existing copies with `python3 scripts/sync_skill_copies.py` (see [How skills are shared](#how-skills-are-shared)).
4. Run the [checks](#checks).

## Generated content

Do not edit these by hand. The next run of `scripts/sync_org.py` overwrites them.

- The regions of `ORG-CHART.md` between `<!-- BEGIN GENERATED: ... -->` and `<!-- END GENERATED: ... -->` markers.
- The `## Org Position` section at the end of each profile's `AGENTS.md`.

To change them, edit the `org:` block in the relevant `profile.yaml` and rerun the script. With the pre-commit hook enabled, a commit with stale output is stopped and the files are regenerated; review the changes, stage them and commit again.

The hook treats skill copies the same way: when a copy differs from `skills/`, it runs `scripts/sync_skill_copies.py` and stops the commit. It never passes `--force`, so if the difference is an uncommitted edit inside a copy, the hook leaves the copy alone and tells you to move the edit to `skills/`.

## Design guidelines

Profiles:

- Give each profile one clear role with first principles that differ from the other profiles.
- In `SOUL.md`, capture what makes this role think differently, and name the related profiles it works with.
- Use the artifact-pyramid output contract (`skills/artifact-pyramids`): the agent's reply is the absolute path to the pyramid's `00-index.md`, not a summary.

Skills:

- Give each skill a single responsibility.
- Use progressive disclosure: `SKILL.md` is a thin index with trigger conditions and loading instructions, and the detailed method lives in `references/`, loaded on demand with `skill_view(name, file_path=path)`.
- Profiles and skills must work on a vanilla Hermes install. Do not depend on agent-specific infrastructure such as council or cashew.

## Commits and pull requests

- Write the commit subject as a short sentence that says what changed, for example `Add Revenue division: cro, account-executive, customer-success-manager`.
- Keep one topic per pull request, and say in the description what the profile or skill does and which skills it needs.

  ```sh
  git push -u origin add-your-profile
  gh pr create --base main
  ```

- Profile Checks runs on pull requests that touch `profiles/`, `skills/`, `scripts/`, `ORG-CHART.md`, `README.md` or the workflow file, and on every push to `main`. It must pass before the merge.
- To propose a profile without building it, open an issue with the **New profile** template.

## Out of scope

Installing a profile into a running Hermes deployment and configuring its gateway keys are covered by that deployment's own setup docs. For local use, see "Using a Profile" in `README.md`.

## License

By contributing, you agree that your contributions are licensed under the project's MIT license (see `LICENSE`).
