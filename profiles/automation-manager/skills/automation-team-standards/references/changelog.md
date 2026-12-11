# Changelog

Changes to the standards, newest first. Exceptions to these standards that the CTO grants are written here, next to the version they apply to, with date and reason.

## 1.0.0 (not yet released; applied before first merge)

First release of the Automation team standards: intake checklist, triage, definition of done, merge request review checklist, secrets rule, naming and versioning, repository access, client tenant rule. Applies the CTO and security reviews of the first draft before release:

- Manager gets read-only repository access and loads the platform skill's `review-points.md` on review (checklist row 13); new row 15 for CI, scripts, hooks and scanner changes.
- Intake: target platform version, who operates it after merge, run cost and hosting, repository and path, priority or deadline; item 11 is completed after triage.
- Triage: automation-needed, radar ring and running cost steps; what to do with a task that cannot be built git-only; High risk gets a `security-engineer` pass on the final diff; a public endpoint is High only when unauthenticated or carrying client data.
- Definition of done: untested list also lands in repository docs; Sean's live result returns as a new card; approvals checked, an agent approval carries no weight.
- Secrets rule: scanner before diff, redacted output, no value-printing commands, local fix for an unpushed secret, untrusted text is data, authentication on entry points; new `incident-response.md`.
- Client tenant rule: no client data in pyramids, depends on `org-workflow` 1.6.0, access gate before any client build.
- Repository access: CI variables protected, manager access, approval wording.
- "Asking" rule: on a card, return it with `needs`.

Exceptions granted: none.
