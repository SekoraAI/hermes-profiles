# Sources and Coverage

Where every fact in this skill came from, what was read and what was not. The skill is distilled from five reviews of https://docs.n8n.io/ done on 2026-12-10 (the docs track n8n stable 3.5.6, beta 3.6.1 at that time). A claim in the references is traceable to a docs URL printed beside it. SECONDARY facts come from the n8n-io/n8n repository (master at commit `882bcd044ef8b0c29b1251f829b9ff186e64c080`, fetched 2026-12-11) and are labelled. Evidence labels are explained in `SKILL.md`.

## Index of docs sections used, by reference file

| Section of docs.n8n.io | Used in |
|---|---|
| `/build/manage-workflows` (export-and-import, n8n-packages, configure-workflow-settings, tag-workflows, view-change-history, workflow-reviews, self-healing-workflows) | `workflow-json-format.md`, `cli-export-import-and-source-control.md` |
| `/build/understand-workflows` (create-and-edit-credentials, save-and-publish-workflows, create-and-run-workflows, workflow-components, understand-executions) | `workflow-json-format.md`, `credentials-and-secrets.md`, `flow-logic-and-error-handling.md` |
| `/build/work-with-data` (data structure, expressions, expression-reference, dates, JMESPath, link-data-items, pin-and-mock-data, data-tables) | `data-model-and-expressions.md` |
| `/build/flow-logic` | `flow-logic-and-error-handling.md` |
| `/build/code-in-n8n` (Code node, built-in shortcuts, cookbook, custom variables) | `code-node.md`, `data-model-and-expressions.md` |
| `/build/integrate-ai`, `/build/build-and-manage-agents`, `/build/agentic-context-management` | `ai-and-mcp-nodes.md` |
| `/integrations/builtin` (core-nodes, trigger-nodes, app-nodes, cluster-nodes, credentials, node-versions, deprecated-nodes) | `node-type-cheatsheet.md`, `node-versions-table.md`, `flow-logic-and-error-handling.md`, `ai-and-mcp-nodes.md` |
| `/integrations/community-nodes` | `community-nodes.md` |
| `/deploy` (use-the-command-line, environment variables, queue mode, task runners, security, Cloud, install options) | `cli-export-import-and-source-control.md`, `hosting-context.md`, `code-node.md` |
| `/administer` (use-source-control-and-environments, environments, external secrets, credentials, RBAC, license) | `cli-export-import-and-source-control.md`, `credentials-and-secrets.md`, `licensing-and-client-work.md` |
| `/n8n-community-license` plus GitHub `LICENSE.md` and `LICENSE_EE.md` | `licensing-and-client-work.md` |
| `/connect` (public API, MCP server, workflow SDK, create-nodes) | `live-access-boundary.md`, `ai-and-mcp-nodes.md` |
| `/changelog` (release notes, v20 and v30 breaking changes, migration tool) | `versions-and-breaking-changes.md`, `node-versions-table.md` |
| `/contribute` (template submission guidelines, terminology) | `credentials-and-secrets.md`, `workflow-json-format.md` |
| `/privacy-and-security` | `licensing-and-client-work.md`, `credentials-and-secrets.md` |

Root URL: https://docs.n8n.io/. Each docs page is available as Markdown by appending `.md`. The sitemaps are at `https://docs.n8n.io/<section>/sitemap-pages.xml`.

## Coverage summary (from the five coverage tables)

| Review | Slice | Sitemap URLs | What was done |
|---|---|---|---|
| /deploy | hosting, env vars, queue mode, CLI, Cloud | 148 | All 148 fetched. The CLI page was read by the reviewer in full; the other 147 were read by 25 sub-agents and mechanically checked (every page cited, every env var in the tables listed, about 12 facts spot-checked). Gaps: the Docker Compose page's embedded compose file was not captured; the docs do not say how Cloud handles `$env` |
| /administer, /privacy-and-security, /n8n-community-license, root | licensing, enterprise, source control, RBAC | 73 | All 73 reviewed; none skipped. The pricing page was read later by the `clo`; several /deploy pages were not fetched and are marked UNVERIFIED. Licence sentences quoted verbatim |
| /build core | workflow JSON, flow logic, data model, expressions, Code node, export, packages | 114 of 147 (33 belong to the AI reviewer) | 56 read in full, 20 in part, 38 fetched but not read at the time of the review. The docs never specify the workflow JSON schema: the field list is SECONDARY |
| AI parts of /build, /connect, /contribute, /changelog | AI nodes, public API, MCP, versioning | 141 | All fetched, not all read in depth. 204-row API endpoint table, 12-month breaking-changes table. Node pages for MCP nodes were in the /integrations slice |
| /integrations | node catalogue, credentials, community nodes | 968 | All downloaded; 124 read in full, 89 partly; **755 are only listed by name and URL** (mostly per-app node, trigger and credential pages). Docs give node versions for about 195 nodes and the nodes removed in 3.0 but never print type strings or credential ids; those are SECONDARY and a few are UNRESOLVED |

Totals: 1,444 sitemap URLs across the five slices (the /build slice counted once: 114 plus 33).

## Pages the skill author read after the reviews (CEO coverage directive)

Because the build review left the expression and data-transformation pages unread, the author read these from the saved copies of the live docs and cites them in `data-model-and-expressions.md`, `code-node.md` and `credentials-and-secrets.md`: the expression-reference pages (array, binaryfile, boolean, customdata, date, datetime, httpresponse, item, nodeinputdata, nodeoutputdata, number, object, prevnodedata, string) and Root, WorkflowData and ExecData; work-with-dates-and-times; query-json-data and JMESPath; approaches-for-transforming-data; expressions-for-data-transformation; the LangChain Code node page; create-and-edit-credentials; use-templates. Spot-checks of specific claims against the saved pages (for example the base64 description inversion on the String page, `isEmpty()` on numbers and booleans, `merge()` base precedence, `hasField()` case sensitivity, `$exec.mode` values) all matched.

## What was NOT reviewed (do not state facts about these)

- About 755 per-app node, trigger and credential pages under /integrations. Rule: read the node's page on demand (`node-type-cheatsheet.md`).
- The 39 core-node pages that were read only in part. Same rule.
- UI-only pages: keyboard shortcuts, favorite items, view-all-executions, view-executions-for-a-single-workflow, and section index pages.
- n8n's Self-Hosted Enterprise Terms, Cloud Enterprise Terms, Acceptable Use Policy and AI Terms (https://n8n.io/legal/). The pricing page, the Self-Serve Terms and the Master Enterprise Terms were read by the `clo` on 2026-12-10 (`licensing-and-client-work.md`, "Sources"); the pricing page changes, so per-plan feature matrices beyond that read are UNVERIFIED.
- The Docker Compose compose file, Cloud `$env` behaviour, the remote n8n CLI's own docs beyond what the export-and-import page says, the standalone OpenAPI file.
- The real shape of exported workflow JSON from any particular version: no docs page gives it. A real export from the target repository is the only complete source.
- Behaviour that needs a running instance (all runtime behaviour, import resolution, credential matching, webhook registration, publishing, queue mode).

## Disagreements and UNVERIFIED items carried into the references

| Topic | Where |
|---|---|
| Whether `callerPolicy: any` was removed in 3.0 | `versions-and-breaking-changes.md` A22 |
| The list of `ai_*` connection types (docs LangChain Code page lists 12; source master differs) and the sub-node to type mapping | `ai-and-mcp-nodes.md` |
| Type string format of community nodes; behaviour on import with a missing package | `community-nodes.md` |
| Whether expressions must be single-line (JMESPath page versus the expressions page) | `data-model-and-expressions.md` |
| Which JSON keys an editor download contains; `workflow.json` contents inside a package; key names of the workflow settings field and node settings | `workflow-json-format.md` |
| How `versionId` is treated on import | `workflow-json-format.md` |
| Whether Environments Classic layout beyond `workflows/<id>.json` | `cli-export-import-and-source-control.md` |
| Whether the CLI import fires instance external hooks | `hosting-context.md` |
| Which node parameter keys hold Code node source and sub-workflow ids | `code-node.md`, `flow-logic-and-error-handling.md` |
| Docs-internal inconsistencies (trial-end deletion versus the 90-day window; the OIDC mention in two Community-edition lists; the Hetzner page copying wording) | `hosting-context.md`, `licensing-and-client-work.md` |

## Live API facts (the `n8n-operator`)

`live-access-boundary.md` and `live-api-runbook.md` rest on a separate research pass done on 2026-12-12: the docs pages for the public API (authentication, build-and-run workflows and executions, instance operations), the data-redaction page, the instance roles and sharing pages, and the n8n source at tag `n8n@2.49.7` (the workflow and execution public controllers, the API-key scope definitions, the workflow update service). The docs describe a newer release than 2.49.7, so wherever they differ the 2.49.7 source is what the files state. The research was done without access to a running instance: every statement about runtime behaviour is docs or SECONDARY (source), and the items marked [verify live] in the runbook are what the post-install checks settle. Findings that contradicted the first design and are reflected in the files: the update call needs `publishIfActive=false` and answers 403 when it would publish but still saves the draft; read-only fields (including `tags` and `active`) are rejected with 400, not ignored; `includeData` defaults to false; `workflow:execute` does not exist before 2.50.0; `settings` and `staticData` changes on a published workflow take effect without the activate scope. A second pass (the fix round after review) read the same tag again for four items the first pass only took from the docs, and all four are present in the 2.49.7 source: the `GET /discover` route (it answers the key's active scopes in `data.scopes`), the `limit` maximum of 250 with a default of 100, the `Idempotency-Key` header on `POST /workflows` (1 to 128 visible ASCII characters; 422 for a different request with the same key; 409 while the first is running), and the `Retry-After` header on a 429 from the public API rate limiter. A third pass (the combined fix round) re-derived the expected status of every post-install check from the same tag, reading the public API router (`public-api-controller.registry.ts`: the order of authentication, path-parameter check, API-key scope, access scope, licence and body, and the 405 answer for a known path with another method), the public controllers (workflows, executions, evaluations, credentials, users, projects, variables, community packages, source control, security policy, tags, audit, discover), the idempotency middleware (which `POST` routes honour the header, and that a failed request releases its key), the REST authentication middleware (session cookie only, for check 18) and the access check (an admin passes on a global scope, so an unknown id reaches the handler and answers 404). Findings that changed the text: `POST .../run` has no route at 2.49.7 (the router answers 405, and a 404 shows the same thing), not a 403 for a missing scope; check 18 is `/rest/api-keys` and answers 401; the `Idempotency-Key` header is honoured on `POST /workflows` and not on `PUT`; the list answers by `name` but its items carry no `description`.

## Review inputs applied

The CTO and security reviews of the Automation team files and the security engineer's pre-commit scanner requirements (appended verbatim as Appendix A of `credentials-and-secrets.md`, section numbers prefixed with A) are applied in this skill and in the team standards. The per-finding record is in the delivering pyramid.
