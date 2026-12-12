# n8n Operator: Hermes Profile

n8n workflow operator that works on a **live n8n instance through the public REST API only, and only as drafts**. It reads workflows and executions, creates new workflows as inactive drafts and updates existing ones as drafts, and writes a sanitised export of what it staged so the git-only [`n8n-engineer`](../n8n-engineer/README.md) can commit it. It never publishes, activates, runs, deletes or touches credentials. Sean publishes.

It reports to the [`automation-manager`](../automation-manager/README.md), which writes its cards and reviews its pyramids, and it is a peer of the `n8n-engineer`: the engineer has no n8n access and the operator has no repository access. It uses no instance MCP server and no n8n CLI, and it holds no GitLab token.

## What This Profile Provides

- **Reads** of workflow definitions and execution status, with node errors only in redacted form. Findings reference executions by id, node and finding, never by payload.
- **Draft workflows**: a new inactive copy of a workflow, or a saved draft of an existing one, marked in the workflow description so its changes are distinguishable from Sean's own edits.
- **A sanitised export** of each draft, scanned and hashed, for the engineer's merge request. Git is the source of truth; the instance holds a staging copy.
- **A pyramid** with the call log, a read-back of the published state before and after, what is untested and what Sean must do.

## What It May and May Not Do

| It may | It never |
|---|---|
| List and read workflows (pinned data excluded) | Publish, activate or deactivate a workflow |
| List and read executions (status; redacted node errors when needed) | Run, execute, test, retry or stop an execution |
| Create a workflow (it starts inactive) | Delete, archive or move a workflow |
| Update a workflow as a draft (`publishIfActive=false` on every update) | Touch credentials, users, projects, variables, tags, security settings, source control or community packages |
| Write a sanitised export into its pyramid | Hold a repository token, push, merge or approve; create cards; put a payload in a pyramid, card or memory; work on `client-<slug>` cards |

Default practice for a **published production workflow**: the operator works on a copy, and Sean swaps it in. It edits an original in place only when the card says so and why.

## How the Key Is Protected (read this)

The n8n API key is created under **Sean's own admin account**, labelled `hermes-n8n-operator`, and limited to six scopes: `workflow:read`, `workflow:list`, `workflow:create`, `workflow:update`, `execution:read`, `execution:list`. It is stored in `~/.hermes/profiles/n8n-operator/.env`, mode 600.

- **The file mode does not isolate the key.** Every Hermes profile on the same Mac runs as the same macOS user and can read that file. The key is protected by its **scopes**, its **expiry** and Sean's ability to **revoke** it, not by file isolation.
- **The scopes are the only boundary the instance enforces.** Because the account behind the key is an admin, a key created with extra scopes, or with the "All" preset, would carry admin power. Create it with **Custom**, exactly the six scopes above, and prove it with the post-install checks below.
- **What the key can do if misused:** read every workflow and every execution on the instance (executions can hold personal data), and create or save drafts of any workflow. It cannot publish, run, delete, or read or change credentials, users or projects.
- **A known hole.** On the researched n8n version, a change to a *published* workflow's `settings` or `staticData` takes effect live, even without the publish scope. The profile never sends them (settings are sent unchanged, `staticData` never), and works on copies by default, but nothing on the instance stops a misuse of the key from doing it. One post-install check confirms this on a throwaway workflow.
- **One more procedural rule the instance cannot enforce:** `redactExecutionData=false` would succeed with this key, because the instance checks the admin user's rights, not the key's. The profile never sends it.
- **Attribution:** n8n attributes the operator's edits to Sean's account. The operator starts each workflow's `description` with `[hermes-n8n-operator <card id> <date>]` and does not rename existing workflows.
- **Revoking** is deleting that one key (Instance settings, n8n API). Sean's login is not affected.

## Setup (for Sean and the CEO, after this pull request is merged)

None of these steps is part of the pull request. The profile is installed in a supervised step by the CEO, who installs `SOUL.md` and `AGENTS.md` from the reviewed drafts and regenerates the org chart; until then the profile does not exist on the instance.

### 1. Install the profile (CEO)

```bash
scripts/install_profiles.sh install --only n8n-operator
scripts/install_profiles.sh check --only n8n-operator
```

The profile carries no model, credentials or tool settings; the instance supplies them. Intended model: `claude-opus-5-5` (provider `anthropic`), instance configuration, not recorded in the profile.

### 2. Create the key (Sean, in the n8n UI, signed in as himself)

Instance settings, n8n API, Create.

| Setting | Value |
|---|---|
| Label | `hermes-n8n-operator` |
| Expiration | **90 days** (recommended). Never choose "no expiry". The expiry cannot be changed after creation: put a reminder in your calendar at day 75 |
| Scopes | **Custom**, never the All preset. Exactly: `workflow:read`, `workflow:list`, `workflow:create`, `workflow:update`, `execution:read`, `execution:list`. Confirm "6 of 6" in the key's scope dialog. The final list is confirmed on the live scope picker |

Copy the key when it is shown; it is shown once. Do not paste it into chat, a card, a note or a terminal command line.

### 3. Write the key into the profile's `.env` (Sean, in a terminal)

This reads the address and the key at hidden prompts, so the key is never echoed, never on a command line, never in your shell history and never seen by an agent. It works in both zsh (the macOS default) and bash. The key's input is not echoed; the address is, so use your instance address, `<your n8n URL>` (for example `https://n8n.example.com`, no trailing slash, no `/api/v1`).

```bash
(
  umask 077
  f=~/.hermes/profiles/n8n-operator/.env
  mkdir -p "$(dirname "$f")"; touch "$f"
  printf 'n8n base URL (https://...): '; IFS= read -r U
  printf 'n8n API key (input hidden): '; stty -echo; trap 'stty echo' EXIT; IFS= read -r K; stty echo; printf '\n'
  { grep -v -E '^N8N_(BASE_URL|API_KEY)=' "$f"; printf 'N8N_BASE_URL=%s\nN8N_API_KEY=%s\n' "$U" "$K"; } > "$f.new" && mv "$f.new" "$f"
  chmod 600 "$f"
)
```

Why not `read -rs -p 'prompt: ' K`? In zsh, `-p` means "read from a coprocess", not "prompt" (`read: no coprocess`), and zsh's own `read -rs 'K?prompt: '` is not valid in bash. The block above uses only `printf`, `stty` and `read -r`, which behave the same in both; it was tested in zsh 5.9 and bash 3.2 (the macOS default). Variables live only inside the parentheses and vanish when they close. Other lines already in the file are kept; an earlier `N8N_BASE_URL` or `N8N_API_KEY` line is replaced, never duplicated.

Check it landed, without ever displaying the file:

```bash
grep -c '^N8N_API_KEY=' ~/.hermes/profiles/n8n-operator/.env     # prints 1
grep -c '^N8N_BASE_URL=' ~/.hermes/profiles/n8n-operator/.env    # prints 1
stat -f '%Lp' ~/.hermes/profiles/n8n-operator/.env               # prints 600
```

Never `cat` the file. No agent reads it either: the profile checks the key is present with `grep -c` only.

### 4. Prove the boundary (CEO, once the key exists)

The scopes are the only server-side boundary, so run the 18 post-install checks before the first card, and again after every n8n upgrade. They are listed, with expected status codes, in the `n8n-workflow-engineering` skill, `references/live-api-runbook.md`, section "Post-install checks": publish, unpublish, delete, run, retry, credentials, users and the rest must answer 403 (a run route is simply absent before n8n 2.50.0), a plain update of a throwaway published workflow must answer 403 while saving a draft, the standard update with `publishIfActive=false` must answer 200, and so on. Record the status codes in the install note, never the key or a response body. **Stop and delete the key** if any of checks 2 to 10 answers anything but 403 or check 16 answers 200. No card is sent to the operator until the result is recorded.

### 5. First card

The automation manager sends the first card after step 4. A card to the operator needs the usual intake plus the live-access items (instance and version, workflow, mode, executions needed, source of the change, git follow-up, what Sean does afterwards, credentials by name); see `automation-team-standards`, `references/live-draft-flow.md`.

## Rotation

The key expires after 90 days. Rotate before it does, at about day 75, and at once after any suspected exposure.

1. Create the **new** key as in step 2 (Custom, six scopes, 90 days, same label). The in-place "Rotate" action in the n8n UI keeps the old expiry date, so it does not extend the key's life: create a new key instead.
2. Rerun the command in step 3. It replaces the two lines; it never appends.
3. Check with the three commands after step 3, and run check 11 and check 1 of the post-install list.
4. **Delete the old key** in the n8n UI.
5. Calendar the next rotation.

After a suspected exposure, delete the old key first, before anything else; the incident steps are in `automation-team-standards`, `references/incident-response.md`, section 7.

## Open Questions and Decisions for Sean

Not decided in this profile. They are tracked, with owners, in the standards changelog.

1. **Member role, ownership and sharing.** The first design gave the operator a dedicated member user. The key now sits under Sean's admin account, so the question is moot for the key (it sees every workflow), and it is kept as the fallback if that decision is reversed. On a Community-edition instance a member cannot see other users' workflows at all. Options if reversed: (a) move ownership of workflows to the operator's user, which is not recommended for workflows that use credentials; (b) share workflows or use a team project, which needs a paid plan (check *Plan & usage* in the instance settings); (c) the operator works on copies, which works on any plan and is already the default here. Recommended if reversed: (c), and (b) only on a paid plan.
2. **Accepting that the scopes are the only boundary** under an admin account, including the settings and `staticData` hole, once the post-install checks have run.
3. **Copy first as the default** for published workflows. The CEO chose it in Sean's place; Sean confirms or changes it.
4. **Read access of the operator to the workflow repository.** Not decided, and not needed today: the engineer's files reach the operator on cards. If wanted, it must be a read-only service account whose token no other profile can read, and the security engineer is asked first. The operator never holds a write token: unprotected CI variables in a repository would expose the n8n key to a branch push.
5. **Whether the instance can restrict the operator's tools** (for example to a wrapper that allows only the permitted calls), so the boundary is enforced rather than instructed. For the CTO.
6. **Unverified until the post-install checks:** settings and `staticData` going live without the publish scope; explicit redaction of execution data working on this edition; the key being unable to create other keys; the `GET /discover` call.

## Quick Start

The profile takes cards from the automation manager. A card it can start from looks like this (the manager writes it from the intake checklist plus the live-access items):

> "Sekora's own instance (version: the operator states what it reads). Read only: list the failing executions of the workflow 'Leads: send daily summary' from the last 48 hours, status only, and for the two most recent failures the redacted node error. Report execution ids, failing node, error type and HTTP status code. No payloads. Export of the workflow definition wanted: yes. Tenant: none. After: Sean decides whether a fix card goes to the n8n engineer."

The profile will:

1. Check the card and the key (presence only); read `GET /discover` and stop if it lists more than six operations.
2. Read the executions status-only, then the two redacted errors, one at a time.
3. Read the workflow with pinned data excluded, make the sanitised export, run the scanner and hash it.
4. Write the pyramid: call log, findings by id and node, the export, what is untested, what Sean does.

## Skill Dependencies

| Skill | Provides |
|---|---|
| `org-workflow` | How work is taken, handed on and reported in the org (the contributor loop) |
| `artifact-pyramids` | Progressive disclosure output format |
| `automation-team-standards` | The team's standards, including draft-only live access, the no-payload rule and the live draft to git flow (`live-draft-flow.md`) |
| `n8n-workflow-engineering` | The live-access boundary, the live API runbook with the post-install checks, the workflow JSON format and the scanner used on exports |

## Output Format

Artifact pyramid. The response is the absolute path to `00-index.md`. L1 gives what was done and its state (Staged, In review, In git or Published), the workflows touched, the calls made, the read-back, the git follow-up, the key's health, what is untested and who runs it, and what Sean must do.
