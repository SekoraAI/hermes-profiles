# MR Self-Review Checklist (n8n)

The builder (the n8n-engineer) runs this before opening the merge request and again after the last push. It extends the team checklist (`automation-team-standards` `references/mr-review-checklist.md`, rows 1 to 14) and `definition-of-done.md` Part A. The reviewer's version, with a command for every check, is `review-points.md`; run those commands too: the checks below are what you do while building.

## Before you start the card

- [ ] The card passed intake and states the **target n8n version** (or the repository records it). If not: `versions-and-breaking-changes.md` ("When the version is unknown")
- [ ] You read the repository's README, AGENTS and CONTRIBUTING and know the export format, canonical form, validation steps and where files go
- [ ] The card's tenant matches the data (`client-tenant-rule.md`). Client work: the root card carries the `clo` answer and the repository decision
- [ ] The card does not need live access. If part of it does, you know what you will mark untested and who runs it (`live-access-boundary.md`)

## While building

- [ ] Every node you added or changed: you read its docs page, its credential page and any common-issues or version-history sub-page, checked operations and parameters against the target version, and noted the URL for the MR
- [ ] Every `type` string comes from precedent in the repository, a docs example or `node-type-cheatsheet.md`, not from a lowercase docs slug
- [ ] Existing `typeVersion`s left alone unless the card is to upgrade; a new node uses the current version for the target
- [ ] No removed or deprecated node (`node-versions-table.md`, `versions-and-breaking-changes.md`)
- [ ] Failure path first: each failure on the card has a visible path (error output, Stop and Error, error workflow); retries bounded (max 5 tries, up to 5000 ms) and only on repeatable actions
- [ ] Idempotency: a re-run or a duplicate trigger cannot repeat a side effect (upsert, dedupe key, Remove Duplicates, processed marker), or the MR says what happens
- [ ] Loops end: Loop Over Items `done` wired; any back-edge has an exit
- [ ] Every Webhook, Form, Chat and MCP trigger has authentication, or the MR documents the compensating control; no random-looking path is treated as protection
- [ ] No `$env`, Code node module imports or excluded nodes (`executeCommand`, `localFileTrigger`) unless the card says the target allows them (`hosting-context.md`)
- [ ] Code nodes: output shape `[{json: ...}]`, `pairedItem` on new items, no built-ins missing in the Code node, Luxon `toFormat` not `format`
- [ ] Sub-workflow ids: callers and callees agree; a renamed, copied or new sub-workflow updated every caller; new `id`, `webhookId` and path on a copy
- [ ] Settings that change exposure or behaviour are intentional and named: `errorWorkflow`, `callerPolicy`, `availableInMCP`, `executionOrder`, timeouts, save-data policy
- [ ] Prompts, notes, node names, tags and credential names carry no secret, personal data, client name or instance name

## Before every commit (`credentials-and-secrets.md`)

- [ ] `git status`; explicit `git add <path>`; no `.env`, export, local state or fixture of real data
- [ ] Scanner first (`check_workflow_json.py <paths>`), diff after; clean exit, 0 files skipped, `not_scanned_non_json=0` (or name the non-JSON files on the command line); quote its final line
- [ ] `pinData`, `staticData`, `meta.instanceId`, owner and project fields, `versionId` and timestamps follow the repository's canonical form (stripped by default)
- [ ] Credentials are `{id, name}` references only

## Offline validation (run and report as run)

- [ ] `review-points.md` commands C2 to C25 on every changed workflow file; results recorded in the MR
- [ ] Code node source extracted and syntax-checked (`node --check`, `python3 -m py_compile`) outside the repository
- [ ] Referential integrity: node names, ids, connections, sub-workflow ids, expression references
- [ ] No claim that anything ran, imported, published or connected

## The MR

- [ ] Description follows `naming-versioning.md`, plus: target version and source; docs URLs per node; validation commands and results; "Secrets check" line from the scanner; credentials by type, name and permission; settings changes; rollback
- [ ] "For Sean": the operator handoff block (`cli-export-import-and-source-control.md`): import method, IDs, credentials to create or bind, variables or env vars (names only), publish order, webhook paths and auth, settings changed, live checks
- [ ] Untested list complete, each item with a check and an owner; also in the repository docs ("Live checks")
- [ ] Documentation in the repository: what it does, trigger, systems, credentials by name, failure behaviour, rollback, version and changelog where the repository keeps them
- [ ] Any change to CI config, scripts, hooks, scanner or allow-list is stated; nothing merged, nothing approved
- [ ] Licensing questions raised with the manager (never answered in the MR): hosting, client builder access, enterprise features, community nodes (`licensing-and-client-work.md`)

## Pyramid L1 (what the SOUL requires)

MR URL, branch, head commit; what changed; offline validation as run; untested list and who runs it; what Sean must do; assumptions; files read; and, in "returned" cases, exactly what is missing.
