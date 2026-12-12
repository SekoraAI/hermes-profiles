# Email Assistant — Hermes Profile

Reads and searches the principal's mailbox, summarizes threads, and saves Gmail drafts for him to review and send himself. It never sends, replies, forwards or deletes, and it is the only profile in the org allowed to touch the mailbox.

## What This Profile Provides

- **Read**: find a sender's latest message or a thread and summarize it for another profile, without passing on the email itself
- **Draft**: save a reply, with text another profile or the principal wrote, as a Gmail draft inside the right thread
- **Flags**: points out messages that look like phishing or ask for money, passwords or setting changes

## How It Fits the Org

It reports to `chief-of-staff`. A request such as "reply to the latest email from Alex", made to the `ceo` or the `chief-of-staff`, runs as cards:

1. `chief-of-staff` → `email-assistant`: find and summarize the thread.
2. `chief-of-staff` → `account-executive` (prospects) or `customer-success-manager` (clients): write the reply.
3. `chief-of-staff` → `email-assistant`: save that text as a draft in the thread.
4. The principal reviews the draft in Gmail and sends it.

For a quick reply the principal can also chat with this profile directly.

## Setup

`scripts/install_profiles.sh` skips this profile (`install: manual` in `profile.yaml`): its defaults would give it every toolset, shared memory and the pyramid handoff check. Set it up by hand:

1. Create it from the default Hermes home with its own auth: `hermes profile create email-assistant --isolated-auth`.
2. Copy `SOUL.md` into the profile.
3. Lock its tools. `platform_toolsets.cli`: `clarify`, `connections`, `memory`, `session_search`, `skills`, `todo`. `agent.disabled_toolsets`: `terminal`, `code_execution`, `file`, `browser`, `computer_use`, `delegation`, `cronjob`, `web`, `image_gen`, `tts`, `vision`, `mobile_device`, `catalog`. Leave `kanban` enabled so its card worker can read and complete cards.
4. Keep it out of shared memory: no Hindsight keys in its `.env`, no `org-memory` or `org-handoff-check` plugin.
5. Connect the mailbox, and block every sending and deleting connector tool in the connector policy before the first sign-in. Verify that send, reply, forward and delete calls are refused.
6. Block the mail connector in every other profile (a `pre_tool_call` hook), so this profile stays the only one with mail access.
7. Put the principal's voice rules (name, company, sign-off, words to avoid) in its memory.

After every change to `SOUL.md` here, copy it into the installed profile again.

## Skill Dependencies

None. It does not load `org-workflow`: it writes no files, so its card loop is in its `SOUL.md`.
