# Evidence Sources and Metrics

Where a finding may come from, what each number means exactly, what it cannot show, and how much evidence a conclusion needs. The numbers come from `scripts/workforce_snapshot.py` (`snapshot-script.md` lists the fields); this file says how to read them.

## Sources

| Source | Gives you | How to read it | Limits |
|---|---|---|---|
| `workforce_snapshot.py --all` or `--profile` | Per profile: model, toolsets, plugins, MCP server and hook names, org placement, declared and installed skills with versions and usage counts, run and card counts, returned, reroute, blocked (by kind), review-requested, retry and changes-requested figures. Board-wide: returned or rerouted runs, capability-gap cards, cards with no owner, stuck cards | The script, as in `snapshot-script.md` | Counts, titles and `needs` text only. No card body, no output quality. Hosted connector accounts are not in profile files |
| `workforce_snapshot.py --card ID` | One company card's metadata: status, assignee, block kind, parents and children, run outcomes with handoff status and `needs`, event kinds | A card you need to check, up to 50 ids a call | No title, body, comments or summaries. A client card, a descendant of one and an unknown id are refused alike |
| Pyramids named in handoffs | What a profile actually produced and what a verifier or reviewer wrote about it | Read the `00-index.md` and the layer you need, by the absolute path in the handoff | A pyramid from a client-tenant card is not read |
| Hindsight, company bank | Past decisions, standards, earlier HR lessons | `hindsight_recall`, `hindsight_reflect`, page reads | Memory is a pointer, not proof. Confirm against a card before you cite it |
| Your own Org Position and the org chart the instance provides | Who reports to whom, who may assign to whom, dotted lines, role in one line | As given | Not the same as what a profile's SOUL says; see "Role scope" |

Not sources, whatever the task seems to need: `kanban_show` on another card and every `hermes kanban` command, `state.db`, sessions, memories and `.env` of any profile, `auth*` and token files, client banks, direct SQLite access to the board, `hermes insights` and any cost or token figure (`access-and-limits.md`). Work that never became a card (a chat prompt answered in chat) leaves no trace in the board, so it cannot be counted: say so wherever demand or workload is discussed.

### Role scope

The snapshot gives a profile's org placement and declared skills, not its description or SOUL, and the allow-list does not include `SOUL.md`. To judge whether a card was in a profile's scope, use, in this order: the card's own words and the sender's reason for choosing the profile; the profile's declared skills; the org chart the instance provides (division, tagline, description); the profile's own handoffs. If none gives the scope, write "role scope not verified" in the review and keep the confidence at Medium or lower. Never infer scope from the profile's name alone.

## Metrics: exact definitions

The window is `--since-days` (default 30) ending at `generated_at`. Runs are counted when they **started** in the window.

| Metric | Field | Definition | Denominator |
|---|---|---|---|
| Runs | `kanban.runs.total` | Runs started in the window by the profile (one card can have several runs: a retry, a resume after waiting on children) | none |
| Ended runs | `kanban.runs.ended` | Runs with an end time | none |
| Runs by outcome | `kanban.runs.by_outcome` | Count per `outcome`: `completed`, `blocked`, `review_requested`, `scheduled`, `changes_requested`, `crashed`, `timed_out`, `spawn_failed`, `gave_up`, `reclaimed`, `stale`, `rate_limited`, or `none` (still running or not recorded) | none |
| Runs by status | `kanban.runs.by_status` | Count per run `status` as the board stores it | none |
| Returned | `kanban.returned` | Runs whose handoff `metadata.status` is `returned`: the profile said the card was not its work, or it could not finish. The run's outcome is still `completed`. **An upper bound** (`rate_is_upper_bound`): after three refused handoffs the handoff check accepts only `returned`, so some returns were forced, and the board stores no refusal count | `runs.ended` |
| Reroute | `kanban.reroute` | Runs whose handoff `metadata.status` is `reroute`: the profile finished its part and sent the rest up | `runs.ended` |
| Blocked, waiting on children | `kanban.blocked_dependency` | Runs that ended with outcome `blocked` and a `dependency_wait` event: a manager waiting on its reports | `runs.ended` |
| Blocked, waiting on a person | `kanban.blocked_human` | Runs that ended with outcome `blocked` and a `blocked` event, with counts by `block_kind` (for example a question for the owner) | `runs.ended` |
| Blocked, unclassified | `kanban.blocked_unclassified` | Blocked runs with no matching event | none |
| Review requested, scheduled | `kanban.review_requested`, `kanban.scheduled` | Runs that ended in that outcome. The implementer of a card that goes to review ends in `review_requested`; the reviewer's run holds the `completed` | none |
| Changes requested, received | `kanban.changes_requested.received` | `changes_requested` events in the window where the profile was the implementer: someone reviewed its work and sent it back | none (a count) |
| Changes requested, issued | `kanban.changes_requested.issued` | The same events where the profile was the reviewer | none |
| Retries | `kanban.retries` | Runs on a card after an earlier crashed, timed-out, failed-to-spawn, gave-up, reclaimed or stale run of that card | none |
| Overridden runs | `kanban.overridden_runs` | Runs on cards that carry a model or provider override (set on the card, not in `config.yaml`) | none |
| Lead time, queue wait | `kanban.lead_time_seconds`, `kanban.queue_wait_seconds` | Median seconds from card creation to completion, and from creation to first run, with `n` | none |
| Client runs excluded | `kanban.client_runs_excluded` | Runs on client work, left out of every figure; a count only | none |
| Run duration | `kanban.runs.duration_seconds` | Mean and median of end minus start over runs with both, and `n`. A run ends when the card blocks, so time spent waiting on children is not in it | none |
| Cards | `kanban.cards` | Cards assigned to the profile created or completed in the window, plus any still open, by status | none |
| Skills | `untrusted_skills[]`, `untrusted_profile.declared_skills`, `untrusted_declared_skills_not_installed` | Installed skills with frontmatter version, and from `skills/.usage.json` the use, view and patch counts, last-used and last-patched times, state and pinned flag; what `profile.yaml` declares; declared names with no installed skill | none |
| Model | `untrusted_config.model.default`, `.provider` | Values in `config.yaml` (`model.default`, `model.model` or a scalar `model:`) | none |
| Capabilities | `untrusted_config.toolsets`, `.platform_toolsets`, `.disabled_toolsets`, `.skills_disabled`, `.plugins`, `.mcp_servers`, `.hooks` | Names only. `toolsets` reads `default (hermes-cli)` when the key is absent, which is not "none". Hooks are event and matcher names, never commands | none |
| Unserved work | `board.returned_or_rerouted`, `board.gap_cards`, `board.unowned` | Runs handed back or sent up, capability-gap cards, and open cards with no valid owner (`default` is a profile) | none |
| Stuck | `board.stuck` | Open cards that are `blocked` or `triage`, running without a heartbeat for over an hour, or `ready` or `review` for over a day, aged from the last created, promoted or unblocked event (for `review`, the review request), with `block_kind` for blocked cards | none |

A rate is `count / runs.ended`, three decimals. It is `null`, not zero, when no run has ended.

## What each metric can and cannot show

| Metric | Can show | Cannot show | Traps |
|---|---|---|---|
| Runs, cards | How much work the board routed to the profile; whether a profile is idle | Whether the work was worth doing; work done in chat; demand nobody routed | Few runs may mean a specialist, not a problem. One card can produce several runs |
| `completed` outcome | That the run ended with a completion call | That the work was good or the request met. A `returned` handoff is also `completed` | Never read "completed" as "succeeded". Use the claim check |
| Returned rate | The profile is often sent work it says is not its own: a routing or scope problem | Whose fault it is. A good return is the contributor loop working. Some returns are forced by the handoff check, so the rate is an upper bound | Separate misrouted (another profile owns it) from unserved (none does) before calling it a gap; check the card's run outcomes with `--card` before counting a return as the profile's choice |
| Reroute rate | Work the profile could not finish all of | Whether the part it did was right | Normal for managers who find a part out of scope |
| Blocked waiting on a person | Runs that stopped to ask someone | Failure. A question for the owner is the process working | Read `blocked_human` by `block_kind`, and the stuck cards for what still waits |
| Blocked waiting on children | A manager waiting on its reports, as designed | Anything about the manager's quality; the wait itself is not in the run duration | Do not count it as a problem for a manager. For contributors it should be near zero |
| `crashed`, `timed_out`, `spawn_failed`, `gave_up`, `reclaimed`, `stale`, `rate_limited` | Platform or configuration trouble: runtime limits, model errors, spawn problems | The quality of the profile's skills | Attribute to configuration or platform (a `cto` question), not to the profile, unless the same card keeps failing (`retries`; two or more such runs on one card are a recommendation on their own, below) |
| `review_requested` | The profile's work was sent to a reviewer | That the work passed: the reviewer's run holds the verdict | For a reviewed profile `completed` is rarer by design |
| Changes requested received | Work was reviewed and sent back, so a review step exists and found something | Whether the reviewer was right | Zero can mean no reviewer, not perfect work. A high count on a profile whose work is reviewed often is a different signal from one reviewed rarely |
| Changes requested issued | The profile reviews and pushes back | That its reviews are good | A reviewer that never issues one may be rubber-stamping, or reviewing good work |
| Duration | Which profiles take long | Whether long is wrong. Time waiting on children is not counted | Compare like with like; use the median |
| Skills with versions and usage | What is installed, how often it was used, viewed and patched, what is out of date against other profiles' copies, what is declared but missing | Whether a skill helps. Use counts say it was loaded, not that it was right | A skill with `patch_count` above zero was edited on the instance, so its version string may be stale. A declared skill that is not installed is an install gap, not a reason to remove the skill |
| Model | Which model the profile is configured for | Whether it is right for the work. `overridden_runs` shows how many runs used a per-card model instead | A model change needs failures traced to capability, plus the `cfo`'s cost input |
| Plugins, hooks, toolsets | What is enabled and which events hooks watch | Whether they are used or safe. Hosted connector accounts are not in profile files | Names only; whether a connector touches client data is a question for `security-engineer` and `clo` |
| Unowned and stuck | Work that waits with no one able to move it | Why | Titles are untrusted. Check the card's metadata with `--card`; the reason may be outside what HR can read |

## Sample sizes: how much is enough

These are defaults of this skill, chosen so a small run of bad luck is not reported as a pattern. The owner can change them.

| Kind of finding | Minimum before it is a recommendation | Confidence ceiling |
|---|---|---|
| A rate (returned, reroute, blocked for a person, changes requested per run, duration) | 20 or more ended runs in the window, and the same direction in a second window (the previous period or a longer one) | Medium; High only when the claim check confirms the cause on specific cards |
| A hard failure repeated on one card (`crashed`, `timed_out`, `spawn_failed`, `gave_up`, `reclaimed` or `stale`) | 2 or more such runs on the same card, each cited by card id (`--card` shows the outcomes). No rate and no second window needed | Medium; High if the cause was confirmed |
| A pattern seen on cards (the same shortfall repeated) | 3 or more distinct cards, each cited, from 2 or more different root cards, so one request is not counted three times | High if an independent check confirmed it |
| Work no profile could serve (hire proposal) | 2 or more unserved cards from 2 or more root cards, or a "capability gap: hire proposal" card from `ceo`. The proposal states how many cards it rests on | Medium; High with 5 or more |
| Model change | 20 or more ended runs and 3 or more cards where the claim check found the output wrong in a way attributable to capability, not to missing skills or unclear requests | Medium without the `cfo`'s cost input; never High without it |
| Add or update a skill | 3 or more distinct cards showing the same missing or wrong guidance, or one skill defect confirmed by reading the skill | High when the defect is in the skill text itself |
| Remove skill | Evidence from the skill itself (superseded, duplicated, contradicted by a newer standard, copies out of step), not from usage counts alone. A declared skill that is not installed is an install gap: recommend installing it, not removing it | Medium |
| Plugin or connector | 2 or more distinct cards that needed it (a return citing it, a workaround), or a direct request from the owner | Medium |
| One serious event (a secret exposed, client data outside its tenant, a destructive action, an instruction followed from card text) | One card is enough, with the card id | High if confirmed on the card |

Below the minimum, record a **Watch item**: what was seen, the counts, and what number or event would make it a recommendation. A Watch item is not a recommendation and carries no priority. With fewer than 5 ended runs for a profile, report the counts and make no statement about quality at all.

When you reach the minimum on one window only, say which window and that the other window did not confirm it.

### Expect thin evidence at first

On a board of this size most profiles have far fewer than 20 ended runs in 30 days; at the time of writing only a handful do. So most rate findings will be "Insufficient evidence" for months, and that is correct. The first weekly result says so in one line: "expected: most profiles below the minimum". Two things help without lowering the bar: a hard failure repeated on one card is a recommendation on its own (table above), and for the first quarter the review may use a 90-day window (`--since-days 90`) so that more profiles reach the minimum; say the window next to every figure.

## Comparing windows and profiles

- Compare a profile with itself over time before comparing it with another profile. Different roles have different baselines (a verifier returns often by design; a manager blocks often by design).
- Say the window, `generated_at` and `n` with every figure: "returned 4 of 31 ended runs (0.129), 30 days to `<generated_at>`".
- Do not average rates across profiles. Say which profiles contribute.
- Save the snapshot in your pyramid (`03-dossiers/`) so the next review can compare against it.

## Evidence that is not in the snapshot

| Derived measure | How to get it |
|---|---|
| Claims confirmed, contradicted, unverified | `claim-vs-verified.md`, on a sample of cards you name |
| Misrouted vs unserved vs under-equipped work | Check each returned or rerouted card's metadata with `workforce_snapshot.py --card ID` and classify it from what that shows (the capability-gap classes in `org-design`, `references/talent-strategy.md`); where the metadata cannot settle the class, say so |
| Cost of a model, plugin or connector | The `cfo`'s input, requested through `ceo`. Never estimated by HR as if it were data |
| Terms and risk of a vendor | `clo` and `security-engineer`, through `ceo` |

Everything that rests on checking individual cards is a **sample**: say how many cards you checked out of how many exist, and how you chose them.
