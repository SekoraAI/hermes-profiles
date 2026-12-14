# Naming and Versioning

**The repository's own conventions come first.** Read its README, AGENTS and CONTRIBUTING. Use the defaults below only where the repository is silent, and do not invent a directory layout: where files go is the repository's decision. If the repository says nothing about where a new file belongs, return the card to the manager with the question in `needs` before creating it.

## Names

| Thing | Default | Example |
|---|---|---|
| Files and directories | lowercase, words joined by hyphens, no spaces, a stable extension | `daily-lead-summary.json` |
| Automation or workflow name (the display name) | `<Domain>: <what it does>`, sentence case, no version or date in the name | `Leads: send daily summary` |
| Name of a helper or sub-automation | Same pattern with the word `Helper` or the caller named after the domain | `Leads: format summary (helper)` |
| Step or node names inside an automation | Verb and object, in plain words, unique inside the automation | `Fetch new leads`, `Notify Sean on failure` |
| Credentials | Named for the system and the purpose, never the person, the value, a client or an instance (credential names, node names and tags also appear in exports; the platform scanner checks them) | `crm-read`, `mail-send-alerts` |
| Environment variables, parameters | The repository's convention; otherwise `UPPER_SNAKE_CASE` | `LEAD_SUMMARY_HOUR` |

A name never contains a secret, a client's personal data or a client's real company name unless the repository is that client's.

## Branches

`<type>/<card-id>-<short-slug>` where type is `feat`, `fix`, `docs`, `chore` or `refactor`.

Example: `feat/t_<card-id>-daily-lead-summary`

One card, one branch, one merge request. Start from a fresh copy of the default branch.

## Commits

Short imperative subject of at most 72 characters, a type prefix, the subject names the automation changed, and a body that says why.

```
feat(daily-lead-summary): add failure alert to Sean

The card requires an alert when the morning send fails. The alert
uses the shared alert credential and runs on the error path only.

Card: t_<card-id>
```

- Types: `feat` (new behaviour), `fix` (wrong behaviour corrected), `docs`, `chore` (tooling, housekeeping), `refactor` (no behaviour change).
- Breaking changes: add `BREAKING CHANGE:` in the body and a major version bump (below).
- One logical change per commit; do not mix a rename with a behaviour change.
- Add files by explicit path. Never `git add -A` or `git add .`.

## Merge request

Title: the first commit's subject, or one line in the same form.

Description template:

```
## What and why
<one paragraph; the card id and the goal>

## Changes
- <automation or file>: <what changed>

## Failure handling
<what happens on error, who is alerted, retries, idempotency>

## Credentials
<names or ids only, with who holds each; none if none>

## Validation done offline
<what was run, with the result as it was>

## Untested (needs a live run)
- <item>: <what to check>, <who runs it>

## Rollback
<how to return to the previous behaviour>

## For Sean
<decisions, access, rotation, or merge notes; "nothing" if none>
```

## Versioning

Version each automation, or each package where the repository ships packages, with semantic versioning: `MAJOR.MINOR.PATCH`.

| Bump | When |
|---|---|
| **MAJOR** | A caller or consumer would break: trigger or input shape changes, output shape changes, an automation is removed or renamed, a credential or target system is replaced |
| **MINOR** | New capability that keeps existing callers working: new optional input, new output field, a new step that adds behaviour |
| **PATCH** | Fix or internal change with the same inputs and outputs |

- Record the version where the repository records it (a field, a file, a tag). If it has no convention and a version is useful, propose one in the merge request description rather than inventing a layout. For n8n, where versions live and how to keep auto-changing export fields (`versionId`, timestamps) out of diffs is in `n8n-workflow-engineering` `references/workflow-json-format.md`.
- The version bump size is a decision in the card. If it is not, the specialist proposes and the manager confirms in review.
- A change that touches more than one automation bumps each one by its own change.

## Changelog

Where the repository keeps a changelog, add one entry per merge request, newest first, in Keep a Changelog style:

```
## [1.2.0] - 2026-12-10
### Added
- Failure alert to Sean when the morning send fails (card t_<card-id>).
### Changed
- Send time is read from LEAD_SUMMARY_HOUR instead of fixed.
### Fixed
- Empty days no longer send a blank message.
```

Use `Added`, `Changed`, `Fixed`, `Removed`, `Security`. Write for the person who runs it, not for the person who built it. Never put secrets, client names or data in an entry.
