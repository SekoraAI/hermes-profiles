# n8n Operator: Hermes Profile

n8n workflow operator that works on a **live n8n instance through the public REST API only, and only as drafts**. It reads workflows and executions, creates new workflows as inactive drafts and updates existing ones as drafts, and writes a sanitised export of what it staged so the git-only [`n8n-engineer`](../n8n-engineer/README.md) can commit it. It never publishes, activates, runs, deletes or touches credentials. Sean publishes.

It reports to the [`automation-manager`](../automation-manager/README.md), which writes its cards and reviews its pyramids, and it is a peer of the `n8n-engineer`: the engineer has no n8n access and the operator has no repository access. It uses no instance MCP server and no n8n CLI, and it holds no GitLab token.

## What This Profile Provides

- **Reads** of workflow definitions and execution status, with node errors only in redacted form. Findings reference executions by id, node and finding, never by payload.
- **Draft workflows**: a new inactive copy of a workflow, or a saved draft of an existing one, marked in the workflow description so its changes are distinguishable from Sean's own edits.
- **A draft inventory** with every draft, made by a tested script and not written as prose: every node classified (only a short list of node types that reshape items is "inert"; every other node type is "review", and no node with a code or SQL mode, such as Sort or Merge, is "inert"), every host the script can see with expressions flagged, each credential binding, the webhook and trigger paths, and the difference from the published version (for a new draft, from the engineer's reviewed file), so Sean can see what a draft can do before he runs or publishes it. The automation manager regenerates it from the export and sends the card back on any mismatch.
- **A sanitised export** of each draft, scanned and hashed, for the engineer's merge request. Git is the source of truth; the instance holds a staging copy.
- **A pyramid** with the call log, a read-back of the published state before and after, what is untested and what Sean must do.

## What It May and May Not Do

| It may | It never |
|---|---|
| List and read workflows (pinned data excluded) | Publish, activate or deactivate a workflow |
| List and read executions (status; redacted node errors when needed) | Run, execute, test, retry or stop an execution |
| Create a workflow (it starts inactive) | Delete, archive or move a workflow |
| Update a workflow as a draft (`publishIfActive=false` on every update) | Touch credentials (it never changes a node's credential binding, whatever the card says), users, projects, variables, tags, instance settings, source control or community packages |
| Write a sanitised export into its pyramid | Hold a repository token, push, merge or approve; create cards; put a payload in a pyramid, card or memory; work on `client-<slug>` cards |

Default practice for a **published production workflow**: the operator works on a copy, and Sean swaps it in. It edits an original in place only when the card says so and why, and not at all until the post-install checks have proven that the workflow's settings survive a write unchanged.

## How the Key Is Protected (read this)

The n8n API key is created under **Sean's own admin account**, labelled `hermes-n8n-operator-a` (the next key `-b`, then `-a` again), and limited to six scopes: `workflow:read`, `workflow:list`, `workflow:create`, `workflow:update`, `execution:read`, `execution:list`. It is stored in `~/.hermes/profiles/n8n-operator/.env`, mode 600.

- **The file mode does not isolate the key.** Every Hermes profile on the same Mac runs as the same macOS user and can read that file. The key is protected by its **scopes**, its **expiry** and Sean's ability to **revoke** it, not by file isolation.
- **The key is kept out of command arguments.** The operator sends it from curl's configuration on standard input, fed by the shell builtin `printf`, so no program receives it as an argument. That is all this protects: **other processes of the same macOS user can still read the environment of a running process and the `.env` file**, and every profile on this Mac is that user. That is the accepted residual. The runbook has a test of the arguments you can run once with a dummy value.
- **The scopes are the only boundary the instance enforces.** Because the account behind the key is an admin, a key created with extra scopes, or with the "All" preset, would carry admin power. Create it with **Custom**, exactly the six scopes above, and prove it with the post-install checks below.
- **What the key can do if misused:** read every workflow and every execution on the instance (executions can hold personal data), create or save drafts of any workflow, and, on a published workflow, change its workflow settings field live (next point). It cannot publish, run, delete, or read or change credentials, users or projects.
- **A known hole.** On the researched n8n version, a change to a *published* workflow's settings field (the `settings` object inside the workflow, not the instance settings) or its `staticData` takes effect live, even without the publish scope. **Every key of the workflow settings field is covered**, including the timezone, the error workflow, the execution timeout, the caller policy, the data-saving options, **the redaction policy** and **the MCP availability setting**. The profile never sends `staticData`, sends the workflow settings field unchanged from what it read (a `PUT` merges that field into the stored one instead of replacing it, so a `PUT` that leaves a key out does not remove it; the profile never tries to remove a workflow settings key, and any removal is written up for Sean), and works on copies by default, but nothing on the instance stops a misuse of the key from doing it. One post-install check confirms this on a throwaway workflow, and another proves that a write leaves the whole settings object unchanged before in-place edits are allowed at all.
- **This key can request unredacted execution data** (source-derived, verify live: the request is never sent to test it, and check 17 is the guard). `redactExecutionData=false` needs the `execution:reveal` scope according to the 2.49.7 DTO, but the source checks that scope against the **user** behind the key (an owner or admin holds it for every workflow), not against the key's six scopes, so the instance would accept the request and return the payload. That is exactly why the operator never sends `redactExecutionData=false` (nor `includeData=true` without `redactExecutionData=true`), and why check 17, the redaction canary, exists. The rule is procedure; the instance does not enforce it.
- **Drafts can carry harm.** A draft written with this key, or with a leaked one, can add an HTTP Request, Code or Execute Command node, a webhook, or a credential binding that already exists. A manual run in the UI executes the draft, not the published version. That is why every draft comes with an inventory, and why Sean reads it first (step 5).
- **Attribution:** n8n attributes the operator's edits to Sean's account. The operator starts each workflow's `description` with `[hermes-n8n-operator <card id> <date>]` and does not rename existing workflows.
- **Revoking** is deleting that one key (Instance settings, n8n API). Sean's login is not affected.

## Setup (for the owner and `platform-engineer`, after this pull request is merged)

None of these steps is part of the pull request. `SOUL.md` and `AGENTS.md` are already in this repository (installed from the reviewed drafts before merge). The profile is installed on the instance after the merge in a supervised step: `ceo` creates the install card (through `orchestrator`, naming `platform-engineer` as the executor), `platform-engineer` runs steps 1 and 4 with the owner supervising, and the owner alone does steps 2 and 3 (the key). `ceo` runs no step. Until then the profile does not exist on the instance.

### 1. Install the profile (`platform-engineer`)

```bash
scripts/install_profiles.sh install --only n8n-operator --provider anthropic --model claude-opus-5-5 --workdir "<the instance work directory>"
scripts/install_profiles.sh check --only n8n-operator
```

The profile carries no credentials or tool settings; the instance supplies them. `--provider` and `--model` set the intended model (see Models below); without them the installer copies the default profile's model. **`--workdir` is required here: pass the instance's existing shared work directory** (an absolute path), the one the other profiles' `org-workdir` files already name; read it from any installed profile's `org-workdir`. Without it org-setup uses its own default, `<Hermes home>/org-work`, and does two things: it writes that path into the `org-workdir` file of every profile it sets up, so the operator's pyramids land in a directory no other profile reads, and it runs `hermes kanban boards set-default-workdir default <that path>`, which **resets the work directory of the whole default board for the instance**, not only for this profile. `check --only n8n-operator` compares work directories only across the selected profiles, so with one profile it cannot catch this. After the install, read the new profile's `org-workdir` and confirm that it equals another installed profile's.

**Toolsets.** The operator reads text that outsiders can write (form and webhook input ends up in workflows and executions), holds an admin-account key in its environment, and has a shell on a shared Mac. **It gets no web tools, no browser, no computer-use and no messaging toolset**: a tool that fetches pages is an outbound channel from everything the operator reads. **The terminal's `curl` is also an outbound channel, and it stays**: the operator needs it for the API. What keeps it to the instance is the card's instruction (the allowed calls, the instance's own host) plus the absence of web tools, not a technical block; the key's scopes bound what a call to the instance can do, and nothing bounds what a call to another host would send. Give it only the terminal (`curl`, `jq`, `shasum`, `python3` for the scanner and the inventory script), file access to its card workspace, and the Kanban and org tools. Its n8n documentation comes from the bundled `n8n-workflow-engineering` skill; a card that needs documentation the skill does not hold is returned to the manager, naming the researcher as the likely owner. `profile.yaml` carries no tool settings (the installer reads only its description), so this stays an install step for `platform-engineer`: set it on the installed profile with `hermes tools` and record the result in the install note ("toolsets recorded"). If the instance cannot restrict them, record that as a follow-up for the CTO and the owner (open question 5); the profile still works, with this risk accepted in writing.

### 2. Create the key (Sean, in the n8n UI, signed in as himself)

Instance settings, n8n API, Create.

| Setting | Value |
|---|---|
| Label | `hermes-n8n-operator-a` (first key). The next key is `-b`, the one after `-a` again, so two keys never share a label |
| Expiration | **90 days** (recommended). Never choose "no expiry". The expiry cannot be changed after creation: put a reminder in your calendar at day 75 |
| Scopes | **Custom**, never the All preset. Exactly: `workflow:read`, `workflow:list`, `workflow:create`, `workflow:update`, `execution:read`, `execution:list`. Confirm "6 of 6" in the key's scope dialog. The final list is confirmed on the live scope picker |

Copy the key when it is shown; it is shown once. Do not paste it into chat, a card, a note or a terminal command line.

### 3. Write the key into the profile's `.env` (Sean, in a terminal)

This reads the address and the key at hidden prompts, so the key is never echoed, never on a command line, never in your shell history and never seen by an agent. It works in both zsh (the macOS default) and bash. The key's input is not echoed; the address is, so use your instance address, `<your n8n URL>` (for example `https://n8n.example.com`, no trailing slash, no `/api/v1`). **It refuses an address that does not start with `https://`**, an empty key and a key with spaces, and writes nothing in those cases.

```bash
(
  umask 077
  f=~/.hermes/profiles/n8n-operator/.env
  mkdir -p "$(dirname "$f")"; touch "$f"
  printf 'n8n base URL (https://...): '; IFS= read -r U
  case "$U" in https://?*) ;; *) printf 'The address must start with https://. Nothing was written.\n'; exit 1;; esac
  case "$U" in *[[:space:]]*|*/) printf 'No spaces and no trailing slash. Nothing was written.\n'; exit 1;; esac
  printf 'n8n API key (input hidden): '; stty -echo; trap 'stty echo' EXIT; IFS= read -r K; stty echo; printf '\n'
  case "$K" in ''|*[[:space:]]*) printf 'The key is empty or has spaces. Nothing was written.\n'; exit 1;; esac
  { grep -v -E '^N8N_(BASE_URL|API_KEY)=' "$f"; printf 'N8N_BASE_URL=%s\nN8N_API_KEY=%s\n' "$U" "$K"; } > "$f.new" && mv "$f.new" "$f"
  chmod 600 "$f"
)
```

If you press Ctrl-C at the key prompt and the terminal stays silent when you type, run `stty sane`.

Why not `read -rs -p 'prompt: ' K`? In zsh, `-p` means "read from a coprocess", not "prompt" (`read: no coprocess`), and zsh's own `read -rs 'K?prompt: '` is not valid in bash. The block above uses only `printf`, `stty` and `read -r`, which behave the same in both; it was tested in zsh 5.9 and bash 3.2 (the macOS default). Variables live only inside the parentheses and vanish when they close. Other lines already in the file are kept; an earlier `N8N_BASE_URL` or `N8N_API_KEY` line is replaced, never duplicated.

Check it landed, without ever displaying the file:

```bash
grep -c '^N8N_API_KEY=' ~/.hermes/profiles/n8n-operator/.env     # prints 1
grep -c '^N8N_BASE_URL=' ~/.hermes/profiles/n8n-operator/.env    # prints 1
stat -f '%Lp' ~/.hermes/profiles/n8n-operator/.env               # prints 600
```

Never `cat` the file. Nobody opens it and nothing prints it: the operator checks that the key is there with the variable first and `grep -c` second, and the post-install helper below loads exactly two values from it into shell variables with `grep` and prints neither. Hermes loads the profile's `.env` into the operator's own session, and `N8N_*` is not on the list of provider credentials it strips from a terminal's environment, so the variables are expected to reach the operator's terminal. `platform-engineer` confirms it in step 4; if they do not arrive, it adds the two names to the operator's `terminal.env_passthrough` setting, with the owner's approval. Nobody reads the file to find out.

### 4. Prove the boundary (`platform-engineer`, with the owner supervising, once the key exists)

The scopes are the only server-side boundary, so run the 18 post-install checks before the first card, and again after every n8n upgrade. They are listed, with the exact expected status and the request bodies, in the `n8n-workflow-engineering` skill, `references/live-api-runbook.md`, section "Post-install checks". **Every check acts on a throwaway object made for the purpose** (a published workflow `T`, a failed execution `X` of a synthetic workflow, a workflow id and an execution id proven not to exist), never on a real workflow or execution, with one stated exception: the two list calls (checks 11 and 12, `limit=1`) read the metadata of at most one real item, and only a status code or one boolean is printed. Sean makes `T` and `X` in the UI first and deletes them afterwards; the runbook says how.

**How to run them without reading the key.** In a throwaway shell, load only the two `N8N_*` values from the profile's `.env` into variables (nothing is printed), define the helper `call`, and print only status codes. **`call METHOD PATH` takes the full path and adds no prefix**: almost every check is under `/api/v1`, and check 18 is `/rest/api-keys`, outside it. Quote any path with `?` or `&` (zsh expands them). **One batch of checks is one shell run**: the working directory is removed when the run ends, so checks that share a file (13 to 15 share `get.json`; 17 reads `resp.json`) stay in the same run. Start each batch like this and type your checks where marked; `call GET /api/v1/discover` prints `200  GET /api/v1/discover` and nothing else:

```bash
(
  set +x; umask 077; unset HISTFILE
  f=~/.hermes/profiles/n8n-operator/.env
  N8N_BASE_URL=$(grep '^N8N_BASE_URL=' "$f" | cut -d= -f2-)
  N8N_API_KEY=$(grep '^N8N_API_KEY=' "$f" | cut -d= -f2-)
  case "$N8N_BASE_URL" in https://?*) ;; *) echo 'N8N_BASE_URL is not https'; exit 1;; esac
  [ -n "$N8N_API_KEY" ] || { echo 'no key in the file'; exit 1; }
  w=$(mktemp -d "${TMPDIR:-/tmp}/n8n-operator.XXXXXXXX") && cd "$w" || exit 1
  trap 'cd /; { rm -f -- "${w:?}"/*; } 2>/dev/null; rmdir -- "$w"' EXIT
  call() { m=$1; p=$2; shift 2
    case "$p" in /*) ;; *) echo 'the path must start with /'; return 1;; esac
    printf 'header = "X-N8N-API-KEY: %s"\n' "$N8N_API_KEY" |
      curl -sS -m 30 -K - -X "$m" -o "${OUT:-resp.json}" -w '%{http_code}' "$@" "$N8N_BASE_URL$p"
    printf '  %s %s\n' "$m" "$p"; }
  # ---- the checks go here, for example:
  call GET /api/v1/discover
  call POST /api/v1/workflows/AAAAAAAAAAAAAAAA/publish
  call POST /rest/api-keys -H 'Content-Type: application/json' --data '{}'    # check 18: full path, no /api/v1
)
```

The key is read by command substitution into a variable and sent through the builtin `printf` into curl's standard input: it is never printed and never an argument (other processes of the same user can still read the environment: the accepted residual, above). The working directory with every response is removed when the batch ends. Do not add `set -x`, `curl -v` or `env`. For a write, add `-H 'Content-Type: application/json' --data @body.json` after the path. **Check 17 does not open the response**: after the call it prints only a count, `grep -c 'ZZ-CANARY-A17F' resp.json`, which must be 0 (the runbook explains the canary). The wording of the install note, with everything it must hold, is at the end of the runbook's check section.

**Stop rule.** Run the checks in order and stop at the first result that is not listed here. Listed results: 0a and 0b 404; 1 200 with `data.scopes` an array that equals the six scopes (nothing more, nothing less); 2, 3, 4, 5, 7, 8, 9 and 10 403 (every call listed in the check); 11 200; 12 200 with no item carrying a `data` field; 13 403 with the live version unchanged, and only when `T` is published (`activeVersionId` not null, read in the same run) and the guard line printed `b13 changes the nodes: yes` before the `PUT`; 14 200 with `activeVersionId` (the live version) unchanged and `versionId` changed (an unchanged `versionId` is "fix the body and re-run"); 16 400; 18 401 or 403 on `POST /rest/api-keys`, the full path with no `/api/v1`. Checks 6, 15 and 17 are recorded in the install note, not pass or fail: 6 records 404 or 405 (the route is absent on n8n 2.49.7, shown from the source in the runbook) or 403 (the answer from n8n 2.50.0), and on n8n 2.49.7 a 404 or 405 on it is never a stop; 15 records whether the hole in the workflow settings field is live on this instance; 17 sets "redaction verified" to yes (200 and 0 hits for the canary) or no. Any other result means stop: no card goes to the operator until it is resolved, and the result is recorded in the install note. **A 404 on 2 to 5 or 7 to 10 is not a wrong path: it means the key can do what it must not.** n8n checks the key's scope before it looks the object up, and checks 2 to 5, 7 and 8 use `W0` or `E0` (ids that do not exist), so a 404 there shows that the scope check passed. Checks 9 and 10 have no lookup (n8n 2.49.7 never answers 404 there), so a 404 on them is unexplained and is read the same way. The same holds for a 400, 415 or 422 on 2 to 5 and 7 to 10 (the body is read after the scope check). A 404 on 13 is a reason to delete the key only when the throwaway `T` is proven to exist first, by a `GET` of `T` that answers 200 in the same run, before the `PUT`: with that proof a 404 on 13 is unexplained, so delete the key (the 403 of check 13 comes from the handler after the lookup, not from the scope gate, so the reason given for 2 to 5 does not carry); without it the object is wrong, so fix the object and re-run. Sean deletes the key in the n8n UI whenever a check shows that the key can do what it must not, and check 1 passing does not change that: it shows the stored scopes, and these checks show what the instance enforces. Sean also deletes the key on a 2xx on 2 to 10 (6 included), 16 or 18, a 400, 415 or 422 on 18, a scope list with anything outside the six, a 2xx on 13 from a body that changes the nodes of a published `T`, 13 or 14 with the live version changed, and a 5xx on 2 to 10 or on 13 that persists when that check is run once more (a 5xx can follow the scope gate, so it is unresolved). A 403 on 11 or 12 is not one of those cases: a scope is missing, so stop, and Sean issues a new key with all six. Nothing is deleted when the check never reached the scope gate or the object is wrong: a 401, a 429, a timeout, a first 5xx (run that check once more; a 5xx on any check outside 2 to 10 and 13 is found out and run again), a 405 on any check but 6, a 404 on 1 or 18, a 404 on 13 without the `GET` 200 of `T`, a 200 on 13 from a body that changes no node or from a `T` that is not published (the body or the object is wrong: fix it and re-run, never "delete the key"), 0a or 0b not 404, a missing throwaway `T` or `X`. Find out why, fix the path, the version statement or the object, and run that check again. Checks 1, 13, 14 and 18 are the ones that prove the never-publish control. The hash of the workflow settings field in check 14 sets "settings round trip proven" to yes or no.

No card goes to the operator until all of this is in the install note. `platform-engineer` records every result there as it runs the checks; the automation manager reads the note before the first card and sends none while a check has not passed or is not recorded.

### 5. First card, and what Sean does with every draft

The automation manager sends the first card after step 4. A card to the operator needs the usual intake plus the live-access items (instance and version, workflow, mode, executions needed, source of the change, git follow-up, what Sean does afterwards, credentials by name, and from the install note: "redaction verified" and "settings round trip proven"); see `automation-team-standards`, `references/live-draft-flow.md`.

**Before you run or publish an operator draft** (the manager's report repeats this, and says plainly: *manual runs execute the draft; review the inventory first*):

1. Read the draft's **inventory** in the operator's report. It is made by a script from what the instance stored, and the automation manager has regenerated it and found it equal (a mismatch sends the card back). It lists every node with a class (only a short list of types that merely reshape items is "inert", and **no node with a code or SQL mode is on it: Sort and Merge are "review" in every mode**; every other type is "can act externally, review"; an unknown type is "unclassified, review"), every host the script can see with expressions flagged "dynamic host, review" (a URL it cannot read the way n8n would is "unparsed host, review", never shown), each credential binding (type, name, id), the webhook and trigger paths (never printed), and what is new compared with the baseline (the published version, or for a new draft the engineer's reviewed file). It cannot see everything (for example a bare host in an oddly named field, or the error workflow in the settings field), which is why it says "every host the script can see" and not "every host".
2. Anything that is new and that the card did not ask for (a host, a binding that is not the one the engineer's file already carries, a code or webhook node) is a reason to stop and ask. For a new draft built from the engineer's file, the file's own bindings are the baseline: the operator sends them unchanged and they pass; any other binding is "review".
3. Do **not** press Execute on the draft before step 1 is done. A manual run runs the draft with your credentials.
4. For a copy: check each node's credential binding, and know what a swap changes: the workflow id (anything that refers to the original by id, such as Execute Workflow nodes and error-workflow settings, still points at the old one), the execution history (stays with the original) and the webhook path (publishing both gives a 409).
5. Publish only from git after the engineer's merge request is merged.

## Rotation

The key expires after 90 days. Rotate before it does, at about day 75, and at once after any suspected exposure.

1. Create the **new** key as in step 2 (Custom, six scopes, 90 days) with the **other** label: if the old key is `hermes-n8n-operator-a`, the new one is `hermes-n8n-operator-b`, and the other way round. The in-place "Rotate" action in the n8n UI keeps the old expiry date, so it does not extend the key's life: create a new key instead.
2. Rerun the command in step 3. It replaces the two lines; it never appends.
3. Check with the three commands after step 3, and run check 11 and check 1 of the post-install list.
4. **Delete the old key** in the n8n UI: the one with the other label.
5. Calendar the next rotation.

After a suspected exposure, delete the old key first, before anything else; the incident steps are in `automation-team-standards`, `references/incident-response.md`, section 7. Once a month Sean checks the workflow list sorted by last change for edits that carry no `[hermes-n8n-operator ...]` marker and no card he knows (section 7 says how).

## Decided

Both are tracked in the standards changelog and in `live-draft-flow.md`.

- **The key sits under Sean's admin account, and the six Custom scopes are the only boundary.** Sean chose this on 2026-12-12 and accepted that nothing else on the instance limits the key (the workflow settings field and `staticData` hole included, once the post-install checks have run). **Reversing it** means a dedicated member user for the operator and the key created under that user: that is the fallback of open question 1, with its own limits (on a Community-edition instance a member sees no other user's workflows), and the post-install checks run again against the new key.
- **The key is exactly the six scopes; there is no narrower option.** An earlier open question (number 8) offered `execution:list` only as a way to keep payloads out of reach. It is closed by the CEO's ruling and withdrawn: `includeData=true` works with `execution:list` alone (it limits routes, not data), so the option would have been misleading. The guard on execution data is status-only default reads, never `includeData` without `redactExecutionData=true`, and the redaction canary (check 17).

## Open Questions for Sean

Not decided in this profile. They are tracked, with owners, in the standards changelog. The numbers are kept so that references to them stay valid: 2 and 8 are no longer open (see "Decided").

1. **Member role, ownership and sharing.** The first design gave the operator a dedicated member user. The key now sits under Sean's admin account, so the question is moot for the key (it sees every workflow), and it is kept as the fallback if that decision is reversed. On a Community-edition instance a member cannot see other users' workflows at all. Options if reversed: (a) move ownership of workflows to the operator's user, which is not recommended for workflows that use credentials; (b) share workflows or use a team project, which needs a paid plan (check *Plan & usage* in the instance settings); (c) the operator works on copies, which works on any plan and is already the default here. Recommended if reversed: (c), and (b) only on a paid plan.
2. *Decided, see above:* the admin-account key and the scopes as the only boundary, including the hole in the workflow settings field and `staticData`.
3. **Copy first as the default** for published workflows. The CEO chose it in Sean's place; Sean confirms or changes it. In-place edits of published workflows stay off until the round trip of the workflow settings field is proven.
4. **Read access of the operator to the workflow repository.** Not decided, and not needed today: the engineer's files reach the operator on cards. If wanted, it must be a read-only service account whose token no other profile can read, and the security engineer is asked first. The operator never holds a write token: unprotected CI variables in a repository would expose the n8n key to a branch push.
5. **Whether the instance can restrict the operator's tools.** Toolsets are set per profile on the instance (step 1); a guard wrapper around the API calls (allow-list of method and path, `publishIfActive=false` forced, no `redactExecutionData=false`) would be hygiene but not enforcement, because every profile runs as one macOS user and the key sits in a file they can all read. The real fix is a key holder the other profiles cannot read. For the CTO; not needed for this pull request.
6. **Unverified until the post-install checks:** changes to a published workflow's settings field and `staticData` going live without the publish scope; explicit redaction of execution data working on this edition (proved by a canary count, and the field paths of the `jq` whitelist); the key being refused on the one internal route tried (check 18, which proves less than "the key cannot mint keys"); `POST .../run` answering 404 or 405 on 2.49.7 (check 6, recorded); and the 404 of checks 0a and 0b for an admin key. Every expected status in the check list is derived from the 2.49.7 source and none has been seen on a running instance. `GET /discover`, the `limit` maximum of 250, the `Idempotency-Key` header on creates and `Retry-After` exist in the 2.49.7 source; how the live instance answers them is settled by check 1 and by use.
7. **Personal data and the model provider.** Reading workflows and redacted executions puts their content into the model's context and the profile's session history, and company memory can retain what appears there. The no-payload rules govern what is written, not what is read. The status-only default for executions limits this. Not blocking: after the merge, ask the `security-engineer` and the `clo` whether reading this data through the model provider is acceptable and what the session and memory retention means for it. Until answered, keep the status-only default.

## Models

Intended model: provider `anthropic`, model `claude-opus-5-5`, set by the install command in step 1 (`--provider anthropic --model claude-opus-5-5`); instance configuration, not recorded in `profile.yaml`. The automation manager is intended to run `claude-sonnet-5-5`.

## Quick Start

The profile takes cards from the automation manager. A card it can start from looks like this (the manager writes it from the intake checklist plus the live-access items):

> "Sekora's own instance (version: the operator states what it reads). Read only: list the failing executions of the workflow 'Leads: send daily summary' from the last 48 hours, status only, and for the two most recent failures the redacted node error (install note: redaction verified: yes). Report execution ids, failing node, error type and HTTP status code. No payloads. Export of the workflow definition wanted: yes. Tenant: none. After: Sean decides whether a fix card goes to the n8n engineer."

The profile will:

1. Check the card and the key (presence only); call `GET /api/v1/discover`. A 404 or no answer is a note, not a reason to stop; but when it answers, the operator stops unless `data.scopes` is an array with nothing outside the six (a missing list stops it too).
2. Read the executions status-only, then the two redacted errors, one at a time, printing only a fixed list of fields.
3. Read the workflow with pinned data excluded, make the sanitised export from the read-back, run the scanner, hash it, and run the inventory script on the export (the Markdown goes into L1, the JSON into L2).
4. Write the pyramid: call log, findings by id and node, the export and inventory, what is untested, what Sean does. It removes its working directory (one per card) before it ends.

## Skill Dependencies

| Skill | Provides |
|---|---|
| `org-workflow` | How work is taken, handed on and reported in the org (the contributor loop) |
| `artifact-pyramids` | Progressive disclosure output format |
| `automation-team-standards` | The team's standards, including draft-only live access, the no-payload rule and the live draft to git flow (`live-draft-flow.md`) |
| `n8n-workflow-engineering` | The live-access boundary, the live API runbook with the post-install checks, the workflow JSON format, the scanner used on exports and the draft inventory script (`scripts/draft_inventory.py`). It is also the operator's only source of n8n documentation: the profile has no web tools |

## Output Format

Artifact pyramid. The response is the absolute path to `00-index.md`. L1 gives what was done and its state (Staged, In review, In git or Published), the workflows touched, the draft inventory, the calls made, the read-back, the git follow-up, the key's health, what is untested and who runs it, and what Sean must do.
