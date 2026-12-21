# Installing the profiles into a Hermes instance

This guide lists what each profile adds to a Hermes instance and how to add all of them, or a chosen few, with `scripts/install_profiles.sh`. The installer also sets the instance up so the profiles work as one organization on the Kanban board ([Org workflow](#org-workflow)). It works the same for a native install and for Hermes in a container, because the script asks Hermes where its profiles live.

**Tested with:** on 2026-12-04, with the installer run under `dash`.

- Hermes Agent v0.23.6 on macOS, native install, in a separate empty Hermes home: `install` for all 42 profiles, `check`, `update`, `list`, `--dry-run`, `--only`, `--provider`/`--model`/`--base-url`, copying the model from the default profile, and `--with-credentials`.
- Hermes Agent v0.23.2 in the official Docker image: the container steps below, `list`, `--dry-run`, then `install`, `check` and a chat for one profile, with and without `--with-credentials`, on an instance whose model is a custom endpoint.

A chat was run for one profile only, and `--model-from` with a profile other than `default` was not run.

The org workflow was tested on 2026-12-05 with Hermes Agent v0.23.6 on macOS, in a separate empty Hermes home, with `ceo`, `cto`, `technical-architect` and `security-engineer` on `claude-haiku-5-5`. `org-setup` and `check` passed, and:

- **A card for the CTO:** the CTO split it into cards for technical-architect and security-engineer, waited on them, and combined their results. Every pyramid path in the handoffs still existed afterwards.
- **An unassigned card:** it went to the CEO. The CEO asked for the missing decisions with options and blocked the card with `needs_input`.
- **Human channels:** the plugin subscribed the CEO's human channel when the CEO claimed a card, before its worker ran.

On 2026-12-06 it was installed in the official Docker image, Hermes Agent v0.23.2, with all 42 profiles on `claude-haiku-4-5` (`install --with-credentials`; `check` reported 0 problems), and the dispatcher running in the gateway. A card for the CTO went through the whole loop in about 10 minutes: two child cards, link and dependency block, promotion when both were done, then a resumed CTO that completed with a combined result. That first run found two problems, fixed in `org-workflow` 1.2.0:

- The CTO wrote its combined pyramid in its scratch workspace, so only the `00-index.md` it passed in `artifacts` survived (Hermes copies those to `kanban/attachments/<card>/`). Each card now creates its output directory as its first command, writes only with absolute paths, and checks the pyramid before it reports.
- On a second run the CTO created its child cards with its own card in `parents`, which deadlocks: Hermes turned its dependency block into `needs_input`. The manager loop now forbids that, and says how to recover, since workers cannot unlink cards.

With 1.2.0 a third run (about 9 minutes) worked: correct links between cards, and all three pyramids complete in the work directory. But the CTO linked to its children's pyramids with relative paths one directory off, and no card set `metadata.status` or `metadata.pyramid`. A fourth run showed why instructions alone were not enough with `claude-haiku-4-5`: one profile skipped the check entirely, and its nested `metadata` turned into text inside `summary` (a malformed tool call). The children also named their directories `<root>_arch` and `<root>_sec`, because the card template asked the manager for an id that does not exist until the card is created.

1.4.0 enforces the handoff instead of asking for it. The `org-handoff-check` plugin refuses a `kanban_complete` without flat `metadata.status` and `metadata.pyramid`, with the pyramid outside `<work dir>/<root card id>/<own card id>/`, or with broken links, and the card template tells each child to use its own card id. In a fifth run (about 13 minutes) all three cards completed with `status` and `pyramid`, directories named by card id, clean summaries and no broken links. The plugin refused technical-architect's handoff three times; it fixed the problems and its fourth call passed the check.

Shared company memory was set up on 2026-12-06 and 2026-12-07 in the same Docker instance, with all 42 profiles recalling from one Hindsight bank (`org-setup --memory-bank <company bank> --memory-url ...`; `check` reported 0 problems). On a throwaway bank, a card's result was stored by the `org-memory` plugin, and a later card in another profile recalled it; the bank was then deleted. The real bank was not written to during testing. Rolling it out to 42 profiles in one run, and later in batches of 5, was followed by a host crash of the Docker Desktop VM; batches of 3 finished, and the installer can be rerun safely after a crash. A weekly review of the bank by the curator profile is not set up.

On 2026-12-07 the same 42 profiles ran a fan-out across all eight executives after the instance had been moved from Docker to a native install. The move left every `org-workdir` pointing at the container's path, which does not exist outside the container. That exposed gaps fixed in `org-workflow` 1.5.0 and `org-handoff-check` 1.1:

- With no usable work directory, workers wrote to `$HERMES_HOME/work` (the skill's old fallback), to the card workspace or to directories of their own, and several rewrote their own and other profiles' `org-workdir` until the check passed. After three refusals the check let `done` through anyway, so broken handoffs were recorded and stored in company memory. Now there is no fallback, the check reads the work directory once when the worker starts, a `done` is refused while the directory is unusable, and after three refusals only `returned` is accepted. `check` reports profiles whose `org-workdir` differs or is not writable.
- The CEO created one card per executive, blocked before linking them (so the block waited for a human), then created a second set of cards for the same work and linked those. The check now refuses `kanban_block`, and a `done`, while cards the worker created are not linked, and the manager loop says never to create a second set.
- One executive reported direct reports that do not exist in the org chart. The skill now says to state only what the Org Position and the cards support.

The 1.5.0 changes are not yet re-tested on an instance.

On 2026-12-08 a card for the CEO was escalated to a Slack channel on the native instance. The message first never arrived: the CEO runs its own Slack app, the subscription named no owner profile, and the gateway's notifier dropped it silently. The reply in the thread did not unblock the card either, because the CEO had Kanban tools only for the CLI. `org-human-channels` 1.1 now subscribes as the owning profile, `human-escalation.md` (`org-workflow` 1.5.1) tells the CEO to record a thread reply with `kanban_comment` and `kanban_unblock`, and the install notes say to pass `--platforms "cli slack"`. The Slack path then worked end to end: a message to the CEO became cards for the CTO and CLO, the CTO split its card for the technical architect and security engineer, and the CEO reported in the thread. On `claude-haiku-4-5` two cards could not finish, because the model repeatedly put `metadata` inside `summary` and the handoff check refused each call, and the CEO then reported the work as complete and blamed the system. `org-workflow` 1.5.2 tells managers to report unfinished cards as unfinished, not to explain failures they have not read, and not to invent roles or next steps. Run the profiles that assign cards (`scripts/org-managers.txt`) on a stronger model than `claude-haiku-4-5`; the instance in this test moved them to `claude-sonnet-5-5` and has not been re-tested since.

Not tested:

- No message was actually delivered to a chat platform.
- A manager prompted in a gateway or TUI chat was not tested.
- An unassigned card and the CEO's `needs_input` escalation were not repeated in Docker.

## What each profile adds to the instance

Hermes keeps one directory per profile, for example `~/.hermes/profiles/<name>/` on a native install. Installing a profile from this repo means creating that directory with Hermes and then adding three things from `profiles/<name>/`:

| From this repo | Goes to | What Hermes does with it |
|---|---|---|
| `SOUL.md` | `<profile dir>/SOUL.md` | Loads it as the profile's identity at the start of every session. It ends with the profile's generated **Org Position**: manager, reports, escalation path and who it may assign cards to. |
| `skills/` (every entry) | `<profile dir>/skills/` | Lists each skill for the agent, which loads one with `skill_view('<skill>')`. A category directory such as `architecture/` is copied whole. |
| `profile.yaml` | `<profile dir>/profile.yaml` | Reads `description`, which the Kanban decomposer uses to route tasks by role. Hermes ignores the `skills:` and `org:` blocks. |

Every profile the installer manages bundles the `org-workflow` skill, which describes how it takes work, hands work on and reports back. For those 47 profiles this is 47 profile directories and 184 skill directories. The 48th profile, `email-assistant`, is set up by hand ([Profiles installed by hand](#profiles-installed-by-hand)) and bundles no skills, so it has no `org-workflow` and no skill directory.

`hermes profile create` adds the rest of the directory itself: an empty `.env`, the session database, and folders for memories, sessions, logs and cron jobs.

## What is not installed

These files in `profiles/<name>/` are for people and for coding agents working in this repo. Hermes does not read them from a profile directory, so the installer does not copy them:

- `README.md`
- `AGENTS.md` and `CLAUDE.md`. Hermes loads `AGENTS.md` from the directory a session runs in, not from the profile directory.
- `bin/hermes-profile-wrapper.sh` (the nine executive profiles only), a helper for Paperclip adapters.
- The repo's root `README.md` (the org chart).

Two consequences:

- The **Loading Order** and **Trigger Patterns** in a profile's `AGENTS.md` do not reach the installed agent. It still sees its skills by name and description, and each `SOUL.md` states the output contract.
- The org position does reach the installed agent, through the generated section at the end of `SOUL.md`.

## What the instance must supply

The profiles carry no model settings, credentials or tool configuration. Each installed profile needs:

- **A model.** A new profile has no model until one is set. The installer copies the model settings (provider, model, endpoint) from the instance's default profile, or sets the ones you pass.
- **A login or API key for that model.** The installer creates each profile without credentials: it holds no keys of its own and uses the default profile's logins for any provider it has not signed in to. If the default profile is signed in to its provider (a login, or a key in the environment Hermes runs in), nothing more is needed. A key kept in the default profile's own `.env` file, which is where Hermes stores the key of a custom endpoint, is not shared: for that case install with `--with-credentials`. See [Model options](#model-options).

Optional, and not covered by this guide:

- A gateway API key per profile, if another system (for example Paperclip) calls the profile through the gateway. Follow the deployment's own profile setup guide.
- A memory provider and bank per profile.
- Tool permissions, MCP servers and connectors per profile. A new profile starts with the Hermes defaults.
- GitHub PR reviews: one GitHub App each for the `reviewer`, `security-engineer` and `cto` profiles, so they can post their reviews and `agent-review/<role>` checks on pull requests. Each App's private key and four settings go in that profile's own directory (`github-app.pem` and `.env`). Setup, permissions and the accepted risk are in the [operator guide](skills/github-pr-review/references/operator-guide.md); making the checks required is in the [ruleset guide](skills/github-pr-review/references/ruleset-guide.md). Without the Apps, a review card that names a pull request is returned with "missing credentials".

No profile needs an environment variable. The only per-profile settings are the optional GitHub App settings above, which the three reviewing profiles read from their own `.env` file, not from the environment.

## Before you start

1. **Check the Hermes version.** Run `hermes --version`. The installer needs `hermes profile create` to accept `--no-credentials`, `--no-skills` and `--no-alias`, and stops with a message if it does not.
2. **Check the default profile works.** `hermes chat -q "hello"` should get an answer. New profiles copy their model settings from it.
3. **Decide which profiles to install.** All of them is the default. A running gateway that serves every profile starts serving each new one as soon as it is created.
4. **Back up the instance** if it already has profiles you care about.

## Step 1: Get this repo onto the instance

The installer runs where Hermes runs, as the user that owns the Hermes data.

**Native install.** Clone the repo anywhere on that machine:

```sh
git clone https://github.com/SekoraAI/hermes-profiles.git
cd hermes-profiles
```

**Hermes in a container.** Clone the repo on the container host, copy it into the container's data volume, and open a shell in the container. Replace `hermes-container` with your container's name, `hermes` with the user Hermes runs as, and `/opt/data` with the path of the data volume:

```sh
git clone https://github.com/SekoraAI/hermes-profiles.git
docker exec -u hermes hermes-container mkdir -p /opt/data/src/hermes-profiles
git -C hermes-profiles archive HEAD | docker exec -i -u hermes hermes-container tar -x -C /opt/data/src/hermes-profiles
docker exec -it -u hermes hermes-container sh
cd /opt/data/src/hermes-profiles
```

`git archive` sends the committed files only, so commit or stash local changes first.

- Use the Hermes user, never root. Files written as root make the gateway fail on files it cannot read or write.
- Do not mount a host SSH key or pass a git token into the container to clone there; every profile's terminal could read it.

## Step 2: See what would happen

```sh
scripts/install_profiles.sh list
scripts/install_profiles.sh install --dry-run
```

`list` shows which profile names already exist on the instance. `--dry-run` prints the model settings new profiles would get and what would be installed, and changes nothing.

The installer skips every name that already exists and leaves that profile untouched. If an existing profile should be replaced by the one from this repo, decide that per profile: either remove it first (see [Remove](#remove)) or bring it up to date with [Update](#update), which overwrites its `SOUL.md` and the skills that come from this repo.

## Step 3: Install one profile and test it

Install one profile first, so a model or login problem shows up once and not on every profile:

```sh
scripts/install_profiles.sh install --only ceo
scripts/install_profiles.sh check --only ceo
hermes -p ceo skills list
hermes -p ceo chat -q "In one line, what is your role? Then list the skills you can load."
```

Run the chat from a directory that is not a git checkout, so no project `AGENTS.md` is loaded.

Expected: `check` ends with `0 problems` (it also checks the org setup), the skills list shows the profile's skills from this repo plus `hermes-agent`, and the reply describes the profile's role.

If the reply is "Hermes is not connected to any AI provider yet", or says the provider rejected the API key (HTTP 401), the profile cannot read the key the default profile uses. Remove the test profile and install it again with the default profile's credentials, then use the same option in Step 4:

```sh
hermes profile delete -y ceo
scripts/install_profiles.sh install --only ceo --with-credentials
```

## Step 4: Install the rest

```sh
scripts/install_profiles.sh install
scripts/install_profiles.sh check
hermes profile list
```

The install is safe to run again: it skips every profile that already exists. It exits with status 1 if any profile failed.

## Org workflow

`install` ends by running `org-setup`, which configures the instance so the profiles work as one organization. Run it on its own with `scripts/install_profiles.sh org-setup`; it is safe to run again. `--no-org-setup` skips it during `install`.

### What it changes

| Change | Why |
|---|---|
| Creates the shared work directory (default `<Hermes home>/org-work`, or `--workdir <absolute path>`) and writes its path to `<profile dir>/org-workdir` in every installed profile | Profiles write their artifact pyramids there. A card's own scratch workspace is deleted when the card completes, which would break the paths profiles hand to each other. |
| `hermes kanban init`, and sets the default board's work directory to the same path | Creates the board. Cards created with workspace kind `dir` then work in the shared directory. |
| `kanban.auto_decompose false` | Hermes' built-in decomposer routes triage cards by description and ignores the org chart. The managers split work instead. |
| `kanban.default_assignee ceo`, `kanban.orchestrator_profile ceo` | Work without an owner goes to the CEO, the top of the chart. |
| `hermes -p <name> tools enable kanban` for each profile in `scripts/org-managers.txt`, on each platform in `--platforms` (default `cli`) | A manager prompted in a chat can then create cards. Profiles started by the dispatcher for a card get the Kanban tools automatically. |
| Installs the `org-human-channels` plugin from `plugins/` into `<Hermes home>/plugins/` and enables it | When a profile with a `human-channels.txt` claims a card, the plugin subscribes those chats to the card before the profile starts. A Kanban worker cannot subscribe chats itself. |
| Installs the `org-handoff-check` plugin into `<profile dir>/plugins/` of every installed profile and enables it there | Before a Kanban worker's `kanban_complete` runs, it checks the handoff: `metadata.status`, and a `metadata.pyramid` that exists at `<work dir>/<root card id>/<card id>/00-index.md` with no broken links. It refuses the call with a list of problems, so the model fixes them and tries again. It also checks what the gateway will deliver to people (on `kanban_complete` and `kanban_request_review`): the only attachment accepted is the card's own plain-text brief `<pyramid dir>/00-brief.txt`, required for a `done` (no index, Markdown, HTML, PDF or image: Slack renders them and local links open "Not Found"), and the brief, `summary` and `result` may carry no link syntax, no URL except `https://` on exactly github.com or gitlab.com, no other scheme, no domain-like word or IP address, and no local path outside a labelled brief line or a backtick code span in the summary. A `done` is also refused while the work directory is missing or not writable, and while cards the worker created are not linked to its card; a `kanban_block` is refused in that second case too. After three refusals only `metadata.status: "returned"` is accepted, and still only when what it delivers is safe, so a card can always leave the worker (no attachments, a plain summary) but never as a broken `done`. The work directory is read once when the worker starts, so editing `org-workdir` does not make a handoff pass. Workers load plugins from their own profile. |
| Writes `--human-channel` values to `<ceo profile dir>/human-channels.txt` | The chats where the CEO reaches the people who run Hermes. |

`scripts/org-managers.txt` is generated from the org chart: every profile with direct reports or staff, plus the orchestrator.

Add each gateway platform people use to prompt the managers, for example `--platforms "cli telegram"`. Each platform has its own toolset selection in Hermes. A profile that runs its own bot for a platform (for example the CEO with a Slack app of its own, `platforms.slack.enabled` in its config) needs that platform in `--platforms` too (`--platforms "cli slack"`), or in Slack it has no Kanban tools and can neither create cards nor unblock one when a person answers in a thread. For such a profile the `org-human-channels` plugin subscribes the human channels as owned by that profile; without that the gateway's notifier drops the message silently.

### How the profiles work together

Every profile loads the `org-workflow` skill at the start of a prompt or card, and its Org Position says which loop to follow.

- **Managers** split the work into what is theirs and what belongs to their reports or dotted-line peers. They create one card per part, link their own card behind those cards, and block on the dependency. When every card is done, Hermes starts the manager again with the results. It combines them, writes its own pyramid and completes its card, which in turn wakes whoever was waiting on it.
- **Contributors** do the work and complete the card with the path to their pyramid. Work that is not theirs is completed with `status: returned`, so the manager can route it again.
- **A chat prompt** that needs other profiles becomes a root card assigned to the profile that was prompted. A gateway, TUI or Desktop chat that creates a card is sent its completion. A classic CLI chat is not, so follow the card with `hermes kanban show <id>`.

### Human channels

The CEO asks people when no profile clearly owns the work, or when a decision belongs to the principal: it writes the question and options on its card and blocks the card with `needs_input`.

The `org-human-channels` plugin has already subscribed the human channels to every card the CEO claims, so the gateway sends those chats both the question and, for every card that reaches the CEO, the final result. Restart the gateway after installing or updating the plugin.

Give one `--human-channel` per chat, as `"<platform> <chat id> [<thread id>|-] [dm|group|channel|thread]"`:

```sh
scripts/install_profiles.sh org-setup --only ceo \
  --human-channel "telegram 123456789" \
  --human-channel "slack C0123456789 - channel"
```

Each run with `--human-channel` replaces the CEO's list. The platform must be connected to the instance's gateway; see each platform's Hermes setup guide. To answer a blocked card, a person comments and unblocks it:

- from a gateway chat: `/kanban comment <id> <answer>`, then `/kanban unblock <id>`;
- from a shell: `hermes kanban comment <id> "<answer>"`, then `hermes kanban unblock <id>`;
- or from the Kanban dashboard.

Without human channels, escalations show only on the board and the dashboard.

### Shared company memory (optional)

With a [Hindsight](https://github.com/vectorize-io/hindsight) server, the profiles can share one company memory bank. `org-setup` sets it up when you pass both options:

```sh
sh scripts/install_profiles.sh org-setup --memory-bank <company bank> --memory-url <Hindsight API URL>
```

The API key must be in Hermes' own environment as `HINDSIGHT_API_KEY`; nothing writes it to a file. In every selected profile, `org-setup`:

| Change | Why |
|---|---|
| Installs the catalog `hindsight` memory provider (`hermes plugins install hindsight --yes-deps --enable`) and sets `memory.provider: hindsight` | Every turn, including Kanban card work, recalls relevant company memory. |
| Writes `<profile dir>/hindsight/config.json`: the URL and bank, `auto_recall: true`, `recall_types: "observation,world,experience"`, `auto_retain: false`, `retain_kanban: true`, `memory_mode: hybrid`, `retain_tags: ["profile:<name>"]` | One bank with tags, not a bank per profile: the profiles are one trust domain, so every profile recalls what any profile stored when it is relevant, and `profile:<name>` records whose memory it is. `retain_kanban` lets a profile save its own memories with `hindsight_retain` while working a card; without it, Kanban workers can only read. The provider recalls only consolidated observations by default; Hindsight builds those in a later step that can lag by many minutes on a busy server, so a finished card would not be recalled until then. Raw facts are recalled at once. Chats do not flood the bank turn by turn. A profile can still store something on purpose with the `hindsight_retain` tool. `org-setup` owns this file and rewrites it on every run. |
| Installs and enables the `org-memory` plugin | The provider never stores Kanban worker turns. When a card completes with `metadata.status: "done"`, the plugin stores one memory: title, profile, summary, write-up path and the opening of the write-up, tagged `profile:`, `card:`, `root:` and `kind:card-result`, with `document_id` `kanban-card-<id>` so a re-run card replaces its memory. Client work is kept out: a card whose Kanban `tenant` is `client-<slug>` (child cards inherit it) is stored in the bank named by the tenant, tagged `client:<slug>`, so one client's memory can be deleted with its bank; while such a card runs, the plugin refuses `hindsight_retain` and built-in `memory` writes. |

Before the first run, give the bank the missions in `plugins/org-memory/bank.json`, so Hindsight keeps decisions, standards and client facts and drops chatter, drafts and tests:

```sh
python3 -c "import json; d=json.load(open('plugins/org-memory/bank.json')); d['name']='<company bank>'; print(json.dumps(d))" |
  curl -sS -X PUT -H "Content-Type: application/json" -H "Authorization: Bearer $HINDSIGHT_API_KEY" \
    --data-binary @- "<Hindsight API URL>/v1/default/banks/<company bank>"
```

Use the server's internal address for `--memory-url` when Hermes and Hindsight share a network, not a public hostname. The default profile is not changed: its memory stays its own.

### The gateway must run

The Kanban dispatcher runs inside the gateway. Without a running gateway, cards stay in `ready` and nothing is worked. The gateway also runs the notifier that sends messages to the human channels, for the platforms connected to it. Check it with `hermes gateway status`, and start it as the deployment's own docs describe.

### Give work to the org

- **Assign a card to an entry point:** `hermes kanban create "<outcome>" --assignee cto --body "<request>"`. The "Where to start" table in the repo's root `README.md` suggests the profile.
- **Leave it unassigned:** it goes to the CEO.
- **Prompt a manager in a chat:** it creates the root card itself.

## Profiles installed by hand

A profile whose `profile.yaml` says `install: manual` (today `email-assistant`) is not managed by the installer, because its defaults would weaken it. `install`, `update` and `org-setup` print a `manual: not managed` line for it and change nothing in it, and `--only` refuses its name for those three. `list` and `check` show it: `check` compares the whole installed `SOUL.md` with the repo's, except the body of its `### Voice rules` section (where the owner writes the principal's voice rules in the installed copy), read only, and counts a difference or a missing file as a problem. It does not check the profile's config, hook or connection. Any `install` value other than `manual`, or a misspelled key, stops the script before it changes anything. Its own `README.md` says how to set it up. This section covers the step such profiles share: letting one work cards from the board without the rest of what `org-setup` adds.

**Give it card tools, and nothing else the org adds.** Checked against the Hermes docs and source on one instance; the live card-run checks are in the profile's README (`Verify`), not repeated here:

- **`config.yaml`.** Leave `kanban` out of `platform_toolsets`, and do not run `hermes -p <name> tools enable kanban`: that would give the profile's chat sessions board tools too (create, list, unblock). Leave `agent.disabled_toolsets` as it is, but remove `kanban` from it if it lists it. That list is applied last, so with `kanban` in it a card run cannot call `kanban_complete` and cannot finish its card.
- **How cards reach it.** The dispatcher in the gateway starts `hermes -p <name>` for a card assigned to the profile and sets the card's id in its environment. The platform then adds the card tools to that run, even though `platform_toolsets` does not list `kanban`. The gateway must be running and the profile must exist. `kanban.dispatch_profiles`, if set, is read from the config of the Hermes home whose gateway runs the dispatcher (normally the default profile's `config.yaml`), not from the profile's own, and it must list the profile.
- **What stays out.** `org-setup` would add the `org-memory` plugin and Hindsight (`memory.provider: hindsight`, `hindsight/config.json`, `HINDSIGHT_API_KEY`), the `org-handoff-check` plugin, the `org-workdir` file and the `org-workflow` skill. Leave all of them out, and create the profile with `--no-credentials --no-skills --no-alias`, not `--isolated-auth`, which copies the default profile's keys and logins. Without `org-handoff-check`, `kanban_complete` accepts a summary with no pyramid, which is the handoff such a profile uses (`handoff: summary` in `profile.yaml`; an exception to the pyramid rule, stated in the org-workflow skill and in the roster's "Exceptions to the org rules" note in `README.md`). Without `org-memory`, its card results are not stored in company memory.
- **The tools come as one set.** A card run gets `kanban_comment`, `kanban_create`, `kanban_link` and `kanban_attach_url` as well as `kanban_show` and `kanban_complete`. No toolset setting narrows that. A profile that reads untrusted text needs a `pre_tool_call` hook that allows only what its cards need and refuses the rest. `email-assistant` has one (`profiles/email-assistant/hooks/card_tool_guard.py`), and its README gives the settings, with the matcher `(?s)kanban_.*|manage_connections|connectors__.*|tool_call|tool_describe` (the leading `(?s)` lets `.` match a newline, so a tool name with one still reaches the hook). In Hermes v1.0.3 (read in its source on 2026-12-14) a Kanban card launch accepts the profile's configured hooks without a prior approval, so the guard loads in card runs. Chat sessions and other runs that are not card launches still need a person's approval at a terminal, and without it the hook is skipped with a warning. A run started in safe mode loads no user hooks at all, so the hook's registration line in the profile's log is the proof for each run. So in card runs the trust anchor is the integrity of the profile's `config.yaml` (its `hooks:` entry) and of the script file; a changed script is not approved again, Hermes records no hash of it, and `hooks doctor` only compares the script's modification time with the one recorded at approval (a replacement that keeps the old time, or any change while the hook was never approved, goes unnoticed). The profile README's "Recurring check" therefore also compares the installed script with the repo copy (`cmp`) and looks at the `hooks:` entry in the profile's config, and a refusal test (its Verify) proves the guard active.
- **Changing the hook or its matcher on a live profile.** Follow the profile README's "Changing the matcher on a live profile" as one ordered list: check that no card of the profile is running and no chat with it is open; keep a dated copy of the installed script and `hooks:` block; copy the new script; edit only the `matcher` and leave `command` byte-identical (the approval stays valid); optionally, to give `hooks doctor` a new baseline, `hooks revoke` with the exact `command:` string (the script's absolute path) and approve again at a terminal at once, back to back, with no chat open with the profile until the check passes (approval records the approval time and the script's modification time, not a hash, so it is no integrity check of its own); `hooks list` and `hooks doctor`; then the README's Verify 2 and 3. A v1.0.3 gateway re-reads each profile's hook config and approvals by itself (about every 30 seconds, and whenever a session opens), so do not restart it, which would stop the dispatcher for every profile; on an older Hermes, restart it once at a quiet time. The README also gives the rollback.
- **Connections.** The hosted connector's tools refuse to run unless the `connections` toolset is in the session, so a profile that uses one keeps it, and the guard limits `manage_connections` to status and display. For `email-assistant` the guard also allows only nine Gmail tools of the connector, so other apps in the shared connection account are refused, and it refuses file arguments (`attachment`, `attachments`) and, on the draft tool, every argument but five (its README, "What the hook allows" and Verify 2). The guard does not hook MCP tools; `no_mcp` in the profile's toolsets closes that route. The same README keeps the profile off the Claude Code login with `auth.adopt_external_logins: false`. That switch does not cover a Claude login made through Hermes itself or one the profile would read from the default profile, so the README also gives the profile a credential row of its own, and its Verify 1 checks for every kind of login (setup step 2 and Verify 1). It does not use the default profile's logins; its model key comes from its own `.env` as its README's setup step 2 says. Every other profile switches the toolset off with `agent.disabled_toolsets` so that the mail connector stays with `email-assistant` (setup step 9 and Verify 4 in its README).

**Verify** with the checks in the profile's README. For `email-assistant`: the deterministic `hooks test` gate refuses a Notion, a Slack and a Gmail send, delete or forward tool name and passes an allowed one, and a live attempt in a chat, read from the session log, refuses a Notion and a Slack tool, directly and in a `tool_call` batch, before the first mail read (a model that never makes the call is not a pass); another profile is refused the mail connector; a card without a quote is returned; a card from anyone else is returned (each with the summary `Returned: <needs>.` and no reason); the hook refuses `kanban_create`, any `kanban_comment` and `kanban_attach_url` in a card run; a send and a delete are refused (on a scratch draft only); a normal card completes with `kanban_show` and `kanban_complete`. After any regeneration of the org chart or update of Hermes, run `scripts/install_profiles.sh check --only <name>`; for the checks that script cannot make (hook, tools, connection), the README's "Recurring check" lists the read-only commands.

## Model options

By default each new profile gets the model settings of the instance's default profile (`model.provider`, `model.default`, `model.base_url`, `model.api_mode`). To change that:

| Option | Effect |
|---|---|
| `--model-from <profile>` | Copy the model settings from another existing profile. |
| `--provider <name> --model <name>` | Set this provider and model. Add `--base-url <url>` for a custom endpoint. |
| `--no-model` | Set nothing. Give each profile a model later with `hermes -p <name> model`. |
| `--with-credentials` | Let Hermes copy the default profile's API keys and model into each new profile. |

**When to use `--with-credentials`.** Without it, a new profile has an empty `.env` and can use only what the default profile shares: its provider logins, and keys set in the environment Hermes runs in. Hermes keeps the key of a custom endpoint in the default profile's `.env`, which is not shared, so such a profile gets HTTP 401 from the endpoint. With the option, Hermes copies the API keys in the default profile's `.env` (not its bot tokens or allowlists) into every new profile. The cost is that each profile then holds its own copy of every one of those keys, and a key you rotate later must be changed in each profile.

`--only "ceo cto reviewer"` limits any command to the named profiles. `scripts/install_profiles.sh --help` lists every option.

To change the model of a profile that is already installed, use `hermes -p <name> model` or `hermes -p <name> config set model.default <model>`. The installer sets a model only when it creates a profile.

### Which model for which profile

The profiles do not pick a model; each installation decides. What the org workflow asks of a model depends on whether the profile assigns cards:

| Tier | Profiles | What the model must do | Guidance |
|---|---|---|---|
| Managers | The profiles in `scripts/org-managers.txt` (reports, staff or `routes_to_any`) | Split a request into cards, create and link them, block on them, merge the children's results, and report honestly to a human. Every handoff is a tool call with nested `metadata`. | Use a strong model. `claude-sonnet-5-5` and `gpt-6.2-sol` (Codex) both ran the whole loop in the 2026-12-09 pilot. `claude-haiku-4-5` failed it on 2026-12-08: it put `metadata` inside `summary` again and again, and its CEO reported unfinished work as complete. |
| Contributors | Every other profile | Do one card's work, write the pyramid, and complete the card with `status` and `pyramid` in `metadata`. | Pick by what the work needs: a strong model for build work and high-stakes review, a mid model for most specialist work, a small model for routine work. `claude-haiku-5-5` is the small model to use; avoid `claude-haiku-4-5` (below). Move a contributor up a tier when its cards keep coming back `returned`, or when its results are thin. |
| Local model (optional) | Contributors whose cards should not leave the network, and that are not in a hurry | The same as a contributor, through an OpenAI-compatible endpoint (`--provider <name> --model <name> --base-url <url>`). | Passed one contributor card in the pilot, with results as faithful as the best cloud model, but about ten times slower. A shared local endpoint also limits how many cards can run at once. Not tested as a manager. |

The default profile is used for chats that name no profile; give it whichever tier those chats need.

**Pilot, 2026-12-09.** One card per model on four paper tasks, on a native v0.23.6 instance, with the model set per card (`hermes kanban create --model <m> --provider <p>`) so no profile config changed. Each task had an answer key. Shared memory was switched off during the run so one model's result could not reach another's card.

| Task (profile) | Models | Result |
|---|---|---|
| Write a small parser to a strict spec, with tests (`backend-engineer`) | `claude-opus-5-5`, `claude-sonnet-5-5`, `gpt-6.2-sol` | All passed 26 hidden tests. `gpt-6.2-sol` was fastest (2 min) with the smallest code and fewest tests; the task did not separate the models. |
| Security review of a design with 8 planted flaws (`security-engineer`) | `claude-opus-5-5`, `claude-sonnet-5-5`, `gpt-6.2-sol`, `claude-haiku-5-5` | All found all 8. Opus and Sonnet gave the clearest, most usable reports; `gpt-6.2-sol` rated cautiously and kept its findings out of the summary layer; `claude-haiku-5-5` was close behind Sonnet in 2 minutes. |
| Atomic notes from meeting notes with gaps and undecided items (`curator`) | `claude-haiku-4-5`, `claude-haiku-5-5`, `gpt-6-luna`, `qwen3.8-flash-next` (local vLLM) | `claude-haiku-5-5` best (exact facts, flagged an ambiguous item, valid links, 1 min). Qwen equally faithful but 19 min. `gpt-6-luna` correct but thin and merged two items. `claude-haiku-4-5` invented a detail, misfiled an undecided item, wrote links that do not resolve, and had `kanban_complete` refused twice for the same malformed call as on 2026-12-08. |
| Go/no-go on a design, delegated to the team and combined (`cto`) | `claude-sonnet-5-5`, `gpt-6.2-sol` | Both split the work, linked and waited for the child cards, merged the results, covered every planted flaw and stated what was unverified. Sonnet (19 min, three levels deep) gave the more decision-ready report; `gpt-6.2-sol` was faster (12 min) and shorter. |

Every card ended `done` with a valid handoff. The only other refusals were links to pyramid paths that contain spaces, which `org-handoff-check` 1.1.2 now reads correctly when written as `<...>` or with `%20`. One run per model on paper tasks is a direction, not a benchmark.

To apply the tiers after installing with the default profile's model, move the managers up:

```sh
grep -v '^#' scripts/org-managers.txt | while read -r p; do
  hermes -p "$p" config set model.default <manager-model>
done
```

Set `model.provider` and `model.base_url` too when the model comes from a different provider. A custom (local) endpoint is defined in the default profile's `config.yaml` under `providers:`; a named profile needs that entry in its own `config.yaml` (and the endpoint key in its `.env`, which `--with-credentials` copies) before it can use it. `org-managers.txt` is regenerated when the org changes, so run this again after an `update` that adds a manager. Record the installation's actual assignments in its own deployment docs.

### The HR profiles

`chro`, `talent-scout` and `performance-reviewer` review the agent workforce (`profiles/chro/README.md`). They are recommend-only, and they read other profiles' skills and configuration, so give them a minimal toolset as a recommendation: the terminal (to run `skills/agent-workforce-review/scripts/workforce_snapshot.py`), file read and write in the work directory, and Kanban. Leave out browsing, messaging, scheduling and delegation. The platform does not enforce this, and all profiles run as one operating-system user, so the toolset narrows what an honest or manipulated HR profile is likely to do; it does not stop it.

`update` copies `SOUL.md` and skills, but not `profile.yaml` or `AGENTS.md`, and it never deletes a skill that the repository no longer has. A removed skill, a changed model, a plugin or MCP server outside this repository and connector accounts are applied on the instance, not by pulling the repository.

**Install `talent-scout` and `performance-reviewer` with the model of `chro`.** All three HR profiles run on `claude-sonnet-5-5`. The two new profiles do not exist on an instance that was set up before they were added, and `update` does not create a profile: use `install`. A plain `install` copies the **default profile's** model, which on many instances is not `claude-sonnet-5-5`, and the manager tier command above moves only the profiles in `scripts/org-managers.txt` (`chro`, not the two reports). So copy the model from `chro`, whose model is already set:

```sh
scripts/install_profiles.sh install --only "talent-scout performance-reviewer" --model-from chro
```

Add the instance's usual `--memory-bank`, `--memory-url` and `--workdir` flags. If `chro`'s model is not `claude-sonnet-5-5` yet, or you installed with a plain `install`, set the model by hand for each of the two:

```sh
hermes -p talent-scout config set model.default claude-sonnet-5-5
hermes -p performance-reviewer config set model.default claude-sonnet-5-5
```

Set `model.provider` and `model.base_url` too when the model comes from a different provider. Check the result with `hermes -p talent-scout config show`.

## What the installer runs

For each profile it runs `hermes profile create <name> --no-credentials --no-skills --no-alias`, copies `SOUL.md`, `profile.yaml` and each entry of `skills/` into the directory Hermes created, and sets the model with `hermes -p <name> config set`. Then it runs `org-setup` ([Org workflow](#org-workflow)). It finds each profile's directory with `hermes -p <name> config path`, so it does not depend on where the instance keeps its data. The three flags:

- `--no-credentials`: without it, Hermes copies the API keys in the default profile's `.env` and its model settings into each new profile. With it, the profile gets an empty `.env` and still uses the default profile's logins. `--with-credentials` drops this flag.
- `--no-skills`: without it, Hermes seeds its full set of bundled skills into the profile. With it, the profile has only the skills from this repo plus the built-in `hermes-agent` skill, and Hermes updates do not add more.
- `--no-alias`: without it, Hermes creates a shell command named after each profile.

## Update

After this repo changes, pull it (and copy it into the container again), then:

```sh
scripts/install_profiles.sh update
scripts/install_profiles.sh check
```

- This overwrites `SOUL.md` and each skill that comes from this repo. Edits made to those files on the instance are lost; make changes in this repo instead.
- It leaves everything else alone: model settings, `.env`, memories, sessions, and skills that did not come from this repo.
- It does not copy `profile.yaml` again, because Hermes stores its own data in that file after install (for example a display name). If a description changed, set it with `hermes profile describe <name> --text "<new description>"`.
- It does not remove a skill that a profile no longer bundles. Delete `<profile dir>/skills/<skill>` by hand.
- A profile added to the repo since the last install shows as `not installed`; run `install` to add it.
- When the org chart changed (a new profile, or a manager gaining its first report), run `org-setup` again so new managers get the Kanban tools.

## Move the instance or its work directory

`org-workdir` in every profile and the default board's work directory hold an absolute path. After moving Hermes to another machine, or from a container to a native install (or back), that path usually no longer exists, and workers can no longer hand off. Run `org-setup` again with the new location, then `check`:

```sh
scripts/install_profiles.sh org-setup --workdir <absolute path of the new work directory>
scripts/install_profiles.sh check
```

Pass the same `--platforms`, `--human-channel` and `--memory-bank`/`--memory-url` as before; `org-setup` rewrites what it owns. Never edit `org-workdir` by hand or let an agent edit it: every profile and the handoff check must read the same path. Copy existing pyramids from the old work directory into the new one if you still need them; cards and memories that name old paths keep naming them.

## Remove

```
hermes profile delete -y <name>
```

This deletes the profile directory, including its memories and sessions. Hermes stops that profile's gateway connection first.

## Open questions

- **Loading order.** The skill loading order in each profile's `AGENTS.md` does not reach the installed agent. The org position does, through `SOUL.md`.
- **Profile distributions.** Hermes can install and update a profile with `hermes profile install <directory>` when the directory has a `distribution.yaml`. Adding one per profile would give `hermes profile update`, but that install does not copy `profile.yaml` (so no description), and it seeds bundled skills unless the profile is set to opt out.
