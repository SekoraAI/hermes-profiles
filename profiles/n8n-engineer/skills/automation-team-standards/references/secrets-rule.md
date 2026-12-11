# Secrets Rule

**Credentials are referenced by id or name, never by value. No token, key, password, pinned data or customer data is ever written into a committed file, a card, a comment, a merge request, a pyramid or a memory.**

## What counts

| Is a secret | Is not a secret |
|---|---|
| API keys, access tokens, bearer tokens, passwords, private keys | The name or id a platform uses for a credential ("Billing API credential", an internal credential id) |
| Webhook URLs that carry a secret in the path or query | A webhook path that is only a route and is protected elsewhere (say so in the docs) |
| Connection strings with a user and password | Host names and ports of Sekora's own services, when the repository already lists them |
| Signing secrets, encryption keys, client secrets, refresh tokens | A statement that a credential exists, who holds it, and what it may do |
| The `GITLAB_TOKEN` of any profile | |

## What must not be committed even though it is not a password

- **Pinned data, sample payloads, execution output, test fixtures** that came from a real system. They hold real names, emails, ids and sometimes tokens. Use invented placeholder data, clearly fake.
- **Exports from a live system** without reading them first. Exports can include credential values, instance URLs and real data. If an export is the only source, strip it and report what was removed.
- **Client data of any kind** in a Sekora repository or a card without the client's tenant (`client-tenant-rule.md`).
- Local files: `.env`, key files, editor or tool state, downloaded exports. Check `git status` before every `git add`, and add files by explicit path.

## Where credentials live

- In the target platform's own credential store, referenced from the work by name or id.
- In a profile's own `.env` for tooling that profile uses (for example `GITLAB_TOKEN`), put there by the person who owns it. Never ask for the value in chat or on a card; never print it.
- Never in a repository, a card, a comment, a pyramid or a memory.

When a card needs a credential the specialist does not have, the specialist writes down the name and the permission needed, and goes on with a placeholder reference. It does not ask for the value.

## Check before every commit

1. `git status` and `git diff --cached`: read every added line.
2. Search the staged diff for key shapes and words: `token`, `secret`, `password`, `api_key`, `apikey`, `bearer`, `authorization`, `BEGIN PRIVATE KEY`, long random strings, URLs with `user:pass@`, `hooks.` or webhook URLs with long paths.
3. Search for pinned or sample data fields if the platform stores them in the exported file.
4. If the platform skill has a pre-commit check (n8n: see `n8n-workflow-engineering`), run it too. It adds platform-specific checks; it does not replace this list.
5. Say in the merge request that the check ran, and what it covered.

A clean search is not proof of absence. If a file is unreadable to you, such as a large export, say so.

## If a secret was committed

| Where it is | Do |
|---|---|
| Staged or committed locally, **not pushed** | Stop. Do not push. Return the card to the manager, and put the incident first in the "for Sean" part of the pyramid. Do not rewrite history unless the manager says to: leave the evidence |
| **Pushed**, on a branch or in a merge request | Stop. Return the card to the manager at once, with the incident first in the "for Sean" part of the pyramid. The credential is treated as exposed: **Sean rotates it**, whatever happens to the commit. Removing it from history does not make it safe |
| Found in someone else's commit, in a card, a comment, a pyramid or a memory | Same: stop and return the card to the manager |

The manager tells Sean in its own report, first line, and raises the incident with `security-engineer`. In every case: do not paste the secret into any report. Say which file and line, what kind of secret, and which credential to rotate. The manager asks `security-engineer` about scope and follow-up (`triage.md`).

## Pre-commit check

The platform skill owns the exact pre-commit check, because what an exported file contains depends on the platform. This standard requires that one exists and is run; the specialist uses it on every commit.
