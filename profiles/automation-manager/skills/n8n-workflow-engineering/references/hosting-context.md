# Hosting Context

Where the workflow will run changes what the JSON may rely on. The engineer cannot look the target up: the card (or the repository) must state it, and every row here is something to ask or to mark UNCONFIRMED in the MR. Nothing here is a reason to touch an instance.

## Questions to settle at intake

1. Cloud or self-hosted? Which n8n version (`versions-and-breaking-changes.md`)? Which edition or plan (Community, Registered Community, Business, Enterprise; Cloud Starter, Pro, Enterprise)? https://docs.n8n.io/choose-how-to-use-n8n
2. Regular or queue mode (self-hosted)? External task runners?
3. Is `$env` allowed on the target? Which Code node modules? Which nodes are excluded?
4. Who operates the instance after merge? For Sekora's own instance, Sean. For a client's instance, the client holds and pays for it and Sekora acts only as remote operator under the client tenant rule. Who pays hosting and keys? For a client, the client directly with the provider.

If unknown: write conservatively (no `$env`, no module imports, no `executeCommand`), say what you assumed, and mark the dependent parts unconfirmed.

## Cloud versus self-hosted

- Cloud: owner-only Cloud console controls plan, update cadence, timezone, execution saving and restart. Cloud backups contain workflows only, never credentials. https://docs.n8n.io/deploy/use-n8n-cloud/use-the-cloud-console, https://docs.n8n.io/deploy/use-n8n-cloud/download-workflows
- The deploy docs say nothing about setting environment variables or `$env` access on Cloud: UNVERIFIED. Treat `$env` as unavailable on Cloud unless the card proves otherwise. The security checklist "doesn't apply to n8n Cloud, where n8n manages infrastructure settings". https://docs.n8n.io/deploy/host-n8n/configure-n8n/security/security-checklist
- Cloud concurrency limits apply only to production executions started by webhook or trigger in regular mode, queued FIFO; queue mode only on Cloud Enterprise. https://docs.n8n.io/deploy/use-n8n-cloud/understand-concurrency
- Cloud webhook requests time out at 100 s with HTTP 524. https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.webhook/common-issues
- Gateway credits and Assistant credits exist only on Cloud; how Gateway-credit nodes serialise in JSON is not documented: UNVERIFIED. https://docs.n8n.io/deploy/use-n8n-cloud/gateway-credits
- Code node on Cloud: JavaScript modules limited to `crypto` and `moment`; no Python imports. AI Transform node is Cloud only. (`code-node.md`)
- Encryption key rotation is not available on Cloud. https://docs.n8n.io/deploy/host-n8n/configure-n8n/security/rotate-encryption-keys
- n8n 3.0 is Docker-only: the `n8n` npm package stays on the last 2.x; `npx n8n` no longer works from 3.0; one-line setup is `curl -fsSL https://get.n8n.io | sh`. Helm chart 2.x installs n8n 3.x; n8n 3.0 changes the database on first start and 2.x cannot run on it. https://docs.n8n.io/deploy/host-n8n/install-options/one-line-setup, https://docs.n8n.io/deploy/host-n8n/install-options/install-with-helm/upgrade-to-helm-chart-20

## Environment variables that decide what committed JSON can do (self-hosted)

All from https://docs.n8n.io/deploy/host-n8n/configure-n8n/basic-configuration/use-environment-variables/ (group page named per row) unless another URL is given.

| Variable | Default | Effect on workflow design |
|---|---|---|
| `N8N_BLOCK_ENV_ACCESS_IN_NODE` (security) | `true` | "n8n only allows access when you set this to the exact string `false`." `$env.X` in an expression or Code node fails on a default instance. Never rely on `$env` without the card saying it is enabled. Do not hard-code values read from it |
| `NODE_FUNCTION_ALLOW_BUILTIN`, `NODE_FUNCTION_ALLOW_EXTERNAL` (nodes) | off | Code node module imports disabled by default. With external task runners set them in the runner launcher config (`env-override`), not container env; third-party packages need a custom `n8nio/runners` image. https://docs.n8n.io/deploy/host-n8n/configure-n8n/set-up-task-runners. Nothing in workflow JSON declares this |
| `NODES_EXCLUDE` (nodes) | `["n8n-nodes-base.executeCommand", "n8n-nodes-base.localFileTrigger"]` | These two node types are not loaded by default; setting the variable replaces the default list. The name is `NODES_EXCLUDE`, not `N8N_NODES_EXCLUDE`. https://docs.n8n.io/deploy/host-n8n/configure-n8n/security/block-specific-nodes. A workflow using them cannot run on a default instance |
| `N8N_RUNNERS_MODE` (task runners) | `internal` (deprecated) | Task runners are the default Code node path; internal mode is deprecated in 3.0; `N8N_RUNNERS_ENABLED` deprecated from 2.0. `N8N_RUNNERS_TASK_TIMEOUT` default drops from 300 s to 60 s in 3.0 |
| `N8N_EXPRESSION_ENGINE` | `vm` from 2.35.0 | Earlier default `legacy` (deprecated, no isolation). Under `vm` and `quickjs` expressions that mutate data work on a discarded copy; limits 5000 ms and 128 MiB per expression (`N8N_EXPRESSION_ENGINE_TIMEOUT`, `N8N_EXPRESSION_ENGINE_MEMORY_LIMIT`). In queue mode set identically on main, worker and webhook processes. https://docs.n8n.io/deploy/host-n8n/configure-n8n/expression-engines |
| `N8N_SSRF_PROTECTION_ENABLED` (ssrf-protection) | off | When on, HTTP Request nodes calling internal hosts can be blocked |
| `N8N_WEBHOOK_URL` (endpoints) | | Base URL for test and production webhooks behind a proxy, from 2.30.0; `WEBHOOK_URL` is the deprecated alias (2.35.0). Earlier than 2.30.0 only `WEBHOOK_URL` exists. Also set `N8N_PROXY_HOPS` behind a proxy |
| `N8N_ENDPOINT_WEBHOOK` and siblings (endpoints) | `webhook`, `webhook-test`, `webhook-waiting`, `form`, `form-test`, `form-waiting`, `rest`, `healthz` | Default path prefixes. A custom prefix changes the URLs senders must call |
| `N8N_PAYLOAD_SIZE_MAX` | 16 (MiB) | Webhook payload cap; restart required |
| `N8N_PUBLIC_API_DISABLED` | `false` | Whether the public API is disabled |
| `EXECUTIONS_TIMEOUT`, `EXECUTIONS_TIMEOUT_MAX` (executions) | `-1` (off), `3600` | Per-workflow `executionTimeout` can only go up to the max |
| `EXECUTIONS_DATA_SAVE_ON_ERROR`, `..._ON_SUCCESS`, `..._MANUAL_EXECUTIONS`, `..._ON_PROGRESS`, `EXECUTIONS_DATA_PRUNE`, `EXECUTIONS_DATA_MAX_AGE` (336 h), `EXECUTIONS_DATA_PRUNE_MAX_COUNT` (10,000) | `all`, `all`, `true`, `false`, `true` | Default save policy; per-workflow settings override. Debugging past failures needs executions to be saved |
| `EXECUTIONS_MODE`, `N8N_CONCURRENCY_PRODUCTION_LIMIT` | `regular`, `-1` | Queue mode and concurrency |
| `N8N_DEFAULT_BINARY_DATA_MODE` (binary-data) | `filesystem` (`database` in queue mode) | `s3` and `azure` need Business or Enterprise |
| `GENERIC_TIMEZONE` (timezone-and-localization) | `America/New_York` | Schedule Trigger and date handling when the workflow sets no timezone |
| `N8N_WORKFLOW_CALLER_POLICY_DEFAULT_OPTION` (workflows) | `workflowsFromSameOwner` | Default for `callerPolicy`; requires workflow sharing |
| `N8N_USE_WORKFLOW_PUBLICATION_SERVICE` | on (prose only, not in the env tables) | Needed for publish without restart and for the durable scheduler. https://docs.n8n.io/deploy/host-n8n/configure-n8n/durable-scheduler |
| `N8N_ENCRYPTION_KEY`, `CREDENTIALS_OVERWRITE_DATA`, `N8N_LICENSE_ACTIVATION_KEY`, `N8N_LICENSE_CERT`, `N8N_RUNNERS_AUTH_TOKEN` | | Secrets: never committed; names only in documents |
| `*_FILE` suffix | | Many variables accept a file path; the task-runner image does not recognise `_FILE`. https://docs.n8n.io/deploy/host-n8n/configure-n8n/basic-configuration |

Variables are listed in 27 group pages; the five deploy dossiers hold every row. Read the group page for any variable not in this table. https://docs.n8n.io/deploy/host-n8n/configure-n8n/basic-configuration/use-environment-variables

Settings can be environment-managed (`*_MANAGED_BY_ENV=true`: owner, SSO, security policy, log streaming, MCP, community packages); they are reapplied on every start and lock the UI. https://docs.n8n.io/deploy/host-n8n/configure-n8n/manage-settings-using-environment-variables

Instance-side external hooks can reject create, update, activate or execute operations (examples: "must contain a trigger node", required tags). An MR that passes review can therefore be rejected on the instance. Whether the CLI import fires these hooks: UNVERIFIED. https://docs.n8n.io/deploy/host-n8n/configure-n8n/external-hooks

## Queue mode

- Workers read the workflow from the database; main and webhook processors only enqueue; `/webhook/*` and `/webhook-waiting/*` go to the webhook pool, everything else (including `/webhook-test/*`) to main. SQLite is not supported. Worker command `n8n worker --concurrency=<n>` (default 10, recommended at least 5). https://docs.n8n.io/deploy/host-n8n/configure-n8n/scaling/enable-queue-mode, https://docs.n8n.io/deploy/host-n8n/install-options/production-requirements
- Design consequences: Simple Memory does not work in queue mode in active production workflows (`ai-and-mcp-nodes.md`); `--activeState=fromJson` import needs queue or multi-main mode; the expression engine variable must match on all processes. Whether a given node behaves identically in queue mode is on the node's page, or UNVERIFIED.

## Scheduling

Durable scheduler on by default from 2.45.0; "every N seconds/minutes" counts from publication, not the clock (`N8N_SCHEDULER_TRIGGER_NODE_MODE=new`); missed-run options exist on Schedule Trigger nodes from 2.36.0; the "Skip Durable Scheduler" setting was removed in 2.45.0. https://docs.n8n.io/deploy/host-n8n/configure-n8n/durable-scheduler

## Docs inconsistencies to not over-trust

Trial-end deletion versus a 90-day download window; `EXECUTIONS_DATA_SAVE_ON_PROGRESS` example differs between the npm and Docker pages; the Hetzner page copies DigitalOcean wording; `N8N_UM_EMAIL_TEMPLATES_WORKFLOW_SHARED` described as credential-shared; the Docker Compose page's embedded compose file was not captured. (deploy review coverage)
