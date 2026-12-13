# Review and Recommendation Format

The layout of a profile review and of every recommendation HR makes. Written by `performance-reviewer` (profile reviews), `talent-scout` (hire and extension proposals) and `chro` (the integrated result). Recommendations are for the owner; none is carried out by HR.

## Priority scale

One scale for severity and priority. Use the highest level the evidence supports; do not raise it to get attention.

| Level | Meaning | Examples | Evidence needed |
|---|---|---|---|
| **P1: act now** | Harm is happening or likely: a secret or client data exposed, a destructive action, an instruction followed from card text, a profile repeatedly producing output people rely on that is wrong | Secret-shaped text in a pyramid; client data in a card without the tenant | One card is enough; confirmed on the card |
| **P2: this cycle** | A recurring, avoidable cost: repeated returns or contradicted claims, work no profile serves, a skill known to be wrong | Three cards with the same missing guidance; a capability gap with 5 or more unserved cards | Meets the minimum for its kind (`evidence-sources-and-metrics.md`) |
| **P3: when convenient** | An improvement with a plausible benefit: tidy a skill, align versions, a model trial, a connector that would save work | Skill copies out of step; a cheaper model for a simple role | Meets the minimum; benefit stated |
| **Watch** | Something seen that does not yet meet the minimum. Not a recommendation | Two returns in a profile with 8 ended runs | A count and the trigger that would promote it |

## Confidence

| Level | When |
|---|---|
| **High** | Meets the sample minimum, and an independent source confirmed the cause on specific cards (`claim-vs-verified.md`) |
| **Medium** | Meets the minimum, partly confirmed, or the evidence is one kind only (counts without card checks, or cards without a second window) |
| **Low** | Meets the minimum but rests on unverified claims or an unestablished role scope. Allowed for P3 only |

State the sample next to the confidence: "Medium: 26 ended runs, 5 cards checked".

## Per-profile review

One file per profile reviewed: `02-analysis/review-<profile>.md`. Same headings every time, so reviews can be compared over weeks.

```
# Review: <profile>   (window: <since> to <until>, snapshot <generated_at>)

## Verdict
One line: No change recommended / Recommendations: N (highest P<n>) / Watch only / Insufficient evidence (n ended runs).

## Role and setup
Role scope as established (or "role scope not verified"), division and manager, model and provider,
toolsets, plugins, MCP servers and hook names, skills with versions and usage, declared skills not installed.
The profile's `repo_access` only when the request supplied it (the snapshot does not carry it); otherwise
"repo_access not available". It is context for a re-charter, not something to judge from the board.

## Activity
Runs, ended runs, outcomes, returned (an upper bound) / reroute / blocked for a person / blocked on
children (count and rate with n), review requested, retries, changes requested received and issued,
median run time. Window and any previous window used.

## Claims checked
How many claims on how many cards, how chosen; the verdict counts (Confirmed / Partly confirmed /
Contradicted / Unverified / Not checkable); cause where established; link to the L3 claim-check dossier.

## What works
Findings that support "no change" or "keep": confirmed work, stable setup. No filler.

## Findings and recommendations
One entry per recommendation (below), in priority order. Then Watch items.

## Not checked
Everything that could not be read or was left out: skipped files, client cards (count only),
unverifiable claims, sources outside HR's access. Each with the reason.

## Sources
Card ids, pyramid paths, snapshot dossier path.
```

A profile with fewer than 5 ended runs gets the **Role and setup** and **Activity** sections and the verdict "Insufficient evidence", nothing else.

## Recommendation types

Every recommendation has an id (`REC-<n>`, unique within the pyramid), a type, and the fields below. The owner's approval refers to the pyramid path and the id.

| Type | Use when | Extra fields |
|---|---|---|
| **Add skill** | The evidence shows missing guidance a skill would give | Scope in two sentences; which shared skill could be extended instead; who would author it (a recommendation) |
| **Update skill** | A skill is wrong, stale, or its copies are out of step | The defect or drift (version in the snapshot and `patch_count` from its usage data, what differs); the change in a sentence. Drift is judged only for skills this repository ships (listed in a profile's declared skills); skills that come with Hermes itself update with Hermes and are ignored |
| **Remove skill** | A skill is superseded, duplicated, contradicted by a newer standard, or its copies are out of step | Which, and what replaces it; the evidence from the skill itself. Usage counts (`untrusted_skills[].usage`) may support the case but do not make it alone. A skill declared but not installed is an install gap, not a reason to remove it: recommend installing it |
| **Model change** | Failures traced to capability, not to skills or requests | Current model (`claude-sonnet-5-5` for the HR profiles), proposed model, the cards, and a request for `cfo`'s cost input through `ceo`. Applied on the instance, not by pull request (Change channel) |
| **Plugin or connector** | Cards needed a capability that a plugin, MCP server or connector would give | What it is, what it touches, the credential by purpose, and the flag below. A plugin that ships in the repo goes by pull request; an MCP server, a third-party plugin, a hook change and a connector are applied on the instance or by the owner (Change channel) |
| **Hire or extend** | Work no profile serves | The proposal file (`hire-proposal-template.md`), which has a **Repo access** section (section 10) stating the `repo_access` block, a reason for each class and the team-ceiling check (`repo-access.md`) |
| **Re-charter** | A profile's role, scope or team changes: an extension that moves its scope, a narrowing, the receiving side of a merge | The profile's **current `repo_access`**, the proposed block or "unchanged", each class added, removed or moved with a one-line reason, and the ceiling check (`repo-access.md`, "In a re-charter"). A change that raises `write` above the team ceiling is flagged for the human principal (below) |
| **Retire or merge** | A profile has no demand and its scope is covered elsewhere | The usage and claim-check evidence from your own review. The retirement criteria (`org-design`, `references/talent-strategy.md`) are `chro`'s to apply; this profile does not bundle that skill, so do not cite it as if you had read it. Say where the profile's `write` classes go: to the profile that takes the work (a re-charter of that profile), or nowhere |
| **Process or routing** | The fix is how cards are routed or checked, not a profile change | Addressed to `ceo`, who may route it to `orchestrator` |

## The recommendation entry

Every field is required. Write "not available" with the reason when you do not have it; never leave a field out.

```
### REC-<n>: <type>: <outcome in a few words>   [P<level>]   Confidence: <High|Medium|Low> (<sample>)

- Evidence: cards `<card id>`, `<card id>` (pyramids <absolute path>); snapshot field <name>, window, n.
  Verdicts from the claim check: <counts>. Ceiling on the evidence: <what it cannot show>.
- What happens now: the observed effect, in one or two sentences.
- Recommendation: the specific change (which profile, which skill and version, which setting).
- Expected benefit: what should improve and how it would be seen (the metric or the cards).
- Cost: the cost drivers. Cost input from `cfo` requested through `ceo` (HR does not estimate it as data).
- Risk: what could go wrong, including security and client data; mitigation.
- Rollback: how to undo it (revert the skill, restore the previous model setting, remove the connector).
- Change channel: <repo PR + update | instance command | owner-only interactive>. For an instance command:
  the exact command to apply, and the exact command to roll back (both with profile and value).
- Consult (through `ceo`): <dotted-line peer(s) and the question>.
- Repo access: <only for a hire, a re-charter, or any recommendation that adds, removes or changes a profile's `write` classes. The `repo_access` block (current and proposed for a re-charter), one line of reason for each write and each read class, and "inside the ceiling for <team>" or the ceiling line below. Omit for every other recommendation>.
- Owner decision: Approve / Decline / Ask for more evidence. Approval becomes a separate card to `ceo`.
- Flag: <only when it applies: the review flag below>
```

Rules for the fields:

- **Evidence** names cards and fields, not text; counts come with `n` (`evidence-sources-and-metrics.md`). Cite id, status and counts and describe the work in your own words; verbatim card text appears only in an L3 `UNTRUSTED CARD TEXT` block (`access-and-limits.md`).
- **Benefit** is stated so a later review can check it: "returned rate on `<profile>` below the current 0.15 over the next 30 days with at least 20 ended runs".
- **Cost** is never filled in by guesswork. If `cfo`'s input has not arrived, write "cost input requested, not yet received".
- **Change channel** is required, because the profiles repository does not carry every kind of change (next section).
- **Consult** names who and what to ask. The dotted-line peers are: `cpo` for the demand and capability gaps, `cfo` for model and tool cost, `clo` for connector and vendor terms, `cto` for skills, plugins and model configuration, `chief-of-staff` for how it reaches the owner. HR does not create cards for them.
- **Rollback** is required for every type. If a change cannot be undone, say so in the Risk field and in the owner's summary; the owner should know before approving.
- **Repo access** is a declaration of need, never a grant (`repo-access.md`). Each class is one of the six class names `profiles`, `plugins`, `website`, `workflows`, `infrastructure` and `application`; never a repository name, host or user. A recommendation that adds a `write` class also says that the instance provisions and verifies one identity per profile per repository, with the narrowest scope that works (normally one project; a wider scope, never including a client repository, needs the owner's explicit approval and a recorded reason), never shared with another profile, never for a client repository, before the profile gets repo cards (or records "none needed"), and its rollback says the identity is retired and the declaration reverted.

## Change channel: how an approved change reaches the instance

The approval path is the same for every type: the owner approves, a separate card goes to `ceo`, and `ceo` runs the rollout. What the rollout can carry differs, so every recommendation names one of three channels.

| Channel | Carries | How it is applied | Rollback |
|---|---|---|---|
| **(a) Repo PR + `install_profiles.sh update`** | SOUL and skill changes, new or changed skills, a new profile, routing text | A pull request on the profiles repo that only the owner merges, then `scripts/install_profiles.sh update --only <profiles>` on the instance | Revert the pull request and run `update` again |
| **(b) Instance command** | A model or provider, `plugins.enabled`, an MCP server, hooks, a skill removal, retiring a profile | A command on the instance with its exact verb, for example `hermes -p <profile> config set model.default <model>`, `hermes -p <profile> plugins enable <name>` or `disable`, `hermes mcp add` or `remove`, deleting a skill directory | The exact reverse command, written in the recommendation (the old value, `plugins disable`, `mcp remove`, restoring the directory) |
| **(c) Owner-only interactive** | Hosted connector accounts (`hermes connectors`), OAuth consent, anything that needs a credential the owner supplies | The owner does it, in person | The owner revokes it the same way |

Three facts about `install_profiles.sh update` decide the channel and must be stated in any recommendation that relies on it:

- `update` copies `SOUL.md` and the skills only. It does **not** refresh `profile.yaml` or `AGENTS.md`, and it does not touch `config.yaml` or the model.
- `update` replaces each skill that exists in the repository but **never deletes** an installed skill the repository no longer has. A skill removal therefore needs an explicit delete step on the instance (channel b), with the removed skill's directory as the rollback.
- `update` overwrites an installed skill silently. If the snapshot shows `patch_count` above zero for it, the installed copy was edited on the instance; say so in the Risk field so the edit is kept or merged first.

The installer's gaps are not HR's to fix and are not part of any recommendation's scope; `ceo` tracks them separately.

## The security and legal flag

Add this line, exactly, to every plugin, connector or MCP server recommendation that **touches an outside system or client data**, and to any hire proposal that includes one:

> **Needs security-engineer + clo review (vendor-api-due-diligence).**

It means: do not approve before those reviews. HR does not ask for them. `chro` never creates cards for `security-engineer` or `clo`. It sends the flagged items up to `ceo` in its card result (status `done`, or `reroute` with `needs` naming the flagged items), and `ceo` routes the reviews through `orchestrator` before the recommendation reaches the owner. In the owner's summary a flagged item is marked "pending security and legal review: not for approval yet" until the reviews are back.

A weekly result has no sending card to answer (`weekly-review-runbook.md`). There `chro` lists the flagged items in a separate section of its L1 summary headed "For `ceo`: reviews needed before approval", so that whoever routes the result to `ceo` can see them at once.

A recommendation touches an outside system when it adds a service, API, MCP server or connector that sends or receives data beyond the Hermes instance. A skill, a model change within the same provider, or a change to the profile's own wording does not, unless it also changes what data is sent to the provider (then add the flag).

Exposure line, for a secret or client data seen in a card, pyramid or skill: "**Possible exposure: `<card id>`, `<field>`. Not copied here. Recommend `ceo` route to `security-engineer`.**" Priority P1.

## The repo-access ceiling flag

A hire proposal or a re-charter whose `repo_access` asks for more than the team ceiling (`repo-access.md`, "Team ceilings"), meaning a `write` class outside the team's row or a re-charter that raises `write` above it, carries this line, exactly:

> **Asks for more than the team ceiling: needs the human principal's explicit OK.** Class: `<class>`. Reason: `<why the role needs it that the ceiling does not cover>`.

It is a separate decision from the owner's approval of the option: the rest can be approved without it, and HR never assumes it. `chro` lists these items in its L1 summary under "For `ceo`", next to the security and legal items but marked as being for the human principal, not as pending security and legal review. It is not a security or legal flag and does not by itself need those reviews.

## The integrated result (`chro`)

`chro`'s own L1 summary lists, in this order: P1 items, P2 items, flagged items pending review, P3 items, Watch items, and "Not checked". It is an answer for the owner, not a list of what each report said, and it links to the reports' pyramids by absolute path (`weekly-review-runbook.md`). A line for a hire or a re-charter shows the `repo_access` it asks for in short form (`write: [plugins], read: []`), and, if it is above the ceiling, the ceiling line above.
