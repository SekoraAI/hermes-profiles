# Merge Request Review Checklist

The manager runs this on every merge request from a specialist, against the actual diff and the files in the branch, not the description. It reads the pushed head commit and every commit in the range from its own read-only repository access (`repo-access.md`), never the specialist's token, and runs the platform scanner itself before reading the diff (`secrets-rule.md`). The specialist runs the same list on its own work before opening the request.

The manager's verdict is written in its pyramid and reported to Sean. It does not click Approve or Merge in the repository host: no agent in this team merges or approves. Sean merges.

## Before reading the diff

- [ ] The card passed intake (`intake-checklist.md`) and the tenant matches the data classes
- [ ] You have the merge request URL, the branch and the head commit. Review that commit, and say which one in the verdict
- [ ] The merge request's draft state is what it should be (a `Draft:` title and the `⛔ Not ready to merge` first body line while work is left). If Sean marked it ready early, convert it back with `glab mr update <iid> --draft` and comment why (`org-workflow`, `artifacts.md`, "Code changes"). A reviewer never converts it to ready
- [ ] The repository's README, AGENTS and CONTRIBUTING were read by the specialist and you know what they require

## The checklist

| # | Area | Check | Fail when |
|---|---|---|---|
| 1 | **Scope** | The diff does what the card asks and nothing else | Unrelated files changed, reformatting noise hides the real change, a card item is missing |
| 2 | **Secrets** | No credential value, token, key, password, webhook secret or connection string in any file, any commit of the branch, or the MR text | Any. Stop the review and go to `incident-response.md` |
| 3 | **Data** | No pinned or sample data, execution output, export or file that came from real people or a client | Any. Client data in a Sekora repository is a stop (`client-tenant-rule.md`) |
| 4 | **Credentials** | Credentials are referenced by name or id only, and each one is listed in the docs with who holds it | A credential is used but not listed, or the reference differs between environments without a note |
| 5 | **Naming** | Branch, files, workflow names, commits and MR title follow `naming-versioning.md` and the repository's conventions | Names break the convention, or collide with an existing one |
| 6 | **Error handling** | Each failure named on the card has a path: what happens to data in flight, who is alerted, how | Failures are swallowed, alerts go nowhere, or the failure path was never described |
| 7 | **Idempotency** | A repeated trigger or a re-run does not duplicate, double-send or corrupt | A re-run would repeat a side effect and nothing guards it, or the risk is not stated |
| 8 | **Retries and limits** | Retries exist where the target tolerates them, with a bound; rate limits and volumes from the card are respected | Unbounded retries, retries on non-repeatable actions, no pacing against a stated limit |
| 9 | **Rollback** | The MR says how to return to the previous behaviour, and it is possible | No rollback, or rollback needs data that will be gone |
| 10 | **Documentation** | The repository documents what it does, trigger, systems, credentials by name, failure behaviour, rollback; a changelog entry and version bump where the repository keeps them | Behaviour is only in the MR text, which is not part of the repository |
| 11 | **Untested items** | Everything not run is listed, with what a live run must check and who runs it. Offline validation output is reported as it was | Anything claimed as tested that could not have been; the list is empty on a change that has a live side |
| 12 | **Risk class** | The depth matches the triage class; High risk has the `security-engineer` and `clo` input on record before the build and the `security-engineer` pass on the final diff recorded before the verdict | Missing for the class |
| 13 | **Platform specifics** | The platform skill's own review points hold: load its `references/review-points.md` (for n8n, in `n8n-workflow-engineering`) and re-run the commands in it; say in the verdict which you ran | Any failing; or the review points were not available and the row was skipped (then the verdict is not "Ready for Sean") |
| 14 | **History** | Small, readable commits; no merge of the default branch into the feature branch unless the repository asks for it; nothing force-pushed over reviewed work | Unreadable history, or review comments are lost |
| 15 | **Pipeline and controls** | A change to CI configuration, scripts, hook configuration, the scanner or its allow-list is called out in the verdict for Sean, whatever the card said. No unprotected CI variable holds a platform credential | A control changed and not called out; the MR does what the card did not ask |
| 16 | **Operator export** | When the card names a sanitised export from the `n8n-operator` as the source: the export is not a repository file (it has no `id`, `tags` or `meta`), so the merge request merges its five keys (`name`, `nodes`, `connections`, `settings`, `description`) into the repository's file and keeps the repository's own `id` and other keys per its format. The five-key hash of the file in the merge request (`jq -S -c '{name,nodes,connections,settings,description}' <file> \| shasum -a 256`) equals the export's apart from edits the card asks for; the staging marker is not in the committed file; the manager has re-run the scanner on the file itself; the merge request says the source is an operator export, shows the diff against the repository's current file, and the engineer made no instance call to check it | The five-key hash differs from the export without a stated reason; the marker or a payload is committed; the repository's `id` was dropped; the engineer contacted the instance; the source is not stated |

## Verdicts

| Verdict | When | What happens |
|---|---|---|
| **Ready for Sean** | All rows pass; any remaining notes are minor and listed | Manager meets Part B of `definition-of-done.md`, then reports |
| **Changes needed** | One or more rows fail and the specialist can fix them | A card back to the specialist listing each finding as file, line or row, what is wrong, and what passing looks like |
| **Stop** | Row 2 or 3 fails, or the work cannot be reviewed safely | Nothing is pushed or merged. Follow `incident-response.md` or `client-tenant-rule.md`; tell Sean |
| **Escalate** | The same finding failed on two rounds, or the answer needs a decision outside the team | `cto`, `clo` or `security-engineer` per `triage.md` |

## Writing the findings

One finding per line, each with: the row number, where (file and line or node name), what is wrong, what would pass. "Improve error handling" is not a finding. "Row 6: the Send step in `<file>` has no failure path, and the card requires an alert to Sean on failure; add one" is.
