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

This section documents the expected setup for the repository the profile works in. **It contains no tokens, and the profile does not request or create one.** Sean does these steps.

For Sekora's own workflows the repository is `gitlab.com/sekora-ai/consulting/n8n-workflows` (private), cloned over HTTPS at `~/git/n8n-workflows`. The profile does not assume that repository's layout: on every card it first reads the repository's README, AGENTS and CONTRIBUTING and follows them.

| Item | Expected |
|---|---|
| Identity | A GitLab service account made for this profile, invited to this one project with the **Developer** role. Created by Sean |
| Token | A token for that service account with `api` and `write_repository` scopes and an expiry. Do not tick "self rotate" |
| Where the token lives | `GITLAB_TOKEN` in `~/.hermes/profiles/n8n-engineer/.env` and nowhere else. Never in a repository, card, comment, pyramid or memory |
| Git authentication | The repo-local credential helper `~/.hermes/bin/git-credential-hermes-gitlab`, reading the calling profile's `.env` |
| Remote | HTTPS |
| Default branch | `main`, protected: nobody pushes to it, merges only by Sean |
| Changes | Branch and merge request only. No agent merges or approves |

**1. Put the token in the profile's `.env`** without echoing it. Check whether the line exists first:

```bash
grep -c '^GITLAB_TOKEN=' ~/.hermes/profiles/n8n-engineer/.env
read -s T; printf 'GITLAB_TOKEN=%s\n' "$T" >> ~/.hermes/profiles/n8n-engineer/.env; unset T
```

**2. Clone over HTTPS and set the repo-local credential helper.** Clone outside any synced folder. Set the helper in the clone's own config only, never globally. The empty entry resets the chain so macOS's `osxkeychain` does not store the token:

```bash
git clone https://gitlab.com/sekora-ai/consulting/n8n-workflows.git ~/git/n8n-workflows
cd ~/git/n8n-workflows
git config --local --unset-all credential.helper || true
git config --local --add credential.helper ''
git config --local --add credential.helper "!$HOME/.hermes/bin/git-credential-hermes-gitlab"
git config --local credential.https://gitlab.com.useHttpPath true
printf 'protocol=https\nhost=gitlab.com\n\n' | git credential-osxkeychain erase
```

**3. Protect `main` on the server.** Allowed to push: no one. Allowed to merge: Maintainers (Sean). The enforcement is GitLab's, not the profile's good behaviour.

**4. Attach the repository to the profile** (projects are per profile):

```bash
hermes -p n8n-engineer project create "n8n workflows" --slug n8n-workflows \
  --primary ~/git/n8n-workflows \
  --description "n8n workflows repository: branch and merge request, never push to main; read README and AGENTS first"
```

**5. Verify before first use.**

- In GitLab, Members shows the service account as Developer on this project only, and the token's scopes are exactly `api` and `write_repository`.
- `HERMES_HOME=~/.hermes/profiles/n8n-engineer git -C ~/git/n8n-workflows ls-remote origin` succeeds; the same command with the `HERMES_HOME` of a profile that has no token fails.
- A push to a throwaway branch works and is then deleted; a push to `main` is refused. Never test with a push to `main`.

If a profile's push or clone fails, it returns the card with the error and does not search for another token.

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
