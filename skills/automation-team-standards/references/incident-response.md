# Incident Response: A Secret Reaches a Commit, a Merge Request or a Card

The principle: **the fix for an exposed secret is rotation. Removing it from history is hygiene.** Rotate first, clean up second, and do not let cleaning delay rotating. Written for agents; contains no values.

## 0. First five minutes (anyone who finds it)

1. **Stop.** Do not push, do not open or update a merge request, do not run a tool in a mode that prints values, do not paste the value anywhere, and do not "just check" with the issuer.
2. **Record only this**: file, JSON pointer or line, what kind of secret, which credential or system it belongs to, which commit (SHA), whether the commit left the machine. No value, no prefix, no suffix.
3. **Return the card** to the manager. A specialist that finds it does nothing else.
4. **Manager, same turn**: complete its own card with a summary starting `SECURITY INCIDENT: <kind> in <system>`, and open a card for `security-engineer` with the record from step 2. The manager may not assign cards to `cto`: the summary of its own card reaches whoever sent the work (normally the CTO). The manager has no human channel (only the CEO has one), so the CEO relays to Sean. Do not wait for the review to finish.
5. **Time targets** (set by Sean; suggestions): Sean told within 15 minutes of detection in working hours; high-scope credentials (GitLab tokens, cloud keys, an n8n API key, anything that writes or moves money) rotated within the hour; the rest the same working day.

## 1. Classify

| Class | Where the value is | Exposed to |
|---|---|---|
| **A** | Local commit or staged, never pushed | This Mac: every Hermes profile (one macOS user), local backups |
| **B** | Pushed branch, open merge request, its description or comments, a CI log | Everyone with access to the project, the host itself, e-mail notifications, runners, anything that clones |
| **C** | Merged to the default branch | As B, plus every clone and every deploy that follows |
| **D** | A card, comment, pyramid, memory, chat message, shared-drive file | Everything that reads that store: the company memory is recalled by every profile; a shared-drive file is visible to all members and keeps version history |
| **E** | Any of the above and it is a client's credential or client data | The client's rules and contract apply (section 5) |

A secret that was displayed in a tool result (for example by `git diff` or a search) is also class D: it sits in that profile's session database and may be written into the finished-card text.

## 2. Rotation (all classes except an unpushed commit that never appeared anywhere else)

| Step | Who | Detail |
|---|---|---|
| 1. Revoke or disable at the issuer | **Sean** (or the system's owner; for a client, the client through Sean) | Revoke first, then issue a replacement. Do not wait for the replacement if the old one has broad scope |
| 2. Issue the replacement | The owner | The new value goes straight into the target system's credential store or the profile's `.env` by the person who owns it (`read -s`, never through chat, a card or an agent). **Replace** the `GITLAB_TOKEN=` line; do not append a second one (the helper reads the first) |
| 3. Check the exposure window | `security-engineer`, with the owner | From the commit time to the revocation: what the issuer's logs show for that key. Result: "used only by us" or "unexplained use", with times |
| 4. Replace in the work | The specialist, on a new card | Only if the credential name or id changed; work references credentials by name or id |
| 5. Record | `security-engineer` | A short incident note: what, when, class, who rotated, window, follow-ups. No value |

If the credential is a profile's own `GITLAB_TOKEN`: revoke it in the service account's access tokens, review the project's recent pushes, branches and merge requests made with it, issue a new one with the same scopes and an expiry, replace the `.env` line, repeat the verification in the profile's README.

## 3. Cleaning, by class

**A. Committed locally, not pushed.** After recording the finding, drop the unpushed commits (`git reset` to the parent), delete the file or value, expire the reflog and run `git gc --prune=now` in that clone. The report is the evidence; the commit is not. Then check class D (where else the value went). If the value appeared nowhere else and the clone is not synced, rotation is optional; ask `security-engineer` when in doubt, and rotate if the credential came from a real system and was displayed in tool output.

**B. Pushed to a branch or a merge request.**
- Rotate. Always.
- Close the merge request (do not merge) and delete the branch. The commit stays reachable through the merge request refs and its SHA until the host garbage-collects, and the MR's diff versions keep it.
- Do **not** force-push a cleaned history over the same branch and carry on: old versions and the SHA remain. Start a new branch from the default branch and a new merge request with the cleaned change.
- Delete (do not edit) comments that contain the value; replace a description and treat the older version as exposed. E-mail notifications already carried it.
- A CI log that printed it: Sean deletes the job log or pipeline.
- Optional hygiene by Sean: the host's blob-removal maintenance, or a request to the host's support. Never a substitute for rotation. UNVERIFIED which refs it removes: check the current host UI.

**C. Merged to the default branch.** Rotate and follow B. A history rewrite of the default branch is **Sean's decision**. Policy: rewrite only when the value cannot be rotated, or personal or client data that must be erased is in the history (with `clo` consulted). Otherwise leave history alone, remove the value in a follow-up commit and rely on rotation. A rewrite needs the branch unprotected temporarily, a force push, every clone deleted and re-cloned and open merge requests rebased, and it does not remove forks, mirrors, caches or other clones. Also find out what the merge triggered: if an instance imported the workflow with the value, the instance is another place to rotate.

**D. Card, comment, pyramid, memory, shared-drive file, chat.**

| Where | Do |
|---|---|
| Kanban card or comment | Rotate. Ask `ceo` to have the text removed or redacted: it creates the card (through `orchestrator`) for `platform-engineer`, naming the card and field, never the value. The instance operator may do it directly. The specialist cannot edit the board |
| Pyramid or any file in the shared work directory | Replace the file with a redacted one **and delete the old versions** in the drive's version history; tell Sean the file location |
| Memory | Ask `ceo` to have the item deleted (a card through `orchestrator` for `platform-engineer`, naming where it is, never the value), or the operator who administers memory. A finished card is stored too; a card text that carried the value needs the same request. Memory is recalled by every profile |
| Session transcript | Sits in the profile's own database. Note it in the incident record; rotation is the control |
| Chat message | The workspace owner removes it; rotate anyway |

## 4. Who is told, and what each does

| Who | Told when | Does |
|---|---|---|
| **Sean** | Always, first, through the CEO's human channel | Revokes and reissues. Decides on history rewrite, blob removal, a client notice. He alone merges and alone holds the issuer accounts |
| **automation-manager** | By the finder, same turn | Opens a card for `security-engineer` only (the incident reaches the CTO through the summary of its own card); puts the incident first in its report; stops reviewing that work until Sean acknowledges rotation |
| **security-engineer** | Card from the manager | Scope and window analysis, the incident note, the scanner gap (section 6) |
| **cto** | The `SECURITY INCIDENT` summary of the manager's completed card, when the CTO sent the work (otherwise whoever sent it passes it on) | Aware that a team standard failed; owns the follow-up on the scanner and the standards |
| **ceo** | Via the card | Relays to the owner's human channel; creates the card (through `orchestrator`) for `platform-engineer` to make the memory and board removals |
| **clo** | Only if personal data, client data or a client credential is involved | Decides on notification duties; for personal data the notification clock is short (often 72 hours from awareness) and the legal decision is not the team's |
| **The client** | Only through Sean, and only for class E | Told by Sean what was exposed, what was rotated and the window. The client rotates their own credentials |

## 5. Client credentials and client data (class E)

- The card must carry the client's `client-<slug>` tenant. If the finding is on an ordinary card, that is a second incident (client data on a card without the tenant): treat it like a committed secret.
- The client's credential is the client's to rotate. Sean tells the client. The details of the exposure stay on the client's card, never on an ordinary one and never in a pyramid in the shared drive.
- Do not use the exposed credential to "see what it can do".

## 6. After the incident

1. **Why did the scanner and the review miss it?** `security-engineer` finds the missing rule or case and sends it to the scanner's author as a requirement, with a test built at run time.
2. Check the other files from the same source (the same export may hold other values).
3. If it came from the process (a real export imported as "sample data"), fix the card template or the intake item that allowed it.
4. The manager's report keeps "incident" visible until Sean says it is closed. A merge request is never reported ready while an incident on it is open.
5. The lesson, without the value, is stored by `security-engineer`.

## 7. The live-access key (the n8n API key of `n8n-operator`)

The key sits in `~/.hermes/profiles/n8n-operator/.env`, which every profile on the shared Mac can read. It belongs to Sean's own admin account, limited by six scopes (`live-draft-flow.md`). Treat any sign that it left that file as class D. The key's label alternates `hermes-n8n-operator-a` and `hermes-n8n-operator-b`, so during a rotation the old and the new key never share a name.

| Step | Who | Detail |
|---|---|---|
| 1. Revoke | **Sean**, at once, before anything else | Instance settings, n8n API: delete the **one** key that is in use. Name it by its label (`-a` or `-b`) and its expiry date, because after a rotation two keys exist for a short time. His login is not affected. Do not wait for the review to finish |
| 2. Find what it did | Sean, with `security-engineer` | The workflow list sorted by last-updated time over the exposure window (workflow history on a non-Enterprise instance keeps 24 hours only). Look for changes not explained by an operator card. Workflows are drafts, but changes to the workflow settings field and `staticData` on a published workflow are live (`live-draft-flow.md`): check those first. Also look at new workflows (an inactive draft can carry an HTTP Request or Code node). Executions read with the key may have exposed personal data: tell the `clo` if so |
| 3. Replace | Sean | Create a new key (Custom, six scopes, 90 days) with the **other** label, write it with the hidden-input command in the profile README, and run the presence check. Never through a card or chat |
| 4. Repeat the checks | `platform-engineer`, on a card `ceo` creates through `orchestrator`, with the owner supervising | The post-install checks in `n8n-workflow-engineering`, `references/live-api-runbook.md`, recorded in the install note before the next operator card |
| 5. Clean the trail | As section 3, class D | A key that reached a card, comment, pyramid, memory or shared-drive file |

Signs the key may be exposed: the value appears in any tool output, card, pyramid or commit; the key shows up in a process listing or a command line; an API response shows a header the operator should not see; the operator reports a scope outside the six in the `GET /discover` answer. The operator stops and returns the card; it does not investigate with the key.

**Monthly check (Sean, with the engineer's monthly check of the other `.env` files).** The edit marker is written by the operator itself, so a stolen key leaves none. Once a month, open the instance's workflow list sorted by last change and look for workflows updated since the last check that carry no `[hermes-n8n-operator <card> <date>]` marker at the start of the description and no card Sean knows of, and for changes to the workflow settings field on published workflows. Anything unexplained is treated as an exposure: steps 1 to 3 above.
