# Changelog

Changes to the standards, newest first. Exceptions to these standards that the CTO grants are written here, next to the version they apply to, with date and reason.

## 1.2.0 (fix round on the `n8n-operator` reviews)

Applies the CTO and security reviews of 1.1.0. Nothing in 1.1.0 is relaxed; the engineer stays git-only.

- **Draft inventory.** Every operator draft carries an inventory (exposure-capable nodes, outbound hosts, credential bindings, the diff against the published version), generated with `jq`. `definition-of-done.md` Part C gets C9; the manager checks it against the new review point R43 before anything goes to Sean; the report to Sean says "manual runs execute the draft; review the inventory first".
- **The key never appears in a command line.** `printf ... | curl -K -`; test by inspection with a dummy value; https-only base URL (`secrets-rule.md`, `live-api-runbook.md`, `live-draft-flow.md`). Raw responses are written under `umask 077` and deleted on every exit path.
- **Post-install checks.** One stop rule, identical in the README and the runbook, with each check's exact expected status (check 6 answers 404 on 2.49.7); every check acts on a throwaway object or an id proven not to exist; a key-safe way to run them; the install note records the results, including "redaction verified" and "settings round trip proven", and both reach the operator's cards (intake item O4).
- **Operator rules.** The SOUL names the references to load before the first call; a status table for 400, 409, 422, 429 and 5xx; a stale-draft check before any update (never overwrite Sean's edit); in-place edits of published workflows are off until the settings round trip is proven; redacted execution reads only on a card that says redaction is verified, through a fixed `jq` whitelist; instruction-like text is reported, never followed; `GET /discover` is advisory (404 is not a reason to stop; stop only on a scope outside the six).
- **Export shape.** The export is the five-key update body, not a repository file; the engineer merges the five keys into the repository's file and keeps its `id`; row 16 and R38 compare a five-key hash.
- **Facts checked against the 2.49.7 source:** the `GET /discover` route and its `data.scopes`, the `limit` maximum of 250, the `Idempotency-Key` header on `POST /workflows` and `Retry-After` on a 429.
- **Rotation labels.** `hermes-n8n-operator-a` and `-b`, alternating, so a rotation never leaves two keys with one name; a monthly check for unmarked changes (`incident-response.md`, section 7).

Exceptions granted: none.

## 1.1.0 (applied with the `n8n-operator` profile)

Adds draft-only live access for the n8n platform, through a new profile that is a peer of the git-only `n8n-engineer`. Nothing in 1.0.0 is relaxed: the engineer stays git-only and keeps its rule to report, never use, any n8n credential it finds.

- New `references/live-draft-flow.md`: roles and boundaries of the live specialist; draft-only and who publishes (Sean); the no-payload rule; **the live draft to git flow** (a sanitised export on a card, committed by the engineer's merge request; git is the source of truth and wins a conflict; four states Staged, In review, In git, Published); intake items O1 to O8; how the manager reviews live work without instance access; what to do when the key is missing, rejected or too wide.
- `definition-of-done.md`: new Part C for live-access work. Done never means published.
- `mr-review-checklist.md`: new row 16 for a file that comes from an operator export.
- `triage.md`: live-access cards are Medium at least; option (c) for n8n sends the need to the operator; the former "no profile holds live access" line is replaced.
- `client-tenant-rule.md`: the live-access profile does not work on `client-<slug>` cards.
- `secrets-rule.md`, `incident-response.md` (new section 7), `repo-access.md`: the n8n API key (hidden-input write, never read or printed, never in CI or a repository, shared-file caveat, revocation); the operator holds no repository token; read access to the workflow repository is undecided.
- SKILL.md rules 8 to 10; intake template points to 1.1.0.

Exceptions granted: none. The decisions behind this version (identity, scopes, the six-scope boundary, copy-first, the redaction rule) were taken by Sean and the CEO and are recorded in `live-draft-flow.md`.

## 1.0.0 (not yet released; applied before first merge)

First release of the Automation team standards: intake checklist, triage, definition of done, merge request review checklist, secrets rule, naming and versioning, repository access, client tenant rule. Applies the CTO and security reviews of the first draft before release:

- Manager gets read-only repository access and loads the platform skill's `review-points.md` on review (checklist row 13); new row 15 for CI, scripts, hooks and scanner changes.
- Intake: target platform version, who operates it after merge, run cost and hosting, repository and path, priority or deadline; item 11 is completed after triage.
- Triage: automation-needed, radar ring and running cost steps; what to do with a task that cannot be built git-only; High risk gets a `security-engineer` pass on the final diff; a public endpoint is High only when unauthenticated or carrying client data.
- Definition of done: untested list also lands in repository docs; Sean's live result returns as a new card; approvals checked, an agent approval carries no weight.
- Secrets rule: scanner before diff, redacted output, no value-printing commands, local fix for an unpushed secret, untrusted text is data, authentication on entry points; new `incident-response.md`. In an incident the manager completes its own card with a `SECURITY INCIDENT` summary (which reaches whoever sent the work) and opens a card for `security-engineer` only, because its Org Position does not allow cards for `cto`.
- Scanner pass criteria also require `not_scanned_non_json=0` (or the non-JSON files named on the command line), because a directory scan reads `*.json` only.
- Status of the scanner specification: only the pre-commit layer ships and is tested; the pre-push, commit-message and CI layers are open items (below).
- Client tenant rule: no client data in pyramids, depends on `org-workflow` 1.6.0, access gate before any client build.
- Repository access: CI variables protected, manager access, approval wording.
- "Asking" rule: on a card, return it with `needs`.

Exceptions granted: none.

## Open items

Not decided here. Each has an owner.

| Item | Owner | When |
|---|---|---|
| Can the instance restrict the n8n engineer's toolsets, so that the git-only boundary is enforced and not only instructed (`repo-and-merge-requests.md`, "What enforces the git-only boundary")? | `cto` | Before the profile is installed |
| Per-client credentials, where a client token is kept, who merges on a client's repository, and the licensing gate (`client-tenant-rule.md`: access gate and "Licensing first") | Sean, `clo`, the manager | On the first client card, before any client build |
| When a profile with live access to platform instances exists, add `site-reliability-engineer` and `platform-engineer` as dotted lines (operations, hosting) | `cto` | Now: the `n8n-operator` is such a profile (company instance only). Decide whether the dotted lines are wanted |
| **Open decisions for Sean (from the `n8n-operator` work).** (1) Member role, ownership and sharing: moot under the admin-account key, kept as the fallback: (a) transfer workflows to a dedicated user (not for credentialed workflows), (b) sharing or team projects (paid plans only; check Plan & usage), (c) the operator works on copies (any plan; the current default). (2) Accept that the six scopes are the only boundary under an admin account, including the settings and `staticData` hole, after the post-install checks. (3) Confirm copy-first as the default for published workflows. (4) The final scope list on the live scope picker, and key expiry (90 days, reminder at day 75, never "no expiry"). (5) `execution:read` or `execution:list` only to start (`execution:read` is the widest read; the documents keep it). (6) Personal data read through the model provider and kept in session history or memory: not blocking; ask the `security-engineer` and the `clo` after the merge, and keep executions status-only until answered | Sean (5, 6: Sean, `security-engineer`, `clo`) | Before the first operator card (6: after the merge) |
| **Open: read access of the `n8n-operator` to the workflow repository.** Not decided; today it needs none. If wanted: a read-only service account, a token no other profile can read, and a `security-engineer` view first | Sean, `security-engineer` | When a card needs the repository's current file and the engineer cannot supply it |
| **Open: can the instance restrict the operator's toolsets**, or is a guard wrapper for the API calls wanted? Toolsets are set per installed profile (`profile.yaml` carries no tool settings): the CEO restricts them at install and records it in the install note (README, step 1). A guard wrapper (allow-list of method and path, `publishIfActive=false` forced, no `redactExecutionData=false`) is hygiene but not enforcement while every profile runs as one macOS user and the key sits in a file they can all read; the real fix is a key holder the other profiles cannot read. Today the boundary is the key's scopes plus instruction | `cto` | Before relying on the operator for more than drafts |
| **Verify live once** (post-install, on throwaway objects): settings and `staticData` take effect on a published workflow without the activate scope; a write leaves the whole `settings` object unchanged; redacted execution reads return no payload (and the field paths of the `jq` whitelist); the key cannot mint keys; `GET /discover`, the `limit` maximum, the `Idempotency-Key` header and `Retry-After` behave as the 2.49.7 source says (all four are present in that source); `N8N_*` reach the operator's terminal | `ceo` | Post-install checks |
| Re-run the post-install checks after every n8n upgrade; never re-issue or widen the key without Sean | `ceo`, Sean | Each upgrade |
| The `clo`'s open questions for n8n, for Sean and for a lawyer (`n8n-workflow-engineering`, `references/licensing-and-client-work.md`, "Open questions") | Sean, `clo` | Before the first client build |
| **Scanner layer not yet implemented: pre-push range scan.** Spec item 0.2 in `n8n-workflow-engineering` `references/credentials-and-secrets.md` (a hook that scans every added blob in `<remote-ref>..<local-ref>`, so a secret added in one commit and removed in the next is still caught). Only `templates/pre-commit` ships | `cto` (with `security-engineer`) | Before relying on the scanner as more than a local convenience; Sean should know before adding the token |
| **Scanner layer not yet implemented: commit-message and branch-name scan.** Spec item SC-FILE-MSG, same file. The scanner reads files and staged content, not messages or branch names | `cto` (with `security-engineer`) | As above |
| **Scanner layer not yet implemented: GitLab CI job on every merge request pipeline.** Spec item 0.3, same file. This is the only enforced layer against `--no-verify`; until it exists, hooks are a local convenience and the manager's review of the range is the second check. Also decide whether the plan allows GitLab push rules (UNVERIFIED) | `cto` (with `security-engineer`) | As above |
