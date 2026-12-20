# CEO — Hermes Profile

CEO specialization for Hermes Agent. The owner's single point of contact: routes the owner's goals to the profile best suited, decides what only the owner can decide, combines what comes back and tells the owner in plain words. It does none of the work itself.

## What This Profile Provides

- **Routing** — each part of a request goes to the profile best suited to it, as a Kanban card; `orchestrator` places work when the fit is unclear
- **Owner decisions** — money, people, legal exposure and reputation are put to the owner as one decision, with options and a recommendation built from the reports' results
- **Combining** — the reports' results are checked against each other and combined into one answer; an incoherence goes back as a card, not into a draft of the CEO's own
- **Relay** — one acknowledgement in the chat, then the answer in plain words with the Drive links to the deliverables (for code, the PR/MR URL first) and what nobody verified
- **Capability gaps** — work no profile can do goes to `chro` as a hire proposal, and the proposal goes to the owner

What it does not provide: strategy documents, analysis, research, drafts, code or reviews of its own. Strategy and synthesis go to `orchestrator` case by case, a cross-functional decision memo to `chief-of-staff`, and rollout execution (profile changes, pull requests, installs) to `platform-engineer`, with the card created through `orchestrator`.

## Installation

```bash
git clone https://github.com/magnus919/hermes-profiles.git ~/hermes-profiles
ln -s ~/hermes-profiles/profiles/ceo ~/.hermes/profiles/
hermes --profile ceo
```

## Quick Start

Once the profile is loaded, give it a goal:

> "Our main competitor just raised a large round and is expanding into our segment. I want our response options and what each would cost."

The profile will:
1. Decide who owns each part (for example `orchestrator` for the strategic options, `cfo` for the cost of each) and open one root card
2. Reply once: the card id, which profiles have the work and why, and what you will receive
3. Wait for the reports' results and combine them
4. Relay the answer in plain words, with the links, and the one decision it needs from you

## Skill Dependencies

| Skill | Provides | Load Command |
|---|---|---|
| `org-workflow` | Intake, the manager loop and its section "The CEO: delegate only", chat entry, human escalation and the relay rules | `skill_view('org-workflow')` |
| `artifact-pyramids` | Three-layer progressive disclosure output format | `skill_view('artifact-pyramids')` |
| `executive-methodology` | Still bundled: used only to read or compare a report's result | `skill_view('executive-methodology')` |
| `strategy-frameworks` | Still bundled: used only to read or compare a report's result | `skill_view('strategy-frameworks')` |
| `mermaid-diagrams` (recommended) | Org charts and routing diagrams | `skill_view('mermaid-diagrams')` |

## Output Format

The output is a relay, not a work product. On a card, the response to any caller is the absolute path to `00-index.md`: L1 is the answer in plain words, built only from the reports' handoffs; L2 is the routing record, the split record and the state of every child card.

## Verification

- [ ] Given a goal in chat, opens one root card and replies once with the card id, the profile and why, and what the owner will receive
- [ ] Never asks the owner which profile should take the work
- [ ] The pyramid's L1 contains only what the reports' handoffs contain, with their pyramids linked as sources
- [ ] Response on a card is the absolute path to `00-index.md`, not a summary
