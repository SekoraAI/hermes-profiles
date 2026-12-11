# Community Nodes

Community nodes are npm packages that add nodes to a self-hosted instance. In a repository they show up as a node `type` string that no docs page defines. Rule: **do not add a community node to a workflow unless the card names the package, its version and the instance that has it installed.**

## Facts

All from https://docs.n8n.io/integrations/community-nodes unless a URL says otherwise. Read 2026-12-10; all 11 pages in the section were fetched in full.

- Four install methods: nodes panel (verified nodes only), GUI (from npm), manual from the command line, environment variables. https://docs.n8n.io/integrations/community-nodes/installation-and-management
- Unverified community nodes are not available on n8n Cloud and require self-hosting. Same page.
- Only an instance owner or admin installs and manages them; all members can use installed nodes. https://docs.n8n.io/integrations/community-nodes/installation-and-management/install-verified-community-nodes
- GUI install: Browse lists npm packages tagged `n8n-community-node-package`; a package may be given as `name@version` or a dist-tag, which resolves once at install; the installer must tick "I understand the risks of installing unverified code from a public source". https://docs.n8n.io/integrations/community-nodes/installation-and-management/gui-installation
- Manual install is required for queue mode or private packages: `~/.n8n/nodes`, `npm i n8n-nodes-<name>`, restart. https://docs.n8n.io/integrations/community-nodes/installation-and-management/manual-installation
- Environment-variable install (from n8n 2.21.0): `N8N_COMMUNITY_PACKAGES_MANAGED_BY_ENV=true` plus `N8N_COMMUNITY_PACKAGES` as a JSON list of `{name, version, checksum?}` (checksum `sha512-...`, requires `version`). n8n reconciles on every startup and **uninstalls packages not listed**; the Community nodes settings page becomes read-only; unverified packages need a checksum or `N8N_UNVERIFIED_PACKAGES_ENABLED=true`, or n8n fails to start. This is the only documented route a deployment pipeline can drive declaratively. https://docs.n8n.io/integrations/community-nodes/installation-and-management/environment-variable-installation
- From n8n 3.0 `N8N_UNVERIFIED_PACKAGES_ENABLED` defaults to false: unverified community nodes cannot be installed and installed ones stop loading. https://docs.n8n.io/changelog/v30-breaking-changes
- Docker: persist `~/.n8n/nodes` or set `N8N_REINSTALL_MISSING_PACKAGES=true` (may slow startup). https://docs.n8n.io/integrations/community-nodes/troubleshooting
- Risks: "full access to the machine n8n runs on", access to workflow data, possible breaking changes in new versions. Verified nodes are vetted by n8n; others are unverified. n8n keeps a blocklist of nodes that cannot be installed. Disable with `N8N_COMMUNITY_PACKAGES_ENABLED=false` (self-hosted). https://docs.n8n.io/integrations/community-nodes/risks, https://docs.n8n.io/integrations/community-nodes/blocklist
- Package naming for builders: starts `n8n-nodes-` or `@<scope>/n8n-nodes-`; nodes and credentials listed in `package.json` under the `n8n` attribute. https://docs.n8n.io/integrations/community-nodes/building-community-nodes
- A community node shows a Package icon in the nodes panel; several packages can share a name. https://docs.n8n.io/integrations/community-nodes/using-community-nodes

## UNVERIFIED

- The `type` string format for community nodes in workflow JSON (the docs do not specify it; the usual shape is the package name followed by the node name, but that is not documented). Take it from an existing export, never from a guess.
- What happens on import when the package is not installed (the docs do not say; the package-import docs say a missing node type makes the workflow unpublishable: https://docs.n8n.io/build/manage-workflows/n8n-packages/how-import-works).

## Rules for the engineer

1. A community node needs: package name, version (pinned), verified or unverified, the instance's install method, and the `type` string taken from an existing export or the package's own docs.
2. Unverified packages run with machine access: raise it as a risk in the MR, and list it for `security-engineer` on a card the manager creates (the engineer does not create cards).
3. License: a package carries its own license (its npm page and repository state it). n8n's LICENSE.md says third party components incorporated into the n8n Software "are licensed under the original license provided by the owner of the applicable component"; it does not address community nodes installed separately. n8n's paid terms put community nodes on the self-hosted customer. Record the package's SPDX license in the MR; anything other than MIT, Apache-2.0, BSD or ISC, or no stated license, goes to the manager and the `clo`.
4. Never write the package's credential values; credential types the package defines are referenced by id and name like any other.
5. Pin the version in the MR; say that the operator installs it (declaratively with `N8N_COMMUNITY_PACKAGES` or in the UI). Never commit instance configuration with real values.
6. Reviewing a community node's source is outside this profile's remit unless the card includes it.
