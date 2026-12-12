# Code Node

Rules for writing and reviewing Code nodes in JSON without running them. A Code node is source code embedded in a JSON string; treat it as code under review.

## Modes and languages

- Two modes: "Run Once for All Items" (default; executes once regardless of input count) and "Run Once for Each Item". Language selection exists from node version 2 (version 1 is JavaScript only; current is 2). https://docs.n8n.io/build/code-in-n8n/using-the-code-node, https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.code
- JavaScript (Node.js): promises and `console.log` supported; `import` and `export` are not supported, use `require`; self-hosted can import built-in and external npm modules only when enabled (`NODE_FUNCTION_ALLOW_BUILTIN`, `NODE_FUNCTION_ALLOW_EXTERNAL`; off by default); n8n Cloud cannot import external modules and offers two: `crypto` and `moment`. https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.code, https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.code/common-issues
- With external task runners the allow-lists must be set in the runner launcher config (`env-override`), and third-party packages need a custom `n8nio/runners` image. Nothing in workflow JSON declares this: state module needs in the MR for the operator. https://docs.n8n.io/deploy/host-n8n/configure-n8n/basic-configuration/use-environment-variables/task-runners
- Python: Pyodide was removed in n8n 2.0. Native Python runs on task runners (from n8n 1.111.0, stable in n8n 2) and supports only `_items` in all-items mode and `_item` in per-item mode; no other n8n built-in methods or variables; bracket access (`item["json"]["x"]`), not dot access; on self-hosted, standard-library and third-party imports only if the `n8nio/runners` image includes and allow-lists them; on Cloud no Python imports at all; it does not run if `N8N_PYTHON_ENABLED` is false. "Upgrading to native Python is a breaking change." Static data is not provided. https://docs.n8n.io/build/code-in-n8n/using-the-code-node, https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.code. The docs still show Python tabs with `_input`, `_json`, `_vars` for the removed Pyodide variant: treat those as legacy. https://docs.n8n.io/build/code-in-n8n/cookbook
- Native Python on 2.0: no `_input` built-in, no dot-access notation; the Python tool receives `_query`. https://docs.n8n.io/changelog/v20-breaking-changes
- The Code node cannot access the file system or make HTTP requests (use Read/Write Files from Disk and HTTP Request) and cannot access credentials (`this.getCredentials()` is not available). https://docs.n8n.io/build/code-in-n8n/using-the-code-node, https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.code/common-issues. Consequence: never ask for or embed a key in a Code node; authenticated calls go through HTTP Request with a credential.
- Task runners are the default execution path for Code nodes (2.0); the task timeout default drops from 300 s to 60 s in 3.0 (`N8N_RUNNERS_TASK_TIMEOUT`). https://docs.n8n.io/changelog/v20-breaking-changes, https://docs.n8n.io/changelog/v30-breaking-changes
- The "Ask AI" tab of the Code node was removed in 3.0; previously generated code keeps running. https://docs.n8n.io/changelog/v30-breaking-changes

## Data in and out

- Return an array of objects each wrapping a `json` object: `[{ json: { ... } }]`; `json` must be an object. https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.code/common-issues
- Linking: with more than one input item, returned new items need `pairedItem` (the input index), otherwise a downstream `$('X').item` fails at run time. See `data-model-and-expressions.md`. https://docs.n8n.io/build/work-with-data/reference-data/link-data-items/preserving-linking-in-the-code-node
- Binary: `await this.helpers.getBinaryDataBuffer(itemIndex, binaryPropertyName)` (JavaScript only; avoid `items[0].binary.data.data`). https://docs.n8n.io/build/code-in-n8n/cookbook/code-node/get-the-binary-data-buffer
- Empty result check: `Object.keys(items[0].json).length === 0`. https://docs.n8n.io/build/code-in-n8n/cookbook
- `console.log()` and `print()` output goes to the browser console, not to anything a git-only reviewer sees. https://docs.n8n.io/build/code-in-n8n/cookbook

## Built-ins

- JavaScript `$variableName` and `$methodName()`; legacy Pyodide `_variableName`. https://docs.n8n.io/build/code-in-n8n/using-the-code-node
- Not every expression-reference entry works in the Code node. "All data transformation functions ... are only available in the expressions editor, not the Code node" (`.isEmpty()`, `.toDateTime()`, and every entry marked "Custom n8n functionality" may be missing). `DateTime.format()` throws `format is not a function` in the Code node: use `toFormat()`. `dt.plus(7, 'days')` and `dt.minus(7, 'days')` do not raise an error and do not add or subtract in the Code node: use `dt.minus({ days: 7 })`. https://docs.n8n.io/build/code-in-n8n/use-built-in-shortcuts, https://docs.n8n.io/build/work-with-data/transform-data/expression-reference/datetime
- `$binary` is not available in the Code node; `$json` only in "Run Once for Each Item". https://docs.n8n.io/build/work-with-data/reference-data/reference-previous-nodes
- `$jmespath()` is available in the JavaScript Code node, not in Python. https://docs.n8n.io/build/code-in-n8n/use-built-in-shortcuts/jmespath
- `$execution.customData` is Code node only (and the Execution Data node can set but not read it). `$execution.resumeUrl` is available in workflows with a Wait node or a node that waits for a webhook response. https://docs.n8n.io/build/code-in-n8n/cookbook/built-in-methods-and-variables-examples/execution
- `$env` access from the Code node is blocked by default (`N8N_BLOCK_ENV_ACCESS_IN_NODE=true`, since 2.0). https://docs.n8n.io/changelog/v20-breaking-changes, https://docs.n8n.io/deploy/host-n8n/configure-n8n/basic-configuration/use-environment-variables/security
- `$evaluateExpression()` does not work in the Code node (2.0; removed 3.0). `$getPairedItem` removed in 3.0. https://docs.n8n.io/changelog/v30-breaking-changes
- HTTP-node-only variables (`$pageCount`, `$request`, `$response`) are not Code node variables. https://docs.n8n.io/build/code-in-n8n/use-built-in-shortcuts/http-node
- The LangChain Code node (a different node) offers `this.addInputData`, `this.addOutputData`, `this.getInputConnectionData`, `this.getInputData`, `this.getNode`, `this.getNodeOutputs`, `this.getExecutionCancelSignal`; the node was deprecated in 2.35.0 as unsafe and removed in 3.0. Do not write it. https://docs.n8n.io/build/code-in-n8n/use-built-in-shortcuts/langchain-code-node, https://docs.n8n.io/changelog/v30-breaking-changes

## Custom variables and static data (referenced from Code)

- Custom variables: read-only strings; key at most 50 characters, value at most 1000; characters `A-Z a-z 0-9 _`; global or project-scoped (project scope from 1.118.0); read as `$vars.<name>`; a missing value is `undefined` and workflows do not automatically fail; created only by instance owners and admins; plan-gated (Cloud Pro/Enterprise, self-hosted Business/Enterprise). They are changed only in the UI. Do not hard-code a variable's value in JSON. https://docs.n8n.io/build/code-in-n8n/define-custom-variables
- Variables in packages travel with their value unless excluded; under the new Environments feature "Variables travel with their values ... Keep secrets in credentials, not in variables." https://docs.n8n.io/build/manage-workflows/n8n-packages, https://docs.n8n.io/administer/environments/promote-changes
- Workflow static data: see `flow-logic-and-error-handling.md` (idempotency table).

## Reviewing a Code node offline

Checks and commands are in `review-points.md`. In short:

| Check | How |
|---|---|
| Source readable in the review | Put the decoded code in the MR description (the command to extract it is in `review-points.md`; the parameter key names that hold the code are not in the docs: UNVERIFIED, inspect a real export) |
| Syntax | Parse the extracted JavaScript with a linter or `node --check`; Python with `python3 -m py_compile` |
| Disallowed modules for the target | `require(` of anything other than `crypto` and `moment` on Cloud; module allow-list on self-hosted is the operator's setting |
| Removed or unsupported APIs | `$getPairedItem`, `$evaluateExpression`, Pyodide-only names (`_input`, `_json`, dot access) |
| Secrets | No literal key, token or password; no `process.env` or `$env` bulk reads (scanner rules SC-CODE-ENV and SC-KEY-LITERAL, `credentials-and-secrets.md`) |
| Dynamic code | `eval(`, `Function(`, `child_process`, `fs` are advisory findings the MR must answer (Appendix A section A3.6) |
| `pairedItem` | Present on returned new items when more than one input is possible |
| Not testable offline | Runtime behaviour, Luxon differences, task-runner allow-lists on the target, native Python syntax differences ("There may be other minor syntax differences") |
