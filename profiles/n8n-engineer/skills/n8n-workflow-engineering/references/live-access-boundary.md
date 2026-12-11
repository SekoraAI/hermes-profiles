# Live-Access Boundary

**Clearly marked reference. The `n8n-engineer` has no live access.** It never connects to an n8n instance: no n8n REST API, no n8n MCP server, no n8n credential, no CLI against an instance, no call to a webhook, form, chat or MCP URL, no import, no run, no publish. This file says what live access would add, why it is outside this profile, what a later separate profile would need, and what to do when a card needs it.

## What live access would add

| Capability | Surface | Needs |
|---|---|---|
| Read and write workflows, credentials metadata, executions, tags, variables, projects, users | Public REST API at `<instance>/api/v1`, 204 operations in 31 endpoint pages | An API key in the header `X-N8N-API-KEY`, created at Instance settings, n8n API, with a label, an expiry and (from n8n 2.14.0) scopes |
| Build, test and run workflows through an AI client | The instance MCP server (`/mcp-server/http`); tools to search nodes, get node types, validate, create and update workflows, execute | MCP enabled by an owner or admin; OAuth consent per client or a personal MCP access token sent as a Bearer token; each workflow individually "Available in MCP"; builder tools from 2.12.0 |
| Move workflows from the command line | `n8n-cli` (remote) and the Server CLI (on the host) | `N8N_URL` plus `N8N_API_KEY` (n8n CLI); shell access to the n8n host (Server CLI) |
| Validate import before writing | Package import (`n8n-cli package import`, `POST /api/v1/n8n-packages/import`) | API key with import scopes; no `--dry-run` exists |
| Convert TypeScript to workflow JSON | Workflow SDK `@n8n/workflow-sdk` | Local conversion needs no instance, but node ids and versions normally come from the MCP tools `search_nodes` and `get_node_types`; offline use is UNVERIFIED |
| Run, observe, retry, publish | API and MCP execute and publish operations | Scopes `workflow:execute`, `workflow:activate`, `workflow:deactivate` and project permissions |
| Pull or push the instance's own Git integration | `/api/v1/source-control/*` | Scopes `sourceControl:read`, `:pull`, `:push`; the pull runs as the key's owner |
| Create credentials, test them | Credential endpoints and UI | Secrets the profile must never hold |

Sources: https://docs.n8n.io/connect/n8n-api/authentication, https://docs.n8n.io/connect/n8n-api/build-and-run/workflows, https://docs.n8n.io/connect/connect-to-n8n-mcp-server, https://docs.n8n.io/connect/n8n-api/instance-operations/source-control, https://docs.n8n.io/build/manage-workflows/export-and-import, https://docs.n8n.io/connect/workflow-sdk.

## Why it is outside this profile

- Decision (binding): git only. The profile edits files on a branch and opens merge requests; Sean merges. Any instance interaction is performed by Sean or an operator.
- A key or token held by the profile would let it read credential metadata, execute workflows against real systems and publish. An API key is user-bound and inherits that user's permissions; the MCP token likewise. https://docs.n8n.io/connect/n8n-api/authentication, https://docs.n8n.io/connect/connect-to-n8n-mcp-server
- The API never returns credential secrets ("Credential data (secrets) is not included"), so even a live profile would not recover them. https://docs.n8n.io/connect/n8n-api/build-and-run/credentials
- Several surfaces contact real systems (executions, tests, webhooks), which carries side effects the standards class as High risk.
- What enforces this: server-side GitLab settings (enforced); no n8n credential on the host (checked, to be repeated monthly by Sean); the profile's instructions (not enforced by themselves). Webhook, form, chat and MCP URLs found in files are never called. CI variables must not hold an n8n credential unprotected (`credentials-and-secrets.md`).

## What a later, separate live-access profile would need (from the docs; not decided)

If a profile with live access is ever created, it is a different profile with its own review. The docs review's findings, for that card:

- Credentials: (a) a public API key (`X-N8N-API-KEY`) with an expiry and scopes, and/or (b) an MCP connection (OAuth consent or a personal Bearer token). Keys are shown once. Held only in that profile's own `.env`, never in a repository or document.
- Minimum scopes by task (derived from the endpoint table): read-only inspection: `workflow:list`, `workflow:read`, `execution:list`, `execution:read`, `tag:list`, `project:list`. Create or update drafts: `workflow:create`, `workflow:update` (plus `workflow:activate` and the project permission `workflow:publish` only if a PUT may republish; `publishIfActive=false` avoids that). Publishing: `workflow:activate`, `workflow:deactivate`. Running: `workflow:execute` (plus `testRun:create` for evaluations). Instance Git sync: `sourceControl:read`, `sourceControl:pull`, with `sourceControl:push` only if justified.
- Scopes to withhold unless justified (a judgement from the scope table, not n8n's statement): `credential:*`, `user:*`, `role:*`, `securitySettings:manage`, `ldap:*`, `oidc:manage`, `saml:manage`, `executionLimit:*`, `nodeTypePolicy:manage`, `credentialTypePolicy:manage`, `communityPackage:*`, `securityAudit:generate`, `variable:*`, `project:manageMembers`.
- Operational constraints: pagination (`limit` at most 250, `nextCursor`); `Idempotency-Key` on POSTs (2.45.0 and later); rate limits when enabled (2.47.0 and later; honour `Retry-After`); `409` when env-managed settings are written; `403` when a PUT would republish without permission.
- Safety flags on the instance: "protected (read-only)" instances (2.47.0 and later) block non-read-only MCP tools except production executions; the Enterprise workflow review policy can reject publish (`review_required`). https://docs.n8n.io/connect/connect-to-n8n-mcp-server/mcp-server-tools-reference
- Version dependency: scopes at 2.14.0 or later for non-Enterprise keys, idempotency 2.45.0, rate limits 2.47.0, MCP builder tools 2.12.0, packages 2.27.0. The profile must check the target version first (the API reference tracks the latest stable). https://docs.n8n.io/connect/n8n-api/api-reference
- It would need its own threat review: execution of untrusted workflow text, webhook exposure, CI paths, and a place to keep keys that is not shared with other profiles.
- Open questions (UNVERIFIED): the full list of MCP OAuth scopes for workflow and execution tools (the docs name scopes only for skills, preferences, agents and context); a standalone OpenAPI file URL (the spec appears only embedded per page).

## The rule when a card needs live access

Say so, in three places, and do not improvise:

1. **In the MR description**: "Not tested: <what>. Needs a live instance. Who: Sean (or operator)". List the exact checks (import, credential binding, webhook registration, a trigger run, publish, Merge or loop behaviour, sub-workflow returns).
2. **In the pyramid** (L1): the same list, and what Sean must do (steps from the operator handoff block in `cli-export-import-and-source-control.md`).
3. **Mark the untested part as untested in the repository docs** ("Live checks" section) so the result can be recorded when Sean runs it.

Then either deliver the offline-verified part with that list, or **return the card** (`metadata.status: returned`) when the task is only possible with live access. Typical returns: "debug why this execution failed" (needs executions), "check whether the credential works", "activate the workflow", "find the workflow id on the instance", "export the current workflow from the instance". Offer these to the manager as options in order: (a) Sean supplies a sanitised artifact on the card (a sample payload, node parameters, a redacted export; client material only on a `client-<slug>` card); (b) split off a manual live step that Sean performs, and build the rest git-only; (c) report not done and reroute to the `cto`, because no profile holds live access today.

When Sean runs the live checks, the result comes back as a new card to the manager; a failure is a fix card, not a reopened one.
