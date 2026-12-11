# AI and MCP Nodes in Workflow JSON

How AI cluster nodes and MCP nodes appear in JSON, what to check, and what stays outside git. **JSON only. No live use:** the instance-level n8n MCP server, the public API and the n8n CLI need a live instance and are outside this profile (`live-access-boundary.md`). Do not call, connect to or test any MCP server, model API or agent.

## Cluster nodes

- Cluster nodes are groups: one root node defines the main functionality and one or more sub-nodes attach to it to provide services or resources. https://docs.n8n.io/integrations/builtin/cluster-nodes, https://docs.n8n.io/integrations/builtin/node-types
- LangChain concept to node mapping: Chain and Agent are root nodes; language model, memory, tool, retriever, embeddings, document loader, output parser and text splitter are sub-nodes; vector store is a root node. https://docs.n8n.io/build/integrate-ai/langchain-in-n8n
- Chains cannot use memory; agents decide which tools to call and can. https://docs.n8n.io/build/integrate-ai/understand-ai-components/agents-vs-chains
- In sub-nodes an expression such as `{{ $json.name }}` always resolves to the FIRST input item, not per item. https://docs.n8n.io/integrations/builtin/cluster-nodes/root-nodes/n8n-nodes-langchain.vectorstorepgvector

## Connections in JSON

Sub-nodes are the **source** in `connections`, keyed by the sub-node's name, with an `ai_*` key and the same value in the destination's `type`, pointing at the root. Decoded from the docs example workflows. https://docs.n8n.io/build/integrate-ai/understand-ai-components/agents-vs-chains

```json
"OpenAI Chat Model": { "ai_languageModel": [ [ { "node": "AI Agent", "type": "ai_languageModel", "index": 0 } ] ] },
"Simple Memory":     { "ai_memory":        [ [ { "node": "AI Agent", "type": "ai_memory",        "index": 0 } ] ] },
"Wikipedia":         { "ai_tool":          [ [ { "node": "AI Agent", "type": "ai_tool",          "index": 0 } ] ] }
```

Regular data flow keeps `main`. Connection types seen in docs example workflows: `ai_languageModel`, `ai_memory`, `ai_tool`, `ai_outputParser`, `ai_retriever`, `ai_embedding`, `ai_document`, `ai_textSplitter`, `ai_vectorStore`. https://docs.n8n.io/build/integrate-ai/ai-examples/call-apis, https://docs.n8n.io/build/integrate-ai/ai-examples/use-website-content

Known chains of sub-nodes (docs examples):
- Language model feeds an Auto-fixing Output Parser (`ai_languageModel`), which feeds the Basic LLM Chain (`ai_outputParser`); a Structured Output Parser feeds the Auto-fixing parser (`ai_outputParser`). https://docs.n8n.io/build/integrate-ai/ai-examples/call-apis
- Query side: Pinecone Vector Store (`ai_vectorStore`) to Vector Store Retriever (`ai_retriever`) to Question and Answer Chain. Insert path: Default Data Loader (`ai_document`) and Embeddings OpenAI (`ai_embedding`) feed the vector store node; Recursive Character Text Splitter (`ai_textSplitter`) feeds the Default Data Loader. https://docs.n8n.io/build/integrate-ai/ai-examples/use-website-content

Disagreement between sources, so UNVERIFIED which list is complete for the target version:
- The LangChain Code node docs list 12 connection types: `ai_agent`, `ai_chain`, `ai_document`, `ai_embedding`, `ai_languageModel`, `ai_memory`, `ai_outputParser`, `ai_retriever`, `ai_textSplitter`, `ai_tool`, `ai_vectorRetriever`, `ai_vectorStore`. https://docs.n8n.io/build/code-in-n8n/use-built-in-shortcuts/langchain-code-node
- The n8n source on master (SECONDARY) lists `ai_agent`, `ai_chain`, `ai_document`, `ai_embedding`, `ai_languageModel`, `ai_memory`, `ai_outputParser`, `ai_retriever`, `ai_reranker`, `ai_textSplitter`, `ai_tool`, `ai_vectorStore`, `main`.
- The docs do not map each sub-node to its `ai_*` type, and the typeVersions in the embedded examples are old. Do not copy example typeVersions into new workflows (Agent 1.1/1.5, Chain LLM 1.3/1.4, Memory 1.1/1.2 appear in examples; AI Agent v1 was removed in 3.0). https://docs.n8n.io/changelog/v30-breaking-changes
- Rule: take the sub-node to `ai_*` mapping and the exact `type` strings from an existing AI workflow in the repository or from the docs examples; if neither exists, mark the wiring unconfirmed and return the card rather than guessing.

AI Canvas Group rule: an AI node and its sub-nodes (chat model, memory, tools) must be in a Canvas Group together if grouped. https://docs.n8n.io/build/understand-workflows/workflow-components/canvas-groups

## Root nodes (what the pages say)

| Node | Type string (SECONDARY) | Node version | Facts |
|---|---|---|---|
| AI Agent | `@n8n/n8n-nodes-langchain.agent` | 3.1 | Needs at least one tool sub-node. The agent-type setting was deprecated in 1.82.0: every agent is a Tools Agent. Node v1 removed in 3.0 (SQL Agent, Conversational, OpenAI Functions, Plan and Execute, ReAct modes gone); for SQL use a Postgres or MySQL tool sub-node. Options: System Message, Max Iterations (default 10), Return Intermediate Steps, Enable Streaming (default on; needs Chat Trigger or Webhook with Response Mode Streaming). Many app nodes (GitHub, GitLab, Gmail, Google Drive, Google Sheets, Airtable, HTTP Request, Code, Call n8n Workflow) can be used as tools. https://docs.n8n.io/integrations/builtin/cluster-nodes/root-nodes/n8n-nodes-langchain.agent, https://docs.n8n.io/integrations/builtin/cluster-nodes/root-nodes/n8n-nodes-langchain.agent/tools-agent |
| AI Agent Tool | `@n8n/n8n-nodes-langchain.agentTool` (INFERRED from file name) | 3 | Nested multi-agent. https://docs.n8n.io/integrations/builtin/cluster-nodes/sub-nodes/n8n-nodes-langchain.toolaiagent |
| Basic LLM Chain | `@n8n/n8n-nodes-langchain.chainLlm` | 1.9 | Prompt from previous node (`chatInput`) or defined; Require Specific Output Format with output parsers. https://docs.n8n.io/integrations/builtin/cluster-nodes/root-nodes/n8n-nodes-langchain.chainllm |
| Question and Answer Chain | `@n8n/n8n-nodes-langchain.chainRetrievalQa` | 1.7 | Uses a vector store as retriever. |
| Summarization Chain | `@n8n/n8n-nodes-langchain.chainSummarization` | 2.1 | Methods Map Reduce (recommended), Refine, Stuff; prompts must include `"{text}"`. |
| Information Extractor, Text Classifier, Sentiment Analysis | `...informationExtractor` (1.2), `...textClassifier` (1.1), `...sentimentAnalysis` (1.1) | | Schema or category definitions in parameters; model temperature near 0 advised for sentiment. Pages under the root-nodes index. |
| LangChain Code | (do not use) | | Deprecated 2.35.0 as unsafe; removed in 3.0 with no replacement. |
| Vector stores | e.g. `@n8n/n8n-nodes-langchain.vectorStorePGVector` (1.4) | | Modes Get Many, Insert Documents, Retrieve Documents (as vector store for chain/tool, as tool for agent); PGVector uses the Postgres credential. https://docs.n8n.io/integrations/builtin/cluster-nodes/root-nodes/n8n-nodes-langchain.vectorstorepgvector |

Sub-node type strings and versions (chat models `lmChat*`, embeddings, memory, tools, parsers, retrievers, text splitters) are in `node-type-cheatsheet.md`.

Other facts to carry into a review:
- Simple Memory (`memoryBufferWindow`) does NOT work in queue mode in active production workflows. https://docs.n8n.io/integrations/builtin/cluster-nodes/sub-nodes/n8n-nodes-langchain.memorybufferwindow
- HTTP Request attaches directly to an AI Agent as a tool since n8n 1.90.0; there is no separate HTTP Request Tool node (removed in 3.0). https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.httprequest/version-history
- Call n8n Workflow Tool: source Database (From list or ID) requires the sub-workflow to be published for production agent runs, else the tool result is `Workflow is not active and cannot be executed`, or Define Below (workflow JSON). https://docs.n8n.io/integrations/builtin/cluster-nodes/sub-nodes/n8n-nodes-langchain.toolworkflow
- Structured Output Parser: Generate from JSON Example (all fields mandatory) or Define using JSON Schema (`$ref` not supported). https://docs.n8n.io/integrations/builtin/cluster-nodes/sub-nodes/n8n-nodes-langchain.outputparserstructured
- OpenAI Chat Model: models loaded dynamically from the account; "Use Responses API" toggle; built-in tools only with AI Agent. https://docs.n8n.io/integrations/builtin/cluster-nodes/sub-nodes/n8n-nodes-langchain.lmchatopenai
- On n8n Cloud some AI nodes accept "Use Gateway credits" instead of an own key (from 2.36.0, certain Cloud plans only; not Cloud Enterprise or self-hosted). How such nodes serialise in JSON is not documented: UNVERIFIED; SECONDARY says `credentials` entries can carry an automatic `__aiGatewayManaged` key that must never be set by hand. https://docs.n8n.io/build/understand-workflows/use-gateway-credits
- `$fromAI(key, description?, type?, defaultValue?)` lets the model fill tool parameters. https://docs.n8n.io/build/integrate-ai/ai-examples/use-ai-for-parameters
- Evaluations: one Evaluation Trigger per workflow; light evaluations use data tables or Google Sheets. https://docs.n8n.io/build/integrate-ai/test-and-improve-ai-workflows. Human-in-the-loop for tool calls is a documented pattern. https://docs.n8n.io/build/integrate-ai/ai-examples/human-in-the-loop-for-tools
- AI nodes need model credentials that exist on the instance. Credential secrets are never returned by the API ("Credential data (secrets) is not included"), so a repository can neither carry nor recover them. https://docs.n8n.io/connect/n8n-api/build-and-run/credentials
- Prompts and system messages are text in `parameters`: keep them free of secrets, personal data and client names (the scanner checks all strings).

## MCP nodes: JSON only

Three different MCP things, not to be confused. https://docs.n8n.io/build/integrate-ai/mcp-servers, https://docs.n8n.io/connect/connect-to-n8n-mcp-server

| Thing | In workflow JSON? | Git-only rule |
|---|---|---|
| MCP Client Tool (`@n8n/n8n-nodes-langchain.mcpClientTool`, 1.4; agent as MCP client) and MCP Client (`...mcpClient`, 1.1; as a workflow step) | Yes: nodes with an endpoint URL, authentication choice (bearer, generic header, multiple headers, OAuth2, none) and tool selection (All, Selected, All Except) | May be written. The endpoint is a URL; never a credential. Authentication must reference a credential by id and name. The connection is never tested. https://docs.n8n.io/integrations/builtin/cluster-nodes/sub-nodes/n8n-nodes-langchain.toolmcp, https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-langchain.mcpclient |
| MCP Server Trigger (`@n8n/n8n-nodes-langchain.mcptrigger` slug; type string SECONDARY `@n8n/n8n-nodes-langchain.mcpTrigger`, 2.1; workflow as MCP server) | Yes: a trigger node connected only to tool nodes; SSE and streamable HTTP; test and production MCP URLs; authentication None, n8n User Auth (OAuth2, version 2+), Bearer, Header | A capability endpoint: **authentication must be configured or the MR documents the compensating control** (`credentials-and-secrets.md`). Optional Instructions field from 2.36. https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-langchain.mcptrigger |
| Instance-level n8n MCP server (`/mcp-server/http`), the Workflow SDK `@n8n/workflow-sdk`, `@n8n/cli`, the docs MCP servers | No. Instance features and tools | **Out of bounds.** `live-access-boundary.md` |

- A workflow becomes reachable through the instance MCP server only when `settings.availableInMCP` is set, the workflow is active and holds at least one active Webhook node (API docs). Review that flag in an MR as an exposure change. https://docs.n8n.io/connect/n8n-api/build-and-run/workflows
- MCP credential: OAuth2; "Register Client Automatically" is on by default. https://docs.n8n.io/integrations/builtin/credentials/mcp
- The MCP registry in the node panel creates an MCP credential automatically on sign-in: a UI action, not repository content. https://docs.n8n.io/build/integrate-ai/mcp-servers
- The Workflow SDK converts TypeScript to workflow JSON locally; whether it works fully offline (node metadata) is UNVERIFIED, and the docs recommend instance tools (`search_nodes`, `get_node_types`) for node ids and versions. Do not use it for this profile's work. https://docs.n8n.io/connect/workflow-sdk

## Not in workflow JSON (instance state)

- n8n Agents (standalone, Preview; separate from the AI Agent node; enabled in instance settings; channels Slack, Telegram, Linear, Microsoft Teams, WhatsApp) and agent definitions. They travel in packages, not as workflow JSON. https://docs.n8n.io/build/build-and-manage-agents
- Preferences and skills (Instance settings, Context) shape how the n8n Assistant and MCP clients build workflows. They are instance state. https://docs.n8n.io/build/agentic-context-management
- The n8n Assistant, AI workflow builder, Ask n8n AI, Chat Hub and self-healing act on a live instance. https://docs.n8n.io/build/ways-of-building-workflows
- AI Transform node: Cloud only. https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.aitransform

## What to check offline, and what is untested

| Offline | Untested (needs a live run) |
|---|---|
| Every `ai_*` connection source and target name exists; each root has the sub-nodes it needs (model for an agent, at least one tool for an agent); no removed nodes (AI Agent v1, LangChain Code, HTTP Request Tool, legacy OpenAI nodes); typeVersions from the current table; no secrets in prompts; auth set on MCP Server Trigger | Model output, tool calls, memory behaviour, queue-mode behaviour of Simple Memory, MCP connections, credentials resolving, token cost |
