# Repository Access

How the Automation team's specialists reach a git repository, and what they do when they cannot. Written for agents; the one-time setup is done by Sean (the n8n engineer's README lists the steps). It contains no tokens, ids or installation-specific values.

## The expected setup

| Item | Expected |
|---|---|
| Identity | A GitLab service account made for the profile, with the **Developer** role on the one project it works in, not a member of the group. Created by Sean |
| Credential | `GITLAB_TOKEN` in the profile's own `.env` only (exactly one such line, mode 600), put there by Sean. Never in a repository, card, comment, pyramid or memory. Never printed |
| Git credential helper | The repo-local helper `~/.hermes/bin/git-credential-hermes-gitlab`, which reads the calling profile's `.env`. It is installed by the human principal outside this repository. Set in the clone's own config, not globally |
| Clone | HTTPS, outside any synced folder, under `~/git/` (for the n8n repository: `~/git/n8n-workflows`) |
| Default branch | Protected on the server: push allowed to no one, merge allowed to Maintainers, no force push |
| CI | Every CI/CD variable at project and group level is Protected and environment-scoped; no unprotected variable holds a platform credential; pipelines from non-protected branches get no secrets. CI config, scripts, hooks, the scanner and its allow-list are under `CODEOWNERS` for Sean |
| Changes | Branch and merge request only |
| Merge | Sean merges. No agent merges or approves |

The enforcement is server-side. The profile's own discipline is the second layer, not the first. A Developer token can push a branch that changes the CI configuration, and the pipeline then runs with every variable that is not Protected: that is why the CI row exists. Any diff touching CI config, scripts, hooks, the scanner or its allow-list is called out for Sean, whatever the card said.

The manager reads merge requests with its own read-only service account (Reporter role, invited only to the one project, scopes `read_api` and `read_repository`, its own `.env`), never the specialist's token. That account cannot post merge request comments, so the manager records its review verdict in its pyramid and the card summary, not on GitLab. Setup and the verify step (the token reads the merge request and diff; a push is refused) are in the manager's README.

## First thing on every card

1. `git -C <clone> fetch` and check out a fresh branch from the default branch (`naming-versioning.md`).
2. **Read the repository's README, AGENTS and CONTRIBUTING (if present) and follow them.** Do not assume the layout, naming or process from another repository or from memory. They decide where files go, how work is validated and what a merge request must contain.
3. If the README and AGENTS are absent, or silent on something the card needs, return the card to the manager with the missing items in `needs`. Do not invent a layout.
4. Say in the pyramid which files you read.

## Rules

- Branch from the default branch; one card, one branch, one merge request. Push the branch and open the merge request. Do nothing else with the remote.
- Never push to the default branch. Never force-push a branch with a merge request under review unless the manager asks.
- Never merge, approve, or edit project settings, protected-branch rules or approval rules. Do not rely on the role to prevent approval: a Developer with an API-scoped token can generally approve unless approval rules say otherwise. The rule is: **no agent approves; the merge by Sean is the only gate; an agent approval carries no weight.**
- Add files by explicit path; check `git status` first (`secrets-rule.md`).
- Do not use another profile's token, `.env`, credential helper or SSH key, and do not search for one. If yours does not work, that is a finding, not a puzzle.
- Do not store or print the token; never put it in a remote URL or a command line.

## When access fails

| Symptom | Likely cause | Do |
|---|---|---|
| Clone or fetch asks for a password or returns 401 or 403 | Token missing, expired or not a project member | Stop. Return the card to the manager: "no repository access", plus the exact command and the error message with any credential removed. Do not look for another token |
| Push to a branch is refused | Role is below Developer, or the branch name is protected | Stop. Return the card with the standard `push access:` line (below) |
| Push to the default branch is refused | Working as intended | Open a branch and a merge request |
| Merge request cannot be created | Token lacks API scope or the project has no merge requests | Push the branch, then return the card naming the branch and head commit so Sean can open it |
| The default branch is not protected (visible in the push result or in the project) | Server setting missing | Tell the manager; keep working through a branch and merge request; the manager raises it with Sean |
| The credential helper is not configured in the clone | Setup not finished | Return the card; do not configure a global helper to work around it |

A refused push (the "Push to a branch is refused" row) is not a prose return. Complete the card `returned` with the standard `push access:` line from `org-workflow` (`artifacts.md`, "When you cannot push or open the PR/MR"), with `workflows` as the class when the repository is the workflow repository, the full sha, a worktree outside the card workspace and the error with credentials removed. A manager passes that line up unchanged in its own `returned` completion and does not ask the owner: only the CEO asks the human, in one question about access. A push the card body assigns to a named profile ("commit only; <profile> pushes") is routine, not a refusal. Never ask for or relay a token, key or password.

## What the manager checks

- The merge request exists, targets the default branch and was opened by the specialist's service account.
- Nothing was merged or approved by an agent: read the merge request's approvals list and the merge actor in the host UI or API (`definition-of-done.md`, B5).
- The manager reads the pushed head commit and every commit in the range from its own read-only access (or the local clone, `git fetch` then `git show <sha>`), re-runs the platform skill's scanner on the head commit and on every commit, and does not rely on the specialist's statement that the check ran (`secrets-rule.md`).
- If the specialist had no access and delivered a patch instead, the report says so and what Sean must do.
