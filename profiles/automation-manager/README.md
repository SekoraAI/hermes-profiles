# Automation Manager: Hermes Profile

Team lead of the Automation team. It takes in an automation request, checks it is ready to build, decides the platform, hands the build to a platform specialist on a self-contained card, reviews the specialist's merge request against the team's standards, and reports one result. It owns the team's standards, intake, triage, review and quality gate for **any** automation platform. It does not build workflows itself.

## What This Profile Provides

- **Intake:** every request is checked against the intake checklist (goal, trigger, systems, data classes, credentials, environments, failure handling, volumes, acceptance test, tenant) before a card is created.
- **Triage:** size and risk classes, when to split, when to return a card, and when to escalate to the CTO, CLO or security engineer.
- **Platform choice:** decided on the card, with the reason. A platform with no specialist goes to the CTO.
- **Review:** every specialist merge request is reviewed against the merge request checklist, on the real diff and head commit.
- **Quality gate:** work is reported done only when the definition of done is met. Done means reviewed and ready for Sean to merge, with the untested items listed. It never means merged or run live.
- **One honest report:** verdict, what was verified, what is untested, what Sean must do.

It does not merge or approve merge requests. Sean merges.

## Installation

From a clone of this repository, on a Hermes instance (see [`INSTALL.md`](../../INSTALL.md) for options):

```bash
scripts/install_profiles.sh install --only automation-manager
scripts/install_profiles.sh check --only automation-manager
```

The profile carries no model, credentials or tool settings; the instance supplies them. It assigns Kanban cards, so run it on a strong model (see "Managers" in `INSTALL.md`; the n8n engineer's cards depend on its intake being right).

## Quick Start

Send the profile a card, or a request that names the outcome:

> "Automate the weekly invoice reminder: every Monday 08:00, send Sean a list of invoices more than 14 days overdue from the accounting system. It must alert Sean if it fails. The repository is the company workflow repository."

The profile will:

1. Run the intake checklist and ask you in one message for what is missing (credentials by name, time zone, who is alerted, acceptance test).
2. Size and classify the request, and choose the platform with a reason.
3. Create a self-contained card for the platform specialist.
4. Wait, then review the merge request against the checklist.
5. Report: verdict, the merge request and head commit it reviewed, what was verified, what is untested and who runs it, and what Sean must do.

For client work, the root card must carry the tenant `client-<slug>`. The profile stops on a client request without it.

## Team

| Profile | Role |
|---|---|
| `automation-manager` | This profile: standards, intake, triage, review, quality gate |
| [`n8n-engineer`](../n8n-engineer/README.md) | Builds and changes n8n workflows, git-only |

More platform specialists will join under the manager. The standards stay the same when they do.

## Skill Dependencies

| Skill | Provides |
|---|---|
| `org-workflow` | How work is taken, handed on and reported in the org (the manager loop) |
| `artifact-pyramids` | Progressive disclosure output format |
| `automation-team-standards` | The team's standards: intake checklist, triage, definition of done, merge request review checklist, secrets rule, naming and versioning, repository access, client tenant rule |

## Output Format

Artifact pyramid. The response is the absolute path to `00-index.md`. L1 gives the verdict, the merge request and head commit reviewed, what was verified, what is untested, what Sean must do, open questions and every child card with its state.
