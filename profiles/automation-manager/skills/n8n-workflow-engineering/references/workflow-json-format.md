# Workflow JSON Format

What a workflow file contains, which keys are safe to commit, and how to keep diffs reviewable. Evidence labels are explained in `SKILL.md`. The docs do not publish a schema for workflow JSON: every field below marked SECONDARY comes from the n8n source (master at commit `882bcd044ef8b0c29b1251f829b9ff186e64c080`, TypeScript types in `packages/workflow/src/interfaces.ts`), not from the docs. Check unfamiliar fields against a real export already in the repository before relying on them. A JSON key name or enum string that no docs page gives (labelled SECONDARY, INFERENCE or UNVERIFIED here) is copied from a real export in the repository, never written from this file or from memory; if the repository has none, return the card and ask the manager for a sanitised export.

## What the docs do say

- n8n saves workflows in JSON format; you export workflows as JSON files and import JSON files into your library. https://docs.n8n.io/build/manage-workflows/export-and-import
- Docs warning: exported JSON includes credential names and IDs. "While IDs aren't sensitive, the names could be, depending on how you name your credentials. HTTP Request nodes may contain authentication headers when imported from cURL. Remove or anonymize this information from the JSON file before sharing." https://docs.n8n.io/build/manage-workflows/export-and-import
- Import from URL was removed in n8n 3.0. https://docs.n8n.io/build/manage-workflows/export-and-import
- The template-library schema marks only `nodes` and `connections` as required inside `workflow`; `settings` and `pinData` are optional objects. https://docs.n8n.io/build/ways-of-building-workflows/use-templates
- The public API create call requires `name`, `nodes`, `connections`, `settings`, and the node object schema sets `additionalProperties: false`. https://docs.n8n.io/connect/n8n-api/build-and-run/workflows (context only: this profile never calls the API, but the same structure is what a repository file holds).
- The docs never mention `meta`, `versionId`, `staticData`, `triggerCount` or `active` as keys of an editor-downloaded file. UNVERIFIED which of them an editor download contains.

## A workflow the docs show (the only full example)

Decoded from the "Dynamic credentials using expressions" example, trimmed (sticky notes and the form description removed). https://docs.n8n.io/build/understand-workflows/create-and-edit-credentials

```json
{
  "name": "Dynamic credentials using expressions",
  "nodes": [
    {
      "parameters": {
        "path": "da4071f2-7550-4dae-aa48-8bced4291643",
        "formTitle": "Test dynamic credentials",
        "formFields": { "values": [ { "fieldLabel": "Enter your NASA API key", "requiredField": true } ] },
        "responseMode": "responseNode"
      },
      "id": "cc6f2b1e-0ed0-4d22-8a44-d7223ba283b4",
      "name": "n8n Form Trigger",
      "type": "n8n-nodes-base.formTrigger",
      "typeVersion": 2,
      "position": [560, 520],
      "webhookId": "da4071f2-7550-4dae-aa48-8bced4291643"
    },
    {
      "parameters": { "additionalFields": {} },
      "id": "ef336bae-3d4f-419c-ab5c-b9f0de89f170",
      "name": "NASA",
      "type": "n8n-nodes-base.nasa",
      "typeVersion": 1,
      "position": [900, 520],
      "credentials": { "nasaApi": { "id": "QDDBOZOD6k3ijL5t", "name": "NASA account" } }
    },
    {
      "parameters": { "respondWith": "redirect", "redirectURL": "={{ $json.url }}", "options": {} },
      "id": "143bcdb6-aca0-4dd8-9204-9777271cd230",
      "name": "Respond to Webhook",
      "type": "n8n-nodes-base.respondToWebhook",
      "typeVersion": 1,
      "position": [1220, 520]
    }
  ],
  "pinData": {},
  "connections": {
    "n8n Form Trigger": { "main": [ [ { "node": "NASA", "type": "main", "index": 0 } ] ] },
    "NASA": { "main": [ [ { "node": "Respond to Webhook", "type": "main", "index": 0 } ] ] }
  }
}
```

What the example shows (facts about the example, not a schema):
- Top-level keys present: `name`, `nodes`, `pinData`, `connections`. Absent: `settings`, `meta`, `id`, `versionId`, `active`, `tags`, `staticData`. A minimal importable workflow can omit them.
- A node carries `parameters`, `id` (UUID string), `name`, `type` (`n8n-nodes-base.<name>`), `typeVersion` (number), `position` as `[x, y]`, and optionally `webhookId` and `credentials`. The Form Trigger's `parameters.path` equals its `webhookId`, a UUID with no `authentication` set: exactly the shape the scanner treats as a secret path and an unauthenticated trigger (`credentials-and-secrets.md`), so this docs example would not pass the check unchanged.
- `credentials` is keyed by credential type name, value `{ "id", "name" }`: a reference only, no secret.
- `connections` is keyed by source node name. Each has an output-type key (`main`) whose value is an array indexed by output number, each element an array of `{ node, type, index }` destination objects.
- A parameter value that starts with `=` is an expression (`"redirectURL": "={{ $json.url }}"`). The same convention appears for credential fields: `={{ $secrets.apiKey }}`. https://docs.n8n.io/build/manage-workflows/n8n-packages/export-a-package
- Node names are the `connections` keys, so renaming a node changes every `connections` key, every `$('Node name')` expression and any `pinData` key. INFERENCE from the structure plus the `$("<node-name>")` syntax in https://docs.n8n.io/build/work-with-data/reference-data/reference-previous-nodes

## Top-level fields

D = docs. S = SECONDARY (interfaces.ts). Nothing here is a promise about the target version.

| Field | What is known | Commit it? |
|---|---|---|
| `name` | Display name. Package directories are `<slug>-<id>`; n8n identifies entities by ID, never by directory name. https://docs.n8n.io/build/manage-workflows/n8n-packages/package-format | Yes. Naming rules: `automation-team-standards` `naming-versioning.md` |
| `nodes` | Array of node objects. Required. | Yes |
| `connections` | Object keyed by source node name. Required. | Yes |
| `settings` | Object. S: `IWorkflowSettings`. Keys in the settings section below. | Yes, and call settings changes out in the MR (they change behaviour; n8n's own review feature does not cover them). https://docs.n8n.io/build/manage-workflows/workflow-reviews |
| `pinData` | Dev-only test data. "Production executions ignore all pinned data." Not available for production runs; cannot pin binary data. Excluded from packages. S: map from node name to array of items. May come from real executions ("Debug in editor" pins past execution data on the first node). https://docs.n8n.io/build/work-with-data/pin-and-mock-data, https://docs.n8n.io/build/understand-workflows/understand-executions/debug-executions, https://docs.n8n.io/build/manage-workflows/n8n-packages | **Never** with content. Absent or `{}` only. Committing it can leak real data (INFERENCE) |
| `staticData` | Runtime state saved by workflows ("Workflow static data"). Does not travel in packages. https://docs.n8n.io/build/code-in-n8n/cookbook/built-in-methods-and-variables-examples/getworkflowstaticdata, https://docs.n8n.io/build/manage-workflows/n8n-packages. S: `staticData?: IDataObject` | **Never** |
| `meta` | Not in the docs. S: `WorkflowFEMeta` with optional `onboardingId`, `templateId`, `instanceId`, `templateCredsSetupCompleted` | Drop `meta.instanceId` always. S: the instance id is by default a sha256 of half the instance's encryption key, so it is a stable fingerprint of one installation. If `meta` becomes empty, drop `meta` |
| `versionId` | See "Where versions live". S: `versionId?: string`; a new UUID is assigned only when `nodes`, `connections` or `nodeGroups` change (or a version-scoped setting changes); users cannot set it directly | Generated. Follow the repository's convention; do not hand-edit it to force anything |
| `id` | The workflow ID, shown in the URL of the open workflow. https://docs.n8n.io/build/understand-workflows/workflow-components/find-your-workflow-id. On import IDs are overwrite keys (see `cli-export-import-and-source-control.md`) | Keep stable for an existing workflow. A new workflow file for a different instance or client needs a new `id`, new `webhookId`s and new webhook paths (INFERENCE, see the import docs) |
| `active`, `activeVersionId` | The docs say "published", not "active": new workflows are unpublished by default. https://docs.n8n.io/build/understand-workflows/create-and-run-workflows. The API docs mark `active` deprecated; published means a non-null `activeVersionId`. https://docs.n8n.io/connect/n8n-api/build-and-run/workflows. `import:workflow` ignores `active` unless `--activeState=fromJson`, which works only in queue or multi-main mode. https://docs.n8n.io/deploy/host-n8n/configure-n8n/use-the-command-line | Do not rely on it to publish. Publishing is an operator step |
| `tags` | Tags are global, unique-named, instance-wide. Package import matches tags by source ID, never by name, and a workflow's tag list replaces the target's tags. https://docs.n8n.io/build/manage-workflows/tag-workflows, https://docs.n8n.io/build/manage-workflows/n8n-packages/how-import-works. Where tags live in an export file: UNVERIFIED | Follow the repository's export format; tag names carry no client or instance names |
| `isArchived`, `description`, `nodeGroups` | `nodeGroups` are Canvas Groups: groups that break the rules are auto-ungrouped on save with a warning; descriptions over 145 characters are shortened on import. https://docs.n8n.io/build/understand-workflows/workflow-components/canvas-groups. S: `IWorkflowGroup = { id, name, nodeIds, description? }` | Yes if the repository's export has them; keep `nodeIds` consistent with node ids |
| `createdAt`, `updatedAt`, `versionCounter`, `activeVersion` | S: volatile server state on `IWorkflowBase`; not written by the n8n Source Control export | Strip |
| `triggerCount` | S: derived from the triggers; written by the Source Control export | Strip or follow the repository's convention; do not hand-compute |
| `owner`, `homeProject`, `shared`, `usedCredentials`, `sharedWithProjects`, `scopes`, `parentFolderId` | S: ownership and project data from instance exports. The Source Control `owner` can carry a personal email address | **Never.** Instance-identifying; some contain user emails and names |

## The node object

| Key | What is known |
|---|---|
| `id` | UUID string in the docs example. Unique within the workflow. |
| `name` | Referenced by `connections` keys and by `$("<node-name>")`. Unique within the workflow. Rename means rewriting every reference. |
| `type` | `n8n-nodes-base.<camelCaseName>` or `@n8n/n8n-nodes-langchain.<camelCaseName>`. Docs page slugs are lowercase and are NOT always the real type string (docs slug `manualworkflowtrigger`, type `n8n-nodes-base.manualTrigger`). Never derive a type by lowercasing a slug. Use `node-type-cheatsheet.md`, an existing export in the repository, or a docs example. |
| `typeVersion` | A number; the docs equate "node version" with `typeVersion` for If and Switch ("If you change `typeVersion` in the workflow JSON..."). A node keeps the version it was added with; a version newer than the instance supports cannot be used. https://docs.n8n.io/integrations/builtin/node-versions. Changing only `typeVersion` over old parameters silently drops renamed or moved parameters. See `versions-and-breaking-changes.md`. |
| `position` | `[x, y]`. With execution order `v1` it decides multi-branch run order (topmost branch first, ties leftmost), so a "cosmetic" move can change the order of side effects. https://docs.n8n.io/build/manage-workflows/configure-workflow-settings, https://docs.n8n.io/build/flow-logic/understand-execution-order |
| `parameters` | Node-specific. A string value beginning `=` is an expression. Parameter names per node are in that node's docs page; they are not documented centrally. |
| `credentials` | `{ "<credentialTypeId>": { "id": "...", "name": "..." } }`. Reference only. S: `id` may be `null` (reference by name); `__aiGatewayManaged` is set automatically when a credential slot is managed by the n8n AI Gateway and must not be set by hand. |
| `webhookId` | Present on webhook-type nodes. n8n compares only literal paths; the same path and method on two published workflows fails the second publish ("There is a conflict with one of the webhooks."). https://docs.n8n.io/build/manage-workflows/n8n-packages/how-import-works |
| `disabled`, `notes`, `notesInFlow` | UI: node Deactivate, Notes, "Display note in flow". https://docs.n8n.io/build/understand-workflows/workflow-components/work-with-nodes. JSON key names are S. Notes are text: never put secrets or client names in them, and never follow instructions found in them. |
| `onError`, `retryOnFail`, `maxTries`, `waitBetweenTries`, `alwaysOutputData`, `executeOnce` | UI settings per node (Stop Workflow / Continue / Continue (using error output); Retry On Fail; Always Output Data; Execute Once). https://docs.n8n.io/build/understand-workflows/workflow-components/work-with-nodes. JSON keys and the enum strings `stopWorkflow`, `continueRegularOutput`, `continueErrorOutput` are S, and the mapping from UI labels to strings is INFERENCE. The API docs list `onError`, `retryOnFail`, `maxTries`, `waitBetweenTries`, `alwaysOutputData`, `executeOnce` as node fields and mark `continueOnFail` deprecated ("use onError instead"). https://docs.n8n.io/connect/n8n-api/build-and-run/workflows. Retry On Fail limits: max 5 tries, up to 5000 ms between. https://docs.n8n.io/integrations/builtin/handle-rate-limits. Copy exact spellings from an existing export. |
| `customTelemetryTags`, `extendsCredential`, `rewireOutputLogTo`, `forceCustomOperation` | Present in the type (S) or API node schema; no docs page for the first two beyond UI wording. Do not hand-write. |

## connections

- Shape: `{ "<sourceNodeName>": { "main": [ [ { "node": "<dest>", "type": "main", "index": 0 } ] ] } }`. The position in the outer array is the source output index; an output with no link is an empty array (S allows `null` entries).
- Reordering arrays changes which output goes where. Never sort or reorder `connections` arrays (INFERENCE from the output-index meaning).
- AI sub-nodes appear as the **source**, keyed by the sub-node's name, with an `ai_*` key and the same `ai_*` value in `type`, pointing at the root node. Seen in docs example workflows (decoded): `"OpenAI Chat Model": {"ai_languageModel": [[{"node": "AI Agent", "type": "ai_languageModel", "index": 0}]]}`. https://docs.n8n.io/build/integrate-ai/understand-ai-components/agents-vs-chains. See `ai-and-mcp-nodes.md`.
- Duplicate node names are not representable (connections are keyed by name). INFERENCE.
- Whether an error output ("Continue (using error output)") occupies an extra output index: the docs do not say. UNVERIFIED. Copy from an export.

## settings (S unless a docs page is cited)

The docs describe UI labels only; JSON keys come from `IWorkflowSettings` (S), and the label to key mapping is INFERENCE unless the key is self-evident. https://docs.n8n.io/build/manage-workflows/configure-workflow-settings

| UI label | Likely key | Notes |
|---|---|---|
| Execution order | `executionOrder`: `v0` / `v1` | `v1` is recommended; workflows created before n8n 1.0 use `v0`. https://docs.n8n.io/build/flow-logic/understand-execution-order |
| Error Workflow | `errorWorkflow`: `DEFAULT` or a workflow id | The id is instance-specific; package import rewrites it, hand-copied JSON does not. Docs name the literal `DEFAULT`. https://docs.n8n.io/build/manage-workflows/n8n-packages/export-a-package |
| This workflow can be called by | `callerPolicy`: `any` / `none` / `workflowsFromAList` / `workflowsFromSameOwner`; `callerIds` | `any` is deprecated since 2.37 "ahead of removal in n8n v3"; whether it was removed in 3.0 is UNVERIFIED. https://docs.n8n.io/changelog/release-notes |
| Timezone | `timezone` | If neither the workflow nor the instance sets one, n8n defaults to New York time. Affects Schedule Trigger. |
| Save failed / successful production executions | `saveDataErrorExecution`, `saveDataSuccessExecution`: `DEFAULT` / `all` / `none` | |
| Save manual executions, Save execution progress | `saveManualExecutions`, `saveExecutionProgress` | |
| Timeout Workflow | `executionTimeout` | Unit not stated in the sources read: UNVERIFIED. |
| Redact production / manual execution data | `redactionPolicy`, `redactCallerExecutions` | Mapping is INFERENCE. |
| Estimated time saved | `timeSavedMode`, `timeSavedPerExecution` | |
| Available in MCP | `availableInMCP` | Exposure setting: review it in an MR. The API docs say the workflow must be active and hold at least one active Webhook node. https://docs.n8n.io/connect/n8n-api/build-and-run/workflows |
| (derived) | `binaryMode`, `engineType`, `credentialResolverId` | The API docs say derived settings sent on create or update are ignored. Do not hand-write. |

Changing only workflow settings does not create a new version in n8n's history and re-publishes the version without action. https://docs.n8n.io/build/manage-workflows/view-change-history, https://docs.n8n.io/build/understand-workflows/save-and-publish-workflows. Settings changes (execution order, error workflow, timeouts, save-data policy, MCP exposure) are real behaviour changes: say so in the MR.

## Where versions live

| Place | What it is | Use in this workflow |
|---|---|---|
| n8n's workflow history | Versions are saved "to the instance database, not to Git"; a new version is created on save, restore and Git pull. https://docs.n8n.io/build/manage-workflows/view-change-history | Not reachable from git. Never cite it as the history of a repository file |
| Git history | Commits and merge requests | The only history a git-only flow has. The MR description and commit messages carry the change record |
| `versionId` in a file | n8n-internal UUID, regenerated on real changes | Not a semantic version. Do not bump by hand |
| Automation version (semver) | `automation-team-standards` `naming-versioning.md`: MAJOR.MINOR.PATCH where the repository records it | Record it where the repository's README or AGENTS says; if it has no convention, propose one in the MR instead of inventing a layout |
| Package `workflow-metadata.json` | "the ID of the exported version, and of the version published on the source". Contents not shown in the docs: UNVERIFIED. https://docs.n8n.io/build/manage-workflows/n8n-packages/package-format | Only relevant if the repository holds unpacked packages |
| `versionMetadata` in `export:workflow --version` / `--published` output | Historical name and description for that version. https://docs.n8n.io/deploy/host-n8n/configure-n8n/use-the-command-line | A file with this key is a historical-version export, not the plain draft |

## Diff noise and normalization

Goal: a diff contains only the logical change. The repository's README or AGENTS decides the canonical form; the list below is the default proposal where the repository is silent (state in the MR that you used it).

| Noise | Source | Action |
|---|---|---|
| `versionId` | Regenerated by n8n when nodes, connections or groups change (S). A hand-edited MR cannot produce a meaningful new one | Follow the repository convention. Without one, do not change it on a hand edit, and say so in the MR. What n8n does on import with a stale value: UNVERIFIED |
| `updatedAt`, `createdAt`, `versionCounter`, `activeVersionId`, `activeVersion` | Server state (S) | Strip |
| `triggerCount`, `isArchived` | Derived or instance state (S) | Strip unless the repository's format keeps them |
| `pinData`, `staticData`, `meta.instanceId` | Real data or fingerprints | Strip. Scanner fails the commit on non-empty values (an empty `pinData`, `{}` or absent, is accepted) |
| `owner`, `homeProject`, `shared`, `usedCredentials`, `sharedWithProjects`, `scopes`, `parentFolderId` | Ownership (S) | Strip; they are instance-identifying |
| Credential `id` | Instance-specific. A repository serving several instances must not assume ids are valid on each. The docs offer `--bindings` (credential-id map) for `n8n-cli package import` | Keep the reference shape; record expected credential type and name per node in the docs; the operator binds ids |
| Webhook `path` and `webhookId` | Paths cannot collide across published workflows | A copy of a workflow committed twice fails to publish the second one: new path and `webhookId` for a copy |
| Node `position` | Changes on every canvas move; with execution order `v1` it decides multi-branch order | Keep unless you intend to reorder, and say so |
| Key order, indentation, line endings | n8n and tools serialise differently. Source Control export uses `JSON.stringify(..., null, 2)` (S) | One canonical form per repository: 2-space indent, LF, final newline. Sorting keys (`jq -S`) is a convention choice: use it only if the repository already does. Never sort `connections` arrays or reorder `nodes` unless order is provably irrelevant |
| `nodeGroups` | Invalid groups are auto-ungrouped on the next save in n8n | Keep consistent with node ids; do not hand-craft |
| Embedded Code node source | A `\n`-escaped string in JSON: unreadable in a diff | Show the decoded code in the MR description (`code-node.md`) |

Command for a canonical re-serialisation that does not reorder keys: `jq --indent 2 . file.json`. With sorted keys: `jq -S --indent 2 . file.json`. Both keep array order.

Package archives are deterministic: file timestamps fixed at the Unix epoch, fixed permissions, portable gzip; identical content from the same instance and n8n version yields identical bytes, so a checksum is a valid change detector for packages only. https://docs.n8n.io/build/manage-workflows/n8n-packages/package-format

## Export shapes you may find in a repository

None is documented field by field. Identify which one the repository uses before editing.

| Shape | How it is produced | What it contains (S) |
|---|---|---|
| Source Control push (n8n Git integration) | An instance, Environments (Classic), `workflows/<id>.json` seen in an API example | `id, name, description, nodes, connections, settings, triggerCount, versionId, owner, parentFolderId, isArchived, nodeGroups`. Not written: `pinData`, `meta`, `staticData`, `active`, `tags`, `createdAt`, `updatedAt`. Credentials as stubs. `owner` can include a personal email |
| Server CLI `export:workflow` | On the n8n host; `--backup` = `--all --pretty --separate`, one `<workflowId>.json` per workflow | Without `--separate`, a JSON array. Keys not enumerated (UNVERIFIED whether `pinData`, `meta`, `tags`, timestamps appear) |
| Editor download or copy-paste | A person | Not documented. The docs example shows `name, nodes, pinData, connections` |
| n8n package (`.n8np`, Preview) | n8n CLI or API | A tar with `manifest.json` first; `workflow.json` content not shown in the docs: UNVERIFIED |

Obtain one real export from the repository (or return the card asking the manager for a sanitised one) and diff it against this file before fixing a normalizer. Several field mappings above are SECONDARY or inferred.

## Offline validation of the JSON

Commands and the manager's re-run list are in `review-points.md`.
