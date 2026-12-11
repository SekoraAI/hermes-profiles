# Versions and Breaking Changes

Everything a git-only engineer needs to decide which node versions and syntax are safe for a target instance. Sources: the n8n changelog and release notes (read 2026-12-10; stable 3.5.6, beta 3.6.1 at fetch time) https://docs.n8n.io/changelog, https://docs.n8n.io/changelog/release-notes, https://docs.n8n.io/changelog/v20-breaking-changes, https://docs.n8n.io/changelog/v30-breaking-changes. Honest scope: the two breaking-changes pages were read in full; per-release notes were keyword-scanned, not read bullet by bullet. A deprecation phrased without the scan's keywords could be missed. Treat the tables as high-confidence for what is listed, not as proof of absence.

## Rule: the target n8n version is part of the card

Node `typeVersion` and parameter shapes depend on the target instance's n8n version, which a git-only engineer cannot look up. Therefore:

1. The card states the target version (for example `3.4.1`), or the repository records it (README, AGENTS, a version file). Ask at intake (`automation-team-standards` intake checklist; the manager completes it).
2. The MR description states the version used and where it came from.
3. **When the version is unknown**: do not guess silently. Use the node versions in the "current" table of `node-versions-table.md` (they track the latest stable docs), note "target version unknown, current docs used" in the MR, list every node whose behaviour changed between releases (the tables below) as unconfirmed, and tell the manager so the operator checks before import. If the design depends on a version-gated feature (durable scheduler, `N8N_WEBHOOK_URL`, Schedule Trigger missed-run option, packages, scopes), return the card for the missing number instead.
4. Never raise a `typeVersion` over existing parameters just to match the docs: a node keeps the version it was added with, and pasting a node's JSON with an old `typeVersion` into a newer one (or the reverse) silently drops renamed or moved parameters. Add the new node fresh, copy intent not JSON, then delete the old (`node-versions-table.md`). If the card is a bug fix, keep the existing `typeVersion`.
5. A `typeVersion` newer than the instance supports cannot be used; the instance's available versions follow its release. https://docs.n8n.io/integrations/builtin/node-versions

## Versioning and releases

- Semantic versioning MAJOR.MINOR.PATCH; "n8n releases a new minor version most weeks". https://docs.n8n.io/changelog, https://docs.n8n.io/changelog/release-notes
- Channels were renamed `latest` to `stable` and `next` to `beta`; the old tags remain for now; n8n recommends pinning an exact version. https://docs.n8n.io/changelog/v20-breaking-changes
- Version-gated facts that recur: API key scopes on all plans from 2.14.0, idempotency from 2.45.0, API rate limits from 2.47.0, packages from 2.27.0, new Environments from 2.47.0, `N8N_WEBHOOK_URL` from 2.30.0, `vm` expression default from 2.35.0, durable scheduler default from 2.45.0, Schedule Trigger missed-run option from 2.36.0 and node version 1.4.
- Release information lives in five places: the curated Changelog, Release notes (feature-level), GitHub releases, the RSS feed, and archive pages (2.x, 1.x, 0.x). https://docs.n8n.io/changelog/release-notes
- A migration report (Settings, Migration Report) exists on 2.x instances only; from 3.5.0 3.x instances no longer show it. https://docs.n8n.io/changelog/v30-migration-tool
- Window: n8n 2.0 was released 2025-12-05 (archive) or 2025-12-08 (main page); 3.0 beta 2026-10-27, stable from 3.4.1 on 2026-11-26.

## A. Changes that affect workflow JSON, node types and typeVersions

Columns: Version where it landed; what to do in a repository.

| # | Change | Version | What to do |
|---|---|---|---|
| A1 | Start node removed (use Manual Trigger; Execute Workflow Trigger for sub-workflows) | 2.0 | Replace `n8n-nodes-base.start` nodes |
| A2 | Publishing requires a trigger-like node (trigger, poller or webhook), validated on publish | 2.0 | Every workflow meant to be published has at least one |
| A3 | Removed nodes for retired services: Spontit, crowd.dev (+Trigger +credential), Kitemaker, Automizy | 2.0 | Remove or replace |
| A4 | Execute Command and Local File Trigger disabled by default (`NODES_EXCLUDE`) | 2.0 | Do not rely on them |
| A5 | A sub-workflow that enters a waiting state (Wait over 65 s, webhook, form, human in the loop) now returns its final output to the parent (previously the child's input) | 2.0 | Review parents that read the Execute Workflow result |
| A6 | Many legacy nodes removed: Function, Function Item, Item Lists, LangChain Code (no replacement), Cron, Interval, HTML Extract, iCalendar, Convert to/from binary data, Read Binary File(s), Write Binary File, Read PDF, Workflow Trigger, Orbit, legacy OpenAI node, OpenAI Assistant, OpenAI Model, legacy HTTP Request Tool, SerpApi, Manual Chat Trigger, Chat Messages Retriever, Motorhead, Zep memory, Binary Input Loader, JSON Input Loader, GitHub Document Loader, In-Memory/Pinecone/Supabase/Zep Insert and Load vector-store nodes, AI Transform | 3.0 | A workflow with a removed node fails at run and, if published, does not activate. Replacements: Function to Code "Run Once for All Items"; Function Item to Code "Run Once for Each Item"; Item Lists to Split Out, Aggregate, Sort, Limit, Remove Duplicates, Summarize; Cron and Interval to Schedule Trigger; Workflow Trigger to n8n Trigger; Manual Chat Trigger to Chat Trigger; vector Insert/Load to the single store node with an operation |
| A7 | AI Agent node v1 removed (SQL Agent, Conversational, OpenAI Functions, Plan and Execute, ReAct); the latest version replaces all with Tools Agent | 3.0 | Use the latest AI Agent typeVersion; SQL agent becomes a Postgres or MySQL tool sub-node |
| A8 | Edit Image versions 1 and 1.1 removed; v2 uses a different image library (output can differ, Sigma blur removed, PNG and TIFF ignore Quality) | 3.0 | Move to node version 2 |
| A9 | Execute Sub-workflow "Local File" and "URL" sources removed (deprecated 2.34) | 3.0 | Use the Database source or Define Below |
| A10 | Gmail Trigger versions 1 to 1.3 now run with 1.4 behaviour (poll cap 10 default and 50 max, drafts skipped unless Include Drafts, sent and scheduled mail no longer triggers) | 3.0 | Review triggers below typeVersion 1.4 |
| A11 | Always Output Data on multi-output nodes (If, Switch) now adds an empty item only when every output is empty | 3.0 | Re-check nodes with `alwaysOutputData` |
| A12 | Slack API credential requires a signing secret; Slack Trigger fails to publish without it | 3.0 | The operator sets the secret on the credential before publish |
| A13 | Webflow OAuth2 credential: Legacy toggle defaults off (v2 API scopes) | 3.0 | Credential setting for the operator |
| A14 | Chat Trigger WebSocket (Using Response Nodes mode) sends JSON frames with a `type` field | 3.0 | Custom chat clients must parse JSON |
| A15 | Deprecated nodes are frozen in the editor (cannot edit, rename, disable, duplicate, cut, pin; only remove or replace); import and paste still work; saving may be blocked | 3.0 | Never author new deprecated-node usage |
| A16 | Schedule Trigger on the durable scheduler by default: "every N seconds/minutes" runs N apart from publish time, not on clock boundaries; `N8N_SCHEDULER_TRIGGER_NODE_MODE=legacy` and `N8N_SCHEDULER_ENABLED=false` keep the old behaviour but are deprecated | 2.45 | Do not assume clock alignment for sub-hour intervals |
| A17 | Schedule Trigger v1.4: "If Execution Is Missed" option; existing workflows default to skipping missed runs | 2.36 | Option only on typeVersion 1.4 |
| A18 | New default node versions for NEW nodes (existing keep their saved version): Kafka v2 (2.45; one item per input record), SharePoint v2 (2.37), Monday.com V2 (2.45), Azure OpenAI Chat Model v1.1 (2.43), Edit Image v2 (3.0), Odoo v2 (2.23), Calendly Trigger v2 OAuth2 only (2.27), Notion v3 (2.31), Slack v2.7 Message Search (2.35; "Return All" removed in favour of Limit max 50), MongoDB v1.5 bulkWrite (2.38.1), Form and Form Trigger v2.4 separate field name and label (2.1), Anthropic Chat Model v1.6 prompt caching (2.37), AI Agent v3 and Agent Tool v3 (2.40), Chat node v1.3 (2.12), MiniMax v1.2 (2.41), Cal.com Trigger new version on API v2 (2.34) | as listed | Pick the typeVersion intentionally; saved versions are not auto-upgraded |
| A19 | Node renames, display only: Paddle to Paddle Classic (3.2); Azure OpenAI Chat Model to Azure AI Foundry Chat Model (2.42) and "Microsoft Foundry" labels (2.44); Microsoft Excel to Microsoft Excel (OneDrive) (2.31); Data Table node "Update" table operation to "Rename" (2.30); Zendesk new nodes default OAuth2 (3.1) | as listed | The notes state existing workflows are unaffected for Paddle and Azure; for the others UNVERIFIED |
| A20 | Mindee: legacy API deprecated for V2 | 3.4 | Use V2 operations |
| A21 | Motorhead memory node deprecated (2.8), removed 3.0 | 2.8, 3.0 | Another memory node |
| A22 | `settings.callerPolicy: any` deprecated "ahead of removal in n8n v3" | 2.37 | Prefer `workflowsFromSameOwner` (default), `workflowsFromAList` with `callerIds`, or `none`. Whether `any` was removed in 3.0 is NOT stated on the 3.0 breaking-changes page: UNVERIFIED; the public API schema still lists `any` |
| A23 | Enterprise node-type and credential-type policies: restricted nodes cannot be published and executions fail; CLI imports, source-control pulls and credential tests are checked | 2.44 (UI warning 3.4.1) | Expect import or publish refusal when a node type is policy-blocked |

Sources for A: https://docs.n8n.io/changelog/v20-breaking-changes, https://docs.n8n.io/changelog/v30-breaking-changes, https://docs.n8n.io/changelog/release-notes (the named entries), https://docs.n8n.io/changelog.

## B. Expression syntax and Code node

| # | Change | Version | Action |
|---|---|---|---|
| B1 | `$env` access blocked by default in expressions and Code (`N8N_BLOCK_ENV_ACCESS_IN_NODE=true`) | 2.0 | Use credentials; the instance flag restores access |
| B2 | Task runners on by default; all Code node executions run on task runners | 2.0 | `n8nio/runners` image needed for external mode |
| B3 | `$evaluateExpression()` does not work in the Code node; removed in 3.0 | 2.0, 3.0 | Evaluate in an Edit Fields (Set) node before the Code node |
| B4 | Pyodide Python removed; native Python only on external task runners; no `_input`, no dot access; Python tool receives `_query` | 2.0 | Rewrite Python Code nodes |
| B5 | `$getPairedItem` deprecated in 2.30, removed in 3.0 | 2.30, 3.0 | `$('<node>').item`, `.itemMatching(i)`, `.pairedItem(i)` |
| B6 | Ask AI tab removed from Code node (hidden 2.39, removed 3.0); generated code keeps running | 3.0 | Write code directly |
| B7 | Task runner timeout default drops from 300 s to 60 s (`N8N_RUNNERS_TASK_TIMEOUT`) | 3.0 | The operator sets it for tasks over a minute |
| B8 | Editor expression previews use QuickJS by default; runtime engine not stated: UNVERIFIED | 3.4.4 | Preview may differ from runtime |

No other deprecation of a specific expression syntax was found: a scan result, not proof.

## C. Instance configuration that changes between releases (for MRs that depend on it)

3.0: self-hosted requires Docker (npm and npx unsupported); `N8N_UNVERIFIED_PACKAGES_ENABLED` default true to false (unverified community nodes cannot be installed, installed ones stop loading); removed `N8N_PRE_EXECUTE_ERROR_CREATES_EXECUTION`, `N8N_MIGRATE_FS_STORAGE_PATH`, `OFFLOAD_MANUAL_EXECUTIONS_TO_WORKERS`, `N8N_DB_PING_TIMEOUT`, `N8N_WORKFLOW_TAGS_DISABLED`; larger SSRF block list; Compression node limits lowered; CSP enforced; Chat Hub off by default; Import from URL removed. 2.0: `N8N_RESTRICT_FILE_ACCESS_TO` default `~/.n8n-files`; Git node bare repos blocked; MySQL and MariaDB backends dropped; task runner no longer in the `n8nio/n8n` image. https://docs.n8n.io/changelog/v30-breaking-changes, https://docs.n8n.io/changelog/v20-breaking-changes

## D. Fields and API facts that appear in files

- Publish and unpublish replaced activate and deactivate (2.0). The workflow field `active` is deprecated: "Check whether `activeVersionId` is not null instead". `continueOnFail` on nodes is deprecated ("use onError instead"). https://docs.n8n.io/connect/n8n-api/build-and-run/workflows
- CLI `update:workflow` replaced by `publish:workflow` and `unpublish:workflow` (2.0). https://docs.n8n.io/changelog/v20-breaking-changes
- Packages and promotion APIs are Preview: "breaking changes may occur without a major version bump". https://docs.n8n.io/connect/n8n-api/instance-operations/n8n-packages

## E. Open points

- Whether `callerPolicy: any` was removed in 3.0 (A22).
- Whether existing workflows' `typeVersion`s auto-upgrade on import: the notes say per item that existing workflows keep their saved version; no general statement found.
- Nothing is known about 4.0 beyond Chat Hub removal planned for it.
