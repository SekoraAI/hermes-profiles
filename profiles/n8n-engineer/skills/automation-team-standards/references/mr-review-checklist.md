# Merge Request Review Checklist

The manager runs this on every merge request from a specialist, against the actual diff and the files in the branch, not the description. The specialist runs the same list on its own work before opening the request.

The manager's verdict is written in its pyramid and reported to Sean. It does not click Approve or Merge in the repository host: no agent in this team merges or approves. Sean merges.

## Before reading the diff

- [ ] The card passed intake (`intake-checklist.md`) and the tenant matches the data classes
- [ ] You have the merge request URL, the branch and the head commit. Review that commit, and say which one in the verdict
- [ ] The repository's README, AGENTS and CONTRIBUTING were read by the specialist and you know what they require

## The checklist

| # | Area | Check | Fail when |
|---|---|---|---|
| 1 | **Scope** | The diff does what the card asks and nothing else | Unrelated files changed, reformatting noise hides the real change, a card item is missing |
| 2 | **Secrets** | No credential value, token, key, password, webhook secret or connection string in any file, any commit of the branch, or the MR text | Any. Stop the review and go to `secrets-rule.md` |
| 3 | **Data** | No pinned or sample data, execution output, export or file that came from real people or a client | Any. Client data in a Sekora repository is a stop (`client-tenant-rule.md`) |
| 4 | **Credentials** | Credentials are referenced by name or id only, and each one is listed in the docs with who holds it | A credential is used but not listed, or the reference differs between environments without a note |
| 5 | **Naming** | Branch, files, workflow names, commits and MR title follow `naming-versioning.md` and the repository's conventions | Names break the convention, or collide with an existing one |
| 6 | **Error handling** | Each failure named on the card has a path: what happens to data in flight, who is alerted, how | Failures are swallowed, alerts go nowhere, or the failure path was never described |
| 7 | **Idempotency** | A repeated trigger or a re-run does not duplicate, double-send or corrupt | A re-run would repeat a side effect and nothing guards it, or the risk is not stated |
| 8 | **Retries and limits** | Retries exist where the target tolerates them, with a bound; rate limits and volumes from the card are respected | Unbounded retries, retries on non-repeatable actions, no pacing against a stated limit |
| 9 | **Rollback** | The MR says how to return to the previous behaviour, and it is possible | No rollback, or rollback needs data that will be gone |
| 10 | **Documentation** | The repository documents what it does, trigger, systems, credentials by name, failure behaviour, rollback; a changelog entry and version bump where the repository keeps them | Behaviour is only in the MR text, which is not part of the repository |
| 11 | **Untested items** | Everything not run is listed, with what a live run must check and who runs it. Offline validation output is reported as it was | Anything claimed as tested that could not have been; the list is empty on a change that has a live side |
| 12 | **Risk class** | The depth matches the triage class; High risk has the `security-engineer` and `clo` input on record | Missing for the class |
| 13 | **Platform specifics** | The platform skill's own review points hold (for n8n, the list in `n8n-workflow-engineering`) | Any failing |
| 14 | **History** | Small, readable commits; no merge of the default branch into the feature branch unless the repository asks for it; nothing force-pushed over reviewed work | Unreadable history, or review comments are lost |

## Verdicts

| Verdict | When | What happens |
|---|---|---|
| **Ready for Sean** | All rows pass; any remaining notes are minor and listed | Manager meets Part B of `definition-of-done.md`, then reports |
| **Changes needed** | One or more rows fail and the specialist can fix them | A card back to the specialist listing each finding as file, line or row, what is wrong, and what passing looks like |
| **Stop** | Row 2 or 3 fails, or the work cannot be reviewed safely | Nothing is pushed or merged. Follow `secrets-rule.md` or `client-tenant-rule.md`; tell Sean |
| **Escalate** | The same finding failed on two rounds, or the answer needs a decision outside the team | `cto`, `clo` or `security-engineer` per `triage.md` |

## Writing the findings

One finding per line, each with: the row number, where (file and line or node name), what is wrong, what would pass. "Improve error handling" is not a finding. "Row 6: the Send step in `<file>` has no failure path, and the card requires an alert to Sean on failure; add one" is.
