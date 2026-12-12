# Data Model and Expressions

How data moves between nodes, how items are linked, and how to write expressions that are correct without running them. Expressions are plain strings inside `parameters`; offline you can check syntax, referenced node names and forbidden constructs, never the evaluated value.

## Items

- "All data passed between nodes is an array of objects": `[ { "json": { ... }, "binary": { "<name>": { "data": "<base64, required>", "mimeType", "fileExtension", "fileName" (optional) } } } ]`. https://docs.n8n.io/build/work-with-data/understand-n8ns-data-structure
- Nodes process every incoming item individually; nested fields use dot paths (`{{ $json.fruit }}`). Same page.
- In the Code node, n8n adds the `json` key and the array wrapper if missing (from 0.166.0); custom node authors must return `json` themselves. Same page. Code node output rule: `[{ json: {...} }]`, and `json` must be an object, not an array. https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.code/common-issues
- Pinned data is dev-only and not possible for binary output or nodes with several main outputs. https://docs.n8n.io/build/work-with-data/pin-and-mock-data. Never commit it (`workflow-json-format.md`).
- Filtering in the INPUT/OUTPUT panels is visual only; filter during execution with nodes. https://docs.n8n.io/build/work-with-data/filter-out-unwanted-data
- Data tables: per project, default total cap 200 MiB (`N8N_DATA_TABLES_MAX_SIZE_BYTES` self-hosted), "The Data Table node only uses data tables from the same project as the workflow", "Direct programmatic access to data tables from a Code node isn't supported". https://docs.n8n.io/build/work-with-data/data-tables. A table reference from another project cannot be validated offline.

## Item linking (pairing)

- Each output item carries metadata linking it to the input item(s) that produced it, so `$("<node>").item` can look back several steps. Automatic rules: one input to one output links; one input to many outputs links all to it; equal counts link in order; unequal counts or brand-new items cannot be linked automatically and error. https://docs.n8n.io/build/work-with-data/reference-data/link-data-items/how-items-link-through-workflows
- In a Code node you must set linking yourself when you add or return new items, only when there is more than one incoming item: `"pairedItem": i` on each returned item (the index of the input item). Without it "there's no way to trace back from these items". https://docs.n8n.io/build/work-with-data/reference-data/link-data-items/preserving-linking-in-the-code-node
- `$("<node-name>").itemMatching(currentNodeInputIndex)` retrieves linked data in the Code node, for example restoring an email dropped by an Edit Fields node. https://docs.n8n.io/build/work-with-data/reference-data/link-data-items/accessing-linked-items-in-the-code-node. In a converted sub-workflow `itemMatching` needs a fixed index, not an expression. https://docs.n8n.io/build/flow-logic/convert-to-sub-workflows
- Programmatic node authors use `pairedItem` as `{ item: <index>, input?: 0 }`; declarative nodes get it automatically. https://docs.n8n.io/build/work-with-data/reference-data/link-data-items/item-linking-for-node-creators
- Errors when using `.item`: "Info for expression missing from previous node" (a Code or custom node did not return pairing info); "Multiple matching items for expression" (Summarize, Aggregate, Merge combine items); "'<node>' is on another branch" (for example Merge in Append mode; the expression resolves to `null`, the node still succeeds, the error shows in the preview). Fixes: `.first()`, `.last()`, `.all()[index]` instead of `.item`; Merge in Combine mode; return pairing info. https://docs.n8n.io/build/work-with-data/reference-data/link-data-items/item-linking-errors
- These errors surface only at run time or in the editor preview. Not checkable offline: list them as untested.
- A reviewer can grep Code node source for returned new items without `pairedItem` (parameter names inside the node JSON are not documented: UNVERIFIED, inspect a real export).

## Expression syntax

- "Expressions are small pieces of JavaScript-like code you put directly into node parameters using n8n's `{{ ... }}` syntax. They can dynamically set parameter values by using data from previous nodes, workflow metadata, or environment variables." https://docs.n8n.io/build/work-with-data/expressions-versus-data-nodes
- Stored form: a string beginning with `=` (`"redirectURL": "={{ $json.url }}"`). https://docs.n8n.io/build/understand-workflows/create-and-edit-credentials
- Decision table: expressions for a single parameter; Code node for complex transformations; AI Transform generates code (Cloud only; read-only output); Aggregate, Limit, Remove Duplicates, Sort, Split Out, Summarize for common operations. "Use expressions when you can." https://docs.n8n.io/build/work-with-data/expressions-versus-data-nodes, https://docs.n8n.io/build/work-with-data/transform-data/approaches-for-transforming-data
- Best practice from the docs: use an Edit Fields (Set) node to prepare data instead of complex expressions across many nodes. https://docs.n8n.io/build/work-with-data/transform-data/expressions-for-data-transformation
- Multiple statements or variable assignments in an expression need an immediately invoked function: `{{(()=>{ ... return x; })()}}`. https://docs.n8n.io/build/work-with-data/transform-data/expressions-for-data-transformation. The JMESPath page says expressions "must be single-line" (about the `require('jmespath')` form), while the page above shows a multi-line IIFE. Which holds is UNVERIFIED: keep an expression on one line when in doubt. https://docs.n8n.io/build/work-with-data/handle-special-data-types/query-json-data
- Expressions in credential fields are evaluated per execution in that execution's context, so a credential field can reference data from a previous node. https://docs.n8n.io/build/work-with-data/transform-data/expressions-for-data-transformation
- Under the `vm` or `quickjs` expression engines, expressions that mutate data (`$json.count++`, `push`, `sort`) affect only a discarded copy; each expression is limited by default to 5000 ms and 128 MiB. https://docs.n8n.io/deploy/host-n8n/configure-n8n/expression-engines

### Variables available in expressions (root reference)

https://docs.n8n.io/build/work-with-data/transform-data/expression-reference/root

| Variable | Meaning |
|---|---|
| `$json` | JSON of the current item. Shorthand for `$input.item.json` |
| `$binary` | Binary data of the current item. Shorthand for `$input.item.binary`. Not available in the Code node (https://docs.n8n.io/build/work-with-data/reference-data/reference-previous-nodes) |
| `$input` | Input of the current node: `.item`, `.all(branchIndex?, runIndex?)`, `.first(...)`, `.last(...)`, `.params` |
| `$("<node>")` | Data of another node: `.item`, `.first(...)`, `.last(...)`, `.all(...)`, `.itemMatching(i)`, `.isExecuted`, `.params`. https://docs.n8n.io/build/work-with-data/transform-data/expression-reference/nodeoutputdata |
| `$prevNode` | `.name`, `.outputIndex`, `.runIndex` of the node the current input came from; in Merge always the first input connector. https://docs.n8n.io/build/work-with-data/transform-data/expression-reference/prevnodedata |
| `$itemIndex`, `$runIndex`, `$nodeVersion`, `$parameter` | Position of the current item; run index starting at 0; version of the current node; configuration of the current node |
| `$now`, `$today` | Luxon DateTime of now, in the workflow's time zone; `$today` rounded to the day |
| `$workflow` | `.active`, `.id`, `.name`. https://docs.n8n.io/build/work-with-data/transform-data/expression-reference/workflowdata |
| `$execution` / `$exec` | `.id`, `.mode` (`test`, `production`, `evaluation`), `.resumeUrl`, `.resumeFormUrl`, `.customData`. https://docs.n8n.io/build/work-with-data/transform-data/expression-reference/execdata |
| `$execution.customData` | `.get(key)`, `.getAll()`, `.set(key, value)`, `.setAll(obj)`. https://docs.n8n.io/build/work-with-data/transform-data/expression-reference/customdata. Limits: values must be strings, key at most 50 characters, value at most 255, at most 10 items. https://docs.n8n.io/build/understand-workflows/understand-executions/customize-executions-data |
| `$vars` | Custom variables (read-only strings) |
| `$env` | Instance environment variables (self-hosted); blocked by default (`hosting-context.md`) |
| `$secrets` | External secrets vault; "Only available in credential fields"; values never displayed |
| `$if(cond, a, b)`, `$ifEmpty(value, fallback)` | Conditional helpers; empty means `""`, `[]`, `{}`, `null`, `undefined` for `$ifEmpty` |
| `$jmespath(obj, expr)` | JMESPath query; returns `undefined` if the expression is invalid. JavaScript only |
| `$min()`, `$max()`, `numberList(start, end)` | Numeric helpers; `numberList` returns `undefined` (no error) when the difference is not a whole number |
| `$fromAI(key, description?, type?, defaultValue?)` | Lets a model fill a tool parameter. `key`: letters, numbers, underscores, hyphens. `type`: `string` (default), `number`, `boolean`, `json`, `date`, `datetime` |
| `$pageCount`, `$request`, `$response` | HTTP Request node only: pages fetched (starts at 0), the last request, `$response.body/.headers/.statusCode/.statusMessage`. https://docs.n8n.io/build/work-with-data/transform-data/expression-reference/httpresponse |
| `$item` | Item accessor with `.json` and `.binary`. https://docs.n8n.io/build/work-with-data/transform-data/expression-reference/item |

`$getPairedItem` was flagged deprecated in 2.30 and removed in 3.0; use `$('<node>').item`, `.itemMatching(i)` or `.pairedItem(i)`. `$evaluateExpression()` does not work in the Code node and was removed in 3.0. https://docs.n8n.io/changelog/v30-breaking-changes

### Data-type functions

The expression reference lists the functions per type; names and one-line meanings below were read from the pages. For parameters and examples read the page. https://docs.n8n.io/build/work-with-data/transform-data/expression-reference

Availability warning: "Not every method and variable in this reference works in the Code node. The Code node runs plain JavaScript against native Luxon, not n8n's expression engine, so any entry marked **Source: Custom n8n functionality** may be missing". https://docs.n8n.io/build/code-in-n8n/use-built-in-shortcuts

| Type | Page | Names (Custom n8n functionality unless marked JS) |
|---|---|---|
| String | .../expression-reference/string | `base64Decode`, `base64Encode` (the two descriptions on the page are swapped relative to their names: docs inconsistency, check the examples before use), `extractDomain`, `extractEmail`, `extractUrl`, `extractUrlPath`, `hash` (default md5), `isDomain`, `isEmail`, `isEmpty`, `isNotEmpty`, `isNumeric`, `isUrl`, `parseJson` (returns `undefined` for invalid JSON; single-quoted JSON unsupported), `quote`, `removeMarkdown`, `removeTags`, `replaceSpecialChars`, `toBoolean` (`0`, `false`, `no` are false), `toDateTime` (ISO 8601, HTTP, RFC2822, SQL, Unix ms), `toJsonString`, `toNumber` (throws if it does not start with a number), `toSentenceCase`, `toSnakeCase`, `toTitleCase`, `urlDecode`, `urlEncode`. JS: `concat`, `includes`, `indexOf`, `length`, `match`, `replace`, `replaceAll`, `search`, `slice`, `split`, `startsWith`, `substring`, `toLowerCase`, `toUpperCase`, `trim` |
| Number | .../number | `abs`, `ceil`, `floor`, `format`, `isEmpty` (treats `0` as empty: not a null check), `isNotEmpty`, `isEven`, `isOdd` (throw if not whole), `isInteger`, `round`, `toBoolean`, `toDateTime` (timestamp in the workflow time zone, unit must be given if not milliseconds). JS: `toLocaleString`, `toString` |
| Boolean | .../boolean | `isEmpty` (true for `false`, `null`, `undefined`: not a null check), `isNotEmpty`, `toNumber`, JS `toString`. Test for a missing value with `=== null` or the If node's "exists" operator |
| Array | .../array | `append`, `average`, `chunk` (a fractional length is not rounded and does not throw; a non-numeric length errors `chunk(): expected positive numeric arg`), `compact`, `difference`, `first`, `intersection`, `isEmpty`, `isNotEmpty`, `last`, `max`, `min`, `mergeIntoObject`, `pluck`, `randomItem`, `removeDuplicates`, `renameKeys`, `smartJoin`, `sum`, `toJsonString`, `union`, `unique`. JS: `concat`, `filter`, `find`, `includes`, `indexOf`, `join`, `length`, `map`, `reduce`, `reverse`, `slice`, `sort`, `toSpliced`, `toString` |
| Object | .../object | `compact`, `hasField` (top-level, case-sensitive), `isEmpty`, `isNotEmpty`, `keepFieldsContaining`, `keys`, `merge` (the first, base object wins on a clash), `removeField`, `removeFieldsContaining`, `toJsonString`, `urlEncode` (top-level keys only), `values` |
| DateTime (Luxon) | .../datetime | Properties `day`, `hour`, `minute`, `second`, `millisecond`, `month`, `monthLong`, `monthShort`, `quarter`, `weekday` (1 Monday to 7 Sunday), `weekdayLong`, `weekdayShort`, `weekNumber`, `year`, `zone`, `locale`, `isInDST`. Methods `diffTo`, `diffToNow`, `endOf`, `startOf`, `equals`, `extract`, `format` (n8n-only), `hasSame` (ignores time zones), `isBetween`, `isEmpty`, `isNotEmpty`, `minus`, `plus`, `set`, `setLocale`, `setZone`, `toISO`, `toLocal`, `toLocaleString`, `toMillis`, `toRelative`, `toSeconds`, `toString`, `toUTC` |
| Date (JS) | .../date | `toDateTime()` converts a JavaScript Date to a Luxon DateTime |
| BinaryFile | .../binaryfile | `directory` (not set if files are stored in the database), `fileExtension`, `fileName`, `fileSize` (a string), `fileType` (first part of the MIME type), `id`, `mimeType` |

All of the page URLs above are https://docs.n8n.io/build/work-with-data/transform-data/expression-reference/<type>. The Date and DateTime pages, the Number and Boolean `isEmpty` warnings and the Array `chunk` warning are docs warning boxes.

## Dates and times

https://docs.n8n.io/build/work-with-data/handle-special-data-types/work-with-dates-and-times

- n8n passes dates between nodes as strings, so parse them. Use Luxon `DateTime`; vanilla JavaScript `Date()` "doesn't work with some n8n features", for example it does not respect the workflow time zone.
- Luxon has no `new Date('2019-06-23')` equivalent: state the format, `DateTime.fromISO('2019-06-23')` or `DateTime.fromFormat("23-06-2019", "dd-MM-yyyy")`.
- Time zone: default `America/New York` (the page spelling), or the instance `GENERIC_TIMEZONE`, or the workflow setting.
- `$now` is `DateTime.now()`; `$today` is `$now` rounded down to the day. Cast to string they show different formats (ISO vs Unix timestamp).
- `{{$today.minus({days: 7})}}`; `.toLocaleString()`; `DateTime.fromISO(a).diff(DateTime.fromISO(b), 'months').toObject()`.
- Convert a JS date: in expressions `.toDateTime()`, in the Code node `DateTime.fromJSDate()`.
- In Python the two convenience variables exist but you cannot do Luxon operations on them.
- Code node versus expressions: `DateTime.format()` is n8n-only (expressions); in the Code node use Luxon's `toFormat()`. `plus()` and `minus()` in the Code node accept only a Duration-like object (`dt.minus({ days: 7 })`); `dt.minus(7, 'days')` does not raise an error but does not subtract. https://docs.n8n.io/build/work-with-data/transform-data/expression-reference/datetime

## JSON querying (JMESPath)

https://docs.n8n.io/build/work-with-data/handle-special-data-types/query-json-data, https://docs.n8n.io/build/code-in-n8n/use-built-in-shortcuts/jmespath

- `$jmespath(object, searchString)`. JavaScript only: the Python Code node has no `$jmespath()`; write standard Python.
- The parameter order is `search(object, searchString)` in n8n's JavaScript library, the reverse of the JMESPath specification examples.
- Projections: `[*].first`, slice `[:2].first`, object projection `*.age`, multiselect `[].[first, last]`, filter `[?json.name=='Lenovo'].json.category_id` with `$("Code").all()`. JMESPath is the docs' stated alternative to arrow functions in expressions.

## Webhook body access

A Webhook item has `headers`, `params`, `query`, `body`; read `{{$json.body.city}}` or `{{$json['body']['city']}}`. https://docs.n8n.io/build/work-with-data/transform-data/expressions-for-data-transformation

## Common expression errors

https://docs.n8n.io/build/work-with-data/transform-data/expressions-for-data-transformation

| Error | Meaning |
|---|---|
| "The 'JSON Output' in item 0 contains invalid JSON" | JSON mode got invalid JSON or a reference to a field that is not always present |
| "Can't get data for expression" / "Referenced node is unexecuted" | The referenced node has not run yet; guard with `$("<node-name>").isExecuted` |
| "Invalid syntax" | For example a trailing period in `{{ $('If').item.json. }}` |

## Offline checks for expressions

- Balanced `{{ }}`; a `=` prefix on the stored string.
- Every `$('Name')` refers to an existing node name in the same workflow (`review-points.md` has the command).
- No `$secrets` outside credential fields; no `$env` unless the target allows it; no hardcoded values from `$vars`.
- Functions that are "Custom n8n functionality" are not used in Code nodes.
- Not checkable offline: types, evaluated values, item pairing, Luxon behaviour. List as untested.
