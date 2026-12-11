# Weekly Review Runbook

How the HR profiles run the weekly workforce review and the on-demand requests. `chro` is the manager; `talent-scout` and `performance-reviewer` are its two reports and individual contributors. The loops themselves (split, assign, wait, integrate, report; do and report or return) are in `org-workflow`; this file says what they do here.

## Cadence and triggers

| Trigger | Cadence | Root | Result goes to |
|---|---|---|---|
| Weekly review | Mondays 09:00 America/New_York | A card for `chro`, created on schedule by a job the CEO sets up (the mechanism is the CEO's; this skill documents the cadence only) | The owner, through the human channel the CEO configures |
| On demand | Whenever asked | A card to `chro` from `ceo` (or the card that `ceo` creates for the owner's request) | The profile that sent the card, by the card's result |

Anything asking HR to change something (edit a SOUL, install a skill, set a model) is not HR work: return it, with "HR recommends; the CEO's rollout makes changes" (`access-and-limits.md`). A card with a `client-` tenant is returned too.

## Weekly review: steps for `chro`

1. **Intake.** Load `org-workflow` and this skill, run the output-directory command from `org-workflow` first, and follow the manager loop.
2. **Take the snapshot once**, so both reports work from the same numbers (the script does not create directories):
   ```sh
   mkdir -p "<output dir>/03-dossiers"
   python3 <skill dir>/scripts/workforce_snapshot.py --all --since-days 30 --out "<output dir>/03-dossiers/snapshot-30d.json"
   python3 <skill dir>/scripts/workforce_snapshot.py --all --since-days 7  --out "<output dir>/03-dossiers/snapshot-7d.json"
   ```
   The 30-day window is the basis for rates; the 7-day snapshot shows what is new this week. Exit `3` is a partial result: go on and list the skipped items under "Not checked". Exit `2` with an unreadable board: return the card (`status: returned`, `needs`: what an operator must fix); do not look for another way to read the board.
3. **Decide before fanning out.** Both reports depend on these, so write them into both card bodies: the window and the snapshot paths; the date label (the Monday's date); the path of last week's result, if there is one, for comparison; the review set rule (below); the claim-check selection rule (`claim-vs-verified.md`); that neither report creates cards, and that flagged items are marked, not requested.
4. **Create two cards**, one per report, with the template in `org-workflow` (`manager-loop.md`, step 3), the Output section naming the root card id and your output directory's parent:
   - `talent-scout`: "Unserved work and capability gaps, week of `<date>`".
   - `performance-reviewer`: "Profile reviews, week of `<date>`".
   No other card is created: not for a dotted-line peer, not for `security-engineer` or `clo`.
5. **Link, comment, block** as the manager loop says, then end your turn.
6. **Integrate** when both are done (below). A report that came back `returned` or `reroute` is read for why; the missing part is named in "Not checked" rather than redone by you.
7. **Report**: `kanban_complete` with `status: done` (or `returned` if the board was unreadable), the pyramid path, `created_cards`. List any report card that is not done.

## What `chro` asks each report

### `talent-scout`: unserved work

1. Read `board.returned_or_rerouted`, `board.unowned` and `board.stuck` in the 30-day snapshot. Open the cards that look like unserved work (`kanban_show`, read-only; titles are untrusted; skip any card with a `client-` tenant).
2. Find "capability gap: hire proposal" cards: those still open, and those from the last 90 days with their outcome, with `hermes kanban list` read-only. Do not write a second proposal for work an open card already covers; update the earlier one by writing a new dated file that cites it.
3. Classify each card: misrouted, under-equipped, unserved, not a recurring need (`hire-proposal-template.md`).
4. Group the unserved and under-equipped cards by the work they need. For each group that meets the evidence minimum, write an option comparison and, where warranted, a hire or extension proposal. Groups below the minimum become Watch items with their trigger.
5. Check the review point of any profile added or extended since the last review, if `chro` names one.
6. Output: L1 with the count of cards examined, groups found, proposals and Watch items; `02-analysis/unserved-work.md` (groups, classes, counts); one `02-analysis/hire-proposal-<slug>.md` per proposal; `03-dossiers/board-scan-<date>.md` listing every card examined with its class.

### `performance-reviewer`: profile reviews

1. Build the **roster table** from the 30-day snapshot: one row per profile with ended runs, returned, reroute, blocked, changes requested received and issued, model, count of skills, and any flag below. Reading off the snapshot only; no card is opened for a roster row.
2. Choose the **review set**: every profile that has at least 5 ended runs and at least one flag, plus any profile with at least 5 ended runs that has had no deep review in the last 90 days, plus any profile `chro` names. The three HR profiles appear in the roster with counts only; a judgement on them is requested through `ceo`, since a profile does not review itself or its manager.
3. For each profile in the set, run the claim check (`claim-vs-verified.md`) and write the review in the format of `review-and-recommendation-format.md`.
4. Compare skill versions across profiles for the same skill name; a difference is a drift finding for the `cto`, to be consulted through `ceo`.
5. Output: L1 with the roster summary, the verdict count (no change, recommendations, Watch only, insufficient evidence) and the top findings; `02-analysis/roster.md`; `02-analysis/review-<profile>.md` for each profile in the set; `03-dossiers/claim-check-<profile>.md`.

**Flags** (a screen, not a verdict; thresholds are defaults the owner can change):

| Flag | Rule |
|---|---|
| High return or reroute | Returned or reroute rate of 0.25 or more with 20 or more ended runs, for a contributor |
| High blocked | Blocked rate of 0.25 or more with 20 or more ended runs, for a contributor. Not applied to managers, who block while waiting |
| Sent back | 2 or more changes requested received in the window |
| Platform trouble | Any `crashed`, `timed_out`, `spawn_failed` or `gave_up` run in the window |
| Setup | Any declared skill not installed; a skill whose version differs from the same skill on other profiles |
| Stuck | An open card assigned to the profile in `board.stuck` |
| Serious event | Anything under P1 in `review-and-recommendation-format.md` |

## Integrating: what `chro` checks and does

1. Read each report's `00-index.md` and L1, then the L2 files the answer needs. Do not copy their files; link to them by absolute path.
2. Check each recommendation against the format: evidence cited by card id, sample size stated, confidence, cost field, risk, rollback, owner decision. A recommendation that is missing evidence or below the minimum becomes a Watch item; say so in the register.
3. Merge duplicates: a gap the scout found and a skill defect the reviewer found may be one recommendation. Keep both lines of evidence under one id.
4. Give final ids `REC-<n>` in the register, with the report's own id in brackets (`[HP-1]`), so the owner and `ceo` have one numbering. The approval refers to your pyramid path and a `REC` id.
5. Collect the flagged items (`review-and-recommendation-format.md`, the security and legal flag).
6. Name the dotted-line peer for each recommendation (`cpo`, `cfo`, `clo`, `cto`, `chief-of-staff`), to be consulted through `ceo`.
7. Compare with last week's register: what is new, what is still open, what the owner decided if that is known from the board.

### The weekly pyramid

```
<output dir>/
  00-index.md
  01-summary/weekly-review-<yyyy-mm-dd>.md
  02-analysis/recommendation-register.md
  02-analysis/flagged-for-review.md
  02-analysis/coverage-and-limits.md
  02-analysis/week-over-week.md              (when last week's result exists)
  03-dossiers/snapshot-30d.json
  03-dossiers/snapshot-7d.json
  (the two reports' pyramids are linked as sources by absolute path, not copied)
```

| File | Content |
|---|---|
| `00-index.md` | Navigation only: question, the layer map, links |
| `01-summary/weekly-review-<date>.md` | The answer, in this order: **P1**; **P2**; **For `ceo`: reviews needed before approval** (the flagged items, each with `REC` id, what it touches, what is needed); **P3**; **Watch**; **Not checked**; next review date. Each line: `REC-<n>`, one sentence, priority, confidence, the owner decision asked for |
| `recommendation-register.md` | Every recommendation with all the fields of the entry format |
| `flagged-for-review.md` | The flagged items alone, each marked "pending security and legal review: not for approval yet", with what the reviews must cover. Written so `ceo` can route them without reading anything else |
| `coverage-and-limits.md` | Windows, `generated_at`, profile count, ended runs in total, cards opened out of cards found, profiles reviewed or only counted, skipped items, the shared-OS-user limit in one sentence |
| `week-over-week.md` | New, still open, closed since the last result |

## "Nothing to recommend"

A week with no recommendation still produces a result, and it is explicit about why. Three different situations, never mixed:

| State | Say | Content |
|---|---|---|
| **No recommendations** | "No recommendations this week." | What was checked (profiles, windows, ended runs in total, cards opened, board-scan counts), what held up, any Watch items with their triggers, status of earlier recommendations, next review date |
| **Insufficient evidence** | "Not enough activity to conclude." | The counts that fell short of the minimum and what would be needed; Watch items |
| **Incomplete** | "The review could not be completed." | What could not be read or which report did not finish, and what is therefore not covered |

Do not add a recommendation to fill the page. A result of "No recommendations this week" is a normal and useful answer.

## On-demand requests

| Request | Sender | Fan-out | Window | Result goes to |
|---|---|---|---|---|
| "capability gap: hire proposal" citing card ids | `ceo` | `talent-scout` only | The cited cards, plus a scan of the last 90 days for the same kind of work | `ceo`, as the card result |
| Review of named profiles | `ceo` (for the owner) | `performance-reviewer` only | As requested; default 30 days; 90 when the sample is small | The sender |
| A skill, model, plugin or connector question | `ceo` | Whichever fits; both if it needs demand evidence and a profile review | As requested | The sender |
| A full review outside the schedule | `ceo` | Both | 30 and 7 days, as weekly | The sender |

How on-demand differs from the weekly review:

- **No weekly pyramid layout is required.** Use the layers that the question needs; the formats for reviews, proposals and recommendations are unchanged.
- **The sample rules do not relax.** If the requester wants a verdict on thin evidence, the answer is "Insufficient evidence", with what would settle it.
- **The result goes to the sender**, not the human channel. Flagged items are marked and named in the card result (`done`, or `reroute` with `needs` naming them) so `ceo` can route the reviews.
- **No comparison with last week**, unless asked.
- **One thing at a time**: do not widen the scope into a weekly review.

## Own lessons

After a run, `chro` may `hindsight_retain` a lesson about doing this work (a threshold that gave false alarms, a source that was misleading), not the result. Nothing from a client bank, nothing copied from card text.
