# Ruleset guide: requiring the agent review checks

This guide describes the repository ruleset that makes the three agent reviews a condition for merging into the default branch. It is documentation only: nothing in this repository creates or changes a ruleset. Set up the Apps first ([`operator-guide.md`](operator-guide.md)) and run the smoke test there before turning the rule on.

## The rule

Add one `required_status_checks` rule to the ruleset that protects the default branch, and keep its other rules. Each required check is **pinned to its own App** by `integration_id` (the App id):

```json
{
  "type": "required_status_checks",
  "parameters": {
    "strict_required_status_checks_policy": false,
    "do_not_enforce_on_create": false,
    "required_status_checks": [
      { "context": "agent-review/reviewer", "integration_id": <reviewer App id> },
      { "context": "agent-review/security", "integration_id": <security App id> },
      { "context": "agent-review/cto",      "integration_id": <cto App id> }
    ]
  }
}
```

Apply it by updating the existing ruleset through the API (`gh api --method PUT repos/<owner>/<repo>/rulesets/<ruleset id> --input <file>`, where the file holds the ruleset's current rules plus this one), or in the ruleset editor. The editor offers only checks that reported in the last 7 days, so run the smoke test first; the API takes the name and `integration_id` directly.

## Decisions the rule depends on

1. **Pin every check to its own App, never "any source".** A check name is not an identity: without the pin, any App with checks write access, a workflow with `checks: write`, or a commit status with the same context satisfies the rule. Three Apps exist so that the pin can tell the roles apart. A profile with the wrong role posts under a name its App is not pinned for, and the rule ignores that check.
2. **Do not require the path-filtered `Profile Checks` workflow** until its `paths:` filter is removed. The workflow runs on pull requests only when certain paths change; it does not run for a PR that touches only `LICENSE`, `CONTRIBUTING.md` or `INSTALL.md`, and a required check that never reports blocks the merge for ever. Docs-only PRs are exactly such PRs. Remove the filter (or add an always-running gate job) first, then require it.
3. **The checks are the gate, not App reviews.** Keep the `pull_request` rule's required approvals as they are (0 today). The review Apps post reviews for people to read; whether an App approval would count toward required approvals is to be confirmed in the smoke test, and the gate does not rely on it.
4. **Strict mode ("require branches to be up to date") off.** With it on, every merge into the default branch invalidates the three reviews of every open PR (a new sha after the update needs three new review cards). With it off, a reviewed head can merge onto a newer default branch, and the push run of `Profile Checks` on the default branch is the backstop.
5. **Break-glass bypass for the repository admin only.** If an App is suspended, a key is lost or the Checks API is down, nothing can merge. Add the repository admin role as the ruleset's only bypass actor, with bypass mode "for pull requests only" so each use leaves a record on the PR. Never add the App that authors PRs, a review App or a team as a bypass actor. Use the bypass only when a merge cannot wait, and say why on the PR.

## How the rule behaves

- **A check belongs to a sha.** A push gives the PR a new head without any `agent-review/*` run, so the merge is blocked until three new reviews land on it.
- **Docs-only PRs need no path conditions.** The `security` and `cto` roles post a success check "not required: docs-only" on a PR that changes only the four top-level docs, and `reviewer` always reviews, so all three checks always exist. The full rule is in [`SKILL.md`](../SKILL.md), section "Docs-only fast path".
- **Default branch only.** Target the ruleset with these checks at the default branch only: the docs-only path refuses any other base, and the reviews are not designed for PRs into other branches.
- **Draft first.** Reviews run on the draft PR once the build and fix work is done; the PR is marked ready only after all required reviews pass, and the owner merges. Nothing merges automatically.

## Before turning it on

1. The three Apps exist, are installed on this repository only, and their keys and `.env` lines are in place ([`operator-guide.md`](operator-guide.md)).
2. The smoke test has passed, including its "verify" items.
3. The bypass actor is set.
4. Open PRs will need reviews at their current heads once the rule is active.

## Rollout order in this repository

The PR that adds this skill (#6) merges first. The PR that adds the draft-until-done rule to `org-workflow` (#8) then merges the default branch into its branch, regenerates the skill copies (`python3 scripts/sync_skill_copies.py`), takes the higher `org-workflow` version, and is reviewed at its new head.
