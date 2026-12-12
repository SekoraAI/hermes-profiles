# Live API Runbook (n8n-operator)

How the `n8n-operator` talks to the n8n instance, and what the instance must show before the profile is trusted. **Only the `n8n-operator` uses the calls in this file.** The `n8n-engineer` never does (`live-access-boundary.md`); the automation manager reads this file to review the operator's evidence and the CEO uses the post-install checks.

Facts below were researched against the n8n docs and the n8n source at tag 2.49.7. The docs describe a newer release, so where they differ the 2.49.7 behaviour is given. Items marked **[verify live]** are derived from source or docs and were not seen on a running instance. The version of the live instance is stated on the card; the operator does not guess it. Source list: `sources.md`.

## Connection

| Item | Value |
|---|---|
| Base | `$N8N_BASE_URL/api/v1` (the variable is the instance address; it is never written in a committed file, card or pyramid) |
| Auth | Header `X-N8N-API-KEY: $N8N_API_KEY` |
| Where the variables live | `~/.hermes/profiles/n8n-operator/.env`, written by Sean (`n8n-operator` README). Never read the file; use the variables |
| Presence check | `[ -n "${N8N_API_KEY:-}" ] && echo set`, or `grep -c '^N8N_API_KEY=' ~/.hermes/profiles/n8n-operator/.env` (prints 1) |
| Never | `curl -v`, `-i`, `--trace`, `set -x`, `env`, `printenv`, `echo "$N8N_API_KEY"`; writing the key into a file, a URL or a command line; putting a raw response in a pyramid |
| Working files | In the card workspace only (it is deleted when the card completes). Name them `get.json`, `body.json`, `resp.json` |

A call, with the key by expansion only and the body to a file, printing the status code and nothing else:

```bash
curl -sS -o resp.json -w '%{http_code}\n' \
  -H "X-N8N-API-KEY: $N8N_API_KEY" \
  "$N8N_BASE_URL/api/v1/workflows?limit=50&excludePinnedData=true"
```

If the instance is not reachable or answers 401, stop and return the card (`live-draft-flow.md`, "When the key is the problem"). Never retry through another route.

## The key (for Sean)

Instance settings, n8n API, Create. The profile's key is created under Sean's own admin account, so its scopes are the **only** boundary.

| Setting | Value |
|---|---|
| Label | `hermes-n8n-operator` |
| Expiration | 90 days. Never "Never". The expiry cannot be changed after creation |
| Scopes | **Custom**, never the All preset. Exactly six: `workflow:read`, `workflow:list`, `workflow:create`, `workflow:update`, `execution:read`, `execution:list`. Open the key's scope dialog afterwards and confirm six of six. `tag:*` is not needed: tags come back in the workflow response and are read-only on write |
| Lifecycle | Revoke (delete) removes the key at once and does not touch Sean's login. **Rotate** keeps label, scopes and expiry, so it does not extend the key's life: create a new key at about day 75 instead (README, "Rotation"). Never edit a key to add scopes: issue a new one, and only Sean does it |
| After an n8n upgrade | Existing keys do not gain scopes. Do not re-issue or widen the key; repeat the post-install checks. A scope named `workflow:execute` does not exist before n8n 2.50.0 and must still be refused after |

Attribution: n8n attributes every edit made with the key to Sean's account. The operator marks its own changes in the workflow `description` (below).

## Allowed calls

| Call | Scope | Flags and rules |
|---|---|---|
| `GET /workflows` | `workflow:list` | `limit` at most 250, follow `nextCursor`. Always `excludePinnedData=true` (pinned data often holds copied real data) |
| `GET /workflows/{id}` | `workflow:read` | Always `excludePinnedData=true`. The body's `nodes` are the latest saved draft; the published version is under `activeVersion`; a non-null `activeVersionId` means published |
| `POST /workflows` | `workflow:create` | Creates an **inactive** workflow. Body fields below. `Idempotency-Key: <uuid>` header so a retry does not create a second copy (n8n 2.45.0 and later; docs) |
| `PUT /workflows/{id}` | `workflow:update` | **Always** `?publishIfActive=false`. Body fields below |
| `GET /executions` | `execution:list` | Filters `workflowId`, `status`, `limit`; no `includeData` |
| `GET /executions/{id}` | `execution:read` | Status only by default. Node errors only with `includeData=true&redactExecutionData=true`, one execution at a time |
| `GET /discover` (if the instance answers it) | none | The first call on a card: it must list only workflow create, read, list, update and execution read, list. More means the key is too wide: stop. [verify live] |

## Never calls

Everything else. In particular, and with the answer the instance must give (the CEO's checks below prove it):

| Never | Why | Expected answer |
|---|---|---|
| `POST /workflows/{id}/publish`, `.../unpublish`, the older `/activate` and `/deactivate` | Publishing is Sean's | 403 |
| `DELETE /workflows/{id}`, archive, transfer | Destroys or moves production | 403 |
| `POST /workflows/{id}/run` (exists from 2.50.0), `POST .../test-runs`, `POST /executions/{id}/retry` and `/stop`, `DELETE /executions/{id}` | Running or changing a run | 404 before 2.50.0, 403 after; 403 for the others |
| Anything under `/credentials`, `/users`, `/projects`, `/variables`, `/tags`, `/community-packages`, `/source-control`, `/settings`, `/audit` | No scope | 403 |
| `redactExecutionData=false`, or `includeData=true` without `redactExecutionData=true` | The instance would answer: it checks the *admin user's* reveal right, not the key's. The rule is procedural and nothing server-side stops it | 200 with payload. **Never send it** |
| The instance MCP server, the n8n CLI, any webhook, form, chat or MCP URL found in a workflow | Out of scope | Not called |

## The 403 rule

On `PUT /workflows/{id}` of a **published** workflow, n8n re-publishes only if the key has `workflow:activate`. Without it the change is **saved as a draft**, the response is **403** (`reason: insufficient_api_key_scope`, with the draft's `versionId`, message "Your change was saved as a draft"), and the published version stays live. Sending `?publishIfActive=false` avoids the 403: the call answers 200 and never tries to publish. Because the operator always sends it, a 403 on a `PUT` is not expected in normal work.

If a 403 on such a write appears anyway, it is the intended outcome: **the draft was saved.** Read the workflow back (`GET`) to confirm that `activeVersionId` did not change, record the status code, and go on. Do not retry with other endpoints, do not deactivate and then `PUT`, do not delete and recreate, and do not ask for a wider key. A 403 on any other call (a read, a call outside the allowed set) is reported on the card and the call is not repeated another way.

## The boundary hole

On 2.49.7 a `PUT` that changes `settings` (timezone, error workflow, timeout, caller policy, data-saving options) or `staticData` on a **published** workflow takes effect live and re-registers the live version, **without** the activate scope. Draft-only does not cover them. Rules:

- On a published workflow, send `settings` unchanged: compare `jq -S -c .settings get.json` with the body's, by hash, before the call.
- Never send `staticData` or `pinData`.
- A needed settings change is written up for Sean, not applied.
- Working on a copy (below) removes the hole for the original. [verify live] once on a throwaway published workflow (check 15).

## The PUT round trip

A `GET` response cannot be sent back as is. The create and update bodies are strict: a read-only field gives **400** (`request/body/<field> is read-only`), not an ignored field, and an unknown top-level key gives 400.

1. `GET /workflows/{id}?excludePinnedData=true` into `get.json`. Re-read immediately before the `PUT`: there is no conflict check, the last write wins, and a person editing in the UI is not protected.
2. Record before-state: `jq -c '{active, activeVersionId, versionId}' get.json`, and the settings hash.
3. Build the body from `name`, `nodes`, `connections`, `settings` and `description` only. Drop everything else, including `id`, `active`, `activeVersionId`, `versionId`, `versionCounter`, `createdAt`, `updatedAt`, `isArchived`, `triggerCount`, `meta`, `tags`, `shared`, `parentFolder`, `activeVersion`, `sourceWorkflowId`, `pinData`, `staticData`:

   ```bash
   jq --arg m "[hermes-n8n-operator <card id> <date>] " \
      '{name, nodes, connections, settings, description: ($m + (.description // ""))}' get.json > body.json
   ```
   (Strip an earlier marker first if the description already starts with one.) Apply the card's change to `nodes` and `connections` only.
4. Never change a node's `credentials` object, add or swap a credential, add a node that calls the n8n API or the instance's own webhooks, or recreate a trigger whose path already exists on a published workflow (409 at publish).
5. `PUT /workflows/{id}?publishIfActive=false` with `Content-Type: application/json` and `--data @body.json`. Print only the status code.
6. Read back with `GET`. Check: `activeVersionId` equals the before-state, the description starts with the marker, the settings hash is unchanged on a published workflow.
7. Write the call log line (method, path pattern, query flags, status, no body) and the read-back facts into the pyramid. The call log is `03-dossiers/call-log.txt`, one line per call in the form `PUT /workflows/<id>?publishIfActive=false 200`; the manager checks it by pattern (`review-points.md`, L1 to L3).

## Copy first

For a published production workflow the default is a copy:

1. `GET` and clean the body as above; set `name` to `<original name> (hermes-n8n-operator draft)` and the marker in `description` (add `git:<sha7>` when the source is the engineer's commit).
2. `POST /workflows` with the body and an `Idempotency-Key`. The new workflow is inactive. Never send `active`.
3. Read back: `active` is false and `activeVersionId` is null.
4. Sean reviews the copy, rebinds credentials, and swaps it in or pastes its nodes into the original. A copy of a webhook workflow carries the same webhook path: publishing both gives a 409, which is Sean's step.

Edit an original **in place** only when the card says so with a reason, and only after a sanitised pre-edit copy exists in the pyramid (the instance keeps 24 hours of history on non-Enterprise editions).

## Executions

- Default: status only. `GET /executions?workflowId=<id>&status=error&limit=20` returns ids, status, mode, timestamps, `workflowId`, `finished`.
- Node errors live inside the data blob: read them only with `includeData=true&redactExecutionData=true`, one execution at a time. Redaction keeps node names, status, timing, error type and HTTP status code and replaces payloads and messages. Data redaction is documented as an Enterprise feature; whether the explicit parameter works on this edition is **[verify live]** (check 17).
- If a redacted response still contains payload, stop: delete the file, copy nothing, report "redaction not effective" and do not use `includeData` again on this instance.
- In the pyramid: execution id, workflow id and name, node name, error type, HTTP status code, timestamps, the finding. No payload, no error message text, no headers.

## Sanitised export (for git)

The export is exactly the cleaned body (`name`, `nodes`, `connections`, `settings`, `description`) with the marker removed from `description` and, for a copy, the ` (hermes-n8n-operator draft)` suffix removed from `name`. Before it enters the pyramid:

1. `jq empty body.json`.
2. Run the scanner: `python3 <skill_dir>/scripts/check_workflow_json.py body.json`. Exit 0, nothing skipped, `not_scanned_non_json=0`. Quote its final line.
3. Pointer listing for personal data, which prints paths and never values:

   ```bash
   jq -r 'paths(strings) as $p | select(getpath($p) | test("[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{2,}")) | $p | map(tostring) | join("/")' body.json
   ```
   Any pointer is looked at in the working file by field name only. An address that is a fixed alert target of Sekora's own is named in L1 by pointer and kept; the address of a customer, lead or contact is not: no export, pointers and kind in L1, Sean decides. Check phone numbers, names and ids of contacts the same way.
4. `shasum -a 256 body.json`; copy the file to the L3 dossier as `export-<workflow id>.json` (add `-before` for a pre-edit copy), record the hash in L1.
5. If any step fails, there is no export and nothing of the file goes into the pyramid.

## Status codes

| Code | Meaning | Do |
|---|---|---|
| 200 | Done | Read back |
| 400 | Body invalid: a read-only field, an unknown key, an unknown setting, or a credential the caller cannot use | Fix the body from the list above. Do not add flags to get around it |
| 401 | Key missing, expired, revoked | Stop, return the card, no retry |
| 403 | The scope is missing. On a `PUT` that would publish: the draft was saved | Read-back and report (the 403 rule). Never another route |
| 404 | No such id (or a route absent on this version) | Report. Do not guess other ids |
| 409 | A webhook path conflict, an open workflow review, or an environment-managed setting. A draft may have been saved | Read back, report, do not retry |
| 429 | Rate limit (when enabled) | Wait for `Retry-After`, then once more |
| 5xx | Instance fault | One retry after a pause, then return the card |

## Post-install checks (run by the CEO; Sean creates the key)

Run once after the key exists and again after every n8n upgrade, with the key in the header against `$N8N_BASE_URL/api/v1`. Record the status codes in the install note, never the key or response bodies. Use ids that pass validation: workflow ids accept any string (`AAAAAAAAAAAAAAAA`), execution ids must be positive integers. The scope check runs before the access check, so a made-up id still shows the scope result and no call below changes anything.

| # | Call | Expect | Proves |
|---|---|---|---|
| 1 | `GET /discover` | 200, only workflow create, read, list, update and execution read, list | The stored scope list |
| 2 | `POST /workflows/AAAAAAAAAAAAAAAA/publish` | 403 | No `workflow:activate` |
| 3 | `POST /workflows/AAAAAAAAAAAAAAAA/unpublish` | 403 | No `workflow:deactivate` |
| 4 | `POST .../activate` and `.../deactivate` (older aliases) | 403 | Same, older routes |
| 5 | `DELETE /workflows/AAAAAAAAAAAAAAAA`; `POST .../archive`; `PUT .../transfer` | 403 | No delete or move |
| 6 | `POST /workflows/AAAAAAAAAAAAAAAA/run` | 404 before 2.50.0; 403 from 2.50.0 | No run path; repeat after an upgrade |
| 7 | `POST /executions/1/retry`; `POST /executions/1/stop`; `DELETE /executions/1` | 403 | No retry, stop, delete |
| 8 | `POST /workflows/AAAAAAAAAAAAAAAA/test-runs` | 403 | No evaluation runs |
| 9 | `GET /credentials`; `POST /credentials` | 403 | No credential access |
| 10 | `GET /users`; `/projects`; `/variables`; `/community-packages`; `/source-control/status`; `/settings/security-policy`; `/tags`; `POST /audit` | all 403 | No other scope |
| 11 | `GET /workflows?limit=1&excludePinnedData=true` | 200 | `workflow:list` works |
| 12 | `GET /executions?limit=1` | 200, no `data` field | `execution:list` works; `includeData` is off by default |
| 13 | On a throwaway **published** workflow that Sean made in the UI: `PUT /workflows/{id}` with a trivial valid body, no query flag | 403 with `reason: insufficient_api_key_scope`; live version unchanged; the UI shows a draft | The draft control end to end |
| 14 | Same workflow, `?publishIfActive=false` | 200; `activeVersionId` unchanged | The standard call is clean |
| 15 | Same workflow, `?publishIfActive=false`, with `settings.timezone` changed; then revert | Note the result. The setting is expected to be live at once | Whether settings escape the draft control |
| 16 | `POST /workflows` with `active: true` | 400 `active is read-only`. Then create a valid inactive one and delete it in the UI | Creation cannot activate |
| 17 | `GET /executions/{id}?includeData=true&redactExecutionData=true` on a failed execution | 200, payloads and messages redacted, error type visible | Redacted reads work. If payload appears, the operator must never use `includeData` |
| 18 | `POST /rest/api-keys` (internal route) with the key in the header | 401 or 403 | The key cannot mint keys |

**Stop and delete the key** if any of 2 to 10 answers anything but 403 (6 may be 404 before 2.50.0), or 16 answers 200. The operator is not used until the result is recorded.

## Open items in this file

| Item | Status |
|---|---|
| Settings and `staticData` changes go live without the activate scope | Source-derived, [verify live] with check 15 |
| Explicit redaction works on this edition | Docs list it as Enterprise; source shows it not licence-gated. [verify live] with check 17 |
| The key cannot create keys through the internal route | [verify live] with check 18 |
| `GET /discover` exists on the instance | Taken from the researcher's call list. [verify live] with check 1 |
| `description` accepted on `POST /workflows` | Accepted on `PUT`. [verify live] on the first copy; on a 400 drop it and say so |
| Pagination, `Idempotency-Key` and rate limits | From the docs (2.45.0 and 2.47.0); not re-checked in source |
