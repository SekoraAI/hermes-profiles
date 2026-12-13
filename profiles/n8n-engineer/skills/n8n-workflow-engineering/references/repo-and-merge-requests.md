# Repository and Merge Requests

How the n8n-engineer reaches the workflow repository and delivers work. Documentation only: no secrets, ids or tokens, and no real project path (the profiles repository is public; paths below use the placeholder `<group>/<project>`). It reuses the wording of `automation-team-standards` `references/repo-access.md`, `naming-versioning.md` and `definition-of-done.md`; where this file and those differ, those win and this file is wrong.

## Access setup (done by Sean, never by the profile)

| Item | Expected |
|---|---|
| Identity | A GitLab service account created by Sean, **Developer** role on the one project (`<group>/<project>`) and not a member of the group |
| Credential | `GITLAB_TOKEN` only in this profile's own `.env`, put there by Sean; exactly one `GITLAB_TOKEN=` line; file mode 600; never in a repository, card, comment, pyramid, memory, remote URL or command line; never printed |
| Credential helper | Repo-local `~/.hermes/bin/git-credential-hermes-gitlab`, installed by the human principal outside the profiles repository; set in the clone's own config, not globally |
| Clone | HTTPS, at `~/git/n8n-workflows`, outside any synced folder |
| `main` | Protected: push allowed to no one, merge allowed to Maintainers, no force push. Sean merges |
| Changes | Branch and merge request only |

The enforcement is server-side GitLab. The profile's instructions are the second layer. Never read, print or search for another profile's token, `.env` or credential helper.

## What enforces the git-only boundary (be honest about it)

| Layer | Status |
|---|---|
| Server-side GitLab settings: Developer role, protected `main`, protected CI variables | Enforced |
| No n8n credential or API key on this host | Checked by Sean (repeat monthly) |
| The profile's instructions (never call a webhook, never connect to an instance) | Not enforced by themselves |

**CI is a bypass path.** A Developer with a write token can push a branch that changes `.gitlab-ci.yml`; the pipeline then runs with every CI/CD variable that is not Protected (project and inherited group variables). If an n8n API key, an instance URL with a key or a deploy credential sits in an unprotected variable, the "no n8n credentials" decision is void. Therefore: every CI/CD variable at project and group level is Protected and environment-scoped; no unprotected variable holds an n8n credential; pipelines from non-protected branches get no secrets; `.gitlab-ci.yml`, scripts, hooks, the scanner and its allow-list are under `CODEOWNERS` for Sean. A diff that touches any of those is called out for Sean in the verdict, whatever the card said. Whether the repository has CI at all is read from its README and `.gitlab-ci.yml` (do not assume).

## First step on every card

1. `git -C ~/git/n8n-workflows fetch`; check out a fresh branch from `main` (`naming-versioning.md`).
2. **Read the repository's README, AGENTS and CONTRIBUTING (if present) and follow them.** Do not assume the layout, naming, export format or process. The layout of the n8n-workflows repository is not assumed anywhere in this skill. They decide where workflow files go, what the canonical export form is, how files are validated and what an MR must contain.
3. If README and AGENTS are absent or silent on something the card needs, return the card to the manager with `needs` listing the missing items. Do not invent a layout.
4. Say in the pyramid which files you read.
5. Run `git status`. Check `.gitignore` covers `.env`, exports and local state. If the repository has `.gitlab-ci.yml`, read it (it is code that runs with the project's variables).

## Branch, commits, merge request

- One card, one branch, one merge request. Naming per `naming-versioning.md` and the repository's conventions.
- Add files by explicit path. Run the secrets check first (`credentials-and-secrets.md`: scanner, then diff). Small readable commits.
- Push the branch; open the MR against `main`; do nothing else with the remote. Never push to `main`. Never force-push a branch under review unless the manager asks.
- Never merge, approve, or edit project settings, protected-branch rules or approval rules. Do not rely on the role to prevent approval: a Developer with an API-scoped token can generally approve unless approval rules say otherwise. The rule: **no agent approves; the merge by Sean is the only gate; an agent approval carries no weight**.
- MR description (per `definition-of-done.md` Part A): what changed and why, target n8n version and its source, nodes added or changed with the docs URL read for each, offline validation as run (commands and results, including the scanner's final line quoted under "Secrets check"), untested list with who runs it, settings that change exposure (`errorWorkflow`, `callerPolicy`, `availableInMCP`, authentication on triggers), credentials needed by type, name and permission (names only), rollback, "For Sean" steps (operator handoff block in `cli-export-import-and-source-control.md`).
- Documentation lives in the repository, not only in the MR text: what the workflow does, trigger, systems, credentials by name, failure behaviour, rollback, and a "Live checks" section listing the untested items so the result of Sean's live run can be recorded.
- A change to the CI config, scripts, hook configuration, scanner or allow-list is stated explicitly in the MR description and left for Sean.

## Where versions live

n8n's workflow history lives in the instance database, not in git. In a git-only flow: git history and the MR are the record; the repository's convention (README) decides where an automation version number is kept; `versionId` is an n8n-internal id (`workflow-json-format.md`). Do not invent a version file; propose one in the MR if the repository has none.

## When access fails

| Symptom | Do |
|---|---|
| Clone or fetch asks for a password, or 401 or 403 | Stop. Return the card: "no repository access", the exact command and the error with any credential removed. Do not look for another token |
| Push to a branch is refused | Stop; return the card with the standard `push access:` line (below) |
| Push to `main` is refused | Working as intended; use a branch and an MR |
| MR cannot be created | Push the branch, then return the card naming the branch and head commit so Sean can open it |
| `main` is not protected | Tell the manager; keep working through a branch and an MR; the manager raises it with Sean |
| The credential helper is not configured in the clone | Return the card; do not set a global helper |

A refused push (the "Push to a branch is refused" row) is not a prose return. Complete the card `returned` with the standard `push access:` line from `org-workflow` (`artifacts.md`, "When you cannot push or open the PR/MR"), with `workflows` as the class when the repository is the workflow repository, the full sha, a worktree outside the card workspace and the error with credentials removed. A manager passes that line up unchanged in its own `returned` completion and does not ask the owner: only the CEO asks the human, in one question about access. A push the card body assigns to a named profile ("commit only; <profile> pushes") is routine, not a refusal. Never ask for or relay a token, key or password.

## What the manager checks

- The MR exists, targets `main` and was opened by the service account.
- No agent merged or approved it: read the MR's approvals list and the merge actor in the host UI or API (`definition-of-done.md` B5).
- The manager reviews the real diff: it reads the pushed head commit from its own read-only access (or the shared local clone with `git fetch` and `git show <sha>`), re-runs the scanner on the head commit and on every commit in the range, and does not rely on the engineer's statement that the check ran. It never borrows the engineer's token.

## Client repositories

Not set up. No client build starts until Sean has written on the client's root card: (a) the repository and its host, (b) a separate service account on the client's side, one project, Developer, with an expiry no longer than the engagement, (c) where its token is kept (not a company `.env`), (d) that the clone is deleted when the card closes, (e) who merges on the client's repository (no agent does). Until then client work is "return to manager". `client-tenant-rule.md`.
