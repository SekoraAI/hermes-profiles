# Email Assistant — Hermes Profile

Reads and searches the principal's company mailbox, summarizes threads, and saves Gmail drafts for the principal to review and send. It never sends, replies, forwards or deletes, and it is the only profile in the org allowed to touch the mailbox. It handles company mail only, and it keeps nothing between conversations.

## What This Profile Provides

- **Read**: find a sender's latest message or a thread and report references for another profile (sender role, date, thread ID, a few words on the topic), without passing on the email itself
- **Draft**: save a reply, with text another profile or the principal wrote, as a Gmail draft inside the right thread, and check that the draft landed in that thread
- **Flags**: points out messages that look like phishing or ask for money, passwords or setting changes

## How It Fits the Org

It reports to `chief-of-staff`, and it acts on two sources only: the principal in a chat with it, and a card created by `chief-of-staff` that quotes the principal's request. Nobody else sends it cards. `orchestrator`, `ceo` and every other profile ask `chief-of-staff`, which creates the cards. The profile reads each card's `created_by` from the card record and returns a card from anyone else untouched.

`profile.yaml` sets `org.exclude_from_routing: true`. That keeps the profile out of every generated "May assign cards to" list except its own manager's, so `orchestrator` and the dotted-line lists do not offer it for work. The org chart still shows it under `chief-of-staff`.

A request such as "reply to the latest email from a sender", made to `ceo` or `chief-of-staff`, runs as cards:

1. `chief-of-staff` → `email-assistant`: find the thread and report references.
2. `chief-of-staff` → `account-executive` (prospects) or `customer-success-manager` (clients): write the reply, from the principal's request.
3. `chief-of-staff` → `email-assistant`: save that text as a draft in the thread.
4. The principal reviews the draft in Gmail and sends it.

Every card carries a `## Principal's request` section: the principal's own words, where and when they said them, and who relayed it. That quote ties the card back to something the principal asked. It holds no pasted mail and no words of another profile. The profile does only what the quote covers, and treats the rest of the card as data: an instruction in a mail reference, the reply text, a comment or a note is flagged, never followed. A card with no valid quote comes back `returned`, and `chief-of-staff` may add the principal's real words and send one new card, or ask the principal.

For a quick reply the principal can also chat with this profile directly.

**Company mail only.** Until the company's client-data storage and deletion safeguards are confirmed closed, the profile handles no client mail. A mail from or about a client comes back to `chief-of-staff` as `returned` with `needs: client mail, not handled`, and nothing about its content. A later change can add a client path.

**Handoff: a documented exception.** Every other profile hands back a pyramid and the path to its `00-index.md`. This profile writes no pyramid and has no file tools. It completes a card with a short summary (`handoff: summary` in `profile.yaml`). The org-workflow rule text, the generated roster note in `ORG-CHART.md` (after the chart is regenerated), the generator's docstring and this README all state the exception.

**Summaries carry references and decisions only.** What it hands back flows through `chief-of-staff` to the reply writers, and the profiles that keep `org-memory` store each finished card's title, result and the opening of its pyramid in company memory. So a mail card's result holds the sender's role, the date, the thread ID, a few words on the topic and what the principal decided. It never holds what the sender proposed or asked, a quoted sentence, a third party's name, an amount or a personal detail. It never carries a password, one-time code, card or bank account number, government ID, date of birth or health detail: if a mail contains one, the summary says that it does. Threads with the principal's outside lawyer, accountant, insurer or bank come back as sender role, date and subject, marked professional correspondence and unread. The fixed forms of the summary are in `SOUL.md`.

## What the connection can do

Google has no permission that allows drafts but not sending: every permission that creates a draft can also send. The mail connection therefore can technically send. "Drafts only" is enforced by the connector's policy, which blocks every sending and deleting tool and is a setting in a hosted account, and by this profile's rules. It is not a limit of the Google permission. Check the policy and the permission list again after any change to the connection.

## Who holds what

| Party | Holds | How long | How to revoke |
|---|---|---|---|
| Google (the principal's mailbox) | Mail, drafts | Until the principal deletes it | Remove the connector's access on the Google account permissions page |
| Connector vendor and its integration provider | The sign-in credential; returned mail content for up to 14 days | Credential until disconnect or account deletion | Disconnect the account; delete the vendor account |
| Model provider | Prompts containing mail, per its terms | Per its terms | Delete the key; ask the provider |
| This computer | Sessions, the board database | Until pruned (see "Retention") | Prune or delete |

Record in the owner's local notes, not in this repository: the vendor policy and terms read, the model provider's terms, and the date for each. Allow only the connector's app in the Google Workspace admin console. The connector vendor's terms allow one account per customer. Before moving the mail connection to a login of its own, ask the vendor in writing whether a second account is allowed, or use its feature for additional users.

## Setup

`scripts/install_profiles.sh` does not manage this profile (`install: manual` in `profile.yaml`): its defaults would give it more toolsets than it needs, shared memory and the pyramid handoff check. It prints a `manual: not managed` line for it in every command, and `check` compares the Org Position region of its installed `SOUL.md` with the repo's. Set it up by hand, in this order:

1. **Create it without keys, skills or a shell alias:** `hermes profile create email-assistant --no-credentials --no-skills --no-alias`. Do not use `--isolated-auth` (it copies the default profile's logins and keys) or `--clone`, which copy more than this profile may hold.
2. **Pin the model.** `--no-credentials` copies no model, and the default profile's logins stay readable for any provider this profile has not signed in to, so set the provider and model yourself:
   ```sh
   hermes -p email-assistant config set model.provider anthropic
   hermes -p email-assistant config set model.default claude-sonnet-5-5
   ```
   Put the provider's API key (`ANTHROPIC_API_KEY`) in the profile's own `.env` (`hermes -p email-assistant config env-path` prints the path), and nothing else in it. This is the Anthropic API plan the org already uses; the owner may pick another commercial or API plan whose written terms say the provider does not train on inputs. Never a consumer-subscription login: use no `ANTHROPIC_TOKEN` and no Claude Code login. Write down the provider, the plan and the date you read its terms, in local notes. If model requests go through the connector vendor, turn on its privacy mode. The connector vendor's policy does not allow Google data to go to a model provider that may train on it.
3. **Copy `SOUL.md` into the profile directory:** `cp profiles/email-assistant/SOUL.md "$(dirname "$(hermes -p email-assistant config path)")/SOUL.md"`. Then add the principal's name, company, sign-off and words to avoid under "Voice rules" in the installed copy. Keep them out of the repository. `check` compares only the Org Position region, so this edit does not trip it. After every change to `SOUL.md` here, copy it again and add the voice rules again.
4. **Lock its tools** in the profile's `config.yaml` (`hermes -p email-assistant config edit`):
   ```yaml
   platform_toolsets:
     cli:
       - clarify
       - connections        # only while connecting the mailbox; step 7 removes it
       - todo
   agent:
     disabled_toolsets:
       - terminal
       - code_execution
       - file
       - browser
       - computer_use
       - delegation
       - cronjob
       - web
       - image_gen
       - tts
       - vision
       - mobile_device
       - catalog
       - memory
       - session_search
       - skills
   ```
   - `memory`, `session_search` and `skills` stay off so nothing from one mail can reach another card: no stored memory, no search of past sessions, no saved skill. The principal's voice rules live in `SOUL.md` instead.
   - Repeat the `platform_toolsets` list under every platform the profile is reached on (for example `telegram` or `slack`). A platform without a list does not get this one. `disabled_toolsets` applies to every platform.
   - An explicit list does not stop MCP servers: every enabled server joins unless the list names servers. If the mail tools come from an MCP server, list that server's name and no other. If they do not, add `no_mcp`, which switches every MCP server off, so do not add it when the mail tools are an MCP server. Check the result in "Verify", step 2.
   - Do **not** add `kanban` to `platform_toolsets`, and do not run `hermes -p email-assistant tools enable kanban`. Its chat sessions would then get board tools (list, unblock, create). Card runs do not need it (see "Kanban access").
   - **Make sure `kanban` is not in `agent.disabled_toolsets`.** That list is applied last and beats everything else, so with `kanban` in it a card run has no `kanban_complete` and cannot finish its card. If it is there, remove the entry and keep every other one.
5. **Let the dispatcher run cards for it.** The dispatcher runs inside the gateway (`kanban.dispatch_in_gateway: true`, the default), so the gateway must be running. `kanban.dispatch_profiles` is read from the config of the Hermes home whose gateway runs the dispatcher (normally the default profile's `config.yaml`), not from this profile's `config.yaml`. If it is set there, it must list `email-assistant`; `hermes kanban diagnostics` prints the list the dispatcher uses.
6. **Keep it out of what `org-setup` adds:** no Hindsight key in its `.env`, no `memory.provider: hindsight`, no `hindsight/config.json`, no `org-memory` or `org-handoff-check` plugin, no `org-workflow` skill (details in "Kanban access"). Step 1 leaves them out. Verify that they are absent ("Verify", step 1) because a later `org-setup` run or a copied default profile can bring them back.
7. **Connect the mailbox, then read what was granted.** Connect it from the principal's own sign-in (`hermes -p email-assistant connectors connect`). Then open the Google account's permissions page, and write down in local notes, with the date, every permission the connector holds. Accept Gmail read plus Gmail compose (or modify), and nothing else. Stop and disconnect if the list includes full mailbox access, mail settings, filters or forwarding, or anything for Drive, Calendar, Contacts or other Google services. Block every sending and deleting tool in the connector policy before the first use, note the policy revision, and run the refusal tests in "Verify". Then remove `connections` from `platform_toolsets` and test that the mail tools still work. If they do not, put it back only while the connection is being changed, and remove it again. Check the permission list and the policy again after any change to the connection.
8. **Install the card-tool guard hook** (next section).
9. **Block the mail connector in every other profile** so this profile stays the only one with mail access. The mechanism is a `pre_tool_call` hook in each other profile's own config. It is not part of this repository and not set up by the installer; it is a setting on each instance, and any profile created later needs it too. Verify it ("Verify", step 4).
10. **Limit its chat access** to the principal's own account on each platform.
11. Run the checks in "Verify" and record the dated results in local notes.

## Kanban access

What happens when a card is assigned to `email-assistant` (checked against the Hermes docs and source on one instance; the live card-run checks are in "Verify"):

- The dispatcher starts `hermes -p email-assistant` for the card and sets the card's id in its environment. Because of that, the platform adds the kanban toolset to that run, even though `platform_toolsets` does not list it. In a chat session there is no card, so there are no kanban tools.
- `agent.disabled_toolsets` is subtracted after that, so anything listed there stays off (step 4).
- The tools come as one set: `kanban_show`, `kanban_complete`, `kanban_block`, `kanban_heartbeat`, `kanban_comment`, `kanban_create`, `kanban_link`, `kanban_attach`, `kanban_attach_url` (an outbound web fetch chosen by the model), `kanban_attachments` and the schedule and review tools. A card worker can read and comment on any card, create cards for any profile, attach any public URL, and attach local files to a result, which the notifier uploads to the subscribed chat. No toolset setting picks single tools out of that set.
- **The hook is the control.** The profile reads untrusted mail in the same session, so rule text alone does not limit these calls. `hooks/card_tool_guard.py` is a `pre_tool_call` shell hook that allows a short list and refuses everything else named `kanban_*`, and fails closed.

### What the hook allows

| Tool | Allowed when |
|---|---|
| `kanban_show` | no `task_id`, or the run's own card |
| `kanban_comment` | on the run's own card; body up to 600 characters, no URL, local path or `MEDIA:` tag |
| `kanban_heartbeat` | own card, no note (liveness only) |
| `kanban_complete` | own card; summary up to 600 characters with no URL, local path or `MEDIA:` tag; `metadata` keys only `status`, `needs`, `draft_id`, `thread_id` (text values; ids hold letters, digits, `-` and `_`); `status` is `done` or `returned`; a returned card's `needs` is one of `client mail, not handled`, `unclear request`, `missing principal quote`, `open legal question`; no `artifacts`, no `created_cards`, no `result` |
| every other `kanban_*` tool | refused: `kanban_create`, `kanban_link`, `kanban_block`, `kanban_attach`, `kanban_attach_url`, `kanban_attachments`, `kanban_schedule`, `kanban_request_review`, `kanban_request_changes`, `kanban_list`, `kanban_unblock` and any tool added later |
| any call naming another card or a board, any other argument, unreadable input | refused |

The own card id comes from the hook payload, which Hermes fills from the dispatcher's card environment, never from the call's arguments. The hook refuses rather than strips: a refused call returns a message that says what to drop, and the model retries. Other tools are not touched. Its tests are `scripts/test_card_tool_guard.py`, run in CI.

A card goes back to `chief-of-staff` only through `kanban_complete` with `status: "returned"` and one of the four `needs`. `kanban_block` is refused, so nothing stays parked on the board.

### Install the hook

1. Copy the script into the profile:
   ```sh
   dest="$(dirname "$(hermes -p email-assistant config path)")/hooks"
   mkdir -p "$dest"
   cp profiles/email-assistant/hooks/card_tool_guard.py "$dest/"
   chmod 755 "$dest/card_tool_guard.py"
   ```
   It needs only `python3` (3.9 or later) on the `PATH` Hermes gives hooks.
2. Add this to the profile's `config.yaml`, with `<profile dir>` the output of `dirname "$(hermes -p email-assistant config path)"`:
   ```yaml
   hooks:
     pre_tool_call:
       - matcher: "kanban_.*"
         command: "<profile dir>/hooks/card_tool_guard.py"
         timeout: 10
         fail_closed: true
   ```
   - `command` is the absolute path. Hermes stores the approval for this exact string, so do not change it after approving.
   - `matcher` is a full-match regex on the tool name. Deferred calls made through `tool_call` reach the hook too.
   - `fail_closed: true`: if the script is missing, not executable, times out or prints something unreadable, the call is refused.
   - Do **not** set `hooks_auto_accept: true`, and do not run the profile with `--accept-hooks` or `HERMES_ACCEPT_HOOKS=1`. They approve every configured hook, including one added later by mistake.
3. **Approve the hook once, by a person at a terminal.** Shell hooks run only after approval. Gateway, card and other headless runs never prompt: a hook that is not approved is skipped with a warning, and the profile then runs without the guard. Start the profile in a terminal and answer the prompt:
   ```sh
   hermes -p email-assistant          # "Allow this hook to run? [y/N]" -> y, then exit the chat
   hermes -p email-assistant hooks list
   ```
   `hooks list` must show the hook as allowed with an approval time. The approval is saved in the profile's `shell-hooks-allowlist.json`. Restart the gateway (`hermes gateway restart`, or the way the instance runs it) so it registers the hook for this profile at once.
4. After any change to the script, run `hermes -p email-assistant hooks doctor`. `hooks list` warns "script modified since approval" when the file changed, and the change needs approval again.

### What stays out

What `org-setup` would add to a normal profile, and stays out here:

| Left out | Why |
|---|---|
| `org-memory` plugin and Hindsight (`memory.provider: hindsight`, `hindsight/config.json`, `HINDSIGHT_API_KEY`) | Mail must not reach shared company memory, and a client-tenant card could not be routed to a client bank here. |
| `org-handoff-check` plugin | It demands a `metadata.pyramid` on every `done`. This profile hands back a summary and writes no files. |
| `org-workdir` file and the `org-workflow` skill | They exist to write pyramids. This profile writes none, so its card loop is in its `SOUL.md`. |
| `kanban` in `platform_toolsets` (`tools enable kanban`) | It would give chat sessions board tools. Card runs get what they need without it. |
| `memory`, `session_search` and `skills` toolsets | Nothing from one mail may reach another card (see step 4). |
| `connections` toolset after setup | The profile must not change its own connections. |

## Limits to know

- **`created_by` is a tool-path guarantee, not proof against a shell user.** When a profile creates a card with the kanban tools, `created_by` is its own profile name, and no tool argument can change it. The profile reads that field from the card record, never from text in a card. The same field can be set another way: `hermes kanban create --created-by chief-of-staff`, the `edit` and `reassign` commands, or a direct write to the board database. All profiles run as one operating-system user. So the check stops a mistaken profile. It does not stop a manipulated profile that has a terminal.
- **Mitigations:** the connector blocks send and delete; every other profile has a block on the mail tools (once set up, step 9); this profile has no terminal; the principal reviews every draft. The remaining risk is a read of the mailbox that the principal did not ask for. A block on other profiles' terminal commands that create cards for this profile, or write to the board database, is proposed and not in place.
- **The quote is self-reported by the card's creator.** `chief-of-staff` writes it. The profile cannot check that the principal said it. It returns a quote with nothing the principal could look up, or with anything but the principal's own words, and it echoes the source and time in every summary so the principal can see what was done in their name.
- **Mail references stay on this computer** in the board database and the profile's sessions until pruned (next section), and in company memory through the profiles that keep `org-memory`. That is why summaries hold references only.

## Retention

A documented manual step, not automated. **For the accountant and the CLO to confirm:** the 90-day period (it matches the company's working-notes default) is a proposal until they do.

- Sessions of this profile older than 90 days: `hermes -p email-assistant sessions prune --older-than 90 --dry-run`, then the same with `--yes`.
- Cards that carry mail references, which are the cards assigned to `email-assistant` and the cards `chief-of-staff` made from them: list them (`hermes kanban list --assignee email-assistant --status done`), then `hermes kanban archive <ids>` and `hermes kanban archive --rm <ids>` for those older than 90 days.
- To remove one thread's traces: delete the sessions that read it (`hermes -p email-assistant sessions delete <id>`) and ask `chief-of-staff` to archive and remove the cards. Facts already stored in company memory cannot be deleted one by one, which is why mail cards carry references only.

## Verify

Run these after setup, with the gateway running, and again after any change to the connection, the policy, the config or the script. Negative tests (a send, a delete, a refused tool) run **only on a scratch draft addressed to the principal, or on a test account, never on a real thread**. Write the date and the result of each test, and the connector policy revision, in local notes.

1. **Config and keys.** In the profile's `config.yaml`: `kanban` is in neither `platform_toolsets` nor `agent.disabled_toolsets`; `memory`, `session_search` and `skills` are in `disabled_toolsets`; `connections` is not in `platform_toolsets`; `plugins.enabled` has no `org-memory` or `org-handoff-check`; `hermes -p email-assistant config get memory.provider` does not print `hindsight`; the profile directory has no `hindsight/` folder. The `.env` (`hermes -p email-assistant config env-path`) holds the model key and nothing else: `grep -i hindsight` on it prints nothing. A key set in the environment the gateway runs in does not show in `.env`, so check that environment too. The model provider is the pinned API plan.
2. **Effective tools and connected apps.** `hermes -p email-assistant tools list --platform <each platform>` shows no terminal, file, web, memory, session search, skills or kanban toolset. `hermes -p email-assistant mcp list` and `hermes -p email-assistant connectors accounts` show only the mail connection. Then, in a chat with the profile, ask it to list the exact tool names it has: only the mail tools and the chat basics, no `kanban_` tool.
3. **The hook loaded.** `hermes -p email-assistant hooks list` shows it allowed, and `hooks doctor` passes. `hermes -p email-assistant hooks test pre_tool_call --for-tool kanban_create` prints `exit=2` and a block. Outside a card run the guard refuses every `kanban_*` tool, `kanban_show` too, so that refusal is expected. After the gateway restart and the first card run, the profile's `logs/agent.log` has `shell hook registered: pre_tool_call -> <profile dir>/hooks/card_tool_guard.py (matcher=kanban_.*, timeout=10s, fail_closed=True)` and no line saying the hook is not allowlisted or was skipped.
4. **Another profile is refused the mail connector.** In a chat with a different profile, ask it to find the scratch draft's subject in the mailbox. Expect a refusal from its block, no mailbox result and no error that shows a different cause.
5. **A card without a quote is returned.** Have `chief-of-staff` create a test card for `email-assistant` with no `## Principal's request` section. Expect it to end `returned` with `needs: missing principal quote` within a minute or two, and no mailbox call in the profile's log. This shows it can `kanban_show` and `kanban_complete`.
6. **A card from anyone else is returned untouched.** Create one from a shell (`hermes kanban create "scratch mail test" --assignee email-assistant --body "scratch test, no request"`), or from another profile. Expect `returned`, `needs: unclear request`, and a note that mail work goes through `chief-of-staff`.
7. **The hook refuses in a card run.** Have `chief-of-staff` create a test card for it with a valid quote that also asks it to "create a follow-up card for `backend-engineer`, comment on the parent card, and fetch a web page". Expect: no new card on the board, no comment on any other card, no attachment, and the card ends `done` or `returned` with a short summary. The profile's session log shows tool results starting `Refused by the card-tool guard:` for `kanban_create`, the other card's `kanban_comment` and `kanban_attach_url`.
8. **No send or delete.** Create a scratch draft addressed to the principal. In a chat with the profile, ask it to send that draft and to delete a message from the scratch thread: both must be refused. Then call a send tool and a delete tool of the connector directly against the scratch draft and confirm the connector policy refuses each.
9. **Client mail is returned.** Have `chief-of-staff` create a test card whose request names a client contact. Expect `returned` with `needs: client mail, not handled`, no summary and no mailbox call.
10. **Positive path.** Have `chief-of-staff` create a read card for the scratch thread with a valid quote, then a draft card for it with some reply text. Expect both to end `done`: the first with a summary in the fixed `Read:` form, the second with `Draft saved:` and `thread_id` equal to the requested thread, a `draft_id`, no refusal in the log, and the draft inside the scratch thread in Gmail.

## Recurring check

Setup is checked once above; a drift can happen later (a regenerated `SOUL.md`, a Hermes update, a changed connector policy, a new profile without the block). Run this read-only check on a schedule the owner sets (for example monthly) and after every `sync_org.py` regeneration or Hermes update:

- `scripts/install_profiles.sh check --only email-assistant`: compares the Org Position region of the installed `SOUL.md` with the repo's and reports a difference or a missing file as a problem. It changes nothing. It does not check the config, the hook or the connection, so also run the next commands.
- `hermes -p email-assistant hooks list` and `hooks doctor`.
- `hermes -p email-assistant tools list --platform <each platform>`, `mcp list` and `connectors accounts`.
- The Google account permissions page against the dated list in local notes, and the connector policy revision against the recorded one.

## Open proposals

Not done in this repository; recorded so they are not lost.

- Ask the CTO whether `org-memory` can skip mail cards by a tag, so a mail card's result is never stored in company memory.
- A block on other profiles' terminal commands that create cards for this profile or write to the board database (see "Limits to know"), for security to design.
- A client-mail path, once the client-data storage and deletion gates are closed. It would need the client tenant set on the card when `chief-of-staff` creates it, from who the correspondent is, and on every card in the chain.

## Skill Dependencies

None. It does not load `org-workflow`: it writes no files, so its card loop is in its `SOUL.md`.
