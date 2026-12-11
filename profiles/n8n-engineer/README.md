# n8n Engineer: Hermes Profile

n8n workflow engineer that works **git-only**. It edits n8n workflow JSON and the repository's other files on a branch, validates them offline, and opens a merge request. It never connects to a live n8n instance: no n8n REST API, no n8n MCP server, no n8n credentials, no webhook calls. It cannot run, activate or test a workflow, so every report separates what was validated offline from what needs a live run.

It reports to the [`automation-manager`](../automation-manager/README.md), which writes its cards and reviews its merge requests. Sean merges.

## What This Profile Provides

- **New and changed n8n workflows** as workflow JSON and supporting files in the repository, in small, reviewable diffs.
- **Failure handling and idempotency** designed with the workflow: alerts, retries, what happens to data in flight.
- **Offline validation** with the checks of the `n8n-workflow-engineering` skill, reported as they ran.
- **Repository documentation** for what it builds: trigger, systems, credentials by name, rollback.
- **A merge request** with a standard description, and a pyramid that states what is untested and what Sean must do.

## What It Does Not Do

| Not this profile | Why and where it goes |
|---|---|
| Connect to or change a live n8n instance, run or activate a workflow | Boundary of the profile. If a card cannot be finished without it, the profile says so in the merge request and pyramid, marks what is untested, and returns the card if the task is impossible git-only |
| Hold or ask for credential values | Credentials are referenced by name or id only. Sean or the instance owner holds them |
| Merge or approve a merge request | Sean merges |
| Work on platforms other than n8n | The automation manager routes it |
| Handle a client's data without a `client-<slug>` card | See the client tenant rule in `automation-team-standards` |

## Installation

From a clone of this repository, on a Hermes instance (see [`INSTALL.md`](../../INSTALL.md) for options):

```bash
scripts/install_profiles.sh install --only n8n-engineer
scripts/install_profiles.sh check --only n8n-engineer
```

The profile carries no model, credentials or tool settings; the instance supplies them. Workflow JSON is dense and the profile reasons about failure paths without being able to run anything, so give it the strongest model the instance offers.

## Repository Access Setup

This section documents the expected setup for the repository the profile works in. **It contains no tokens, and the profile does not request or create one.** Sean does these steps. Paths use the placeholder `<group>/<project>` because this repository is public: the real project path is kept in Sean's local install notes.

For Sekora's own workflows the repository is `gitlab.com/<group>/<project>` (private), cloned over HTTPS at `~/git/n8n-workflows`. The profile does not assume that repository's layout: on every card it first reads the repository's README, AGENTS and CONTRIBUTING and follows them.

**Sequencing and readiness, which Sean should know before adding the token.** The token goes in only after the pre-commit scanner (`scripts/check_workflow_json.py` in the `n8n-workflow-engineering` skill) exists, has its tests, and has been run once against a known-bad fixture. That layer is shipped and tested. The other layers of the scanner specification are **not yet implemented**: the pre-push check over every commit in the range, the scan of commit messages and the branch name, and the GitLab CI job that would enforce the check on every merge request. They are listed as open items for the CTO in the standards changelog (`automation-team-standards`, `references/changelog.md`). Until the CI job exists, the only enforced layer is server-side GitLab (protected `main`, Developer role, merge by Maintainers); the pre-commit hook is skipped by `git commit --no-verify`, and the manager's review of the pushed range is the second check. Sean decides whether that is enough to add the token now or whether to wait for the CI job. Until the token is in place, no card goes to this profile, because with a write token and no platform check it would commit n8n exports unchecked.

### What enforces the git-only boundary

| Layer | Status |
|---|---|
| Server-side GitLab: Developer role on one project, protected `main`, merge by Maintainers only, protected CI variables | Enforced |
| No n8n credential or API key on this host (names checked in every profile's `.env` and `config.yaml`; repeat monthly) | Checked by Sean, not enforced |
| The profile's instructions: never connect to an instance, never call a webhook, form or MCP URL found in a file | Instruction only. All profiles run as one macOS user and can read each other's `.env`; the profile has a terminal and network access |

Ask the CTO whether the instance can restrict this profile's toolsets.

| Item | Expected |
|---|---|
| Identity | A GitLab service account made for this profile, invited to this one project with the **Developer** role and not to the group. Created by Sean |
| Token | A token for that service account with `api` and `write_repository` scopes and an expiry of 90 days (Sean sets a reminder). Do not tick "self rotate" |
| Where the token lives | `GITLAB_TOKEN` in `~/.hermes/profiles/n8n-engineer/.env` and nowhere else, exactly one `GITLAB_TOKEN=` line, file mode 600. Never in a repository, card, comment, pyramid or memory |
| Git authentication | The repo-local credential helper `~/.hermes/bin/git-credential-hermes-gitlab`, reading the calling profile's `.env`. The helper is not part of this repository: the human principal installs it on the host, outside the repo, before the token is added. The helper takes the first matching line, so a second appended line is ignored |
| Remote | HTTPS |
| Default branch | `main`, protected: push allowed to no one, merge allowed to Maintainers (Sean), force push off |
| Changes | Branch and merge request only. No agent merges or approves |

**1. Put the token in the profile's `.env`** without echoing it. Make sure the file ends with a newline and has no `GITLAB_TOKEN=` line yet (if it has one, this is a rotation: see below):

```bash
f=~/.hermes/profiles/n8n-engineer/.env
touch "$f"; chmod 600 "$f"
[ -n "$(tail -c1 "$f")" ] && printf '\n' >> "$f"
grep -c '^GITLAB_TOKEN=' "$f"      # must print 0 here
read -s T; printf 'GITLAB_TOKEN=%s\n' "$T" >> "$f"; unset T
grep -c '^GITLAB_TOKEN=' "$f"      # must print 1
```

**Rotation** (every 90 days, or at once after an incident): create the new token, **replace** the `GITLAB_TOKEN=` line (do not append a second one), revoke the old token in GitLab, then run the `ls-remote` check of step 5.

**2. Clone over HTTPS and set the repo-local credential helper.** The helper `~/.hermes/bin/git-credential-hermes-gitlab` is not in this repository; the human principal installs it outside the repo, and the commands below assume it exists. Clone outside any synced folder. Set the helper in the clone's own config only, never globally. The empty entry resets the chain so macOS's `osxkeychain` does not store the token:

```bash
git clone https://gitlab.com/<group>/<project>.git ~/git/n8n-workflows
cd ~/git/n8n-workflows
git config --local --unset-all credential.helper || true
git config --local --add credential.helper ''
git config --local --add credential.helper "!$HOME/.hermes/bin/git-credential-hermes-gitlab"
git config --local credential.https://gitlab.com.useHttpPath true
printf 'protocol=https\nhost=gitlab.com\npath=<group>/<project>.git\n\n' | git credential-osxkeychain erase
```

**3. Protect `main` on the server, and close the CI path.** Allowed to push: no one. Allowed to merge: Maintainers (Sean). No force push. Protect tags (`v*`). The enforcement is GitLab's, not the profile's good behaviour. A Developer can push a branch that changes `.gitlab-ci.yml`, and the pipeline then runs with every CI/CD variable that is not Protected: so every CI/CD variable at project **and** group level is Protected and environment-scoped, no unprotected variable holds an n8n API key, an instance URL with a key or a deploy credential, and pipelines from non-protected branches get no secrets. Put `.gitlab-ci.yml`, scripts, hooks, the scanner and its allow-list under `CODEOWNERS` for Sean.

**4. Attach the repository to the profile** (projects are per profile):

```bash
hermes -p n8n-engineer project create "n8n workflows" --slug n8n-workflows \
  --primary ~/git/n8n-workflows \
  --description "n8n workflows repository: branch and merge request, never push to main; read README and AGENTS first"
```

**5. Verify before first use.**

- In GitLab, Members (with the inherited filter off) shows the service account as Developer on this project only and not in the group; `GET /projects?membership=true` lists only this project; the token's scopes, read back from `/personal_access_tokens/self`, are exactly `api` and `write_repository` and it has an expiry.
- `GET /projects/:id/protected_branches/main` shows `push_access_levels` = No one (0), `merge_access_levels` = Maintainer (40) and `allow_force_push` = false. A site repository's setting (merge by Developers and Maintainers) must not be copied here: a Developer token could then merge its own MR. If the CEO's read-only audit script for GitLab tokens is available, use it (it prints no token).
- CI: the project has no CI/CD variable holding a secret that is not Protected (project and group level), and the README says whether pipelines run on MR branches at all.
- `HERMES_HOME=~/.hermes/profiles/n8n-engineer git -C ~/git/n8n-workflows ls-remote origin` succeeds; the same command with the `HERMES_HOME` of a profile that has no token fails (isolation test).
- A push to a throwaway branch works and is then deleted; a push to `main` is refused. Never test with a push to `main`.
- No `N8N*` variable in any profile's `.env` and no n8n entry in any profile's `config.yaml` (names only: `grep -c`).

If a profile's push or clone fails, it returns the card with the error and does not search for another token.

## Rollout order

1. The CEO installs the SOUL and AGENTS drafts (`SOUL.draft.md`, `AGENTS.draft.md`) above the generated Org Position block, deletes the drafts in the same commit, and runs `scripts/sync_org.py --check`, `scripts/sync_skill_copies.py --check` and `scripts/validate_profiles.py`. Until then the branch is not mergeable and `scripts/install_profiles.sh install` must not be run: the live `SOUL.md` files hold placeholders.
2. The client tenant rule depends on `org-workflow` 1.6.0 (branch `memory-attributable-client-banks`). Merge that branch first, then rebase this one and run `scripts/sync_skill_copies.py`. Until the profile's `org-workflow` copy contains the client rule, client work is returned to the manager.
3. The scanner and hook template exist and were run against a known-bad fixture (above).
4. Sean sets up the repository access (above). Only then does the manager send cards to this profile.

## Models

Intended model: `claude-opus-5-5` (instance configuration, not recorded in the profile). The automation manager is intended to run `claude-sonnet-5-5`.

## Quick Start

The profile takes cards from the automation manager. A card it can start from looks like this (the manager writes it from the intake checklist):

> "Build an n8n workflow in the company workflow repository: every weekday 07:30 Europe/London, read yesterday's rows from the 'Orders' sheet (credential `sheets-read`), post a summary to the team chat (credential `chat-post`). On any failure, message Sean and stop; a rerun must not post twice. Tenant: none. Acceptance test: given the sample fixture in the card, the summary has these three lines. Offline part: JSON valid, no credentials values, failure branch present. Live part: Sean runs it once."

The profile will:

1. Check the card against the intake checklist; return it if something is missing.
2. Read the repository's README, AGENTS and CONTRIBUTING.
3. Build the workflow on a branch, failure path and idempotency first.
4. Validate offline, check the staged diff for secrets, commit and push the branch.
5. Open the merge request and report the pyramid: merge request, branch, head commit, what changed, validation done offline, what is untested, what Sean must do.

## Skill Dependencies

| Skill | Provides |
|---|---|
| `org-workflow` | How work is taken, handed on and reported in the org (the contributor loop) |
| `artifact-pyramids` | Progressive disclosure output format |
| `automation-team-standards` | The team's standards: intake checklist, triage, definition of done, merge request review checklist, secrets rule, naming and versioning, repository access, client tenant rule |
| `n8n-workflow-engineering` | The git-only n8n method: workflow JSON, offline validation, pre-commit check, failure and idempotency patterns |

## Output Format

Artifact pyramid. The response is the absolute path to `00-index.md`. L1 gives the merge request URL, branch and head commit, what changed, validation done offline, what is untested and needs a live run, and anything for Sean to do.
