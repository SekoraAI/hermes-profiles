# Licensing and Client Work

## Not legal advice; pending review by `clo`

This file quotes the license terms as the docs and the license files stated them when they were read (2026-12-10), lists what is clearly permitted or prohibited by those words, and lists open questions. It does not resolve ambiguity. The `clo` reviews it next. Until the `clo` has answered the open questions, no client build starts on this basis, and any card that raises a licensing question goes to the manager and the `clo`, not to the engineer to decide. Where this file marks a point AMBIGUOUS, it means the quoted text supports more than one reading.

Quote note: sentences are quoted from the sources below. Dash characters inside quotations were replaced by plain hyphens to follow the repository's style; nothing else was changed. The GitHub license files can change; what was read is what was served on 2026-12-10.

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

The pricing page (https://n8n.io/pricing/), the legal pages (https://n8n.io/legal/) and the paid-plan terms were NOT read. Per-plan feature matrices are UNVERIFIED.

## Which license applies to what

- "n8n uses the Sustainable Use License and n8n Enterprise License. These licenses are based on the fair-code model." https://docs.n8n.io/n8n-community-license
- "The Sustainable Use License applies to all our source code hosted in our main GitHub repository except: Content of branches other than master. Source code files that contain `.ee.` in their file name. These are licensed under the n8n Enterprise License." Same page.
- "The Community license, officially the Sustainable Use License ("SUL"), is free and applies to the self-hosted version of n8n only. n8n Cloud is a paid subscription with its own terms; this page doesn't apply to it." https://docs.n8n.io/n8n-community-license/community-license/license-faq
- "Proprietary licenses are available for enterprise customers. Get in touch (license@n8n.io) for more information." https://docs.n8n.io/n8n-community-license
- Edition names: Community (free; "what n8n runs without a license key"), Registered Community (free key; unlocks Folders, Debug in editor, Custom execution data), Business, Enterprise (paid). Cloud plans: Starter, Pro, Enterprise. https://docs.n8n.io/choose-how-to-use-n8n, https://docs.n8n.io/deploy/host-n8n/community-edition-features
- Not in the Community edition: Custom variables; Environments; External secrets; External storage for binary data; Log streaming; Multi-main mode; Team projects; SSO; Sharing of workflows and credentials; Version control using Git. https://docs.n8n.io/deploy/host-n8n/community-edition-features. The two docs lists differ slightly on SSO (OIDC named on one page only): https://docs.n8n.io/choose-how-to-use-n8n.

## The Sustainable Use License text (verbatim)

https://github.com/n8n-io/n8n/blob/master/LICENSE.md

- Header: "Source code files that contain ".ee." in their filename or ".ee" in their dirname are NOT licensed under the Sustainable Use License. To use source code files that contain ".ee." in their filename or ".ee" in their dirname you must hold a valid n8n Enterprise License specifically allowing you access to such source code files and as defined in "LICENSE_EE.md"."
- Copyright License: "The licensor grants you a non-exclusive, royalty-free, worldwide, non-sublicensable, non-transferable license to use, copy, distribute, make available, and prepare derivative works of the software, in each case subject to the limitations below."
- Limitations: "You may use or modify the software only for your own internal business purposes or for non-commercial or personal use. You may distribute the software or provide it to others only if you do so free of charge for non-commercial purposes. You may not alter, remove, or obscure any licensing, copyright, or other notices of the licensor in the software. Any use of the licensor's trademarks is subject to applicable law."
- Notices: "You must ensure that anyone who gets a copy of any part of the software from you also gets a copy of these terms. If you modify the software, you must include in any modified copies of the software a prominent notice stating that you have modified the software."
- Termination: "If you use the software in violation of these terms, such use is not licensed, and your license will automatically terminate. If the licensor provides you with a notice of your violation, and you cease all violation of this license no later than 30 days after you receive that notice, your license will be reinstated retroactively. However, if you violate these terms after such reinstatement, any additional violation of these terms will cause your license to terminate automatically and permanently."
- Definitions: "'Your company' is any legal entity, sole proprietorship, or other kind of organization that you work for, plus all organizations that have control over, are under the control of, or are under common control with that organization." "'You' refers to the individual or entity agreeing to these terms." "'Use' means anything you do with the software requiring your license."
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
- On a customer-hosted deployment as part of a paid product: "This is permissible, but it may sit in gray territory. ... once the customer has local access, it's hard to guarantee they can't build workflows. Confirm your architecture with license@n8n.io before launch."

### Product value and backend use (FAQ, verbatim)

- "The Sustainable Use License restricts use where the commercial value of a product derives entirely or substantially from n8n functionality. In practice, this means: is n8n the thing being sold, or is it a tool that supports something else being sold?"
- "You can use n8n as a backend processing engine in your own product under the Community license, as long as only your backend communicates with n8n, and end users do not access n8n UI or configure n8n workflows."
- OEM: "OEM deployment of n8n requires a separate commercial agreement with n8n." "n8n branding is required as part of an OEM integration." https://docs.n8n.io/deploy/host-n8n/deploy-as-an-oem-integration

### Licence reporting

"If you hold a paid licence, your instance continues to report usage counts and your licence identifier whether or not telemetry is switched off. This reporting is necessary to operate your licence and cannot be disabled." https://docs.n8n.io/privacy-and-security

## What the quoted text clearly permits and prohibits

Clearly permitted by the quoted sentences (still subject to the `clo`'s review):
- Charging for workflow creation, setup, maintenance, training and consultancy. FAQ bullets and the community license page.
- Building workflows for clients on the consultant's own instance if clients cannot create or edit them. FAQ.
- Installing, configuring, building workflows and maintaining n8n on a client's own infrastructure, "as long as you don't offer hosting as well". FAQ.
- Client-owned accounts and credentials connected to workflows built for them, if clients cannot use the workflow builder. FAQ.

Clearly prohibited by the quoted sentences:
- Hosting n8n as a service where clients build workflows; letting external end users build or configure workflows through any interface, including API, MCP or an AI agent; forking to launch a competing product; white-labelling; using enterprise features that ask for a license key without an Enterprise license. FAQ.
- Offering hosting of a client's n8n instance in addition to services: the FAQ says this "would compete with n8n's own Cloud offering" and conditions the permission on not doing so.
- Removing or obscuring license notices. SUL.

## What this means for the profile (rules, not legal conclusions)

These follow the binding decisions for the team and do not decide any open question.
- Client builds happen only on cards with tenant `client-<slug>`, on client-owned equipment, VPS or cloud, with Sekora acting as remote operator, never on Sekora machines. The client pays hosting and AI keys. `client-tenant-rule.md` in `automation-team-standards` governs the card; this file only informs the licensing question.
- The n8n-engineer works git-only. It does not run n8n, does not host, and does not use enterprise features (Sekora's own Source Control or Environments use is not part of this profile). Whether editing JSON in git and importing it by other means touches an enterprise feature is open question 8 below.
- A card that asks the engineer to: install or host n8n for anyone, give a client access to a builder or API or MCP, add a client-facing editor, build a product whose value is n8n itself, or use a feature that needs a license key, is returned to the manager for the `clo`.
- Never commit a license key, certificate or activation key (`credentials-and-secrets.md`).
- Do not write a license conclusion in a README, MR or client-facing text. Quote the sentence and cite the URL, and say "pending `clo`".

## Open questions for the `clo` (not answered here)

Raised by the docs review; each marks a point where the quoted text supports more than one reading.

1. AMBIGUOUS: remote operator on client-owned infrastructure. The FAQ allows "maintaining n8n on their behalf" provided Sekora is not "also hosting". Where does maintaining end and hosting begin? Does holding admin credentials, or running a deploy pipeline from Sekora infrastructure that applies merged workflow JSON to the client instance, count as hosting?
2. AMBIGUOUS: who is the licensee. The SUL grants a license to "you" for "your own internal business purposes". On a client instance the client is the licensee. Is Sekora's own use (editing and validating JSON, possibly a local test instance) a separate "use" needing its own basis? Is a test instance on Sekora hardware within Sekora's "internal business purposes" when the output goes to a client?
3. AMBIGUOUS: "provide it to others". The SUL allows distribution only "free of charge for non-commercial purposes". When Sekora installs n8n on a client's server and charges for installation, is that "providing it to others"? The FAQ allows installation services; the license text has no carve-out. Is the FAQ part of the license?
4. FAQ versus license text, and reliance. The FAQ is a docs page, not part of `LICENSE.md`, and the contributor license agreement lets n8n change the license. Should Sekora hold written confirmation from license@n8n.io for the remote-operator model? Also: the community license page says "not making n8n available to your customers for them to connect their accounts and build workflows" while the FAQ allows end users to connect accounts if they cannot build. Is "and" cumulative?
5. A client's employees editing workflows Sekora built: the headline says "created or modified by you or people in your organization". Does a client editing its own instance change Sekora's position?
6. Multi-instance. "Manage n8n across multiple client environments, contact license@n8n.io; a partner program ... is in development." Does remote operation of several client-owned instances fall under it? Must Sekora contact n8n before the first client build?
7. Enterprise features on client instances. May a non-licensee configure features that a client's Business or Enterprise key unlocks? Does a consultant "represent" the client under the Enterprise License sentence "you (and any entity that you represent)"? May Sekora use enterprise features for "development and testing" while building for a client?
8. n8n's Git-based source control is a paid feature. Is editing and committing workflow JSON outside n8n, and importing it by other means into a Community instance, a use of an enterprise feature? What does "Use enterprise features that ask for a license key without an Enterprise license" cover: toggling gated features only, or reproducing their function externally?
9. Registered Community key (Folders, Debug in editor, Custom execution data): under which license are these features, and must the client register rather than Sekora?
10. "Internal business purpose": are a client's customers "people outside of your business"? Is a workflow built to serve the client's customers acceptable?
11. Termination and cure: who bears the risk when a client instance becomes non-compliant because of Sekora's configuration? Does the client contract need a compliance warranty or indemnity?
12. Trademarks and branding: may Sekora use "n8n" in client deliverables, repository names and the profile name?
13. Third-party and community nodes: do node packages added to workflows carry license obligations toward clients? (`community-nodes.md`)
14. Paid-plan terms and consultant access: the pricing page and the subscription terms were not read. UNVERIFIED.
15. Telemetry and licence reporting on client instances: does Sekora need to flag this in client data processing terms when operating remotely?
