# workforce_snapshot.py

Read-only evidence snapshot of the agent workforce on one Hermes home, for the
HR profiles (`chro`, `talent-scout`, `performance-reviewer`). Python 3.9+,
standard library only. It collects facts; it recommends and changes nothing.

```sh
python3 workforce_snapshot.py --all [--since-days 30] [--format json|markdown] > <your output dir>/03-dossiers/snapshot-30d.json
python3 workforce_snapshot.py --profile NAME [--profile NAME ...] [...]
python3 workforce_snapshot.py --card ID [--card ID ...] [--format json|markdown]
```

The script writes only to stdout (the result) and stderr (one line listing what
was skipped). It has no option that writes a file. To keep a snapshot,
redirect stdout into your own output directory.

| Option | Meaning |
|---|---|
| `--home PATH` | Hermes home. Default: `$HERMES_HOME`, or its grandparent when the parent directory is named `profiles` (a profile's own home). |
| `--all` / `--profile NAME` | Every profile, or the named ones (repeatable). The home itself is the profile `default`; the others must match `[a-z0-9][a-z0-9-]*` and be a real directory (not a symlink) under `<home>/profiles/`. |
| `--card ID` | Metadata-only lookup of company cards (repeatable, at most 50): tenant class, status, assignee, block kind, parent and child ids, run outcomes with handoff `status` and `needs`, and event kinds. No title, body, comments or summaries. A client card, a descendant of one, or an unknown id is refused with the same message and no data: listed under `refused_cards` (exit 3) when other ids in the call were output, exit 2 with nothing printed when every id was refused. |
| `--board SLUG` | Read `<home>/kanban/boards/<SLUG>/kanban.db` (`default`: `<home>/kanban.db`). Without it and without `--home`, `$HERMES_KANBAN_DB` is used when set (it must name a file called `kanban.db`, not a symlink), else `<home>/kanban.db`. An explicit `--home` always reads that home's own board. |
| `--since-days N` | Window for the Kanban metrics, 1 to 3650 (default 30). |
| `--format` | `json` (default) or `markdown`. |

Exit codes: `0` success, `2` refused or invalid input (including a board
whose tenants cannot be checked, every `--card` id refused and the 20-second
internal timeout), `3` partial result (something in a requested profile was
unreadable or refused, or some `--card` ids were refused). One stderr line
lists everything skipped and why.

## What it reads (allow-list)

- The board's `kanban.db`, through a `file:...?mode=ro` URI with
  `PRAGMA query_only=ON` and an SQLite authorizer that allows only `SELECT`,
  column reads, `count`/`max`/`min` and `PRAGMA table_info` (no `ATTACH`, no
  other pragma). `immutable=1` is used only for a database whose header says
  WAL and that has no `-wal` or `-shm` file, which `mode=ro` cannot open; a
  locked rollback-journal database is refused, not read.
- Per profile (the home for `default`, `<home>/profiles/<name>/` for the
  others): `config.yaml`, `profile.yaml`, `skills/.usage.json` and `SKILL.md`
  files under `skills/`, at most three directories deep. Regular files with a
  single link only; symlinked directories and skill directories whose names are
  not name-shaped are skipped.

`open_allowed()` is the only function that opens a profile file, and a test
checks the source for any other file access and for any write. Both the given
path and its `realpath` must match the allow-list in the same profile, and the
file is then opened one directory at a time with `O_NOFOLLOW`. So a `..`, a
symlink, a hard link or a parent directory swapped for a symlink after the
check that leads to `.env`, `auth*`, token files, `state.db`, `sessions/`,
`memories/` or outside the home is refused and reported.

From the database it reads counts, card ids, titles, assignees, statuses,
timestamps, block kinds, model overrides (as a yes/no), links, only the
`status` and `needs` keys of run metadata, and only the `kind`,
`implementer` and `reviewer` keys of event payloads. It never outputs card
bodies, comments, run summaries, errors or transcripts.

## Client cards

A card is a company card only if its `tenant` is NULL or empty after NFKC
normalisation, strip and casefold. Every other card (`client-acme`,
` client-acme`, `client_acme`, `acme`, anything), and every descendant of one
through `task_links`, is excluded entirely. A link from a parent that is not on
the board excludes the child too. Only counts are reported:
`client_cards_excluded` for the board and `client_runs_excluded` per profile.
A board without `tasks.tenant` or `task_links` is refused (exit 2).

## Snapshot contents

Per profile: `untrusted_config` (model and provider; `toolsets`, or
`default (hermes-cli)` when the key is absent; platform toolsets; disabled
toolsets and skills; plugins; MCP server names; hook event names with their
matchers, never commands), `untrusted_profile` (org fields, declared skills),
`untrusted_skills` (path, name, version, disabled, usage counts and timestamps
from `skills/.usage.json`; `patch_count` and `last_patched_at` show local
edits), and `kanban`:

| Field | Meaning |
|---|---|
| `runs` | Total, ended, by outcome, by status, duration mean and median |
| `returned` | Handoff `status: returned`; `rate_is_upper_bound` because the handoff plugin forces `returned` after repeated refusals |
| `reroute` | Handoff `status: reroute` |
| `blocked_dependency` | Runs that ended waiting on child cards (`dependency_wait` event): normal manager work |
| `blocked_human` | Runs that ended blocked for a person (`blocked` event), with counts by `block_kind` |
| `blocked_unclassified` | Blocked runs with no matching event |
| `review_requested`, `scheduled` | Runs that ended in those outcomes |
| `retries` | Runs on a card after an earlier crashed, timed-out, failed-to-spawn, gave-up, reclaimed or stale run |
| `overridden_runs` | Runs on cards with a model or provider override |
| `lead_time_seconds`, `queue_wait_seconds` | Medians: created to completed, created to first run |
| `changes_requested` | Received as implementer, issued as reviewer |
| `client_runs_excluded` | Runs on excluded cards (count only), so a profile busy on client work does not look idle |

Board: cards by status; `returned_or_rerouted`; `gap_cards` (titles starting
`capability gap:`, with status and age); `unowned` (no assignee, or not a
profile in this home; `default` is a profile); `stuck` (blocked or triage with
`block_kind` and age, running with no heartbeat for an hour, ready or review
for 24 hours, aged from the last `created`, `promoted` or `unblocked` event, or
the review request). Every list is capped at 200 items, with the number left
out under `truncated`.

`connectors_note`: hosted connector accounts are not in profile files; the
hooks that gate them are listed under `untrusted_config.hooks`.

## Secrets and untrusted text

Every string taken from the board or from a profile's files is untrusted. It
appears only in fields named `untrusted_*` (or nested in one), control and
bidirectional characters are stripped, and it is capped: names 64, versions 32,
models 80, org values 64, hook matchers 120, titles 120, `needs` 200. A name
that is not name-shaped (letters, digits and `._:/@+-`) becomes
`[invalid name]`, so a sentence cannot pass as a plugin, skill or model name.
In Markdown every data value is in backticks on one line.

Config values under a key that looks like key, token, secret, password, pwd,
credential, auth, bearer, cookie, private or dsn, and any text that looks like
a secret (vendor prefixes such as `sk-`, `xox?-`, `ghp_`, `AKIA`/`ASIA`, `SG.`,
JWTs, `Authorization:` and `Cookie:` headers, URL credentials, webhook URLs,
`password is ...`, PEM private-key headers, UUID-style keys, long hex and
random-looking tokens, also when written with look-alike Cyrillic or Greek
letters) are replaced with `[REDACTED]` in every output, error messages
included. Plugin and server names are redacted only when a secret word is a
whole word of the name (`api_key`, not `keycloak-mcp`). Input is cut to the cap
plus 256 characters before redaction, redaction runs before the final cut, and
every redaction pattern runs in linear time. The line reader for `config.yaml`,
`profile.yaml` and `SKILL.md` frontmatter is not linear on a long run of
whitespace, so it skips any line longer than 2048 characters before a pattern
sees it; the file is listed as skipped and the result is partial (exit 3).
The JSON output always parses: a final text-level redaction pass is applied
only when its result is still valid JSON (every key and string has already
been redacted).

Known limits of redaction: a secret with no recognisable shape and no
secret-like key next to it (a lowercase-only word, a 32-letter string with no
digits) is not detected.

## Limit

All profiles run as one OS user, so the operating system does not stop one
profile from reading another's `.env`, sessions or memories. The allow-list in
this script plus the SOUL and skill rules are the control. Anyone running other
tools can still read those files.

## Tests

```sh
python3 -m unittest discover -s skills/agent-workforce-review/scripts
```

Fixtures are synthetic, built in a temporary directory; fake secrets are
assembled at run time. They include a fixture on the real Hermes board schema
and one test per row of the security review's adversarial fixtures (tenant
variants, `--out` targets, secret shapes, 100 KB inputs).
