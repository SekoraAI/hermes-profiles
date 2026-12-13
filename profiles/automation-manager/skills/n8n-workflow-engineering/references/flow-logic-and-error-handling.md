# Flow Logic and Error Handling

Branching, merging, looping, waiting, execution order, error workflows, retries and sub-workflows, with the git-only consequences. Failure path and idempotency come first in every build (`automation-team-standards`). Nothing here can be proven by running; list the runtime behaviour as untested.

## Execution order

- Setting `v0` or `v1`. `v1` (recommended; workflows created from n8n 1.0) completes each branch before the next, ordering branches by canvas position top to bottom, ties leftmost. `v0` (legacy, workflows created before 1.0) runs the first node of every branch, then the second node of every branch. https://docs.n8n.io/build/flow-logic/understand-execution-order, https://docs.n8n.io/build/manage-workflows/configure-workflow-settings
- Converting nodes to a sub-workflow creates a workflow with `v1` ordering whatever the parent uses. https://docs.n8n.io/build/flow-logic/convert-to-sub-workflows
- Git consequence: with `v1`, node `position` decides multi-branch order. Moving a node in JSON (or auto-layout) can reorder side effects. Preserve positions unless you intend to reorder, and say so in the MR. INFERENCE from the docs rule plus `position` in the JSON.

## Splitting and merging

- IF and Switch turn one branch into several; branches can be merged back. https://docs.n8n.io/build/flow-logic/split-with-conditionals
- Merging: the Merge node, the Code node (merge data from several executions in loops) and Compare Datasets ("outputs up to four different data streams"). https://docs.n8n.io/build/flow-logic/merge-data
- If: node version 2.4 is the current default (2.3, 2.2, 2.1, 2 earlier; 2 was a breaking change that introduced the conditions builder). Changing only `typeVersion` in the JSON keeps the old condition behaviour until the node is opened in the editor. Conditions have a data type and comparison (String, Number, Date and Time, Boolean, Array, Object), AND or OR, "Convert types where required" (called "Less Strict Type Validation" in n8n 1.58.x and earlier), option Ignore Case. https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.if
- Switch: current 3.5 (3 was breaking: conditions builder, fallback, multi-match). Modes Rules or Expression; option Fallback Output (None by default, Extra Output, Output N), "Send data to all matching outputs"; from 3.3 Number of Outputs cannot be an expression. Same `typeVersion` caveat as If. https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.switch
- Filter: passes matching items; "You can't create a mix of AND and OR rules". https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.filter
- Merge: current 3.3. Modes Append (up to 10 inputs from v3), Combine (by matching fields, position, or all possible combinations), SQL Query (v3+; inputs addressable as `input1`, `input2`; AlaSQL), Choose Branch. By default Input 2 wins on clashes. Pasting v3 JSON over a v2 node silently drops Combination Mode, Fields to Match and Include Any Unpaired Items. https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.merge
- Output indices: If has true/false; Switch has one per rule plus the fallback. A wrong output index in `connections` is a logic bug that only a run reveals. A reviewer can read the `connections` arrays and check which output each target hangs on.
- Always Output Data on IF "could cause an infinite loop". https://docs.n8n.io/build/understand-workflows/workflow-components/work-with-nodes. From n8n 3.0, Always Output Data on a multi-output node (If, Switch) adds an empty item only when every output is empty. https://docs.n8n.io/changelog/v30-breaking-changes

## Looping

- Looping is implicit: "Nodes usually run once for each item". Execute Once (node setting) limits a node to the first item. https://docs.n8n.io/build/flow-logic/loop
- Explicit loops: connect an output back to an earlier node's input and stop with an IF; or use Loop Over Items (Split in Batches), batch size 1 for per-item. Loop Over Items has outputs `loop` and `done`; the option Reset needs a termination condition. Current node version 3. https://docs.n8n.io/build/flow-logic/loop, https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.splitinbatches
- Nodes that need an explicit loop: CrateDB insert/update, Code in "Run Once for All Items", Execute Workflow in "Run Once for All Items", HTTP Request (you handle pagination), Microsoft SQL insert/update/delete, MongoDB insert/update, QuestDB insert, Redis (executes once regardless of items), RSS Read, TimescaleDB insert/update. https://docs.n8n.io/build/flow-logic/loop
- Execute Sub-workflow no longer has "run once for each item" (removed in 3.0; a node still set to it fails): per-item calls need Loop Over Items before it. https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.executeworkflow
- A loop is visible in `connections` as a cycle or as a Loop Over Items node. Both can be inspected offline. Whether a loop terminates cannot be proven offline: list as untested, and state the termination condition in the MR.

## Wait

- Pauses mid-execution and resumes with the same data; execution data is offloaded to the database and reloaded. Resume: After Time Interval, At Specified Time, On Webhook Call, On Form Submitted. Current node version 1.2 (1.1 default wait 5 seconds; 1 default 1 hour). https://docs.n8n.io/build/flow-logic/wait, https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.wait
- Resume URL: `$execution.resumeUrl` (webhook) and `$execution.resumeFormUrl` (form). The node that sends the URL must run in the same execution as the Wait node. Authentication for the resume webhook: Basic, Header, JWT or None; apply the webhook authentication rule in `credentials-and-secrets.md` (a resume URL is a capability URL: never put a real one in a committed file).
- Sub-workflow that enters a waiting state (Wait over 65 s, webhook, form, human in the loop) returns the child's final output to the parent since 2.0 (previously the child's input). https://docs.n8n.io/changelog/v20-breaking-changes
- Rate limiting pattern: Loop Over Items `loop` output, API node, Wait, back to Loop Over Items. Retry On Fail is limited to 5 tries and at most 5000 ms between, and HTTP Request does not honour `Retry-After`. https://docs.n8n.io/integrations/builtin/handle-rate-limits

## Triggers

- Every production workflow needs at least one trigger node; a workflow must hold a trigger-like node (trigger, poller or webhook) to be published (2.0). Publishing is separate from saving; new workflows are unpublished; imports land unpublished. https://docs.n8n.io/integrations/builtin/trigger-nodes, https://docs.n8n.io/changelog/release-notes, https://docs.n8n.io/build/understand-workflows/create-and-run-workflows
- Schedule Trigger (current 1.4): must be published; cron has six fields with an optional leading seconds field; timezone is the workflow setting, else the instance `GENERIC_TIMEZONE`; variables in cron are evaluated only at publish time; interval changes take effect after unpublish and re-publish. From 2.45 the durable scheduler runs "every N seconds/minutes" counted from publication, not clock boundaries; "If Execution Is Missed" options exist from node version 1.4. https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.scheduletrigger, https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.scheduletrigger/common-issues
- Webhook (current 2.3): one webhook per path and method; test URL (listens 120 s) versus production URL (needs publish); 16 MB payload default; Cloud 100 s timeout gives HTTP 524; from node version 2 the Respond setting must match the workflow ("No Respond to Webhook node found in the workflow" / "Unused Respond to Webhook node found in the workflow"); Respond to Webhook 1.1+ requires a Webhook, Form Trigger, Chat Trigger or Wait before it; Response Code is in Options from version 2. https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.webhook, https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.webhook/common-issues, https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.respondtowebhook
- Webhook options useful for the authentication rule: Authentication (Basic, Header, JWT, n8n User Auth, None), IP(s) Allowlist (403 for others; set `N8N_PROXY_HOPS` behind a proxy), "Only Run If" expression filter (from 2.28.0). https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.webhook
- Form Trigger: from node version 2.2 set the form slug in `parameters.options.path`; a top-level `parameters.path` is ignored. https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.formtrigger
- Manual Trigger: only one per workflow ("Only one 'Manual Trigger' node is allowed in a workflow"). https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.manualworkflowtrigger
- Polling versus webhook mechanism is not stated for most trigger nodes: UNVERIFIED. https://docs.n8n.io/integrations/builtin/trigger-nodes
- Trigger-specific traps worth reading on the node page: Telegram Trigger (one webhook per bot, so test and production overwrite each other), Slack Trigger (needs the API access token credential, not OAuth2; Slack API credential requires a signing secret since 3.0), Postgres Trigger (n8n creates a trigger and procedure on publish and removes it on unpublish; the credential user needs privileges). https://docs.n8n.io/integrations/builtin/trigger-nodes/n8n-nodes-base.telegramtrigger/common-issues, https://docs.n8n.io/integrations/builtin/credentials/slack, https://docs.n8n.io/integrations/builtin/trigger-nodes/n8n-nodes-base.postgrestrigger

## Error handling

### Node level

On Error per node: Stop Workflow / Continue ("using the last valid data") / Continue (using error output); Retry On Fail ("reruns until it succeeds"); Always Output Data. https://docs.n8n.io/build/understand-workflows/workflow-components/work-with-nodes. JSON keys in `workflow-json-format.md`. `continueOnFail` is deprecated in favour of `onError`. https://docs.n8n.io/connect/n8n-api/build-and-run/workflows

HTTP Request with On Error = Continue or Continue (using error output) emits an item per failed request with an `error` field; from node version 4.5 also `details` (message, httpCode, body). https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.httprequest

### Error workflow

- Set per workflow in settings; "It runs if an execution fails". It must start with the Error Trigger; one error workflow can serve many workflows. https://docs.n8n.io/build/flow-logic/handle-errors-gracefully
- Error Trigger: must be published; "a workflow containing an Error Trigger uses itself as its error workflow by default"; cannot be tested with manual runs. Type string `n8n-nodes-base.errorTrigger` (SECONDARY). https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.errortrigger
- Stop and Error forces a failure under chosen conditions (error message or error object) and triggers the error workflow. https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.stopanderror
- The Error Trigger receives (docs example): `execution { id, url, retryOf, error { message, stack }, lastNodeExecuted, mode }` and `workflow { id, name }`. `execution.id` and `execution.url` are absent when nothing was saved; `retryOf` only for retries. If the main workflow's trigger node fails, the payload is `trigger { error { context, name: "WorkflowActivationError", cause, timestamp, message, node }, mode: "trigger" }` plus `workflow`. https://docs.n8n.io/build/flow-logic/handle-errors-gracefully
- Error workflow executions do not count toward execution quotas. https://docs.n8n.io/build/understand-workflows/understand-executions
- The error workflow has its own ID: `settings.errorWorkflow` holds an instance-specific ID. Package import rewrites it; hand-copied JSON does not. A cross-instance ID is the operator's step to set. Say so in the MR.
- Alert content: do not put secrets or personal data into alert messages (the payload carries workflow and node names and error text).
- Self-healing workflows (Preview) edit live workflows on an instance; those edits would drift from the repository unless someone re-exports them. https://docs.n8n.io/build/manage-workflows/self-healing-workflows

### What a reviewer can check offline for failure handling

- The error workflow file exists in the repository and begins with an Error Trigger.
- Each production workflow's `settings.errorWorkflow` is set (to an ID that exists on the target, or documented for the operator) or the MR documents why not.
- Each failure named on the card has a path: continue-on-error output wired to an alert, or Stop and Error, or error workflow.
- Retries are bounded (`maxTries` within the 5-try cap) and not on non-repeatable actions.
- Not testable offline: that the error workflow fires, payload shape under real failures, retries.

## Idempotency patterns

Standards row 7 and A8 require that a re-run cannot duplicate or corrupt. n8n-specific tools, each with a docs source:

| Need | Tool | Note |
|---|---|---|
| Skip items already processed across executions | Remove Duplicates, operation "Remove Items Processed in Previous Executions" (Value Is New / Higher / Date Later; scope Node or Workflow; History Size default 10,000) | State is stored by n8n in its database; a git-only reviewer cannot see or reset it. https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.removeduplicates |
| Persist small state between runs | Data table (Get row, Upsert row) | Docs recommend data tables over workflow static data. https://docs.n8n.io/build/code-in-n8n/cookbook/built-in-methods-and-variables-examples/getworkflowstaticdata |
| Workflow static data (`$getWorkflowStaticData`) | JavaScript Code node only | Experimental; not available when testing; the workflow must be published and called by a trigger; "may behave unreliably under high-frequency workflow executions". Never commit its content. Same page |
| Idempotent writes to the target | Upsert operations of the target node, or a key check before create | Read the node page for the operation; whether the target tolerates retries is a card question |
| Do not post twice after a failed run | Place the side effect after the last fallible step, or guard with a processed-marker write | Design decision; state it in the MR |
| Webhook retries from a sender | Dedupe key in the payload checked early; "Only Run If" filter does not dedupe | Design decision |
| Duplicate webhook path on a copied workflow | New `path` and `webhookId` | Same path and method on two published workflows fails the second publish |

## Sub-workflows

- Reuse logic with Execute Sub-workflow and the Execute Sub-workflow Trigger ("When Executed by Another Workflow"). Sub-workflow executions do not count toward plan limits. https://docs.n8n.io/build/flow-logic/break-workflows-into-smaller-parts
- Sub-workflow setup: optionally set "This workflow can be called by"; add the trigger; choose "Input data mode": Define using fields below, Define using JSON example, Accept all data. "If there are errors in the sub-workflow, the parent workflow can't trigger it." The last node of the sub-workflow returns data to the parent. Same page.
- Execute Sub-workflow (current 1.4) sources: Database (From list, or Workflow ID taken from the URL), Local File, Parameter (workflow JSON), URL. Local File and URL were removed in 3.0 (deprecated 2.34). https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.executeworkflow, https://docs.n8n.io/changelog/v30-breaking-changes
- Convert to sub-workflow (n8n 1.97.0 and later): no trigger nodes in the selection; exactly one entry node and one exit node; type constraints must be set by hand; `first()`, `last()`, `all()` accessors are transformed with suffixes and must be re-checked. https://docs.n8n.io/build/flow-logic/convert-to-sub-workflows
- The sub-workflow `id` is a cross-file foreign key. In an MR that adds, renames or copies a sub-workflow, check every Execute Workflow, Call n8n Workflow Tool and Workflow Retriever node in the repository that references it. Package import rewrites such references only when selected "from a list", not by expression; an ID that does not exist on the target fails at run time, not at import. https://docs.n8n.io/build/manage-workflows/n8n-packages/how-import-works. The parameter key that holds the ID is not documented: UNVERIFIED, inspect a real export.
- Publishing order on package import is leaves first (sub-workflows before callers). Reviews do not cover called sub-workflows. https://docs.n8n.io/build/manage-workflows/workflow-reviews

## HTTP Request essentials

Current node version 4.5. Authentication: Predefined Credential Type (recommended) or Generic Credential Type (Basic, Custom, Digest, Header, OAuth1, OAuth2, Query, Simplified Custom Auth). Parameters: URL; Send Query Parameters, Send Headers, Send Body with body content types Form URLencoded, Form-Data, JSON, n8n Binary File, Raw. Options include Batching, Pagination, Proxy, Timeout, Redirects, Response. A node pasted at an old version drops renamed parameters (v3 renamed most). From 4.4 credentials are not sent on cross-domain redirect by default. Import cURL (v3+) overwrites existing configuration and imports values as strings. HTTP Request nodes imported from cURL can carry auth headers inside `parameters`: scrub them. https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.httprequest, https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.httprequest/version-history

Pagination: Add Option, Pagination; modes "Response Contains Next URL" (expression such as `{{ $response.body["next-page"] }}`) and "Update a Parameter in Each Request" (for example Query `page` = `{{ $pageCount + 1 }}`; `$pageCount` starts at zero). Page size goes in Send Query Parameters, not Options. Termination needs a live call: untested. https://docs.n8n.io/build/code-in-n8n/cookbook/http-request-node/pagination

## Other core nodes that shape data

Edit Fields (Set, current 3.5; v3.3 and later drop the old "Fields to Set" structure when pasted; empty values become `null`; dot notation on by default), Aggregate, Split Out, Sort (Simple, Random, Code), Limit, Summarize, Remove Duplicates (2), Date and Time (2), Compare Datasets, Rename Keys, Crypto, Extract From File / Convert to File, HTML, XML, Markdown. Operations and options for each are on the node pages (cheat sheet has URLs); read them before editing. https://docs.n8n.io/integrations/builtin/core-nodes

## Offline versus untested summary for a flow-logic change

| Checkable offline | Needs a live run (list as untested) |
|---|---|
| Valid JSON, referential integrity, trigger present, error workflow set, retries bounded, Loop Over Items done/loop wiring, output index wiring, cycle has a termination node | Merge, Wait and rate-limit behaviour; loop termination; Always Output Data effects; pagination termination; sub-workflow input modes and returned data; caller policy; execution-order effects of repositioning; error-workflow firing |
