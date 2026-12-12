# Client Tenant Rule

How the client-data rule in the `org-workflow` skill applies to automation work. That skill defines it ("Client data stays in its client's bank"); this file does not restate it differently. Read the rule there; here is what it means for a workflow, an export, a merge request and a build.

## The rule applied

**Client data** is anything taken from a client's systems, records or documents, and personal data about a client's staff or customers. In automation work that includes:

- workflow or automation exports that come from a client's instance (they can hold the client's credentials, URLs, node settings and data);
- pinned data, sample payloads and test inputs taken from a client's system;
- execution output, logs and error messages from a client's systems;
- screenshots, credentials listings and configuration of the client's accounts.

Handle it **only on cards whose tenant is `client-<slug>`**. On those cards `hindsight_retain` and built-in memory writes are refused and the finished card is stored in the client's own bank (this behaviour comes with `org-workflow` 1.6.0; a profile whose `org-workflow` copy is older than 1.6.0 does not have it, and then client work is returned to the manager). Client data never goes on a card without that tenant. Facts about the relationship itself (the client's name, scope, price, status) are company knowledge and belong on ordinary cards.

**The pyramid and the card text on a client card contain no client data, only references**: which file in the client's repository, which node or step, what was found, with every value redacted. A pyramid is a file in the company's shared work directory, which syncs, keeps version history and is readable by every member of that drive: that is not the client's bank. Anything that must be kept goes in the client's repository or in Sean's client storage, as Sean decides on the client's root card.

## Before any client work

1. **Check the tenant.** If the request involves a client's systems or data and the card's tenant is not `client-<slug>`, stop. The manager does not create the specialist's card. A specialist returns the card. Nobody puts the data on the card to "see if it works".
2. **Licensing first.** Before the first build for a client, the manager sends the question to `clo` (see `triage.md`): the work, the platform's licence terms for the client's use (for n8n: the Sustainable Use License and the Enterprise License, any community nodes, and the open questions in `n8n-workflow-engineering` `references/licensing-and-client-work.md`), the contract, any personal data. No client build starts without the answer on the root card. For n8n the answer is the `clo`'s determination plus n8n's written reply, or Sean's written decision to proceed without it.
3. **High risk.** Client work is High risk in triage: `security-engineer` input is recorded before the card is sent, and a pass on the final diff before the verdict.
4. **Access gate.** No client build starts until Sean has written on the client's root card: (a) the repository and its host; (b) a separate service account on the client's side, one project, Developer role, with an expiry no longer than the engagement; (c) where its token is kept (not a company `.env`: every profile on the shared Mac can read every `.env`, which would defeat the tenant boundary); (d) that the clone is deleted when the card closes; (e) who merges on the client's repository (no agent does). Until then client work is "return to manager".

## Where client builds run

| Rule | Meaning |
|---|---|
| **Client-owned infrastructure only** | The client's equipment, VPS or cloud account, held and paid for by the client. Never a Sekora machine, account or instance |
| **Sekora is the remote operator** | Sekora builds, configures and maintains the automation and the n8n application on the client's infrastructure, through accounts the client grants and can revoke. Sekora does not host |
| **The client pays** | Hosting, and the keys for any AI services the automation calls, contracted and paid by the client directly with the provider. Sekora does not front, mark up, resell or invoice hosting, n8n plans or AI usage. Sekora keys are never used |
| **The client is the licensee** | n8n is pulled from n8n's own distribution onto the client's infrastructure under n8n's license terms. The client holds any n8n license key. Sekora supplies no copy, image, fork or modified build of n8n |
| **Git-only stays git-only** | A specialist that works git-only (such as the n8n engineer) builds in a repository and does not log in to the client's systems or instance. Any access arrangement to client systems is Sean's decision, written on the client's root card |
| **The live-access profile does not work on client cards** | The `n8n-operator`'s key and instance are Sekora's, and its `.env` is readable by every profile on the shared Mac. It returns any card whose tenant is `client-<slug>`. Live access to a client's instance exists only if Sean writes it on the client's root card, with a separate key kept where no other profile can read it. Until then a client's workflow reaches the team as a sanitised artifact from Sean (`triage.md`, option (a)) |

If a request would run client automation on a Sekora machine or with a Sekora key, the manager does not accept it; it goes to `cto`.

## Repositories

Where a client's build lives is decided per client by Sean and written on the client's root card (access gate above). The card names the repository. If it names none, the specialist returns the card and commits nothing. No client material, including anonymised exports, goes into a Sekora repository such as the company's own workflow repository.

## Reporting

- Client data appears only on cards with the client's tenant, as references, never as values; what has to be kept goes where Sean decided, never in a committed file of a Sekora repository and never in a pyramid in the shared work directory.
- Reports that reach ordinary cards, the board or chat summarise results without client data.
- If client data reached a card without the tenant, a repository, a pyramid or a memory: stop, tell the manager, who tells Sean and `security-engineer`. Treat it like a committed secret (`incident-response.md`).

## Checklist

- [ ] Card tenant is `client-<slug>`, and matches the data classes in the intake
- [ ] The profile's `org-workflow` copy contains the client rule (1.6.0 or later)
- [ ] `clo` answered the first-build licensing question (root card)
- [ ] n8n license: client is the licensee, contracts providers directly; n8n's written reply or Sean's decision, and dated license copies, on the root card
- [ ] `security-engineer` input recorded
- [ ] Access gate written on the root card (repository, separate account, token location, clone deletion, who merges)
- [ ] Target is the client's own infrastructure; client pays hosting and AI keys
- [ ] No client data in any committed file, Sekora repository, ordinary card, pyramid or memory
