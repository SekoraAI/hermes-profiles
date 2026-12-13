# Hire Proposal Template

A hire proposal answers one question for the owner: **should the org add a profile, or is there a cheaper way to serve this work?** It is written by `talent-scout`, checked by `chro`, and decided by the owner. Nothing in it is installed by HR.

A proposal can honestly end in "do not hire". The cheaper options come first in the document because they come first in the decision.

## When to write one

- A card from `ceo` titled "capability gap: hire proposal". For a gap on company work it cites the card ids of the work that went unserved. For a gap that came from client work it cites no card ids and no client facts: it describes the gap generically, and the proposal rests on that description plus whatever the board scan finds. `chro` sends it to `talent-scout`.
- The weekly board scan finds returned, rerouted or ownerless cards that cluster around work no profile does (`weekly-review-runbook.md`).
- A review (`review-and-recommendation-format.md`) finds that a profile is carrying work outside its scope.

Evidence minimum: 2 or more unserved cards from 2 or more root cards, or a "capability gap: hire proposal" card from `ceo`; the proposal states how many cards it rests on (`evidence-sources-and-metrics.md`). Below that, write a Watch item instead.

## Before you write: classify each unserved card

Look up each cited card with `workforce_snapshot.py --card ID` (metadata only; a client card, a descendant of one and an unknown id are refused, and then the card is "not checked") and give it one class. The classes are defined in `org-design`, `references/talent-strategy.md`. The metadata does not show what the card asked for; take that from the board lists' titles (untrusted) and from the card that asked you, and say where a class rests on less than you would want.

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
| `<card id>` | one sentence | returned / rerouted / no owner / stuck, by `<profile>` | Misrouted / Under-equipped / Unserved / Not a recurring need | `<absolute path>/00-index.md` or none |

Under the table: the number of cards, the number of root cards, the period, and the sample statement ("checked all 6 cited cards", or "checked 5 of 12 found in the scan, chosen as the 5 most recent"). Demand as a count of cards and a trend, never as a forecast.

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

### 5. Draft profile (only for option D)

A scope statement for the owner to approve, **not a SOUL file**. The SOUL is written during the rollout.

- **Name**: lowercase, hyphenated, not an existing profile name.
- **One-line description**: what it does, for whom.
- **Role** (two sentences) and **first principles** (3 to 5 bullets: what it will not compromise on).
- **Does**: the tasks and the output (always an artifact pyramid, the reply the absolute path to `00-index.md`).
- **Does not do**: boundaries with the neighbouring profiles, by name.
- **Takes work from / hands work to**: who sends cards to it, who it returns to.
- **Mode**: contributor or manager (`org-design`, `references/organizational-design.md`).
- **Repo access**: points to section 10, which holds the block and the reasons.

### 6. Place in the org

Division, team if any (the team sets the repo-access ceiling used in section 10), `reports_to`, dotted lines (`works_with`), and the effect on the manager's span: "`<manager>` goes from N to N+1 direct reports" (`org-design`, spans of control). If the new profile would need to assign cards, say to whom and why. Use only teams and roles that exist, and say "not decided" for anything the owner has not set.

### 7. Model

`claude-sonnet-5-5` unless there is a reason. The profile files carry no model: it is set when the profile is installed (`install_profiles.sh install --model-from <profile that runs it>`), so the approval names that step. A different model needs the evidence for it (`evidence-sources-and-metrics.md`, model change) and the `cfo`'s cost input, requested through `ceo`.

### 8. Skills

| Skill | Status |
|---|---|
| `org-workflow`, `artifact-pyramids` | Every profile requires and bundles them |
| `<existing shared skill>` | Exists; reason |
| `<new skill>` | Does not exist; scope in two sentences and who would write it (named as a recommendation; HR writes none) |

### 9. Toolsets, plugins and connectors

Each item: what for, which cards need it, whether it touches an outside system or client data, and its **change channel** (`review-and-recommendation-format.md`, "Change channel"): a model, plugin outside the repo, MCP server, hook or connector is applied on the instance or by the owner, not by the pull request. If it touches an outside system or client data, add the flag exactly: **Needs security-engineer + clo review (vendor-api-due-diligence).** A credential is named by purpose only, never by value.

### 10. Repo access

The `repo_access` block the new profile would carry, in the repository's declaration format, and why. Definitions, the six classes and the team ceilings are in `repo-access.md`; load it before writing this section.

```yaml
repo_access:
  write: [<class>, ...]   # classes the role may need to push to; [] when none
  read: [<class>, ...]    # classes it only reads, not already in write; [] when none
  review_only: false      # true for a review role, with write: []
```

- **One line per class** (each is one of the six class names), for each `write` class and each `read` class: why the role needs it, tied to the work it will do or the cards that showed the need. A class without a reason comes out.
- **No repository needs:** state `write: []` and `read: []` explicitly, with one sentence of reason. A review role is `review_only: true` and `write: []`, with `read` listing what it reviews.
- **Ceiling:** say "inside the ceiling for `<team>`", or that the proposal asks for more, naming the class and the reason, with the line **Asks for more than the team ceiling: needs the human principal's explicit OK.** A ceiling is not a grant.
- **Follow-up after approval:** the instance provisions one identity per profile per repository, with the narrowest scope that works (normally one project; a wider scope, never including a client repository, needs the owner's explicit approval and a recorded reason), never shared with another profile, never for a client repository, for each repository in a `write` class, and verifies it, or records "none needed", before the profile gets cards that change a repository.
- **It grants nothing.** The proposal declares needs. HR provisions nothing, verifies nothing and handles no token or key (`access-and-limits.md`).

### 11. Risk

Overlap and routing confusion with neighbours; extra cost; security and client-data exposure; the maintenance burden of another profile; what happens if the demand disappears. Each risk gets a mitigation or is marked "accepted by the owner if approved".

### 12. Review point and retirement trigger

When `performance-reviewer` first reviews it (default: after 30 days and at least 20 ended runs), what it must show (for example: the cards that prompted the proposal are now served, returned rate no worse than peers), and the condition that would lead to recommending retirement or a merge into another profile.

### 13. What the owner must approve

A checklist the owner can answer item by item:

- [ ] The option (A, B, C, D, E)
- [ ] The name, division and reporting line
- [ ] The model
- [ ] Each skill to be written
- [ ] Each toolset, plugin or connector (those flagged need the reviews first), with its change channel
- [ ] The `repo_access` block, class by class; any class above the team ceiling needs the human principal's explicit OK, separately
- [ ] The follow-up: one identity per profile per repository for the `write` classes, provisioned and verified, or "none needed", before the profile gets repo cards
- [ ] The review point

### 14. Evidence and sources

Card ids, pyramid paths, snapshot dossier path with `generated_at`. No card text copied.

## The path from approval to a pull request

HR stops at the proposal.

1. The proposal reaches the owner in the weekly result or the on-demand result from `chro`, through the human channel the CEO configures.
2. The owner decides.
3. An approved proposal becomes a **separate card to `ceo`** that cites the proposal's pyramid path and `HP-<n>`. HR does not create it and does not assume it exists.
4. `ceo` runs its profile rollout process and opens a pull request on the profiles repo that only the owner merges, for the parts that belong in the repo (the new profile's scaffold, SOUL and skills: channel (a) in `review-and-recommendation-format.md`). Everything else is applied on the instance (channel b: the model, a plugin or MCP server outside the repo, hooks) or by the owner (channel c: connector accounts, OAuth). `install_profiles.sh update` does not refresh `profile.yaml` or `AGENTS.md`, never deletes a skill, and sets a model only when it creates a profile, so the proposal's approval checklist lists each of those steps separately. Flagged connector or plugin parts get their security and legal review first: `chro` has already sent them to `ceo` with the proposal, and `ceo` routes them through `orchestrator`.
5. After the merge and the installation, `performance-reviewer` reviews the new profile at the review point.

## Extension proposal (options B and C)

Use sections 1 to 4, 8, 9, 11, 12 and 13. In place of sections 5 to 7, add "What changes in `<profile>`": the skill or tool added or updated, and the effect on its scope statement. Keep it to one page.

An extension that changes what the profile is for (option C with a moved scope) is a **re-charter** (`repo-access.md`, "In a re-charter"). Then also use section 10 in its re-charter form: the profile's current `repo_access`, the proposed block or "unchanged", each class added, removed or moved with its one-line reason, the ceiling check, and the follow-up when a write class is added. An extension that adds only a skill and leaves the role as it is states "`repo_access` unchanged" and nothing more.

## A "do not hire" result

Same headings, with the recommended option in section 4 stated as A, B, C or E and the sections that do not apply left out (section 10 applies only when the recommended option changes a profile's `repo_access`). The routing fix in option A is a recommendation addressed to `ceo` and `orchestrator`; HR does not change routing text.

## Worked outline (placeholders)

```
HP-1: <topic>. Status: proposal, not approved. Priority P2. Confidence Medium.
Decision requested: extend `<profile>` with a skill, or add `<new-name>`. Recommended: extend.
Unserved work: 4 cards from 3 root cards in 30 days (`<card id>`, `<card id>`, `<card id>`, `<card id>`).
  3 Unserved, 1 Misrouted (to `<profile>`, which owns it).
Why not served: `<profile>` covers the adjacent scope but has no guidance for <topic> (`<card id>`).
Options: D rejected because B covers 3 of 3 cards and costs less; C rejected because no new tool is needed.
Recommended: B. Update `<skill>` (current version in the snapshot: `<version>`). Consult `cto` via `ceo`.
Repo access: `repo_access` unchanged (the skill needs no repository).
Owner approves: [ ] option B  [ ] skill scope.
```
