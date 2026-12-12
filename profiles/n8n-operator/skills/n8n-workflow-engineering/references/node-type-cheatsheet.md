# Node Type Cheat Sheet

Index of where to look for a node: display name, JSON `type` string, node version (`typeVersion`), credential type id and the docs page. **This is an index, not a substitute for the node's docs page.**

## The rule for every node you add or change

Before adding or changing a node, read its current page on docs.n8n.io (URL in the last column), its credential page (https://docs.n8n.io/integrations/builtin/credentials/<service>) and any `common-issues` or `version-history` sub-page. Check operations and parameters against the **target n8n version**. Cite the page URL in the MR description. The docs review read 124 integration pages in full and 89 in part out of 968 (`sources.md`); this skill covers core nodes, AI cluster basics and community nodes in depth and does **not** describe each app node. The 39 core-node pages that were only partly read are treated the same way: read them on demand.

## How to read this table

- The docs never print a node's JSON `type` string or credential type id. The columns "Type string", "typeVersion list in source", "default" and "Credential type name(s)" are SECONDARY: from the n8n-io/n8n repository, master at commit `882bcd044ef8b0c29b1251f829b9ff186e64c080`, parsed with shell heuristics. https://github.com/n8n-io/n8n/blob/master/packages/nodes-base/package.json
- "Current node version per docs" is from the docs' own "Versioned nodes" table. https://docs.n8n.io/integrations/builtin/deprecated-nodes . The docs equate node version with `typeVersion` (If, Switch, Kafka pages; developer docs `this.getNode().typeVersion`). https://docs.n8n.io/integrations/builtin/node-versions
- Master can be ahead of released n8n (Gmail 2.3 vs docs 2.2, Send Email 2.2 vs 2.1, Outlook 2.1 vs 2, Teams 2.1 vs 2, Discord 2.1 vs 2, MySQL 2.7 vs 2.6, Telegram 1.3 vs 1.2). For an unknown target prefer the docs number (released) and see `versions-and-breaking-changes.md`.
- "UNRESOLVED" means the parser could not extract the value: do not guess. "none declared" means none found in the main node file; for nodes using shared helper code read it as "none known", not "none".
- The shape of the `credentials` block in a workflow is not in these docs pages; use `workflow-json-format.md` and an existing export.
- Page slug is lowercase and not always the type string. The docs' own example JSON shows the real strings for: `n8n-nodes-base.webhook` (2), `.code` (2), `.splitInBatches` (3), `.manualTrigger` (1), `.googleDrive` (3), `.sort` (1), `.limit` (1), `.extractFromFile` (1), `.formTrigger` (2.2), `.form` (1), `.switch` (3.2), `.rssFeedRead` (1.1), `.wait` (1), `.openAi` (1, old node). https://docs.n8n.io/integrations/builtin/app-nodes/n8n-nodes-base.googledrive/common-issues, https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.extractfromfile, https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.form
- Sticky Note has no docs page in the sitemap; `n8n-nodes-base.stickyNote` appears in docs example JSON (`typeVersion` 1, `parameters` with `content`, `height`, `width`, `color`).
- Removed in n8n 3.0 and never to be written: Function, Function Item, Cron, Interval, Item Lists, HTML Extract, HTTP Request Tool, Read/Write Binary File(s), Read PDF, Workflow Trigger, Manual Chat Trigger, OpenAI Assistant, LangChain Code, Convert to/from binary data, iCalendar, and more. Full list in `node-versions-table.md`. https://docs.n8n.io/integrations/builtin/deprecated-nodes

## Where to look for nodes not in the table

| Need | Page |
|---|---|
| Any app node | https://docs.n8n.io/integrations/builtin/app-nodes (page slug: `n8n-nodes-base.<lowercasename>`) |
| Any trigger node | https://docs.n8n.io/integrations/builtin/trigger-nodes |
| AI root and sub-nodes | https://docs.n8n.io/integrations/builtin/cluster-nodes |
| Credentials per service | https://docs.n8n.io/integrations/builtin/credentials |
| Which node versions exist and their status | https://docs.n8n.io/integrations/builtin/node-versions and the "Node versions" or version-history table on the node's own page (only 10 core pages carry one: Code, HTTP Request, If, Merge, Respond to Webhook, Schedule Trigger, Edit Fields (Set), Switch, Wait, Webhook) |
| The real type string of a node not listed here | An existing export in the repository, a docs example JSON, or the n8n source (SECONDARY). If none: mark the node unconfirmed in the MR and return the card if the type cannot be settled |

Do not use a node that is not in the repository's precedent, the docs examples or this table without saying in the MR how its `type` string and `typeVersion` were confirmed.

## Table

| Display name | Type string (SECONDARY) | Current node version per docs (typeVersion) | typeVersion list in source; default (SECONDARY; * = no defaultVersion field, highest listed) | Credential type name(s) (SECONDARY) | Docs URL |
|---|---|---|---|---|---|
| HTTP Request | `n8n-nodes-base.httpRequest` | **4.5** (Versioned-nodes table) | 1, 2, 3, 4, 4.1, 4.2, 4.3, 4.4, 4.5; default: 4.5 | httpSslAuth (SSL cert) + generic types used via Authentication: httpHeaderAuth, httpBasicAuth, httpDigestAuth, httpQueryAuth, httpCustomAuth, httpMultipleHeadersAuth, oAuth1Api, oAuth2Api (names seen in GraphQL node source; HTTP Request source parse only returned httpSslAuth) | https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.httprequest |
| Webhook | `n8n-nodes-base.webhook` | **2.3** (Versioned-nodes table) | 1, 1.1, 2, 2.1, 2.2, 2.3; default: 2.3 | httpBasicAuth, httpHeaderAuth, jwtAuth (chosen by Authentication; shared `credentialsProperty` helper) | https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.webhook |
| Code | `n8n-nodes-base.code` | **2** (Versioned-nodes table) | 1, 2; default: 2 | - (none declared) | https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.code |
| Execute Sub-workflow | `n8n-nodes-base.executeWorkflow` | **1.4** (Versioned-nodes table) | 1, 1.1, 1.2, 1.3, 1.4; default: 1.4* | - (none declared) | https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.executeworkflow |
| Execute Sub-workflow Trigger | `n8n-nodes-base.executeWorkflowTrigger` | **1.3** (Versioned-nodes table) | 1, 1.1, 1.2, 1.3; default: 1.3* | - (none declared) | https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.executeworkflowtrigger |
| If | `n8n-nodes-base.if` | **2.4** (Versioned-nodes table) | 1, 2, 2.1, 2.2, 2.3, 2.4; default: 2.4 | - (none declared) | https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.if |
| Switch | `n8n-nodes-base.switch` | **3.5** (Versioned-nodes table) | 1, 2, 3, 3.1, 3.2, 3.3, 3.4, 3.5; default: 3.5 | - (none declared) | https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.switch |
| Merge | `n8n-nodes-base.merge` | **3.3** (Versioned-nodes table) | 1, 2, 2.1, 3, 3.1, 3.2, 3.3; default: 3.3 | - (none declared) | https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.merge |
| Filter | `n8n-nodes-base.filter` | **2.4** (Versioned-nodes table) | 1, 2, 2.1, 2.2, 2.3, 2.4; default: 2.4 | - (none declared) | https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.filter |
| Loop Over Items (Split in Batches) | `n8n-nodes-base.splitInBatches` | **3** (Versioned-nodes table) | 1, 2, 3; default: 3 | - (none declared) | https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.splitinbatches |
| Wait | `n8n-nodes-base.wait` | **1.2** (Versioned-nodes table) | 1, 1.1, 1.2; default: 1.2* | httpBasicAuth, httpHeaderAuth, jwtAuth (only for webhook-resume authentication; same helper) | https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.wait |
| Edit Fields (Set) | `n8n-nodes-base.set` | **3.5** (Versioned-nodes table) | 1, 2, 3, 3.1, 3.2, 3.3, 3.4, 3.5; default: 3.5 | - (none declared) | https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.set |
| Aggregate | `n8n-nodes-base.aggregate` | not listed | 1; default: 1* | - (none declared) | https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.aggregate |
| Split Out | `n8n-nodes-base.splitOut` | **1.1** (Versioned-nodes table) | 1, 1.1; default: 1.1* | - (none declared) | https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.splitout |
| Sort | `n8n-nodes-base.sort` | not listed | 1; default: 1* | - (none declared) | https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.sort |
| Remove Duplicates | `n8n-nodes-base.removeDuplicates` | **2** (Versioned-nodes table) | 1, 1.1, 2; default: 2 | - (none declared) | https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.removeduplicates |
| Summarize | `n8n-nodes-base.summarize` | **1.1** (Versioned-nodes table) | 1, 1.1; default: 1.1* | - (none declared) | https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.summarize |
| Limit | `n8n-nodes-base.limit` | not listed | 1; default: 1* | - (none declared) | https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.limit |
| Date & Time | `n8n-nodes-base.dateTime` | **2** (Versioned-nodes table) | 1, 2; default: 2 | - (none declared) | https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.datetime |
| Crypto | `n8n-nodes-base.crypto` | **2** (Versioned-nodes table) | 1, 2; default: 2 | crypto | https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.crypto |
| Error Trigger | `n8n-nodes-base.errorTrigger` | not listed | 1; default: 1* | - (none declared) | https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.errortrigger |
| Stop and Error | `n8n-nodes-base.stopAndError` | not listed | 1; default: 1* | - (none declared) | https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.stopanderror |
| Schedule Trigger | `n8n-nodes-base.scheduleTrigger` | **1.4** (Versioned-nodes table) | 1, 1.1, 1.2, 1.3, 1.4; default: 1.4* | - (none declared) | https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.scheduletrigger |
| Manual Trigger | `n8n-nodes-base.manualTrigger` | not listed | 1; default: 1* | - (none declared) | https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.manualworkflowtrigger |
| Execute Command | `n8n-nodes-base.executeCommand` | not listed | 1; default: 1* | - (none declared) | https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.executecommand |
| Read/Write Files from Disk | `n8n-nodes-base.readWriteFile` | **1.1** (Versioned-nodes table) | 1, 1.1; default: 1.1* | - (none declared) | https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.readwritefile |
| Respond to Webhook | `n8n-nodes-base.respondToWebhook` | **1.5** (Versioned-nodes table) | 1, 1.1, 1.2, 1.3, 1.4, 1.5; default: 1.5 | jwtAuth | https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.respondtowebhook |
| n8n Form Trigger | `n8n-nodes-base.formTrigger` | **2.8** (Versioned-nodes table) | 1, 2, 2.1, 2.2, 2.3, 2.4, 2.5, 2.6, 2.7, 2.8; default: 2.8 | httpBasicAuth | https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.formtrigger |
| No Operation | `n8n-nodes-base.noOp` | not listed | 1; default: 1* | - (none declared) | https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.noop |
| Sticky Note | `n8n-nodes-base.stickyNote` | not listed | 1; default: 1* | - (none declared) | no docs page in sitemap |
| Email Trigger (IMAP) | `n8n-nodes-base.emailReadImap` | **2.2** (Versioned-nodes table) | 1, 2, 2.1, 2.2; default: 2.2 | imap | https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.emailimap |
| Extract From File | `n8n-nodes-base.extractFromFile` | **1.2** (Versioned-nodes table) | 1, 1.1, 1.2; default: 1.2* | - (none declared) | https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.extractfromfile |
| Convert to File | `n8n-nodes-base.convertToFile` | **1.2** (Versioned-nodes table) | 1, 1.1, 1.2; default: 1.2* | - (none declared) | https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.converttofile |
| Compare Datasets | `n8n-nodes-base.compareDatasets` | **2.3** (Versioned-nodes table) | 1, 2, 2.1, 2.2, 2.3; default: 2.3* | - (none declared) | https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.comparedatasets |
| Rename Keys | `n8n-nodes-base.renameKeys` | not listed | 1; default: 1* | - (none declared) | https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.renamekeys |
| Chat Trigger | `@n8n/n8n-nodes-langchain.chatTrigger` | **1.5** (Versioned-nodes table) | 1, 1.1, 1.2, 1.3, 1.4, 1.5; default: 1.5 | httpBasicAuth | https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-langchain.chattrigger |
| GraphQL | `n8n-nodes-base.graphql` | **1.1** (Versioned-nodes table) | 1, 1.1; default: 1.1* | httpBasicAuth, httpCustomAuth, httpDigestAuth, httpHeaderAuth, httpMultipleHeadersAuth, httpQueryAuth, oAuth1Api, oAuth2Api | https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.graphql |
| JWT | `n8n-nodes-base.jwt` | not listed | 1; default: 1* | jwtAuth | https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.jwt |
| XML | `n8n-nodes-base.xml` | not listed | 1; default: 1* | - (none declared) | https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.xml |
| HTML | `n8n-nodes-base.html` | **1.3** (Versioned-nodes table) | 1, 1.1, 1.2, 1.3; default: 1.3* | - (none declared) | https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.html |
| FTP | `n8n-nodes-base.ftp` | **1.1** (Versioned-nodes table) | 1, 1.1; default: 1.1* | ftp, sftp | https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.ftp |
| SSH | `n8n-nodes-base.ssh` | not listed | 1; default: 1* | sshPassword, sshPrivateKey | https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.ssh |
| Git | `n8n-nodes-base.git` | **1.1** (Versioned-nodes table) | 1, 1.1; default: 1.1* | gitPassword | https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.git |
| MCP Client | `@n8n/n8n-nodes-langchain.mcpClient` | **1.1** (Versioned-nodes table) | 1, 1.1; default: 1.1 | - (none declared) | https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-langchain.mcpclient |
| MCP Server Trigger | `@n8n/n8n-nodes-langchain.mcpTrigger` | **2.1** (Versioned-nodes table) | 1, 1.1, 2, 2.1; default: 2.1* | httpBearerAuth, httpHeaderAuth | https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-langchain.mcptrigger |
| GitLab | `n8n-nodes-base.gitlab` | **1.1** (Versioned-nodes table) | 1, 1.1; default: 1.1 | gitlabApi, gitlabOAuth2Api | https://docs.n8n.io/integrations/builtin/app-nodes/n8n-nodes-base.gitlab |
| GitLab Trigger | `n8n-nodes-base.gitlabTrigger` | **1.1** (Versioned-nodes table) | 1, 1.1; default: 1.1 | gitlabApi, gitlabOAuth2Api | https://docs.n8n.io/integrations/builtin/trigger-nodes/n8n-nodes-base.gitlabtrigger |
| GitHub | `n8n-nodes-base.github` | **1.1** (Versioned-nodes table) | 1, 1.1; default: 1.1* | githubApi, githubOAuth2Api, githubAppApi | https://docs.n8n.io/integrations/builtin/app-nodes/n8n-nodes-base.github |
| GitHub Trigger | `n8n-nodes-base.githubTrigger` | not listed | 1; default: 1* | githubApi, githubOAuth2Api, githubAppApi | https://docs.n8n.io/integrations/builtin/trigger-nodes/n8n-nodes-base.githubtrigger |
| Slack | `n8n-nodes-base.slack` | **2.7** (Versioned-nodes table) | 1, 2, 2.1, 2.2, 2.3, 2.4, 2.5, 2.6, 2.7; default: 2.7 | slackApi, slackOAuth2Api | https://docs.n8n.io/integrations/builtin/app-nodes/n8n-nodes-base.slack |
| Slack Trigger | `n8n-nodes-base.slackTrigger` | not listed | 1; default: 1* | slackApi | https://docs.n8n.io/integrations/builtin/trigger-nodes/n8n-nodes-base.slacktrigger |
| Google Sheets | `n8n-nodes-base.googleSheets` | **4.7** (Versioned-nodes table) | 1, 2, 3, 4, 4.1, 4.2, 4.3, 4.4, 4.5, 4.6, 4.7; default: 4.7 | googleApi, googleSheetsOAuth2Api | https://docs.n8n.io/integrations/builtin/app-nodes/n8n-nodes-base.googlesheets |
| Google Sheets Trigger | `n8n-nodes-base.googleSheetsTrigger` | not listed | 1; default: 1* | googleApi, googleSheetsTriggerOAuth2Api | https://docs.n8n.io/integrations/builtin/trigger-nodes/n8n-nodes-base.googlesheetstrigger |
| Google Drive | `n8n-nodes-base.googleDrive` | **3** (Versioned-nodes table) | 1, 2, 3; default: 3 | googleApi, googleDriveOAuth2Api | https://docs.n8n.io/integrations/builtin/app-nodes/n8n-nodes-base.googledrive |
| Google Drive Trigger | `n8n-nodes-base.googleDriveTrigger` | not listed | 1; default: 1* | googleApi, googleDriveOAuth2Api | https://docs.n8n.io/integrations/builtin/trigger-nodes/n8n-nodes-base.googledrivetrigger |
| Gmail | `n8n-nodes-base.gmail` | **2.2** (Versioned-nodes table) | 1, 2, 2.1, 2.2, 2.3; default: 2.3 | googleApi, gmailOAuth2 | https://docs.n8n.io/integrations/builtin/app-nodes/n8n-nodes-base.gmail |
| Gmail Trigger | `n8n-nodes-base.gmailTrigger` | **1.4** (Versioned-nodes table) | 1, 1.1, 1.2, 1.3, 1.4; default: 1.4* | googleApi, gmailOAuth2 | https://docs.n8n.io/integrations/builtin/trigger-nodes/n8n-nodes-base.gmailtrigger |
| Google Calendar | `n8n-nodes-base.googleCalendar` | **1.4** (Versioned-nodes table) | 1, 1.1, 1.2, 1.3, 1.4; default: 1.4* | googleCalendarOAuth2Api | https://docs.n8n.io/integrations/builtin/app-nodes/n8n-nodes-base.googlecalendar |
| Microsoft Outlook | `n8n-nodes-base.microsoftOutlook` | **2** (Versioned-nodes table) | 1, 2, 2.1; default: 2.1 | UNRESOLVED (see Outlook Trigger row: microsoftOutlookOAuth2Api, microsoftOAuth2Api, microsoftEntraServicePrincipalApi) | https://docs.n8n.io/integrations/builtin/app-nodes/n8n-nodes-base.microsoftoutlook |
| Microsoft Outlook Trigger | `n8n-nodes-base.microsoftOutlookTrigger` | not listed | 1; default: 1* | microsoftOutlookOAuth2Api, microsoftOAuth2Api, microsoftEntraServicePrincipalApi | https://docs.n8n.io/integrations/builtin/trigger-nodes/n8n-nodes-base.microsoftoutlooktrigger |
| Microsoft Teams | `n8n-nodes-base.microsoftTeams` | **2** (Versioned-nodes table) | 1, 1.1, 2, 2.1; default: 2.1 | microsoftTeamsOAuth2Api, microsoftOAuth2Api, plus a Service Principal credential (id held in constant SERVICE_PRINCIPAL_AUTH: UNRESOLVED) | https://docs.n8n.io/integrations/builtin/app-nodes/n8n-nodes-base.microsoftteams |
| Microsoft Teams Trigger | `n8n-nodes-base.microsoftTeamsTrigger` | not listed | 1; default: 1* | microsoftTeamsOAuth2Api, microsoftOAuth2Api, (+ Service Principal constant: UNRESOLVED) | https://docs.n8n.io/integrations/builtin/trigger-nodes/n8n-nodes-base.microsoftteamstrigger |
| Notion | `n8n-nodes-base.notion` | **3** (Versioned-nodes table) | 1, 2, 2.1, 2.2, 3; default: 3 | notionApi, notionOAuth2Api (from the v3 versionDescription) | https://docs.n8n.io/integrations/builtin/app-nodes/n8n-nodes-base.notion |
| Notion Trigger | `n8n-nodes-base.notionTrigger` | **1.1** (Versioned-nodes table) | 1, 1.1; default: 1.1 | notionApi, notionOAuth2Api | https://docs.n8n.io/integrations/builtin/trigger-nodes/n8n-nodes-base.notiontrigger |
| Airtable | `n8n-nodes-base.airtable` | **2.2** (Versioned-nodes table) | 1, 2, 2.1, 2.2; default: 2.2 | airtableOAuth2Api, airtableTokenApi | https://docs.n8n.io/integrations/builtin/app-nodes/n8n-nodes-base.airtable |
| Airtable Trigger | `n8n-nodes-base.airtableTrigger` | not listed | 1; default: 1* | airtableApi, airtableTokenApi, airtableOAuth2Api | https://docs.n8n.io/integrations/builtin/trigger-nodes/n8n-nodes-base.airtabletrigger |
| Postgres | `n8n-nodes-base.postgres` | **2.9** (Versioned-nodes table) | 1, 2, 2.1, 2.2, 2.3, 2.4, 2.5, 2.6, 2.7, 2.8, 2.9; default: 2.9 | postgres | https://docs.n8n.io/integrations/builtin/app-nodes/n8n-nodes-base.postgres |
| Postgres Trigger | `n8n-nodes-base.postgresTrigger` | not listed | 1; default: 1* | postgres | https://docs.n8n.io/integrations/builtin/trigger-nodes/n8n-nodes-base.postgrestrigger |
| MySQL | `n8n-nodes-base.mySql` | **2.6** (Versioned-nodes table) | 1, 2, 2.1, 2.2, 2.3, 2.4, 2.5, 2.6, 2.7; default: 2.7 | mySql | https://docs.n8n.io/integrations/builtin/app-nodes/n8n-nodes-base.mysql |
| Redis | `n8n-nodes-base.redis` | not listed | 1; default: 1* | redis | https://docs.n8n.io/integrations/builtin/app-nodes/n8n-nodes-base.redis |
| AWS S3 | `n8n-nodes-base.awsS3` | **2** (Versioned-nodes table) | 1, 2; default: 2 | UNRESOLVED | https://docs.n8n.io/integrations/builtin/app-nodes/n8n-nodes-base.awss3 |
| Telegram | `n8n-nodes-base.telegram` | **1.2** (Versioned-nodes table) | 1, 1.1, 1.2, 1.3; default: 1.3* | telegramApi | https://docs.n8n.io/integrations/builtin/app-nodes/n8n-nodes-base.telegram |
| Telegram Trigger | `n8n-nodes-base.telegramTrigger` | **1.5** (Versioned-nodes table) | 1, 1.1, 1.2, 1.3, 1.4, 1.5; default: 1.5 | telegramApi | https://docs.n8n.io/integrations/builtin/trigger-nodes/n8n-nodes-base.telegramtrigger |
| Jira Software | `n8n-nodes-base.jira` | not listed (only Jira Trigger 1.1 is) | 1; default: 1* | jiraSoftwareCloudApi, jiraSoftwareServerApi, jiraSoftwareServerPatApi, jiraSoftwareCloudOAuth2Api, atlassianServiceAccountApi | https://docs.n8n.io/integrations/builtin/app-nodes/n8n-nodes-base.jira |
| Discord | `n8n-nodes-base.discord` | **2** (Versioned-nodes table) | 1, 2, 2.1; default: 2.1 | discordBotApi, discordOAuth2Api, discordWebhookApi | https://docs.n8n.io/integrations/builtin/app-nodes/n8n-nodes-base.discord |
| HubSpot | `n8n-nodes-base.hubspot` | **2.3** (Versioned-nodes table) | 1, 2, 2.1, 2.2, 2.3; default: 2.3 | hubspotApi, hubspotAppToken, hubspotOAuth2Api | https://docs.n8n.io/integrations/builtin/app-nodes/n8n-nodes-base.hubspot |
| Stripe | `n8n-nodes-base.stripe` | not listed | 1; default: 1* | stripeApi | https://docs.n8n.io/integrations/builtin/app-nodes/n8n-nodes-base.stripe |
| Stripe Trigger | `n8n-nodes-base.stripeTrigger` | not listed | 1; default: 1* | stripeApi | https://docs.n8n.io/integrations/builtin/trigger-nodes/n8n-nodes-base.stripetrigger |
| Mattermost | `n8n-nodes-base.mattermost` | not listed | 1; default: 1 | mattermostApi | https://docs.n8n.io/integrations/builtin/app-nodes/n8n-nodes-base.mattermost |
| Asana | `n8n-nodes-base.asana` | not listed | 1; default: 1* | asanaApi, asanaOAuth2Api | https://docs.n8n.io/integrations/builtin/app-nodes/n8n-nodes-base.asana |
| Trello | `n8n-nodes-base.trello` | not listed | 1; default: 1* | trelloApi, trelloOAuth1Api | https://docs.n8n.io/integrations/builtin/app-nodes/n8n-nodes-base.trello |
| Linear | `n8n-nodes-base.linear` | **1.1** (Versioned-nodes table) | 1, 1.1; default: 1.1* | linearApi, linearOAuth2Api | https://docs.n8n.io/integrations/builtin/app-nodes/n8n-nodes-base.linear |
| Supabase | `n8n-nodes-base.supabase` | not listed | 1; default: 1* | supabaseApi, supabaseOAuth2Api | https://docs.n8n.io/integrations/builtin/app-nodes/n8n-nodes-base.supabase |
| SendGrid | `n8n-nodes-base.sendGrid` | not listed | 1; default: 1* | sendGridApi | https://docs.n8n.io/integrations/builtin/app-nodes/n8n-nodes-base.sendgrid |
| Zendesk | `n8n-nodes-base.zendesk` | **1.1** (Versioned-nodes table) | 1, 1.1; default: 1.1* | zendeskApi, zendeskOAuth2Api | https://docs.n8n.io/integrations/builtin/app-nodes/n8n-nodes-base.zendesk |
| WhatsApp Business Cloud | `n8n-nodes-base.whatsApp` | **1.1** (Versioned-nodes table) | 1, 1.1, 1.2; default: 1.2 | UNRESOLVED (constant in source) | https://docs.n8n.io/integrations/builtin/app-nodes/n8n-nodes-base.whatsapp |
| MongoDB | `n8n-nodes-base.mongoDb` | **1.5** (Versioned-nodes table) | 1, 1.1, 1.2, 1.3, 1.4, 1.5; default: 1.5* | mongoDb | https://docs.n8n.io/integrations/builtin/app-nodes/n8n-nodes-base.mongodb |
| Twilio | `n8n-nodes-base.twilio` | not listed | 1; default: 1* | twilioApi | https://docs.n8n.io/integrations/builtin/app-nodes/n8n-nodes-base.twilio |
| Microsoft SQL | `n8n-nodes-base.microsoftSql` | **1.3** (Versioned-nodes table) | 1, 1.1, 1.2, 1.3; default: 1.3* | microsoftSql | https://docs.n8n.io/integrations/builtin/app-nodes/n8n-nodes-base.microsoftsql |
| Pipedrive | `n8n-nodes-base.pipedrive` | **2** (Versioned-nodes table) | 1, 2; default: 2 | pipedriveApi, pipedriveOAuth2Api | https://docs.n8n.io/integrations/builtin/app-nodes/n8n-nodes-base.pipedrive |
| OpenAI | `@n8n/n8n-nodes-langchain.openAi` | **2.3** (Versioned-nodes table) | 1, 1.1, 1.2, 1.3, 1.4, 1.5, 1.6, 1.7, 1.8, 2, 2.1, 2.2, 2.3; default: 2.3 | openAiApi | https://docs.n8n.io/integrations/builtin/app-nodes/n8n-nodes-langchain.openai |
| Anthropic | `@n8n/n8n-nodes-langchain.anthropic` | not listed | 1; default: 1 | anthropicApi | https://docs.n8n.io/integrations/builtin/app-nodes/n8n-nodes-langchain.anthropic |
| Send Email | `n8n-nodes-base.emailSend` | **2.1** (Versioned-nodes table) | 1, 2, 2.1, 2.2; default: 2.2 | smtp | https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.sendemail |
| AI Agent | `@n8n/n8n-nodes-langchain.agent` | **3.1** (Versioned-nodes table; prev. 1 to 3) | default 3.1 (source) | - (uses chat model etc. via sub-nodes) | https://docs.n8n.io/integrations/builtin/cluster-nodes/root-nodes/n8n-nodes-langchain.agent |
| AI Agent Tool | `@n8n/n8n-nodes-langchain.agentTool` (INFERRED from file name `AgentTool.node.ts`; `name` not parsed) | **3** | UNRESOLVED | - | https://docs.n8n.io/integrations/builtin/cluster-nodes/sub-nodes/n8n-nodes-langchain.toolaiagent |
| Basic LLM Chain | `@n8n/n8n-nodes-langchain.chainLlm` | **1.9** | 1 … 1.9 | - | https://docs.n8n.io/integrations/builtin/cluster-nodes/root-nodes/n8n-nodes-langchain.chainllm |
| Question and Answer Chain | `@n8n/n8n-nodes-langchain.chainRetrievalQa` | **1.7** | 1 … 1.7 | - | https://docs.n8n.io/integrations/builtin/cluster-nodes/root-nodes/n8n-nodes-langchain.chainretrievalqa |
| Summarization Chain | `@n8n/n8n-nodes-langchain.chainSummarization` | **2.1** | default 2.1 | - | https://docs.n8n.io/integrations/builtin/cluster-nodes/root-nodes/n8n-nodes-langchain.chainsummarization |
| Information Extractor | `@n8n/n8n-nodes-langchain.informationExtractor` | **1.2** | 1, 1.1, 1.2 | - | https://docs.n8n.io/integrations/builtin/cluster-nodes/root-nodes/n8n-nodes-langchain.information-extractor |
| Text Classifier | `@n8n/n8n-nodes-langchain.textClassifier` | **1.1** | 1, 1.1 | - | https://docs.n8n.io/integrations/builtin/cluster-nodes/root-nodes/n8n-nodes-langchain.text-classifier |
| Sentiment Analysis | `@n8n/n8n-nodes-langchain.sentimentAnalysis` | **1.1** | 1, 1.1 | - | https://docs.n8n.io/integrations/builtin/cluster-nodes/root-nodes/n8n-nodes-langchain.sentimentanalysis |
| Anthropic Chat Model | `@n8n/n8n-nodes-langchain.lmChatAnthropic` | **1.6** | 1 … 1.6; default 1.6 | UNRESOLVED (docs: "Anthropic API key" credential; id not parsed) | https://docs.n8n.io/integrations/builtin/cluster-nodes/sub-nodes/n8n-nodes-langchain.lmchatanthropic |
| OpenAI Chat Model | `@n8n/n8n-nodes-langchain.lmChatOpenAi` | **1.3** | 1, 1.1, 1.2, 1.3 | `openAiApi` (same as OpenAI app node; INFERRED) | https://docs.n8n.io/integrations/builtin/cluster-nodes/sub-nodes/n8n-nodes-langchain.lmchatopenai |
| Embeddings OpenAI | `@n8n/n8n-nodes-langchain.embeddingsOpenAi` | **1.2** | 1, 1.1, 1.2 | `openAiApi` (INFERRED) | https://docs.n8n.io/integrations/builtin/cluster-nodes/sub-nodes/n8n-nodes-langchain.embeddingsopenai |
| Simple Memory | `@n8n/n8n-nodes-langchain.memoryBufferWindow` | **1.4** | 1 … 1.4 | - | https://docs.n8n.io/integrations/builtin/cluster-nodes/sub-nodes/n8n-nodes-langchain.memorybufferwindow |
| Postgres Chat Memory | `@n8n/n8n-nodes-langchain.memoryPostgresChat` | **1.4** | 1 … 1.4 | `postgres` (per Postgres credentials page; id INFERRED) | https://docs.n8n.io/integrations/builtin/cluster-nodes/sub-nodes/n8n-nodes-langchain.memorypostgreschat |
| Structured Output Parser | `@n8n/n8n-nodes-langchain.outputParserStructured` | **1.3** | 1 … 1.3 | - | https://docs.n8n.io/integrations/builtin/cluster-nodes/sub-nodes/n8n-nodes-langchain.outputparserstructured |
| Call n8n Workflow Tool | `@n8n/n8n-nodes-langchain.toolWorkflow` | **2.2** | default 2.2 | - | https://docs.n8n.io/integrations/builtin/cluster-nodes/sub-nodes/n8n-nodes-langchain.toolworkflow |
| Code Tool | `@n8n/n8n-nodes-langchain.toolCode` | **1.3** | 1 … 1.3 | - | https://docs.n8n.io/integrations/builtin/cluster-nodes/sub-nodes/n8n-nodes-langchain.toolcode |
| MCP Client Tool | `@n8n/n8n-nodes-langchain.mcpClientTool` | **1.4** | 1 … 1.4 | MCP credentials (OAuth2/bearer/header; ids UNRESOLVED) | https://docs.n8n.io/integrations/builtin/cluster-nodes/sub-nodes/n8n-nodes-langchain.toolmcp |
| Think Tool | `@n8n/n8n-nodes-langchain.toolThink` | **1.1** | 1, 1.1 | - | https://docs.n8n.io/integrations/builtin/cluster-nodes/sub-nodes/n8n-nodes-langchain.toolthink |
| Vector Store Question Answer Tool | `@n8n/n8n-nodes-langchain.toolVectorStore` | **1.1** | 1, 1.1 | - | https://docs.n8n.io/integrations/builtin/cluster-nodes/sub-nodes/n8n-nodes-langchain.toolvectorstore |
| Vector Store Retriever | `@n8n/n8n-nodes-langchain.retrieverVectorStore` | not listed | 1 | - | https://docs.n8n.io/integrations/builtin/cluster-nodes/sub-nodes/n8n-nodes-langchain.retrievervectorstore |
| Postgres PGVector Store | `@n8n/n8n-nodes-langchain.vectorStorePGVector` | **1.4** | not parsed | `postgres` (INFERRED) | https://docs.n8n.io/integrations/builtin/cluster-nodes/root-nodes/n8n-nodes-langchain.vectorstorepgvector |
| Default Data Loader | `@n8n/n8n-nodes-langchain.documentDefaultDataLoader` | **1.1** | 1, 1.1 | - | https://docs.n8n.io/integrations/builtin/cluster-nodes/sub-nodes/n8n-nodes-langchain.documentdefaultdataloader |
| Recursive Character Text Splitter | `@n8n/n8n-nodes-langchain.textSplitterRecursiveCharacterTextSplitter` | not listed | 1 | - | https://docs.n8n.io/integrations/builtin/cluster-nodes/sub-nodes/n8n-nodes-langchain.textsplitterrecursivecharactertextsplitter |
