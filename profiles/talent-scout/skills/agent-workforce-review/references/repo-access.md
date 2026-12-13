# Repo Access in Proposals and Re-charters

Every profile declares in `profile.yaml` which repositories its role may need. A hire proposal, a re-charter and any recommendation that changes a profile's write classes must state that declaration. This file defines what to state, the team ceilings it is measured against, and where the statement stops.

**HR declares needs; it grants nothing.** A `repo_access` block says what a role may need. It is not a permission, and an approved proposal does not create one. Access exists only when the instance has provisioned and verified an identity for it (see "After approval").

## The declaration

```yaml
repo_access:
  write: [profiles, plugins]    # classes the role may need to push to; [] when none
  read: [application, website]  # classes it only reads or reviews, and that are not in write; [] when none
  review_only: false            # true for a review role; then write is []
```

- **The six classes** are the only values: `profiles` (the org's profiles and skills repository), `plugins` (its own Hermes plugins), `website`, `workflows` (automation workflow definitions), `infrastructure` (infrastructure and deploy configuration) and `application` (product code). Each class is one of these six names. Never write a repository name, path, host or user in a proposal, and never invent a seventh class.
- `read` lists only classes that are not in `write`, because write access includes read.
- A review role is `review_only: true` with `write: []`; its `read` lists the classes it reviews.
- A role with no repository needs states `write: []` and `read: []` explicitly. Leaving the block out is not the same as stating there is no need.
- The repository's validator enforces the shape. HR does not run it; the rollout does.

## One line per class

Under the block, one line for each class in `write` and one for each class in `read`, saying why the role needs it. Tie the reason to the work the role does or to cards that showed the need, not to what a team usually has.

```
write: plugins  - the role changes the org's own plugins when it fixes <kind of work> (cards <ids>)
read:  website  - it checks published pages against the specs it writes; it never pushes there
```

A line without a reason is incomplete. A class with no reason comes out of the block. `write: [], read: []` needs one sentence saying why the role has no repository needs.

## Team ceilings

A ceiling is the most a team's roles are expected to need. It is a limit on what HR may propose without asking more, **not a grant**: most roles need less than their team's ceiling, and the proposal asks only for what the role's work shows.

**The instance's repo-access matrix is authoritative.** The table below is a working copy for drafting proposals. When the two differ (as the request, `ceo` or a copy the requester supplied shows; HR does not search for the matrix), the matrix is right, and HR says so in the proposal, naming the class and the difference, rather than quietly following either. A limit that a class name cannot express (for example `website` for `platform-engineer` is CI files only) lives in the instance's matrix, not in the declaration: the declaration says `website` and nothing more.

| Team or role | Write | Read |
|---|---|---|
| Platform & Reliability | `profiles`, `plugins`, `infrastructure`, `website` (CI files only) | all six classes |
| Delivery | `profiles`, `plugins`, `application`, `website` | `workflows` |
| Automation | `workflows`, `profiles` | none beyond write |
| Developer Experience | `profiles`, `plugins` | `application`, `website` |
| Content Studio | `profiles`, `website` | none beyond write |
| Marketing (`brand-designer`, `seo-specialist`) | `website` | none beyond write |
| Architecture & Planning, Data & ML | `application` | `profiles`, `plugins` |
| Quality & Security, `verifier`, `cto` | none: `review_only: true` | the classes they review |
| Executives and staff | none, unless the role gates a repository | none unless it gates one |

Read the table as follows:

- A proposal for a role in a team **stays inside that team's row**. State it: "inside the ceiling for `<team>`".
- A role that **asks for more** (a write class outside its row, or a read class beyond it) says so in plain words, gives the reason, and marks it **needs the human principal's explicit OK** (below). It is not folded into the rest of the approval.
- A role whose team is not decided yet is measured against the nearest team's row, and the proposal says which and why.
- "CI files only" for `website` means the role writes the repository's continuous-integration files, not its content. The declaration cannot say this; the instance's matrix does, so the proposal names the limit in its reason line and leaves enforcement to the matrix.
- An executive or staff role that gates a repository (for example, it approves what is merged there) states which class and why; otherwise it declares `write: []`.

## When the declaration asks for more than the ceiling

Mark the line, in the proposal or the re-charter and again in the owner summary:

> **Asks for more than the team ceiling: needs the human principal's explicit OK.** Class: `<class>`. Reason: `<why the role needs it that the ceiling does not cover>`.

`chro` lists each such item in its L1 summary under "For `ceo`" (`weekly-review-runbook.md`) so that it reaches the human principal through `ceo`. It is a separate decision from the owner's approval of the option, and the rest of the proposal can be approved without it. HR never assumes the OK.

## After approval

State this follow-up in the proposal, in these words or equivalent:

- After approval, the instance provisions **one identity per profile per repository, with the narrowest scope that works (normally one project; a wider scope, never including a client repository, needs the owner's explicit approval and a recorded reason), never shared with another profile, never for a client repository**, for each repository that belongs to a class in `write`. It then verifies the identity, or records "none needed" (for example when the role will only commit locally and another profile pushes). This happens **before the profile gets cards that change a repository**.
- A class in `read` or a `review_only` role needs no write identity.
- The identities live in the instance's own records, not in the profiles repository, and the profile files carry only the declaration.

HR does not provision, verify or ask for anything in this list. It names the step so the approval checklist has it (`hire-proposal-template.md`, section 13).

## In a re-charter

A **re-charter** is any recommendation that changes what a profile is for or what it is allowed to do: an extension that moves its scope (option C in `hire-proposal-template.md`), a narrowing, the receiving side of a merge, or a change of team. A skill update that leaves the role as it is does not count.

A re-charter states, in a **Repo access** section or field:

1. **Current `repo_access`**: the block the profile declares now. The snapshot does not carry it (`snapshot-script.md`), so take it from the request that asked you or from a copy the requester supplied; if neither gives it, write "current `repo_access` not available: the snapshot does not carry it" and ask `ceo` for it in your result. Never open the profiles repository to find out.
2. **Proposed `repo_access`**: the block after the change, or "unchanged".
3. **The change per class**: each class added, removed or moved between `write` and `read`, with the one-line reason. A class that stays is not repeated.
4. **The ceiling check**: inside the ceiling, or the line above. A change that raises `write` above the team ceiling is flagged for the human principal.
5. **The follow-up** from "After approval" when a write class is added; when one is removed, say that the instance retires the identity it provisioned for it.

A **weekly-review recommendation** of any type that adds, removes or changes a profile's write classes (for example a skill or plugin change that only works if the profile can push to `plugins`) lists the write classes in the same form: the classes, the reason, the ceiling check. A recommendation that leaves the classes alone omits the field.

A **retire or merge** recommendation says where the retired profile's write classes go: to the profile that receives the work (a re-charter of that profile), or nowhere.

## What HR never does here

See `access-and-limits.md`, "Repo access: declarations only".
