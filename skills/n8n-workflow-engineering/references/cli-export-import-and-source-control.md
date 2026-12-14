# CLI, Export/Import, Packages and n8n Source Control

How workflow files get from a repository onto an instance, and back. **All of this runs on a live instance or host, so a git-only engineer reads and writes the files, never runs the commands.** The point of this file: write MR descriptions that tell the operator exactly what to import, publish and set, and avoid committing things that these paths produce or overwrite.

In this file "operator" means the person who runs the instance after merge (Sean), not the `n8n-operator` profile, which only stages drafts and never imports, publishes or runs. Deployment of a merged workflow is a separate step by that person. Nothing in the docs describes a git-driven deploy. https://docs.n8n.io/deploy/host-n8n/configure-n8n/use-the-command-line (INFERENCE from the CLI page).

## Ways to move a workflow (docs)

https://docs.n8n.io/build/manage-workflows/export-and-import

| Way | Notes |
|---|---|
| Copy and paste nodes | In the editor |
| Workflow menu: Download, Import from File | Import from URL was removed in n8n 3.0 |
| n8n CLI (`n8n-cli package ...`) | "the method n8n recommends for moving workflows between instances from the command line. It runs from any machine with network access, carries the folders, projects, and references a workflow needs, and checks an import before writing anything". Needs an API key |
| Server CLI (`n8n export:workflow`, `n8n import:workflow`, ...) | Runs on the n8n host with database access. "n8n recommends the n8n CLI over the Server CLI export and import commands for new work. We plan to deprecated [sic] Server CLI export and import commands, though this is not yet scheduled" |
| Public API workflow endpoints | "To move a single workflow as JSON instead, use the workflow endpoints in the n8n API" |
| n8n source control (Git) | An instance feature, below |

## Server CLI

https://docs.n8n.io/deploy/host-n8n/configure-n8n/use-the-command-line

- The Server CLI runs on the same machine as n8n, has direct database access, bypasses access controls and is available for self-hosted n8n only. For Docker the commands run as `docker exec -u node -it <container> n8n ...` (page example).
- Git-friendly export: `n8n export:workflow --backup --output=<dir>/` equals `--all --pretty --separate`, one JSON file per workflow, "useful for versioning". Other flags: `--id`, `--all`, `--output` / `-o`, `--pretty`, `--separate` (needs `--output` directory), `--projectId` (not with `--all` or `--id`), `--version <versionId>`, `--published` (the published version instead of the draft; with `--all` skips unpublished workflows). Credentials: `--decrypted` writes plain text and must never be committed.
- Import: `n8n import:workflow --input=<file>` or `--separate --input=<dir>/`. Flags: `--projectId` or `--userId` (mutually exclusive), `--skipMigrationChecks`, `--activeState=false|fromJson`.
- IDs are overwrite keys: workflows and credentials with the same ID on the target are overwritten; the docs say to delete or change the IDs before importing to avoid that.
- Import deactivates everything by default. `--activeState=fromJson` (use each file's `active` field) works only in multi-main or queue mode. Known bug: on non-multi-main instances, previously active cron triggers keep running after import until restart.
- Publishing: `n8n publish:workflow --id=<ID> [--versionId=<V>]` (same checks as the editor, including webhook path conflicts); `n8n unpublish:workflow --id=<ID>` or `--all`; there is no `--all` on publish by design; `update:workflow --active=` is deprecated from 2.0. Changes apply without restart when `N8N_USE_WORKFLOW_PUBLICATION_SERVICE` is on (default; checks every 15 s).
- Exports carry `versionMetadata` (historical name and description) when exporting a `--version` or `--published` version; import stores it in workflow history and does not override the current name or description.
- The page does not document the JSON of an exported workflow (single object versus array, fields): UNVERIFIED. `workflow-json-format.md` has the SECONDARY field list.
- Export and import move workflows, their tags and credentials only; not users, projects, folders, execution history, variables, data tables or settings. Imported workflows are not published. https://docs.n8n.io/deploy/host-n8n/configure-n8n/security/rotate-encryption-keys, https://docs.n8n.io/deploy/host-n8n/keep-n8n-running/backup-and-restore
- Restore needs an existing owner user; imported credentials need an owner. Import credentials before workflows in the documented migration. https://docs.n8n.io/deploy/host-n8n/keep-n8n-running/backup-and-restore
- Cloud: the Server CLI is for self-hosted. The way to move workflows on Cloud (n8n CLI or API) is outside what the deploy docs state: UNVERIFIED. Cloud backups hold workflows only, never credentials. https://docs.n8n.io/deploy/use-n8n-cloud/use-the-cloud-console, https://docs.n8n.io/deploy/use-n8n-cloud/download-workflows

## n8n packages (Preview)

https://docs.n8n.io/build/manage-workflows/n8n-packages. "The package format and the API may change in future releases." Available from n8n 2.27.0. Packages are an API feature: "There's no way to export or import a package from the n8n editor."

- Format: gzip-compressed tar (`.n8np` is a naming convention); `manifest.json` must be first. Workflow package: `workflows/<slug>-<id>/{workflow.json, workflow-metadata.json}` plus top-level `credentials/`, `variables/`, `data-tables/`, `tags/`. Folder and project packages nest further. n8n identifies entities by IDs in the manifest and JSON, never by directory name. https://docs.n8n.io/build/manage-workflows/n8n-packages/package-format
- The docs do not show the contents of `workflow.json` or `workflow-metadata.json`: UNVERIFIED.
- Travels: workflows, folders, projects, credential references (id, name, type, expression fields), data table schemas, variables (with values unless excluded), tags, agents. Does not travel: credential secrets, data table rows, executions, users and sharing, **pinned data and workflow static data**, workflow version history. https://docs.n8n.io/build/manage-workflows/n8n-packages
- Import is two-phase: plan and collect all problems, then write. "A refused import writes nothing", but there is "no rollback ... no database transaction around an import". There is no `--dry-run`. https://docs.n8n.io/build/manage-workflows/n8n-packages/how-import-works, https://docs.n8n.io/build/manage-workflows/n8n-packages/import-a-package
- IDs and matching: a new workflow keeps the package's ID; if another workflow already uses that ID anywhere on the instance the import is refused (`workflow-id-conflict`). A matched workflow is found by the recorded source ID, falling back to a target workflow whose ID equals the package's ID, so repeated promotion converges. Conflict policy `new-version` (default) saves a new version; `fail`; `skip`.
- Publishing: imports are written unpublished, then a publishing policy applies once at the end (`preserve-published-state` default). A workflow with a placeholder credential, a missing node type or an archived state is never published. Publish order is leaves first (sub-workflows before callers). A webhook path and method already in use gives "There is a conflict with one of the webhooks."
- Reference rewriting: credential IDs on nodes; sub-workflow IDs on Execute Workflow, Call n8n Workflow Tool and Workflow Retriever nodes only when selected from a list, not by expression; the error workflow in settings; the caller allowlist. Not rewritten: references set by expression; the cached display name on a sub-workflow node.
- Credentials: resolution order is explicit `--bindings` (a source-to-target credential id map), then a matching mode (`id-only` default, `name-and-type`, `type-only`), then a missing mode (`create-stub` default). A wrong type always refuses.
- Tags are matched by source ID, never by name; names are globally unique; when n8n updates a workflow the package's tag list replaces the target's tags.
- Limits: manifest first; relative, unique ASCII paths only; no symlinks; `N8N_IMPORT_MAX_UNCOMPRESSED_BYTES` 314572800, `N8N_IMPORT_MAX_ENTRY_BYTES` 5242880, `N8N_IMPORT_MAX_ENTRIES` 5000; upload cap `N8N_PAYLOAD_SIZE_MAX` 16 MiB. Archives are deterministic (epoch timestamps), so checksums detect change for packages from the same instance and version only. https://docs.n8n.io/build/manage-workflows/n8n-packages/limits-and-permissions
- Packages need the public API and keys with scopes (`workflow:export`, `workflow:import`, `workflow:activate`, and others). That is live access: out of bounds (`live-access-boundary.md`).
- Git consequence: commit plain JSON or unpacked package directories, not `.n8np` binaries alone (a tar is not diffable). A package is only a transport; the repository's own format is whatever its README says.

## Operator handoff block for the MR

Put this under "For Sean" in every MR (Sean or the operator performs it; the engineer does not). Fill what applies; mark the rest "not applicable".

```
Target n8n version: <x.y.z> (source: <card | repository record | docs current: UNCONFIRMED>)
Files: <paths>
Import: <UI import | Server CLI import:workflow | n8n CLI package import>; IDs kept: <yes, overwrite | new id>
Credentials to create or bind: <credential type> named "<name>" for node "<node>", scope needed: <read/write what>
Variables or env vars needed on the instance: <names only, never values>
Publish: <manual by operator | by id> ; order: <sub-workflows first>
Webhooks: <paths and methods> ; auth: <type> ; conflicts checked against: <repository only>
Settings changed: <errorWorkflow | callerPolicy | availableInMCP | ...>
Live checks (untested): <list> ; who: <Sean>
```

## n8n source control and Environments (instance features)

Both features are configured inside a running licensed instance and push or pull through it. A repository worked on without ever connecting to an instance is not using them. https://docs.n8n.io/administer/use-source-control-and-environments, https://docs.n8n.io/administer/environments

| | Environments (Classic) | Environments (new, Preview) |
|---|---|---|
| Plans | Cloud Enterprise; self-hosted Business, Enterprise; from 1.1.0 | Cloud Enterprise; self-hosted Enterprise; from 2.47.0 |
| Model | Instance plus a Git branch; push and pull | Promote and apply; content in an `n8n/` folder at the repository root, as an n8n package |
| Variables in Git | Stubs without values | Written with their values. "Keep secrets in credentials, not in variables." |
| Credentials in Git | Stubs: ID, name, type; other fields only if expressions | ID, name, type and expression fields; never secrets |
| Published state | Pushes the saved version, not the published one | Apply never changes published state; new workflows arrive unpublished |
| Merge conflicts | "n8n can't detect conflicts on workflows"; the repository is the source of truth; a push overwrites Git | Blockers: Missing, No access, Conflict, Moved |
| Format | Only `workflows/<id>.json` is shown in the docs; the rest of the layout is UNVERIFIED | Opaque package; "Apply can't read what Classic pushed" |

- The instance uses one or the other. https://docs.n8n.io/administer/environments
- n8n's own advice: "Design your source control setup so that workflows flow in one direction ... Don't make edits on the production instance and push them. ... Be cautious about manually editing files in the Git repository." https://docs.n8n.io/administer/use-source-control-and-environments/push-and-pull-changes. Git-only consequence: if the repository is an instance's Classic source-control repository, a hand edit can be overwritten by a later push from that instance. Ask on the card which flow the repository follows.
- "n8n doesn't implement all Git functionality: you shouldn't view n8n's source control as full version control", and it "doesn't support a pull request-style review and merge process, unless you do this outside n8n in your Git provider". https://docs.n8n.io/administer/use-source-control-and-environments/use-git-in-n8n
- Protected instance: blocks creating, editing and deleting resources in the UI (and `POST /api/v1/source-control/push`), not the rest of the public API. https://docs.n8n.io/administer/environments/protect-a-production-instance
- Tutorial: "Make sure the repository is private, unless you want your workflows, tags, and variable and credential stubs exposed to the internet." https://docs.n8n.io/administer/use-source-control-and-environments/tutorial-create-environments-with-source-control
- The Classic API endpoints `GET /api/v1/source-control/status`, `POST .../push`, `POST .../pull` (scopes `sourceControl:read`, `:push`, `:pull`; pull runs as the key owner) are instance calls: out of bounds. The docs' own GitHub Action examples use an older `/version-control/pull` path: treat as stale. https://docs.n8n.io/administer/use-source-control-and-environments/use-environments-via-api
- GitLab is the best-supported host in the new feature (promotion reviews as merge requests; token with at least the Developer role; `write_repository`). Whether a client uses it is the client's choice.
- Licensing: n8n's own source control needs Business or Enterprise. The `clo`'s working answer is that editing workflow JSON in git is not a use of the n8n Software, and that n8n's own Source Control or Environments features are not switched on without a key the client holds (`licensing-and-client-work.md`, "Working answers"). Plan names above were checked against n8n's pricing page on 2026-12-10 (Business: self-hosted only, lists "Version control using Git" and "Multiple environments"); the Preview column is not on the pricing page and stays as the docs state it.

### What a repository mirrored from an instance can leak

Variable values (new feature), expression fields in credential stubs that a human filled with a literal, `owner` email addresses in Classic workflow files, pinned data if present, credential names that carry client names. The scanner and `credentials-and-secrets.md` cover them.

## Where versions live and how to keep export noise out of diffs

`workflow-json-format.md` ("Where versions live" and "Diff noise and normalization"). Short form: n8n's workflow history is in the instance database and is not reachable from git; git history and the MR are the record; `versionId` is an n8n-internal UUID, not a semantic version; strip server-managed fields and keep one canonical serialisation per repository.
