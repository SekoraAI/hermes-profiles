# Licensing and Client Work

## Not legal advice; reviewed by `clo` 2026-12-10

This file quotes the license terms as the docs and the license files stated them when they were read (2026-12-10), says what those words permit and prohibit, and records the `clo`'s working status per scenario (the `clo`'s review of 2026-12-10). It is not legal advice and it does not decide any point marked OPEN or CONFIRM. A card that raises a licensing question goes to the manager and the `clo`, not to the engineer to decide.

Gate for client work: no client build starts until the client's root card holds (1) the `clo`'s written determination for that client, and (2) either n8n's written reply to the remote-operator question (Sean sends it to license@n8n.io) or Sean's written decision to proceed without it. Nothing else in this file's question list blocks a build unless the `clo` says so on the root card. Where this file marks a point OPEN or AMBIGUOUS, the quoted text supports more than one reading.

Re-check before every client build: n8n edits its FAQ and its paid terms often (its paid terms have had several versions in 2026). Compare the live pages with the dated copies on the root card.

Quote note: sentences are quoted from the sources below. Typographic quotation marks and apostrophes were straightened, dash characters inside quotations were replaced by plain hyphens to follow the repository's style, link syntax was removed and line breaks were collapsed. No words were changed; an ellipsis marks any omission. The GitHub license files and the FAQ can change; what was read is what was served on 2026-12-10.

## Sources

| Source | URL |
|---|---|
| Community license page | https://docs.n8n.io/n8n-community-license |
| License FAQ | https://docs.n8n.io/n8n-community-license/community-license/license-faq |
| Sustainable Use License (SUL) text | https://github.com/n8n-io/n8n/blob/master/LICENSE.md |
| n8n Enterprise License text | https://github.com/n8n-io/n8n/blob/master/LICENSE_EE.md |
| Editions and what Community lacks | https://docs.n8n.io/deploy/host-n8n/community-edition-features |
| Feature availability | https://docs.n8n.io/administer/understand-feature-availability |
| License keys | https://docs.n8n.io/deploy/host-n8n/configure-n8n/manage-your-license |
| OEM | https://docs.n8n.io/deploy/host-n8n/deploy-as-an-oem-integration |
| Telemetry and licence reporting | https://docs.n8n.io/privacy-and-security |

The pricing page was read by the `clo` on 2026-12-10 (Business: "For companies with < 100 employees", self-hosted only; Enterprise: Cloud or self-hosted); it is n8n's own source of truth and changes. n8n's Self-Serve Terms (26 October 2026) and Master Enterprise Terms (08.2026) were read; the Self-Hosted Enterprise Terms, Cloud Enterprise Terms, Acceptable Use Policy and AI Terms were not. Pricing: https://n8n.io/pricing/. Legal index: https://n8n.io/legal/. Terms read: https://n8n.io/legal/self-serve-terms/ and https://n8n.io/legal/master-enterprise-terms/.

## Which license applies to what

- "n8n uses the Sustainable Use License and n8n Enterprise License. These licenses are based on the fair-code model." https://docs.n8n.io/n8n-community-license
- "The Sustainable Use License applies to all our source code hosted in our main GitHub repository except: Content of branches other than master. Source code files that contain `.ee.` in their file name. These are licensed under the n8n Enterprise License." Same page. The docs page presents two exceptions as a list and "These are licensed under the n8n Enterprise License" follows the second. LICENSE.md is stricter on both: content of branches other than the main branch "are not licensed", and the ".ee" rule covers a directory name as well as a file name (quoted below).
- "The Community license, officially the Sustainable Use License ("SUL"), is free and applies to the self-hosted version of n8n only. n8n Cloud is a paid subscription with its own terms; this page doesn't apply to it." https://docs.n8n.io/n8n-community-license/community-license/license-faq
- "Proprietary licenses are available for enterprise customers. Get in touch for more information." (the link goes to license@n8n.io) https://docs.n8n.io/n8n-community-license
- Edition names: Community (free; "what n8n runs without a license key"), Registered Community (free key; unlocks Folders, Debug in editor, Custom execution data), Business, Enterprise (paid). Cloud plans: Starter, Pro, Enterprise. https://docs.n8n.io/choose-how-to-use-n8n, https://docs.n8n.io/deploy/host-n8n/community-edition-features
- Not in the Community edition: Custom variables; Environments; External secrets; External storage for binary data; Log streaming; Multi-main mode; Team projects; SSO; Sharing of workflows and credentials; Version control using Git. https://docs.n8n.io/deploy/host-n8n/community-edition-features. The two docs lists differ slightly on SSO (OIDC named on one page only): https://docs.n8n.io/choose-how-to-use-n8n.

## The Sustainable Use License text (extracts, verbatim)

https://github.com/n8n-io/n8n/blob/master/LICENSE.md

- Opening list, second bullet: "Source code files that contain ".ee." in their filename or ".ee" in their dirname are NOT licensed under the Sustainable Use License. To use source code files that contain ".ee." in their filename or ".ee" in their dirname you must hold a valid n8n Enterprise License specifically allowing you access to such source code files and as defined in "LICENSE_EE.md"."
- Opening list, other bullets: "Content of branches other than the main branch (i.e. "master") are not licensed." "Content outside of the above mentioned files or restrictions is available under the "Sustainable Use License" as defined below."
- Acceptance: "By using the software, you agree to all of the terms and conditions below."
- No Other Rights: "These terms do not imply any licenses other than those expressly granted in these terms." The FAQ is a docs page and grants nothing under this clause; it states how n8n reads the license today.
- Patents and No Liability clauses exist; neither bears on the scenarios here.
- Copyright License: "The licensor grants you a non-exclusive, royalty-free, worldwide, non-sublicensable, non-transferable license to use, copy, distribute, make available, and prepare derivative works of the software, in each case subject to the limitations below."
- Limitations: "You may use or modify the software only for your own internal business purposes or for non-commercial or personal use. You may distribute the software or provide it to others only if you do so free of charge for non-commercial purposes. You may not alter, remove, or obscure any licensing, copyright, or other notices of the licensor in the software. Any use of the licensor's trademarks is subject to applicable law."
- Notices: "You must ensure that anyone who gets a copy of any part of the software from you also gets a copy of these terms. If you modify the software, you must include in any modified copies of the software a prominent notice stating that you have modified the software."
- Termination: "If you use the software in violation of these terms, such use is not licensed, and your license will automatically terminate. If the licensor provides you with a notice of your violation, and you cease all violation of this license no later than 30 days after you receive that notice, your license will be reinstated retroactively. However, if you violate these terms after such reinstatement, any additional violation of these terms will cause your license to terminate automatically and permanently."
- Definitions: "'Your company' is any legal entity, sole proprietorship, or other kind of organization that you work for, plus all organizations that have control over, are under the control of, or are under common control with that organization." "'You' refers to the individual or entity agreeing to these terms." "'Use' means anything you do with the software requiring your license." "Your company" appears in the license only in the Patents clause. The Limitations say "your own internal business purposes", not "your company's", so the definition does not widen that phrase.
- The license text does not define "internal business purposes". The FAQ gives a gloss (below).
- Third-party components "are licensed under the original license provided by the owner of the applicable component."

## The Enterprise License text (verbatim)

https://github.com/n8n-io/n8n/blob/master/LICENSE_EE.md

"This software and associated documentation files (the "Software") may only be used in production, if you (and any entity that you represent) hold a valid n8n Enterprise license corresponding to your usage. Subject to the foregoing sentence, you are free to modify this Software and publish patches to the Software. You agree that n8n and/or its licensors (as applicable) retain all right, title and interest in and to all such modifications and/or patches, and all such modifications and/or patches may only be used, copied, modified, displayed, distributed, or otherwise exploited with a valid n8n Enterprise license for the corresponding usage. Notwithstanding the foregoing, you may copy and modify the Software for development and testing purposes, without requiring a subscription. You agree that n8n and/or its licensors (as applicable) retain all right, title and interest in and to all such modifications. You are not granted any other rights beyond what is expressly stated herein. Subject to the foregoing, it is forbidden to copy, merge, publish, distribute, sublicense, and/or sell the Software."

The text does not mention license keys, plans, editions or seats. How a Business or Enterprise plan contract relates to this file: UNVERIFIED.

## The docs' own summary and FAQ (verbatim)

From https://docs.n8n.io/n8n-community-license:
- "The license allows you the free right to use, modify, create derivative works, and redistribute, with three limitations: You may use or modify the software only for your own internal business purposes or for non-commercial or personal use. You may distribute the software or provide it to others only if you do so free of charge for non-commercial purposes. You may not alter, remove, or obscure any licensing, copyright, or other notices of the licensor in the software."
- "Provided you are using n8n for internal business purposes, and not making n8n available to your customers for them to connect their accounts and build workflows, you should be able to use n8n."
- "That means you are now free to offer commercial consulting or support services (e.g. building n8n workflows) without the need for a separate license agreement with us."
- For uses the license does not permit: "You must sign a separate commercial agreement with us."
- n8n's contributor license agreement "gives n8n the ability to change its license without seeking additional permission."

From https://docs.n8n.io/n8n-community-license/community-license/license-faq:
- Headline: "If workflows are only created or modified by you or people in your organization, you can use n8n under the Community license for free."
- "Sustainable Use License "Internal business purpose" refers to the use of n8n within your organization or product where people outside of your business can receive or see what your workflows produce."
- "In doubt, contact us at license@n8n.io." Commercial license: sales@n8n.io.

### What you can do under the community license (FAQ bullets)

- "Use n8n community version to help run your business"
- "Use n8n community version for personal projects, learning or research."
- "Build automations for your clients on your instance, as long as your clients do not have the possibility to create or edit them."
- "Charge your customers for workflow creation, setup, and maintenance services."
- "Charge your customers for training and consultancy services"
- "Use n8n behind the scenes in your own product, where users can use and trigger the automations you built, and even connect their own accounts to them."
- "Run several instances of n8n community version"

### What you cannot do under the community license (FAQ bullets)

- "Host n8n as a service and allow your clients to build workflows"
- "Allow external end users to build or configure their own workflows through your product, whether via a custom UI, our API, MCP, or an AI agent acting on the user's behalf."
- "Fork n8n's code to launch your own automation product"
- "White-label n8n by removing our branding and offering n8n as is."
- "Use enterprise features that ask for a license key without an Enterprise license."

### Consulting and agency use (FAQ, verbatim)

- "Consulting and automation services are explicitly permitted under the Sustainable Use License. The key condition is that n8n remains your internal tool, where clients receive outputs, not access."
- "Can I use n8n to deliver automation solutions to multiple clients as a managed service?" "Yes, provided clients do not access your n8n instance directly."
- "Building, running, and maintaining workflows on your own n8n instance on behalf of clients is permitted, including charging consulting or development fees. There is no limit on the number of clients you can serve from a single instance. The determining factor is client access, not client count or revenue volume."
- "Can I install and manage n8n on a client's own server?" "Yes, provided that you are not also hosting for them. Where a client runs n8n on their own infrastructure and needs consultancy or implementation services, you can charge the client for installing, configuring, building workflows, and maintaining n8n on their behalf. This is allowed as long as you don't offer hosting as well, which would compete with n8n's own Cloud offering."
- "If you want to manage n8n across multiple client environments, contact license@n8n.io; a partner program covering multi-instance management is in development."

### Workflow building, credentials and control (FAQ, verbatim)

- "The key question is not whose credentials are used, but who controls the workflow logic. End users may connect their own accounts and credentials to automations you have built for them, as long as they cannot access the n8n workflow builder or configure workflow logic themselves."
- "Triggering or executing pre-built workflows via API or webhooks is fine."
- On a customer-hosted deployment as part of a paid product (the FAQ example: a software vendor sells a document processing tool, n8n is self-hosted at the customer's premises and customers enter their own credentials): "This is permissible, but it may sit in gray territory. Shipping n8n to your customers as part of a paid product comes with extra conditions under the license, and once the customer has local access, it's hard to guarantee they can't build workflows. Confirm your architecture with license@n8n.io before launch." The example is about a vendor shipping n8n inside a product, not about consulting, but it is the FAQ's nearest text on a customer-hosted deployment and it says "extra conditions" without saying what they are. OPEN.

### Product value and backend use (FAQ, verbatim)

- "The Sustainable Use License restricts use where the commercial value of a product derives entirely or substantially from n8n functionality. In practice, this means: is n8n the thing being sold, or is it a tool that supports something else being sold?"
- "You can use n8n as a backend processing engine in your own product under the Community license, as long as only your backend communicates with n8n, and end users do not access n8n UI or configure n8n workflows."
- OEM: "OEM deployment of n8n requires a separate commercial agreement with n8n." "n8n branding is required as part of an OEM integration." https://docs.n8n.io/deploy/host-n8n/deploy-as-an-oem-integration

### Consultant, workshop and OEM text (FAQ and OEM page, verbatim)

- Freelance consultant using client-owned credentials on the consultant's own instance: "This is allowed. The clients have no access to the n8n interface or workflow logic. What makes this permissible is not that the consultant enters the credentials, it is that clients cannot build or modify workflows."
- "The SUL test is not about UI visibility - it is about who controls the workflow logic and whose commercial interests are being served."
- "Whether credentials are end-user-owned or operator-owned is secondary; what matters is whether the end user can build or modify workflows."
- Training company running live demonstrations in paid workshops: "This is allowed because the commercial product is the training itself, not n8n." Conditions listed: "n8n is not provided to participants as a deliverable"; "No ongoing access after the session"; "Only systems owned or controlled by the operator are connected"; "No enterprise features used"; "Fees are charged for the training service, not for n8n access".
- Registered Community: "Registered Community edition: the free Community edition with extra features unlocked by registering your email. Still free." and "Registering a free Community edition also uses a license key." https://docs.n8n.io/deploy/host-n8n/community-edition-features
- OEM defined: "OEM deployment lets you embed n8n's interface in your own product, so your users build and run workflows without leaving it. It requires a separate OEM agreement and n8n branding." And: "OEM deployment is only necessary when you want your users to interact with the n8n editor directly." https://docs.n8n.io/deploy/host-n8n/deploy-as-an-oem-integration
- The consultant examples above describe the consultant's own instance. The FAQ's answer for a client's own server is the "Can I install and manage n8n on a client's own server?" entry quoted earlier.

### Licence reporting

"If you hold a paid licence, your instance continues to report usage counts and your licence identifier whether or not telemetry is switched off. This reporting is necessary to operate your licence and cannot be disabled." https://docs.n8n.io/privacy-and-security

### Paid-plan terms (verbatim extracts)

Read 2026-12-10. Section numbers are those of the pages. These are n8n's terms for paying customers; they do not replace the license text above and they were not read in full beyond the two documents named in "Sources".

- Master Enterprise Terms 1.3, "Authorised User": "any employee, contractor, or other individual who is authorised by Customer to access and use the Software solely on Customer's behalf. Any individual using Customer's access credentials or licence keys or creating an account from an invitation sent by Customer will be presumed to be authorised by Customer."
- Self-Serve Terms 1.1: "Upon registration we grant to you the limited, personal, non-transferable right and licence to access and use the Licensed Software solely for your own internal use, or your own internal business purposes."
- Self-Serve Terms 3.6: "You acknowledge and agree that you can only use the Licensed Software for internal business purposes only and may not transfer, sell, distribute, lease, sublease, assign or licence to any third parties."
- Master Enterprise Terms 8.1: the customer will not "sell, resell, license, sublicense, distribute, rent, lease, or otherwise provide access to the Software or Cloud Services to any third party except as permitted in Section 3.3 and 4.3 above;".
- Licensing metadata (Self-Serve 4.4; Master Enterprise 4.5): "Notwithstanding any such opt-out, we will continue to collect licensing metadata which is transmitted separately via the licence server for compliance and billing purposes." (Master Enterprise wording: "n8n will continue to collect licensing metadata which is transmitted separately via the license server for compliance and billing purposes.")
- Governing law (Self-Serve 9.1): "These Terms are governed by the laws of England and Wales and subject to the exclusive jurisdiction of the courts of London, England."
- The Self-Serve Terms contain no definition of an authorised user and say nothing about contractors or consultants.

## What the quoted text says, by scenario

Status key. ALLOWED: the license text or n8n's own FAQ says yes and nothing quoted here cuts against it. NOT ALLOWED: the license text or the FAQ says no. CONFIRM: n8n's guidance says yes but the license text does not, or the words support two readings; n8n's written reply or a lawyer is needed before a client build relies on it. The FAQ is a docs page, not part of `LICENSE.md`, and `LICENSE.md` says "These terms do not imply any licenses other than those expressly granted in these terms." These are working statuses, not legal conclusions; the `clo`'s full table, with the basis and what would change each status, is kept with the `clo`'s review of 2026-12-10.

| Scenario | Status | Words relied on |
|---|---|---|
| Sekora uses n8n for its own business on its own instance | ALLOWED | SUL "your own internal business purposes"; FAQ "Use n8n community version to help run your business" |
| Sekora builds for clients on Sekora's own instance; clients cannot create or edit and do not access it | ALLOWED (not available to this team: client builds run only on client-owned infrastructure) | FAQ "Build automations for your clients on your instance, as long as your clients do not have the possibility to create or edit them"; "Yes, provided clients do not access your n8n instance directly." |
| A client runs n8n on the client's own infrastructure; Sekora installs, configures, builds and maintains it | CONFIRM | FAQ "Yes, provided that you are not also hosting for them." The license text has no such carve-out; "hosting" is not defined (questions 1 to 4) |
| Sekora hosts n8n for a client, or the client builds on an instance Sekora hosts | NOT ALLOWED | FAQ "Host n8n as a service and allow your clients to build workflows"; "as long as you don't offer hosting as well, which would compete with n8n's own Cloud offering" |
| Reselling n8n access, plans or keys; white-labelling | NOT ALLOWED | SUL "You may distribute the software or provide it to others only if you do so free of charge for non-commercial purposes."; FAQ "White-label n8n by removing our branding and offering n8n as is." |
| Features that ask for a license key, without the key | NOT ALLOWED | FAQ "Use enterprise features that ask for a license key without an Enterprise license."; Enterprise License "may only be used in production, if you (and any entity that you represent) hold a valid n8n Enterprise license". The free Registered Community key is n8n's own offer |
| Enterprise features on a client's own paid plan, configured by Sekora | CONFIRM | Master Enterprise Terms 1.3 counts a contractor acting "solely on Customer's behalf" as an Authorised User; the Self-Serve (Business) terms say nothing about contractors (question 4) |
| The client pays hosting and AI keys | ALLOWED (license-neutral) | FAQ "The key question is not whose credentials are used, but who controls the workflow logic." Sekora paying and re-invoicing hosting or keys is not covered by this and is treated as hosting or reselling |
| Letting end users build or configure workflows through a product (custom UI, API, MCP, AI agent) | NOT ALLOWED | FAQ "Allow external end users to build or configure their own workflows through your product, whether via a custom UI, our API, MCP, or an AI agent acting on the user's behalf." |
| n8n as a backend only; users never see or configure it | ALLOWED | FAQ "as long as only your backend communicates with n8n, and end users do not access n8n UI or configure n8n workflows" |
| Embedding the n8n editor in a product (OEM) | NOT ALLOWED without an OEM agreement | OEM page "OEM deployment of n8n requires a separate commercial agreement with n8n." |
| Shipping n8n to customers' premises in a paid product | CONFIRM | FAQ "This is permissible, but it may sit in gray territory." Confirm the architecture with license@n8n.io; not a model this team builds |
| Workshops with a live instance (Sekora's training offer) | ALLOWED on the FAQ's five conditions | FAQ training example, quoted above |
| Removing or obscuring license notices; forking n8n to launch an automation product | NOT ALLOWED | SUL "You may not alter, remove, or obscure any licensing, copyright, or other notices of the licensor in the software."; FAQ "Fork n8n's code to launch your own automation product" |

## What this means for the profile (rules, not legal conclusions)

These follow the binding decisions for the team and do not decide any open question.
- Client builds happen only on cards with tenant `client-<slug>`, on client-owned equipment, VPS or cloud, with Sekora acting as remote operator (status CONFIRM in the table above), never on Sekora machines. The client pays hosting and AI keys. `client-tenant-rule.md` in `automation-team-standards` governs the card; this file only informs the licensing question.
- The n8n-engineer works git-only. It does not run n8n, does not host, and does not use enterprise features (Sekora's own Source Control or Environments use is not part of this profile). Editing workflow JSON in git is not a use of the n8n Software; see the working answers under "Open questions".
- A card that asks the engineer to do any of the following is returned to the manager for the `clo`: install, run or host n8n for anyone, including a Sekora-run instance for a client; put n8n on infrastructure the client does not own and control, or bill the client for hosting, an n8n plan or AI usage; supply a client with a copy, image, fork or modified build of n8n; give anyone outside the client's own organisation (its customers, partners or other end users) access to the n8n editor, API or MCP, or let them build or configure workflows; build a product or service whose value is n8n itself, or embed the n8n interface in a product; use a feature that needs a license key the client does not hold; add a community node whose license is not recorded. The client's own staff using the client's own instance, including its editor, is the client's use of its own license and is not a trigger.
- Never commit a license key, certificate or activation key (`credentials-and-secrets.md`).
- Do not write a license conclusion in a README, MR, card summary or any client-facing text. Licensing statements for a client come from the `clo` only. In engineering text write "licensing: see the `clo` determination on root card <id>" and nothing more. Quote n8n's words only in this file, and cite the URL.

## Open questions (triaged by the `clo`, 2026-12-10)

Nothing here is answered by this file. Each point is listed under who can answer it.

### Needs n8n's written confirmation (Sean sends; none of this is for an agent to decide)
1. Remote operator versus hosting. The FAQ allows installing, configuring, building and "maintaining n8n on their behalf" and says "provided that you are not also hosting for them". Where does maintenance end and hosting begin? Is remote administration under accounts the client grants, or a deploy step run from Sekora's systems that applies approved workflow JSON to the client's instance, hosting?
2. Reliance on the FAQ. It is a docs page; `LICENSE.md` says "These terms do not imply any licenses other than those expressly granted in these terms"; the contributor license agreement lets n8n change its license. Keep dated copies of the FAQ and license texts and n8n's reply on the client's root card.
3. More than one client instance. The FAQ: "If you want to manage n8n across multiple client environments, contact license@n8n.io; a partner program covering multi-instance management is in development." Treat a second client instance as inside that sentence until n8n replies.
4. A client's paid plan. Enterprise terms define an Authorised User as "any employee, contractor, or other individual who is authorised by Customer to access and use the Software solely on Customer's behalf." The Self-Serve (Business) terms say "solely for your own internal use, or your own internal business purposes" and are silent on contractors. Self-Hosted Enterprise Terms not read. OPEN for Business plans.

### Needs a lawyer
5. Client contract: who carries the license risk if a client instance becomes non-compliant, a warranty and notice duty from the client, workflow ownership, what happens if n8n changes its terms (the SUL ends automatically on violation, with one 30-day cure after n8n's notice).
6. Whether installing and configuring n8n on a client's server for a fee is "provide it to others" under the SUL. Avoided by facts: the client obtains n8n from n8n's distribution and accepts the terms; Sekora supplies no copy.
7. How much the FAQ binds n8n; trademark use in marketing; Business-plan contractor access. English-law input is needed only if a client takes a paid plan (n8n's paid terms are governed by the laws of England and Wales).

### Needs Sean (decisions, not answered here)
8. Will Sekora ever provision a client's VPS or cloud account, hold root or billing credentials, or promise uptime, patching or infrastructure backups in a fee? This decides how close the arrangement is to "hosting".
9. Does the client always contract and pay the VPS, cloud and AI providers directly, never Sekora even temporarily?
10. Which editions will clients run: Community, Registered Community, Business, Enterprise, or the client's own n8n Cloud plan (which removes the hosting question; the Cloud terms were not read)?
11. Will Sean send the confirmation email to n8n before the first client build, and what happens if there is no reply?
12. Which legal entity is Sekora for the license and for client contracts?
13. Do workshops use a live n8n instance with attendees on it?
14. Will Sekora offer a continuing "managed n8n" service with uptime commitments? That is the offer most likely to need a partner agreement with n8n.
15. A Sekora-run test instance with synthetic data, or strictly git-only?

### Working answers (apply; not blocking)
- Sekora's own use (editing and validating JSON; a Sekora test instance with synthetic data) is Sekora using n8n "to help run your business". A test instance holds no client data, workflows or credentials.
- A client's own staff editing workflows on the client's own instance is the client's internal use. The FAQ condition that clients "do not have the possibility to create or edit them" is about workflows built on the consultant's own instance.
- "Internal business purpose" includes use "where people outside of your business can receive or see what your workflows produce". The client's customers receiving outputs is fine; the client's customers building workflows is not.
- Editing workflow JSON in git is not a use of the n8n Software. Do not switch on n8n's own Source Control or Environments features without a key the client holds.
- Registered Community features: the free key is n8n's own offer; the client's instance owner registers, not Sekora.
- Naming: factual use of "n8n" to describe what Sekora does is fine; no n8n logo, no claim of partnership, certification or endorsement, no product or service name containing "n8n". Site and deck copy follows the same rule.
- Community nodes: record package, version and SPDX license before use. MIT, Apache-2.0, BSD and ISC go ahead; anything else or unstated goes to the `clo`.
- Telemetry is a client data-protection matter, not a license one. Never change a client instance's telemetry setting without the client's written instruction; paid-licence reporting cannot be disabled.
