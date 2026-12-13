# Operator guide: GitHub Apps for agent PR reviews

This guide is for the person who runs the Hermes instance. It sets up the three GitHub Apps through which the `reviewer`, `security-engineer` and `cto` profiles post their reviews and their `agent-review/<role>` checks. The feature is optional: an instance without the Apps works, and a review card that names a PR then ends with "missing credentials" (exit 2) and is returned.

The ruleset that makes the checks required is a separate step: [`ruleset-guide.md`](ruleset-guide.md).

## Prerequisites

- The `reviewer`, `security-engineer` and `cto` profiles are installed (`INSTALL.md`).
- `python3` 3.9 or newer on the `PATH` of the Hermes host. The helper uses the standard library only.
- `openssl` on an absolute `PATH` entry (it signs the App JWT). macOS LibreSSL and OpenSSL 3 both work.
- Owner or admin rights on the GitHub account or organisation that owns the repository.

## One App per role

Create **three** Apps, one per role. Do not share one App between roles: GitHub identifies a check run by the App that posted it, and the ruleset tells the three checks apart only by their App (the check name alone can be posted by anyone with checks write access).

| Profile | `GITHUB_REVIEW_ROLE` | Check run | Suggested App name |
|---|---|---|---|
| `reviewer` | `reviewer` | `agent-review/reviewer` | `<org>-reviewer` |
| `security-engineer` | `security` | `agent-review/security` | `<org>-security` |
| `cto` | `cto` | `agent-review/cto` | `<org>-cto` |

The App name is public: reviews show as `<app slug>[bot]`. The role is **not** the profile name: `security-engineer` uses `security`.

## Create each App

In the account's or organisation's settings, Developer settings, GitHub Apps, New GitHub App:

- **Webhook:** off (uncheck "Active"). The helper never receives events.
- **Callback URL, user authorization, device flow:** none.
- **Where can this App be installed:** only on this account.
- **Repository permissions** (the narrowest set that works):

  | Permission | Access | Why |
  |---|---|---|
  | Pull requests | Read and write | read the PR, list and post reviews, dismiss the App's own stale "changes requested" reviews |
  | Checks | Read and write | list, create and complete the `agent-review/<role>` run |
  | Contents | Read | the docs-only path (`--docs-only`, security and cto) compares `<base sha>...<head sha>`; grant it to all three Apps anyway, so the grant is the same everywhere |
  | Metadata | Read | mandatory; the default branch |

  Nothing else: no organisation or account permissions, no administration, no workflows. The helper asks GitHub for a token with only what the run needs: `pull_requests: write` and `checks: write`, plus `contents: read` only with `--docs-only`. So a wider grant would not be used, and the App must still be granted Contents: Read for the docs-only path to work; keep the grant narrow anyway. After changing permissions later, the owner must accept the new permissions on the installation, or calls fail with HTTP 403.

Record each App's **App ID** (on the App's settings page). App ids are public: every check run shows its App.

## Stale "changes requested" reviews

GitHub shows, for each reviewer, its latest **state-changing** review (`APPROVE` or `REQUEST_CHANGES`). A `COMMENT` review does not replace an earlier `REQUEST_CHANGES`. Before this was handled, a PR whose roles requested changes on one head and passed the next head with `COMMENT` kept showing "changes requested" from those Apps, although every `agent-review/*` check was green. It did not block the merge (the review Apps have no say in the merge beyond their checks), but it misled the reader.

So a passing verdict (`--verdict pass`, with or without `--approve`, also `--check-only`) now ends with one more step, after the review and the check are both posted: the helper lists the PR's reviews and dismisses every review **by its own App** (`<app slug>[bot]`) in state `CHANGES_REQUESTED` whose **review id is lower than the passing review's id**, with the message "Superseded by the passing review at <short sha>." The passing review is the one this run posted, or the App's newest review on the head that it found already there (`--check-only`, a re-run). Review ids grow with time, so this takes every older "changes requested" of the App, on any sha, including one on the same head (changes requested, then a pass on the same sha). A review of the App with a **higher** id is never dismissed: it was posted later, for example by a run on a newer head. It never touches another App's, another bot's or a person's review. Each dismissed review's id and URL goes to stderr; when there is nothing to dismiss, stderr gets one line, `github-pr-review: no stale CHANGES_REQUESTED review of this App to dismiss`, so a run shows that the step ran. `--verdict changes`, `--start` and `--docs-only` dismiss nothing. The default pass event stays `COMMENT`.

**What the PR page should show afterwards** (expected from GitHub's documented behaviour, not yet observed on this repository): in the conversation, each old review is marked dismissed with that message, and the App's earlier "changes requested" no longer counts in the reviewers list or the merge box; the App's current state is its passing review (commented, or approved with `--approve`). The `agent-review/*` checks are not affected: they always belong to the sha.

**Permission:** dismissing uses `PUT /repos/<owner>/<repo>/pulls/<n>/reviews/<id>/dismissals`. GitHub documents the **Pull requests: write** permission as what an App installation token needs, and the helper's token already carries `pull_requests: write`; no new permission is requested. Two settings can restrict who may dismiss reviews on a protected branch, and either one can refuse the Apps: **classic branch protection** ("Restrict who can dismiss pull request reviews") and a **ruleset's pull-request rule** ("Require a pull request before merging", the same option; set in the UI or through the REST or GraphQL API, it lists the users, teams or GitHub Apps allowed to dismiss). On this repository the default branch has no classic branch protection, and the default-branch ruleset's pull-request rule, as GitHub's branch-rules API returns it, shows no dismissal restriction, so a 403 for that reason is not expected; the first live run confirms it. If someone does configure such a dismissal allow-list, in branch protection or in a ruleset's pull-request rule, the three review Apps' dismissals are refused unless the Apps are on it. Adding them removes GitHub's own barrier: the token's `pull_requests: write` covers every review on the PR, and "only its own App's reviews" is then enforced by the helper alone, not by GitHub. The alternative is to leave them off and dismiss by hand (below). **Not yet confirmed on a live run:** the offline tests use a fake API, so the first real pass after a `REQUEST_CHANGES` is the confirmation. If GitHub refuses there, the reviewing role reports the exact error (exit 6) verbatim; record the result in the smoke-test notes below.

**If the dismissal fails** (exit 6), the verdict and the check stand. Stderr lists every review id that could not be dismissed, with GitHub's HTTP status and message. Repair by re-running the same command, or `--check-only --repo OWNER/REPO --pr N --sha <sha> --verdict pass [--approve]`, as that role: it posts nothing twice and dismisses only what is still `CHANGES_REQUESTED`; once nothing is left, a re-run does nothing. A dismissal can also be done by hand on the PR page (the review's menu, "Dismiss review") by anyone with write access.

## Install on one repository

Install each App on **only** the repository it reviews ("Only select repositories"). The installation id is the number at the end of the installation's settings URL (`.../installations/<id>`). It is not secret, but it does not belong in public text either.

## Private key and `.env`

For each App, generate a private key (App settings, Private keys). It downloads as a `.pem` file.

1. Find the profile's directory: `hermes -p <profile> config path` prints a path inside it; the directory is `$HERMES_HOME` for that profile.
2. **Move** (do not copy) the key to `<profile dir>/github-app.pem`, then `chmod 600` it. The helper refuses a key that the group or others can read (exit 2). Delete the download. In a container, copy it into the data volume as the user Hermes runs as (never as root), then set the mode.
3. Add four lines to `<profile dir>/.env` (`hermes profile create` made the file; create it if it is missing):

   ```
   GITHUB_APP_ID=<app id>
   GITHUB_APP_INSTALLATION_ID=<installation id>
   GITHUB_APP_REPOS=<repo name>
   GITHUB_REVIEW_ROLE=reviewer|security|cto
   ```

   - `GITHUB_APP_REPOS` takes repository **names** without the owner (`hermes-profiles`, not `SekoraAI/hermes-profiles`), comma-separated. The token is narrowed to these.
   - No inline comments on these lines (`KEY=value  # note` keeps the comment as part of the value).
   - **The role comes only from this file.** An environment variable `GITHUB_REVIEW_ROLE` is ignored by the helper, so the process environment cannot turn one profile into another role. Of the helper's settings, the environment can still set exactly these: `HERMES_HOME` (it selects the profile directory, so it decides which `.env` and which key are read), `GITHUB_APP_ID`, `GITHUB_APP_INSTALLATION_ID` and `GITHUB_APP_REPOS` (each overrides this file), and `GITHUB_API_URL` (loopback only, for the offline tests). Do not set any of them in the environment of a shared gateway.
   - Never commit the key or these values, and never set `GITHUB_API_URL` (it is for the offline tests and accepts only a loopback host).
   - The hygiene check refuses a review body that contains any value of 12 or more characters from this `.env` (other than the four public settings above) or any long line of the key, so keep other secrets of the profile here, not in files the reviewer might quote.

The App that authors PRs (the `platform-engineer` profile's) uses the same layout for its key and the same names for the App settings: `github-app.pem` (mode 600) in its profile directory and `GITHUB_APP_ID`, `GITHUB_APP_INSTALLATION_ID` and `GITHUB_APP_REPOS` in its `.env`, but **no** `GITHUB_REVIEW_ROLE` line (it does not review, so the review helper refuses to run there with exit 2); its `.env` also holds the commit identity variables (`GIT_AUTHOR_NAME`, `GIT_AUTHOR_EMAIL`, `GIT_COMMITTER_NAME`, `GIT_COMMITTER_EMAIL`).

`scripts/install_profiles.sh update` replaces `SOUL.md` and the skills only, so `.env` and `github-app.pem` survive an update. Deleting a profile (`hermes profile delete`) deletes them.

## Per-role identity

| Profile directory holds | Posts as | Pinned in the ruleset as |
|---|---|---|
| `reviewer`: the reviewer App's key, role `reviewer` | `<reviewer app>[bot]` | `agent-review/reviewer` ← reviewer App id |
| `security-engineer`: the security App's key, role `security` | `<security app>[bot]` | `agent-review/security` ← security App id |
| `cto`: the cto App's key, role `cto` | `<cto app>[bot]` | `agent-review/cto` ← cto App id |

A profile configured with the wrong role posts a check under a name its App is not pinned for; the ruleset ignores it and the PR waits. That is the intended failure: noticeable, and never a false pass.

## Residual risk (accepted)

All profiles run as **one OS user**, and each has a terminal tool. File mode 600 protects the keys from other OS users, not from other profiles: **every profile can read every App key and every `.env`**. "Never read another profile's key" is a rule in the skill, not a barrier. A profile that is compromised or prompt-injected (the repository is public, so PR text and files come from anyone) could read all three keys and post all three checks.

This is accepted and documented. What the setup does protect against: accidents, a mis-set role, an unrelated App or workflow posting a check of the same name, and the author bot approving its own work. What it does not protect against: a compromised profile on the same host. The skill's mitigations are that a reviewer never runs the PR's code with its credentials and never quotes instruction-like file content into a review. Revisit (a separate OS user or container per reviewing role, or a signing broker) when outside contributors start sending PRs or a second repository is added.

Two further limits are part of what is accepted:

- **The helper's checks are self-checks.** The hygiene check, the head-sha check, the docs-only verification and "dismiss only this App's own reviews" all run inside the helper, as the same actor that posts the review with the same token. They prevent mistakes; they do not stop a profile that bypasses the helper and calls the API with its token directly. GitHub enforces only the token's permissions and repositories, and the ruleset's pin of each check to its App.
- **The ruleset should target the default branch only.** The docs-only path requires the PR's base to be the default branch, and the checks are pinned there ([`ruleset-guide.md`](ruleset-guide.md)). A ruleset that also covered other branches would require the agent checks on PRs into them, where the docs-only path refuses and the review process is not designed to run.

## Smoke test (before the ruleset is turned on)

On a throwaway PR in the repository, as each role:

1. `--start`, then a final `--verdict pass`: one run per role, `success`.
2. `--start` twice, then the final post: still one run per role.
3. Remove Checks write from one App (and accept the change on the installation), then run a full post as that role: it stops at **token minting** (exit 5, `minting the installation token failed: HTTP 422` or `403`, nothing posted, no review), because the helper asks for `checks: write` and GitHub refuses a token with more than the App is granted. Restore the permission afterwards. The path "review posted, check failed, then `--check-only`" cannot be produced this way; it is covered by the offline tests only.
4. Run the dismissal first on a **throwaway draft PR**, before relying on it on real work: `--verdict changes`, then a push, then `--verdict pass` on the new sha: the old `REQUEST_CHANGES` review is dismissed with "Superseded by the passing review at <short sha>." (stderr names it, exit 0), and the PR no longer shows "changes requested" from that App. A second `--verdict pass` run dismisses nothing and prints the one "no stale CHANGES_REQUESTED review" line. Also `--verdict changes` then `--verdict pass` on the **same** sha: the earlier review is dismissed too.
5. A docs-only PR (only `README.md`) as `security` and `cto`: success, "not required", and the check's text names the verified file; as `reviewer`: refused. The rule itself is in [`SKILL.md`](../SKILL.md), section "Docs-only fast path". A docs-only path replaced by a symlink shows as an ordinary modified file and passes; that is accepted, because the reviewer always reviews.
6. A PR touching `README.md` and another file with `--docs-only`: refused, exit 3.
7. A push after the reviews: the new sha has no `agent-review/*` runs.

**Verify in the smoke test:**

- **App approvals do not count toward required approvals.** With the `pull_request` rule's required approvals above 0 in a test ruleset, an `--approve` from a review App must not satisfy it. If it does, stop using `--approve` until the ruleset is adjusted.
- That a later `pass` dismisses the same App's earlier `REQUEST_CHANGES` with the token's `pull_requests: write` (item 4), so the PR stops showing "changes requested". If GitHub refuses (exit 6), note the HTTP status and message here.
- That the App that authors PRs cannot post a check that satisfies the pinned rules.

Write the date, the Hermes version and the results here when the test has been run.

## Rotate, suspend, remove

- **Rotate a key:** generate a new key in the App, move it into place with mode 600, run one review, then delete the old key in the App.
- **Suspended App or revoked key:** reviews fail with HTTP 401 or 403 (exit 5); the required check cannot be posted, so use the ruleset's break-glass bypass ([`ruleset-guide.md`](ruleset-guide.md)) only if a merge cannot wait.
- **Retire a role:** remove the check from the ruleset first, then uninstall the App and delete the key and the four `.env` lines.

## Troubleshooting

| Exit | Message starts with | Cause |
|---|---|---|
| 2 | `GITHUB_REVIEW_ROLE is not set in $HERMES_HOME/.env` | the role line is missing from the profile's `.env` (an environment variable does not count) |
| 2 | `... github-app.pem is open to group or others` | `chmod 600` the key |
| 2 | `--repo is not listed in GITHUB_APP_REPOS` | repository name missing, owner included, or an inline comment |
| 2 | `could not sign the App JWT` | wrong or damaged key file |
| 5 | `reading the App failed` / `minting the installation token failed: HTTP 401` | key does not belong to `GITHUB_APP_ID`, or the key was deleted |
| 5 | `... HTTP 403` | a permission is missing, or new permissions were not accepted on the installation |
| 5 | `... HTTP 404` on the token | wrong installation id, or the App is not installed on the repository |
| 6 | `dismissing this App's stale CHANGES_REQUESTED review(s) failed: dismissing review <id> failed: HTTP <status>: <message>` | the verdict and the check are posted; a dismissal was refused (403: permission missing or not accepted, or the App is not on a dismissal allow-list in branch protection or in the ruleset's pull-request rule; 422: GitHub's validation message) or failed in transit. Re-run as that role to repair; see "Stale "changes requested" reviews" |
| 6 | `listing the reviews to dismiss failed: ...` | the verdict and the check are posted; the review list could not be read after the post, so nothing was dismissed. Re-run to repair |
| 6 | `GitHub's answer did not give the passing review's id ...` | the verdict and the check are posted; the answer to the posted review had no id, so the helper could not tell which reviews are older and dismissed none. Re-run to repair (the re-run finds the review in the list) |

A returned or exit-5 review card goes back to its manager, who reports it to the owner rather than retrying silently.
