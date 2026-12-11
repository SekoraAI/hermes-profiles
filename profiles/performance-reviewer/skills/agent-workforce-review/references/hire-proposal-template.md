# Hire Proposal Template

A hire proposal answers one question for the owner: **should the org add a profile, or is there a cheaper way to serve this work?** It is written by `talent-scout`, checked by `chro`, and decided by the owner. Nothing in it is installed by HR.

A proposal can honestly end in "do not hire". The cheaper options come first in the document because they come first in the decision.

## When to write one

- A card from `ceo` titled "capability gap: hire proposal", which cites the card ids of the work that went unserved. `chro` sends it to `talent-scout`.
- The weekly board scan finds returned, rerouted or ownerless cards that cluster around work no profile does (`weekly-review-runbook.md`).
- A review (`review-and-recommendation-format.md`) finds that a profile is carrying work outside its scope.

Evidence minimum: 2 or more unserved cards from 2 or more root cards, or a "capability gap: hire proposal" card from `ceo`; the proposal states how many cards it rests on (`evidence-sources-and-metrics.md`). Below that, write a Watch item instead.

## Before you write: classify each unserved card

Open each cited card (`kanban_show`, read-only; never one with a `client-` tenant) and give it one class. The classes are defined in `org-design`, `references/talent-strategy.md`.

| Class | Meaning | Usual fix |
|---|---|---|
| **Misrouted** | A profile exists whose scope covers it; the card went elsewhere | Routing: a note for `ceo` or `orchestrator`. Not a hire |
| **Under-equipped** | The right profile exists but lacked a skill, tool, connector or model | Update a skill, add a skill, extend the profile |
| **Unserved** | No profile's scope covers it | Extend a profile if the scope is adjacent; otherwise a new profile |
| **Not a recurring need** | A one-off | Do nothing, or a one-off card to an existing profile |

Only the cards classed **Unserved** count toward a new profile. If fewer than 2 remain, the proposal says so and the recommendation is not a hire.

## Layout of the proposal file

One proposal per file: `02-analysis/hire-proposal-<slug>.md` in your pyramid. Use these headings in this order.

### 1. Decision requested

One sentence naming the options and your recommendation: "Choose between extending `<profile>` with a skill and adding a new profile `<name>`; recommended: the skill." Add the proposal id `HP-<n>`, status "Proposal, not approved", priority and confidence (`review-and-recommendation-format.md`).

### 2. Unserved work

| Card | What was needed (own words) | What happened | Class | Pyramid |
|---|---|---|---|---|
| `<card id>` | one sentence | returned / rerouted / no owner / stuck, by `<profile>` | Misrouted / Under-equipped / Unserved / One-off | `<absolute path>/00-index.md` or none |

Under the table: the number of cards, the number of root cards, the period, and the sample statement ("opened all 6 cited cards", or "opened 5 of 12 found in the scan, chosen as the 5 most recent"). Demand as a count of cards and a trend, never as a forecast.

### 3. Why existing profiles could not serve it

For each of the 1 to 3 profiles nearest to the work:

- what the profile covers (from its declared skills, Org Position and handoffs; "role scope not verified" if it could not be established);
- what stopped it serving the work (scope, missing skill, missing tool, model), with the card id;
- what it would take to close the gap.

Include the dotted-line peer you would ask: `cpo` whether the demand is real and wanted, `cto` about platform, skill and plugin fit, `cfo` about cost, `clo` about connector and vendor terms. These are consulted **through `ceo`**: say who and what to ask; do not create the card.

### 4. Options compared

| Option | What it covers | Cost (to be confirmed by `cfo`) | Risk | Rollback |
|---|---|---|---|---|
| A. Routing fix: change who receives this work | Misrouted cards | Lowest | The same confusion returns | Revert the routing note |
| B. Update or add a skill on an existing profile | Under-equipped cards | Skill authoring and maintenance | The skill adds to the profile's context load | Remove or revert the skill |
| C. Extend an existing profile: skill, toolset, connector, model | Adjacent scope | As B, plus the tool's cost | Scope creep: the profile does two jobs | Revert the profile change |
| D. New profile | Work with its own role, boundaries and output contract | Highest: another profile to review, maintain and keep consistent | Overlap, routing confusion, maintenance | Retire the profile (`org-design`, `references/talent-strategy.md`, retirement) |
| E. Do nothing | Nothing | None | The work stays unserved | Not applicable |

State the **recommended** option and why. If you recommend D, write one sentence for each of A, B and C saying why it does not cover the work. If you cannot, the recommendation is not D.

### 5. Draft profile (only for options C and D)

A scope statement for the owner to approve, **not a SOUL file**. The SOUL is written during the rollout.

- **Name**: lowercase, hyphenated, not an existing profile name.
- **One-line description**: what it does, for whom.
- **Role** (two sentences) and **first principles** (3 to 5 bullets: what it will not compromise on).
- **Does**: the tasks and the output (always an artifact pyramid, the reply the absolute path to `00-index.md`).
- **Does not do**: boundaries with the neighbouring profiles, by name.
- **Takes work from / hands work to**: who sends cards to it, who it returns to.
- **Mode**: contributor or manager (`org-design`, `references/organizational-design.md`).

### 6. Place in the org

Division, team if any, `reports_to`, dotted lines (`works_with`), and the effect on the manager's span: "`<manager>` goes from N to N+1 direct reports" (`org-design`, spans of control). If the new profile would need to assign cards, say to whom and why. Use only teams and roles that exist, and say "not decided" for anything the owner has not set.

### 7. Model

`claude-sonnet-5-5` unless there is a reason. A different model needs the evidence for it (`evidence-sources-and-metrics.md`, model change) and the `cfo`'s cost input, requested through `ceo`.

### 8. Skills

| Skill | Status |
|---|---|
| `org-workflow`, `artifact-pyramids` | Every profile requires and bundles them |
| `<existing shared skill>` | Exists; reason |
| `<new skill>` | Does not exist; scope in two sentences and who would write it (named as a recommendation; HR writes none) |

### 9. Toolsets, plugins and connectors

Each item: what for, which cards need it, whether it touches an outside system or client data. If it does, add the flag exactly (`review-and-recommendation-format.md`): **needs security-engineer + clo review (vendor-api-due-diligence)**. A credential is named by purpose only, never by value.

### 10. Risk

Overlap and routing confusion with neighbours; extra cost; security and client-data exposure; the maintenance burden of another profile; what happens if the demand disappears. Each risk gets a mitigation or is marked "accepted by the owner if approved".

### 11. Review point and retirement trigger

When `performance-reviewer` first reviews it (default: after 30 days and at least 20 ended runs), what it must show (for example: the cards that prompted the proposal are now served, returned rate no worse than peers), and the condition that would lead to recommending retirement or a merge into another profile.

### 12. What the owner must approve

A checklist the owner can answer item by item:

- [ ] The option (A, B, C, D, E)
- [ ] The name, division and reporting line
- [ ] The model
- [ ] Each skill to be written
- [ ] Each toolset, plugin or connector (those flagged need the reviews first)
- [ ] The review point

### 13. Evidence and sources

Card ids, pyramid paths, snapshot dossier path with `generated_at`. No card text copied.

## The path from approval to a pull request

HR stops at the proposal.

1. The proposal reaches the owner in the weekly result or the on-demand result from `chro`, through the human channel the CEO configures.
2. The owner decides.
3. An approved proposal becomes a **separate card to `ceo`** that cites the proposal's pyramid path and `HP-<n>`. HR does not create it and does not assume it exists.
4. `ceo` runs its profile rollout process and opens a pull request on the profiles repo that only the owner merges. Flagged connector or plugin parts get their security and legal review first: `chro` has already sent them to `ceo` with the proposal, and `ceo` routes them through `orchestrator`.
5. After the merge and the installation, `performance-reviewer` reviews the new profile at the review point.

## Extension proposal (options B and C)

Use sections 1 to 4, 8, 9, 10, 11 and 12. In place of sections 5 to 7, add "What changes in `<profile>`": the skill or tool added or updated, and the effect on its scope statement. Keep it to one page.

## A "do not hire" result

Same headings, with the recommended option in section 4 stated as A, B, C or E and the sections that do not apply left out. The routing fix in option A is a recommendation addressed to `ceo` and `orchestrator`; HR does not change routing text.

## Worked outline (placeholders)

```
HP-1: <topic>. Status: proposal, not approved. Priority P2. Confidence Medium.
Decision requested: extend `<profile>` with a skill, or add `<new-name>`. Recommended: extend.
Unserved work: 4 cards from 3 root cards in 30 days (`<card id>`, `<card id>`, `<card id>`, `<card id>`).
  3 Unserved, 1 Misrouted (to `<profile>`, which owns it).
Why not served: `<profile>` covers the adjacent scope but has no guidance for <topic> (`<card id>`).
Options: D rejected because B covers 3 of 3 cards and costs less; C rejected because no new tool is needed.
Recommended: B. Update `<skill>` (current version in the snapshot: `<version>`). Consult `cto` via `ceo`.
Owner approves: [ ] option B  [ ] skill scope.
```
