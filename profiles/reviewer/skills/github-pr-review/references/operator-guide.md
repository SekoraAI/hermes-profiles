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
  | Pull requests | Read and write | read the PR, list and post reviews |
  | Checks | Read and write | list, create and complete the `agent-review/<role>` run |
  | Contents | Read | the docs-only path compares `<base sha>...<head sha>` |
  | Metadata | Read | mandatory; the default branch |

  Nothing else: no organisation or account permissions, no administration, no workflows. The helper also asks GitHub for a token with only `contents: read`, `pull_requests: write` and `checks: write`, so a wider grant would not be used; keep the grant narrow anyway. After changing permissions later, the owner must accept the new permissions on the installation, or calls fail with HTTP 403.

Record each App's **App ID** (on the App's settings page). App ids are public: every check run shows its App.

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
   - **The role comes only from this file.** An environment variable `GITHUB_REVIEW_ROLE` is ignored by the helper, so the process environment cannot turn one profile into another role. For the other three names an environment variable overrides the file; do not set them in the environment of a shared gateway.
   - Never commit the key or these values, and never set `GITHUB_API_URL` (it is for the offline tests and accepts only a loopback host).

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

## Smoke test (before the ruleset is turned on)

On a throwaway PR in the repository, as each role:

1. `--start`, then a final `--verdict pass`: one run per role, `success`.
2. `--start` twice, then the final post: still one run per role.
3. A full post whose check call fails (for example, temporarily remove Checks write from the App), then `--check-only` with the same verdict: one review, one check.
4. `--verdict changes`, then `--verdict pass` on the same sha: note what the PR shows as the App's review state, and which run the merge box uses.
5. A docs-only PR (only `README.md`) as `security` and `cto`: success, "not required"; as `reviewer`: refused.
6. A PR touching `README.md` and another file with `--docs-only`: refused, exit 3.
7. A push after the reviews: the new sha has no `agent-review/*` runs.

**Verify in the smoke test:**

- **App approvals do not count toward required approvals.** With the `pull_request` rule's required approvals above 0 in a test ruleset, an `--approve` from a review App must not satisfy it. If it does, stop using `--approve` until the ruleset is adjusted.
- Whether a later `pass` (a `COMMENT` review) clears an earlier `REQUEST_CHANGES` from the same App, or the PR keeps showing "changes requested" (item 4).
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

A returned or exit-5 review card goes back to its manager, who reports it to the owner rather than retrying silently.
