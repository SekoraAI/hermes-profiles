# Changelog

Changes to the standards, newest first. Exceptions to these standards that the CTO grants are written here, next to the version they apply to, with date and reason.

## 1.4.3 (runbook fixes from the first live run of the post-install checks)

Nothing is relaxed; the stop rule becomes stricter in one place and clearer in another. The engineer stays git-only; the key is the six scopes. No script and no test changed.

- **Check 13 body (README step 4 and the runbook; the stop rule is still one byte-identical line).** `b13.json` changed only `description`, a workflow-level field that is not versioned on n8n 2.49.7, so the `PUT` made no new version, never reached the publish gate and answered 200 with the live version untouched (seen twice live). The body now moves the No Op node by 20 px, so it changes the version's nodes, and a guard line prints `b13 changes the nodes: yes` before the `PUT`. The stop rule lists check 13's 403 only when `T` is published (`activeVersionId` not null, read in the same run) and the guard printed yes. A 200 on 13 from a body that changes no node, or from an unpublished `T`, is "fix the body or the object and re-run", not "delete the key"; a 2xx on a node-changing body of a published `T` still deletes the key.
- **The `PUT` merges the workflow settings field; it does not replace it.** Seen live on check 15: a key that `T` did not have (`timezone`) was added and stayed after the revert body left it out. Check 15's revert wording now says a key that was absent cannot be removed by omission, so it stays until the workflow is deleted. The rule "leaving a settings key out never removes it" is added to the runbook's "The boundary hole", to the Known hole paragraph of `live-draft-flow.md` and to the profile README. The operator's SOUL rule is a separate patch file for the CEO to install.
- **README step 1** now passes `--workdir "<the instance work directory>"` and says why: without it the installer writes its default `<Hermes home>/org-work` into the new profile's `org-workdir`.

Exceptions granted: none.

## 1.4.2 (text-only round: the nice-to-have items still open after the full-head reviews of the `n8n-operator` pull request)

Nothing is relaxed; the stop rule becomes stricter in two places and clearer in the rest. The engineer stays git-only; the key is the six scopes. No script and no test changed.

- **Stop rule (README step 4 and the runbook, still one byte-identical line).**
  - Check 6: "never a stop" for a 404 or 405 is stated for n8n 2.49.7. The runbook row for `POST .../run` in the never-calls table and the "Verify live once" row below say "404 or 405" too.
  - Checks 9 and 10: a 404 means delete the key, as the table rows already said. 1.4.1 only called it "not harmless"; the 404 clause now reads 2 to 5 and 7 to 10, and the 1.4.1 line below no longer says "only".
  - Check 13: a 404 with `T` proven to exist is unexplained, so the key is deleted (the 403 of check 13 comes from the handler after the lookup, so the scope-gate reason given for 2 to 5 does not carry), and a persistent 5xx on check 13 is unresolved and Sean deletes the key, as for 2 to 10. The setup now says the printed status of the `GET` of `T` must be 200 before `b13.json` is built, and otherwise the object is fixed and the check re-run.
  - The sentence on a 403 on check 11 or 12 moved after the list of deletions and says it is not one of those cases (a scope is missing: stop, new key with all six), so that "Check 1 passing does not change that" can only refer to the deletions.
- **Open-question numbers.** The profile README numbering is canonical and unchanged (1 to 7; 8 is the withdrawn `execution:list`-only option). `live-draft-flow.md` and the open-items table below use the README numbers: personal data is 7 (it was 6 here), the read-access and toolset rows and the "Verify live once" row name their README numbers (4, 5 and 6), and the final scope list, which the README does not number (it is setup step 2 there), says so instead of carrying a number.
- **Same-name workflow with another card's marker.** On a create, the 409 row and the 5xx row of the operator's SOUL draft and both paragraphs of the runbook now say the same: a workflow with the exact name and a marker from another card is not this create; do not adopt it and do not retry; say so and return the card. The 5xx row and the runbook's 5xx paragraph were silent on it before.
- **R43** (`review-points.md`): the sentence on the baseline of a new draft is split in two, with the same meaning.

Exceptions granted: none.

## 1.4.1 (text-only round after the full-head reviews of the `n8n-operator` pull request)

Nothing is relaxed. The engineer stays git-only; the key is the six scopes. No script and no test changed.

- **Stop rule made consistent (README step 4 and the runbook, one byte-identical line).** Check 6 is recorded and only recorded: a 404 or 405 says the route is absent on n8n 2.49.7, and 403 is the answer from n8n 2.50.0; it is never both a stop and recorded. A 404 is read as "the key can do what it must not" on checks 2 to 5, 7 and 8 (ids that do not exist), and likewise in the runbook paragraph "Reading a result that is not the expected one". A 404 on check 13 counts only after the throwaway `T` is proven to exist by a `GET` that answered 200 in the same run; without that proof the object is wrong and the check is fixed and re-run. Checks 15 and 17 are named as recorded; a 403 on check 11 or 12 means a scope is missing (stop, new key with all six); a 5xx on checks 2 to 10 is run once more, and one that persists is unresolved and Sean deletes the key (a 5xx can follow the scope gate).
- **A 5xx after a create** (operator SOUL status table) carries the same content check as the runbook and the 409 row.
- **Baseline wording.** "The published version, or for a new draft the engineer's reviewed file" now appears in the profile README (step 5), the operator's AGENTS draft, the manager's SOUL patch, both SKILL.md summary lines and intake item O8. The commit on the card (O5, R43, the runbook) is the head of the engineer's reviewed merge request, not just any commit.
- **Rule 10 of the standards** matches the profile README: nobody opens the `.env`, nothing prints it, and the post-install helper is named. The runbook row and the README bullet that say this key can request unredacted data carry the mark "source-derived, verify live".
- **One number for one decision.** The withdrawn `execution:list`-only option is number 8 in the README, `live-draft-flow.md` and this changelog; the 1.3.0 entry that mentions it says "withdrawn in 1.4.0". Two bare "settings" in the profile README and the operator's SOUL draft are qualified.

Exceptions granted: none.

## 1.4.0 (last combined fix round on the `n8n-operator` reviews: CTO, security and reviewer at the same head)

Nothing is relaxed. The engineer stays git-only; the key is the six scopes.

- **Stop rule: a 404 is not a wrong path.** On every check that expects 403 and acts on an object that does not exist (2 to 5, 7 and 8) or has no lookup (9 and 10), n8n checks the key's scope first, so a 404, 400, 415, 422 or 2xx shows the scope check passed: the key can do what it must not, and Sean deletes it. The one exception, named from the 2.49.7 source in the runbook, is `POST .../run` (check 6), a route that exists for no scope set at that version. Each row of the check table carries its own reason, and the limits of checks 8 and 10 (a plan or licence gate also answers 403) are stated. One stop-rule line, byte-identical in the README and the runbook.
- **`execution:list` only is withdrawn.** `includeData=true` works with `execution:list` alone, so the option limited routes, not data, and was misleading. Open decision 8, every list-only branch of the stop rule, checks 0b, 1 and 17, the key table and this changelog are cleaned. The CEO's ruling closes Sean's earlier open question. The data guard is status-only default reads, never `includeData` without `redactExecutionData=true`, and the redaction canary.
- **R43 baseline for a new draft.** For a new draft built from the engineer's reviewed file, the baseline is that file at the git commit stated on the card, not an empty workflow: bindings equal to the file's pass, anything else is "review", and the operator sends the file's bindings unchanged (never adds, changes or strips one). A new draft described only in words has an empty baseline. Stated in R43, `definition-of-done.md` Part C, the runbook (step 4, "Draft inventory") and the operator's SOUL draft. The manager checks the before file against the repository itself.
- **Decided: open decision 2.** Sean chose the admin-account key on 2026-12-12 and accepted that the six Custom scopes are the only boundary. Reversing it means a dedicated member user (the fallback of open decision 1). Moved to "Decided" in the README and `live-draft-flow.md`.
- **The key can request unredacted execution data.** The 2.49.7 source checks `execution:reveal` against the user behind the key, not the key's scopes, so `redactExecutionData=false` would be accepted. That is why the operator never sends it and the redaction canary exists.
- **Inventory script (`draft_inventory.py`, `check_workflow_json.py`, tests).** Sort and Merge are off the inert allow-list (Code and SQL Query modes); the other ten entries were audited against the 2.49.7 source; a URL the parser cannot read the way Node's would is "unparsed host, review" (and a URL with userinfo is flagged); expressions are counted per node; the manager's L5 rescan of a pyramid also scans the Markdown inventory; tests run with `-W error::DeprecationWarning`. The inventory schema is `draft-inventory/2`: an inventory made by an older script does not match a regenerated one, and the operator regenerates it.
- **Wording.** Cleanup works in zsh and bash with an empty directory and cannot expand to `/*`; the runbook's "cannot see" line adds `typeVersion`, node-level flags and `connections`; a found create is content-checked; the terminal's `curl` is named as an outbound channel (the boundary is the card instruction and the absence of web tools); `before.json` gets the personal-data pointer step; the checks' list calls are described as reading one item's metadata; bare "settings" is qualified throughout.

## 1.3.0 (combined fix round on the `n8n-operator` reviews: CTO delta, security delta, reviewer)

Applies the third round of reviews. Nothing is relaxed; the engineer stays git-only.

- **The draft inventory is a script.** `n8n-workflow-engineering` `scripts/draft_inventory.py` (with tests) replaces the `jq` program and every regex or manual classifier text. It is fail-closed: a short allow-list of inert node types, every other known node type "can act externally, review", unknown types "unclassified, review"; hosts as `scheme://host[:port]` only, an expression is "dynamic host, review" and never counted as zero; the claim is "every host the script can see; expressions flagged". The operator runs it on the export built from the **read-back**, never on its own request body; the inventory goes through the secret scanner; the manager regenerates it with `--compare` and returns the card on any mismatch. Review point R43 and `definition-of-done.md` C9 follow. Any credential binding difference fails R43: the operator never changes a binding.
- **Post-install checks.** Every expected status re-derived from the 2.49.7 source (table with the reason per check in the runbook). Corrections: check 6 (`POST .../run`) answers **405** at 2.49.7, not 404 (a known path with another method is answered by the router; a 404 also shows the route is absent and is recorded); check 18 is the internal route `/rest/api-keys`, run with the **full path** (the helper adds no prefix), expected **401** (403 also passes), and the text says how little it proves; check 1 asserts set equality with the six; check 12's second condition is in the stop rule; check 17 plants a canary and proves redaction by a count-only grep (0 hits) without opening the response. The stop rule (identical in the README and the runbook) separates a result that shows the key can do what it must not (delete the key) from a wrong path, version or object (fix and re-run).
- **`GET /discover`.** Per card it stays advisory when it does not answer (404 or nothing), and is fail-closed when it answers (a missing `data.scopes` array is a stop). At install it is required, because the 2.49.7 source carries the route.
- **Failed writes.** After a 5xx or a timeout on a write: read back first; a landed write is a success and the stale-draft check is never run against it; a create is found by exact name and marker; a create is retried only with the same `Idempotency-Key` (supported on `POST /workflows` at 2.49.7, not on `PUT`); a 409 on a create means a request with that key is still running.
- **Working files.** One `mktemp -d` directory per card under `umask 077`, removed whole on every exit path the agent controls; the first step of the next card sweeps leftovers by prefix; nothing more is claimed.
- **Wording.** "Instance settings" (never touched) and "the workflow settings field" (sent unchanged from the GET) are kept apart everywhere; what a copy and a new draft may carry in the settings field is stated. "The key is kept out of command arguments" replaces "no process list shows the key"; same-user processes can still read the environment and the `.env` (accepted residual). The operator never changes a credential binding, full stop. `execution:list` only is Sean's choice with checks 0b, 1 and 17 named as skipped or changed, never the default (withdrawn in 1.4.0: the key is exactly the six scopes).
- **Toolsets.** The operator gets no web, browser, computer-use or messaging tools; its n8n documentation is the bundled skill; a card that needs more is returned for the researcher. A CEO install step (`profile.yaml` cannot carry it), recorded in the install note.

Exceptions granted: none.

## 1.2.0 (fix round on the `n8n-operator` reviews)

Applies the CTO and security reviews of 1.1.0. Nothing in 1.1.0 is relaxed; the engineer stays git-only.

- **Draft inventory.** Every operator draft carries an inventory (exposure-capable nodes, outbound hosts, credential bindings, the diff against the published version), generated with `jq`. `definition-of-done.md` Part C gets C9; the manager checks it against the new review point R43 before anything goes to Sean; the report to Sean says "manual runs execute the draft; review the inventory first".
- **The key never appears in a command line.** `printf ... | curl -K -`; test by inspection with a dummy value; https-only base URL (`secrets-rule.md`, `live-api-runbook.md`, `live-draft-flow.md`). Raw responses are written under `umask 077` and deleted on every exit path.
- **Post-install checks.** One stop rule, identical in the README and the runbook, with each check's exact expected status (check 6 answered 404 on 2.49.7 in this version; 1.3.0 corrects it to 405); every check acts on a throwaway object or an id proven not to exist; a key-safe way to run them; the install note records the results, including "redaction verified" and "settings round trip proven", and both reach the operator's cards (intake item O4).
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
| **Open decisions for Sean (from the `n8n-operator` work; the numbers are the profile README's).** (1) Member role, ownership and sharing: moot under the admin-account key, kept as the fallback: (a) transfer workflows to a dedicated user (not for credentialed workflows), (b) sharing or team projects (paid plans only; check Plan & usage), (c) the operator works on copies (any plan; the current default). (2) *Decided on 2026-12-12 (see 1.4.0), no longer open:* the key under Sean's admin account and the six scopes as the only boundary. (3) Confirm copy-first as the default for published workflows. Not numbered in the README (setup step 2 there): the final scope list on the live scope picker, and key expiry (90 days, reminder at day 75, never "no expiry"). (7) Personal data read through the model provider and kept in session history or memory: not blocking; ask the `security-engineer` and the `clo` after the merge, and keep executions status-only until answered. (8) *Withdrawn (see 1.4.0):* the `execution:list`-only option; the key is the six scopes | Sean (7: Sean, `security-engineer`, `clo`) | Before the first operator card (7: after the merge) |
| **Open (README question 4): read access of the `n8n-operator` to the workflow repository.** Not decided; today it needs none. If wanted: a read-only service account, a token no other profile can read, and a `security-engineer` view first | Sean, `security-engineer` | When a card needs the repository's current file and the engineer cannot supply it |
| **Open (README question 5): can the instance restrict the operator's toolsets**, or is a guard wrapper for the API calls wanted? The operator gets **no web, browser, computer-use or messaging tools** (decided: a page-fetching tool is an outbound channel from everything it reads, and its environment holds an admin-account key). Toolsets are set per installed profile (`profile.yaml` carries no tool settings): the CEO restricts them at install and records it in the install note (README, step 1); whether the instance can enforce the restriction is the open question. A guard wrapper (allow-list of method and path, `publishIfActive=false` forced, no `redactExecutionData=false`) is hygiene but not enforcement while every profile runs as one macOS user and the key sits in a file they can all read; the real fix is a key holder the other profiles cannot read. Today the boundary is the key's scopes plus instruction | `cto` | Before relying on the operator for more than drafts |
| **Verify live once** (README question 6; post-install, on throwaway objects): changes to a published workflow's settings field and `staticData` take effect without the activate scope; a write leaves the whole settings field unchanged; redacted execution reads return no payload (a canary count of 0, and the field paths of the `jq` whitelist); the key is refused on `/rest/api-keys` with 401; `POST .../run` answers 404 or 405 at 2.49.7; an admin key gets 404 for an unknown workflow and execution id; `GET /discover`, the `limit` maximum, the `Idempotency-Key` header and `Retry-After` behave as the 2.49.7 source says (all four are present in that source); `N8N_*` reach the operator's terminal | `ceo` | Post-install checks |
| Re-run the post-install checks after every n8n upgrade; never re-issue or widen the key without Sean | `ceo`, Sean | Each upgrade |
| The `clo`'s open questions for n8n, for Sean and for a lawyer (`n8n-workflow-engineering`, `references/licensing-and-client-work.md`, "Open questions") | Sean, `clo` | Before the first client build |
| **Scanner layer not yet implemented: pre-push range scan.** Spec item 0.2 in `n8n-workflow-engineering` `references/credentials-and-secrets.md` (a hook that scans every added blob in `<remote-ref>..<local-ref>`, so a secret added in one commit and removed in the next is still caught). Only `templates/pre-commit` ships | `cto` (with `security-engineer`) | Before relying on the scanner as more than a local convenience; Sean should know before adding the token |
| **Scanner layer not yet implemented: commit-message and branch-name scan.** Spec item SC-FILE-MSG, same file. The scanner reads files and staged content, not messages or branch names | `cto` (with `security-engineer`) | As above |
| **Scanner layer not yet implemented: GitLab CI job on every merge request pipeline.** Spec item 0.3, same file. This is the only enforced layer against `--no-verify`; until it exists, hooks are a local convenience and the manager's review of the range is the second check. Also decide whether the plan allows GitLab push rules (UNVERIFIED) | `cto` (with `security-engineer`) | As above |
