#!/usr/bin/env python3
"""Inventory of what an n8n draft can do. Standard library only; Python 3.9+.

Usage:
    draft_inventory.py DRAFT.json [--before PUBLISHED.json] [--json]
    draft_inventory.py DRAFT.json [--before PUBLISHED.json] --compare INVENTORY.json

DRAFT.json is a workflow object as GET /api/v1/workflows/{id} returns it (the
top-level "nodes" are the draft). PUBLISHED.json is the published version to
compare with: the GET's "activeVersion" object, the pre-edit body, or
{"nodes": []} for a new draft. If --before is given a full GET response (it has
an "activeVersion" key), the published version is read from "activeVersion";
if that is not a workflow object the input is refused (exit 2), so the draft is
never compared with itself by mistake.

Output (stdout only; the script reads its input files and writes nothing):
- Default: Markdown for a hand-off. --json: the same inventory as JSON with
  sorted keys and a fixed order of every list, so two runs on the same input
  give byte-identical output.
- --compare INVENTORY.json regenerates the JSON inventory from DRAFT.json (and
  --before) and compares it with INVENTORY.json. It prints only which sections
  differ, never their content.

Exit codes:
  inventory mode: 0 nothing needs review; 1 at least one item to review (the
                  normal case for any real draft); 2 bad input or refused
                  output (see below).
  --compare mode: 0 the inventory matches; 1 it differs; 2 bad input.
Exit 2 is fail-closed: unreadable or malformed JSON, a top level that is not a
workflow object, a missing or non-list "nodes", a node that is not an object or
has no name, duplicate node names, or nesting too deep. Nothing else is printed
on stdout then, so an empty "all clear" is never produced for input the script
could not read.

What it lists
- Every node: name, type, class, disabled flag, and why it needs review. The
  classification is fail-closed: only the short allow-list INERT_TYPES below is
  "inert"; a known n8n node type that is not on it is "can act externally,
  review"; anything else (community or unknown type, missing type) is
  "unclassified, review". A credential binding makes any node "review". A
  disabled node is still listed, marked disabled: it can be re-enabled.
  Every node also carries the number of expressions in its parameters (a
  string that starts with "=" or holds "{{"). n8n evaluates them in its
  expression sandbox; the script counts them and never evaluates them, so an
  "inert" node with expressions says so in its "Why" column.
- Hosts: every host the script can see; expressions flagged. From URL-like
  parameters (keys named url, uri, endpoint, host, hostname, server, domain,
  proxy, baseUrl and the like, at any depth) it keeps scheme://host[:port]
  only. An expression (starts with "=" or contains "{{") is "dynamic host,
  review" and never counts as zero. A host without a scheme is recorded as
  host[:port] and marked review. A URL with userinfo (user@ or user:pass@) is
  listed by scheme://host[:port] as "URL with userinfo, review"; the userinfo
  is never shown. Any value the parser cannot read with confidence (see "Host
  parser" below) is "unparsed host, review" and its value is not shown.
  scheme://host[:port] forms written inside any other string (for example in
  Code) are listed as "in-text"; one the parser cannot read is "unparsed
  host, review", or "dynamic host, review" when it holds ${...} or {{...}}.
  Never printed: path, query string, fragment, userinfo, header values,
  bodies, code, or any other parameter value.
- Credential bindings: node, credential type, and the credential's name and id
  exactly as the GET shows them. Nothing else exists in the GET to show.
- Webhook paths of nodes n8n serves at a URL (webhook, form, chat and MCP
  triggers, wait, and any other trigger with a path or webhookId): present,
  empty or dynamic, and whether a webhookId is set. The path itself is never
  printed.
- With --before: nodes added, removed, type changed, parameters changed
  (yes/no only), disabled toggled; hosts added and removed; credential
  bindings added, removed or changed (any change is flagged: the operator
  never changes bindings); webhook paths added, removed or changed.

Self-check (a backstop, not the main control). The main control is that the
script only ever emits node names, node types, credential type/name/id, key
names and scheme://host[:port]. Before printing, it scans its own output for
token-shaped text (long hex or base64-like runs, "Bearer ", api_key-style
names, user:pass@ in a URL, a URL with a query string, common token prefixes).
On a match it prints one line to stderr and exits 2 without printing the
inventory. A match usually means a node or credential is named like a secret;
rename it or review the draft by hand.

Allow-list audit (n8n 2.49.7, packages/nodes-base/nodes, read from the
n8n@2.49.7 tag; every version of each node in that tree). Rule: a node type
with any mode that runs user code, user SQL or a second evaluation of
user-supplied text is not inert ("can act externally, review"), whatever mode
a given draft uses. An entry that could not be checked against the source
would have been removed (fail closed); all were checked.

  Entry        Mode check (2.49.7 source)                              Result
  sort         Transform/Sort: type "code" wraps the user text in       REMOVED
               items.sort(...) and runs it in JsTaskRunnerSandbox
               (the Code node's sandbox)
  merge        Merge v3: mode "combineBySql" runs a user-written        REMOVED
               alasql query in an isolated-vm sandbox; the query text
               may embed expressions
  set          v1, v2 (3.x) manual and raw (JSON) modes: values and     kept
               the JSON text are ordinary parameter expressions; raw
               mode resolves each {{ }} of an "=" value with the same
               expression evaluator; no code or SQL mode
  if           V1 conditions (one is a user regex), V2 filter           kept
               conditions; no code or SQL mode
  switch       V1-V3 "rules" and "expression" modes; "expression"       kept
               reads the output index from an ordinary parameter
               expression; rules as in if; no code or SQL mode
  filter       V1 conditions (user regex), V2 filter conditions; no    kept
               code or SQL mode
  noOp         passes items through; no parameters                      kept
  stickyNote   canvas note; execute() returns its input; never a host   kept
  limit        maxItems and keep first/last; nothing else               kept
  splitOut     field names and include options; nothing else            kept
  aggregate    field names and options (includeBinaries keeps binary    kept
               data in memory); nothing else
  renameKeys   key pairs and an optional regex replace on key names;    kept
               no code or SQL mode
Expressions remain the blind spot of every kept entry: any parameter of any
node can be an expression, and expressions run in n8n's expression sandbox
(which has had published escapes). The script counts them per node, it does
not judge them. A user regex (if, filter, switch, renameKeys) can be slow
(ReDoS) but runs no code. Re-run this audit when the target n8n version
changes: a node can gain a mode.

Host parser. The script does not use urllib; it reads the authority itself,
with the WHATWG URL Standard (what Node's URL and so n8n use) as the
reference, and refuses (lists as "unparsed host, review") whatever the two
could read differently:
- Backslash anywhere in the value: WHATWG reads "\\" as "/" in http, https,
  ws, wss, ftp and file URLs, Python's urlsplit does not, so the two can name
  different hosts for one string. Refused.
- ASCII control characters (tab, CR, LF and the rest): WHATWG removes tab
  and newlines anywhere and Python versions differ on it. Refused. Leading
  and trailing C0 controls and spaces are stripped first, as WHATWG does.
- Userinfo: both take the host after the last "@" of the authority (the
  authority ends at the first "/", "?" or "#"). The host is listed with the
  kind "URL with userinfo, review"; the userinfo is dropped. Without a
  scheme, a value with "@" is refused.
- Percent-encoding, non-ASCII characters or spaces in the authority: WHATWG
  percent-decodes the host and maps it through IDNA (UTS 46), so "%2e" or
  full-width letters can become a different ASCII host. Refused. (Hosts that
  are already punycode, xn--, are listed as written.)
- IPv4: WHATWG reads a host whose last label is a number (decimal, octal
  "0..." or hex "0x...") as an IPv4 address ("http://2130706433" is
  127.0.0.1). Only a plain dotted quad (four decimal parts, 0-255, no leading
  zero) is listed; any other numeric host is refused.
- IPv6: must be a valid IPv6 literal in brackets; it is printed in the
  WHATWG form (lower case, longest zero run compressed, no zone id; an
  embedded IPv4 is printed as two hex groups). A zone id ("%") is refused.
- No "//" after the scheme ("http:host", "http:/host"): WHATWG still finds a
  host for special schemes. Refused, also when a host field holds
  "<special scheme>:<something>" without "//".
- Empty host, empty label ("a..b", ".a") or port outside 1-65535: refused.
Known differences that do not change the host: a trailing dot is dropped
("example.com." is listed as example.com); a default port is kept as written
(WHATWG drops ":443" on https); for non-special schemes (postgres, redis and
the like) WHATWG keeps the host as written while the script lower-cases it.
"""

import argparse
import ipaddress
import json
import os
import re
import sys

SCHEMA = "draft-inventory/2"
HOST_SCOPE = "every host the script can see; expressions flagged"
MAX_BYTES = 50 * 1024 * 1024
MAX_DEPTH = 64

# Allow-list of node types known to be inert: they only reshape or route items
# already in the run, open no connection, have no mode that runs user code or
# user SQL (no user JavaScript, no query language), touch no file and cannot
# start or resume a run. Keep it short; every other type needs review. Each
# entry was audited against the n8n 2.49.7 source (table in the docstring);
# Sort (Code mode) and Merge (SQL Query mode) are deliberately not on it.
INERT_TYPES = {
    # Edit Fields: sets or removes fields on items (values may be expressions,
    # which are evaluated in n8n's expression sandbox, not as a Code node).
    "n8n-nodes-base.set",
    # If / Switch / Filter: route or drop items by a condition.
    "n8n-nodes-base.if",
    "n8n-nodes-base.switch",
    "n8n-nodes-base.filter",
    # No Op: passes items through unchanged.
    "n8n-nodes-base.noOp",
    # Sticky note: canvas comment, never executes.
    "n8n-nodes-base.stickyNote",
    # Limit / Split Out / Aggregate / Rename Keys: in-memory reshaping of the
    # current items, no options that reach outside the run.
    "n8n-nodes-base.limit",
    "n8n-nodes-base.splitOut",
    "n8n-nodes-base.aggregate",
    "n8n-nodes-base.renameKeys",
}

# Labels for node kinds that always need review. Matched on the part of the
# type after the last "." (lower case). Not an allow-list: a type missing here
# still needs review; the label only says why.
_LABELS = [
    (("httprequest", "httprequesttool", "graphql"), "sends HTTP requests"),
    (("code", "function", "functionitem", "toolcode", "aitransform"), "runs code"),
    (("sort",), "has a Code mode that runs JavaScript"),
    (("merge",), "has an SQL Query mode that runs a user query"),
    (("executecommand", "ssh"), "runs commands on a host"),
    (("executeworkflow", "toolworkflow"), "calls another workflow"),
    (("mcpclient", "mcpclienttool"), "MCP client: calls tools on an MCP server"),
    (("emailsend", "gmail", "microsoftoutlook", "slack", "telegram", "discord",
      "mattermost", "twilio", "sendgrid", "whatsapp", "microsoftteams",
      "mailgun", "mailjet"), "sends mail or chat messages"),
    (("ftp", "sftp"), "transfers files to or from a server"),
    (("git",), "runs git operations"),
    (("wait",), "pauses and can be resumed from outside (webhook URL)"),
    (("n8n",), "calls the n8n API"),
    (("readwritefile", "readbinaryfile", "readbinaryfiles", "writebinaryfile"),
     "reads or writes local files"),
    (("respondtowebhook",), "answers a webhook call"),
]
_LANGCHAIN = "@n8n/n8n-nodes-langchain."
_KNOWN_PACKAGES = ("n8n-nodes-base.", _LANGCHAIN)

# URL-like parameter keys (lower case, exact) and suffixes.
_URL_KEYS = {"url", "uri", "endpoint", "baseurl", "base_url", "host", "hostname",
             "server", "domain", "proxy", "address", "origin"}
_URL_SUFFIXES = ("url", "uri", "endpoint", "host", "hostname", "server", "domain")

_SCHEME_RE = re.compile(r"^([A-Za-z][A-Za-z0-9+.-]{0,15})://")
# The in-text authority runs to the first delimiter; a backslash is kept in it
# so the strict parser below refuses it (WHATWG reads it as "/").
_IN_TEXT_RE = re.compile(r"(?i)\b([a-z][a-z0-9+.-]{1,15})://([^\s/?#\"'<>`|,;)\]}]+)")
_AUTH_END_RE = re.compile(r"[/?#]")
_NAME_HOST_RE = re.compile(r"^([A-Za-z0-9_.-]+)(?::(\d{0,5}))?$")
_IPV6_HOST_RE = re.compile(r"^\[([0-9A-Fa-f:.]+)\](?::(\d{0,5}))?$")
_NUMERIC_LABEL_RE = re.compile(r"^(?:0[xX][0-9A-Fa-f]*|[0-9]+)$")
_DEC_OCTET_RE = re.compile(r"^(?:0|[1-9][0-9]{0,2})$")
# Refused anywhere in a URL-field value: backslash and ASCII controls.
_UNSAFE_RE = re.compile(r"[\\\x00-\x1f\x7f]")
# WHATWG strips leading and trailing C0 controls and spaces.
_C0_OR_SPACE = "".join(chr(c) for c in range(0x21))
# Schemes WHATWG treats as special (host found even without "//").
_SPECIAL_SCHEMES = {"http", "https", "ws", "wss", "ftp", "file"}
_SAFE_KEY_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,40}$")

# Self-check patterns (backstop only).
_LEAK_PATTERNS = [
    ("bearer", re.compile(r"(?i)\bbearer\s")),
    ("userinfo", re.compile(r"://[^/\s:@]+:[^/\s@]*@")),
    ("url-query", re.compile(r"://[^\s]*[?#]")),
    ("secret-name", re.compile(
        r"(?i)(?<![a-z])(api[_-]?key|access[_-]?token|auth[_-]?token|client[_-]?secret|"
        r"password|passwd|private[_-]?key|secret[_-]?key)(?![a-z])")),
    ("hex", re.compile(r"(?i)(?<![0-9a-z])[0-9a-f]{32,}(?![0-9a-z])")),
    ("jwt", re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.")),
    ("token-prefix", re.compile(r"\b(gh[pousr]_|glpat-|xox[abposr]-|sk-[A-Za-z0-9]{8}|AKIA[0-9A-Z]{8})")),
]
_LONG_RUN_RE = re.compile(r"[A-Za-z0-9+/_=-]{40,}")


class BadInput(Exception):
    """Input the script refuses to inventory (exit 2)."""


# --------------------------------------------------------------------- input

def load_json(path, label):
    try:
        size = os.path.getsize(path)
    except OSError:
        raise BadInput("%s: cannot read the file" % label)
    if size > MAX_BYTES:
        raise BadInput("%s: larger than %d bytes" % (label, MAX_BYTES))
    try:
        with open(path, "rb") as fh:
            raw = fh.read()
        text = raw.decode("utf-8-sig")
    except (OSError, UnicodeDecodeError):
        raise BadInput("%s: cannot read the file as UTF-8 text" % label)
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        # Line and column only; the parser's message can quote input.
        raise BadInput("%s: invalid JSON at line %d column %d" % (label, exc.lineno, exc.colno))
    except RecursionError:
        raise BadInput("%s: JSON nested too deeply" % label)


def workflow_nodes(obj, label):
    if not isinstance(obj, dict):
        raise BadInput("%s: top level is not a JSON object" % label)
    if "nodes" not in obj:
        raise BadInput("%s: no \"nodes\" key; not a workflow object" % label)
    nodes = obj["nodes"]
    if not isinstance(nodes, list):
        raise BadInput("%s: \"nodes\" is not a list" % label)
    seen = set()
    for i, n in enumerate(nodes):
        if not isinstance(n, dict):
            raise BadInput("%s: nodes[%d] is not an object" % (label, i))
        name = n.get("name")
        if not isinstance(name, str) or not name.strip():
            raise BadInput("%s: nodes[%d] has no name" % (label, i))
        if name in seen:
            raise BadInput("%s: two nodes share one name (nodes[%d])" % (label, i))
        seen.add(name)
        if not isinstance(n.get("parameters", {}), dict):
            raise BadInput("%s: nodes[%d].parameters is not an object" % (label, i))
        creds = n.get("credentials", {})
        if creds is None:
            creds = {}
        if not isinstance(creds, dict) or not all(isinstance(v, dict) for v in creds.values()):
            raise BadInput("%s: nodes[%d].credentials is not an object of objects" % (label, i))
        check_depth(n, label, i)
    return nodes


def published_nodes(obj, label):
    if isinstance(obj, dict) and "activeVersion" in obj:
        av = obj["activeVersion"]
        if not isinstance(av, dict) or "nodes" not in av:
            raise BadInput("%s: looks like a full GET response but \"activeVersion\" is not a "
                           "workflow object; pass the published version or {\"nodes\": []}" % label)
        return workflow_nodes(av, label + " activeVersion")
    return workflow_nodes(obj, label)


def check_depth(value, label, index):
    stack = [(value, 0)]
    while stack:
        v, d = stack.pop()
        if d > MAX_DEPTH:
            raise BadInput("%s: nodes[%d] nested too deeply" % (label, index))
        if isinstance(v, dict):
            stack.extend((x, d + 1) for x in v.values())
        elif isinstance(v, list):
            stack.extend((x, d + 1) for x in v)


# ------------------------------------------------------------ classification

def node_type(n):
    t = n.get("type")
    return t if isinstance(t, str) and t else "<missing>"


def classify(n):
    """Return (class, reasons). class is inert, external or unclassified."""
    t = node_type(n)
    short = t.rsplit(".", 1)[-1].lower()
    reasons = []
    if t in INERT_TYPES:
        cls = "inert"
    elif t.startswith(_KNOWN_PACKAGES):
        cls = "external"
    else:
        cls = "unclassified"
    for names, label in _LABELS:
        if short in names:
            reasons.append(label)
    if ("webhook" in short and short != "respondtowebhook") or short.endswith("trigger"):
        reasons.append("starts runs by itself or from outside (trigger or webhook)")
    if t.startswith(_LANGCHAIN) and not reasons:
        reasons.append("AI agent, model or tool node")
    if cls == "external" and not reasons:
        reasons.append("can act externally")
    if cls == "unclassified":
        reasons.append("unclassified type")
    params = n.get("parameters", {})
    if short == "sort" and params.get("type") == "code":
        reasons.append("Code mode set")
    if short == "merge" and params.get("mode") == "combineBySql":
        reasons.append("SQL Query mode set")
    if n.get("credentials"):
        reasons.append("credential binding")
    expr = expression_count(n)
    if expr:
        reasons.append("%d expression%s, evaluated by n8n (not checked)" % (expr, "" if expr == 1 else "s"))
    return cls, sorted(set(reasons))


def expression_count(n):
    """Number of expression strings in a node's parameters (sticky notes: 0)."""
    if node_type(n) == "n8n-nodes-base.stickyNote":
        return 0
    count = [0]

    def emit(s, p, uf):
        if is_expression(s):
            count[0] += 1

    walk(n.get("parameters", {}), [], False, emit)
    return count[0]


# --------------------------------------------------------------------- hosts

def is_expression(s):
    return s.startswith("=") or "{{" in s


def _port(text):
    """'' (no port), ':<n>' for a valid port, or None (refused)."""
    if not text:
        return ""
    p = int(text)
    return ":%d" % p if 0 < p < 65536 else None


def _ipv6_whatwg(text):
    """WHATWG serialisation of an IPv6 literal, or None if it is not valid."""
    try:
        packed = ipaddress.IPv6Address(text).packed
    except ValueError:
        return None
    pieces = [packed[i] << 8 | packed[i + 1] for i in range(0, 16, 2)]
    best, best_len, i = None, 1, 0
    while i < 8:
        if pieces[i] == 0:
            j = i
            while j < 8 and pieces[j] == 0:
                j += 1
            if j - i > best_len:
                best, best_len = i, j - i
            i = j
        else:
            i += 1
    if best is None:
        return ":".join("%x" % p for p in pieces)
    left = ":".join("%x" % p for p in pieces[:best])
    right = ":".join("%x" % p for p in pieces[best + best_len:])
    return left + "::" + right


def _hostport(hp):
    """Normalised host[:port] from a host[:port] text without userinfo, or
    None when the WHATWG parser could read it differently (see the docstring)."""
    if not hp or "%" in hp or any(not 0x21 <= ord(c) < 0x7f for c in hp):
        return None
    m = _IPV6_HOST_RE.match(hp)
    if m:
        host = _ipv6_whatwg(m.group(1))
        port = _port(m.group(2))
        if host is None or port is None:
            return None
        return "[%s]%s" % (host, port)
    m = _NAME_HOST_RE.match(hp)
    if not m:
        return None
    host = m.group(1).lower()
    if host.endswith("."):
        host = host[:-1]
    labels = host.split(".")
    if not host or any(label == "" for label in labels):
        return None
    if _NUMERIC_LABEL_RE.match(labels[-1]):
        # WHATWG reads this as IPv4 (decimal, octal or hex parts): only a
        # plain dotted quad reads the same in both.
        if len(labels) != 4 or not all(_DEC_OCTET_RE.match(x) and int(x) < 256 for x in labels):
            return None
    port = _port(m.group(2))
    if port is None:
        return None
    return host + port


def parse_url_value(s):
    """(kind, host) for a literal value of a URL-like field. kind is literal,
    userinfo, no-scheme or unparsed (host None: the value is never shown)."""
    s = s.strip(_C0_OR_SPACE)
    if _UNSAFE_RE.search(s):
        return "unparsed", None
    m = _SCHEME_RE.match(s)
    if m:
        scheme = m.group(1).lower()
        authority = _AUTH_END_RE.split(s[m.end():], maxsplit=1)[0]
        hp = _hostport(authority.rsplit("@", 1)[-1])
        if hp is None:
            return "unparsed", None
        return ("userinfo" if "@" in authority else "literal"), "%s://%s" % (scheme, hp)
    authority = _AUTH_END_RE.split(s, maxsplit=1)[0]
    head = authority.split(":", 1)[0].lower()
    if "@" in authority or (":" in authority and head in _SPECIAL_SCHEMES):
        # Userinfo without a scheme, or "http:host" (WHATWG finds a host there).
        return "unparsed", None
    hp = _hostport(authority)
    if hp is None:
        return "unparsed", None
    return "no-scheme", hp


def in_text_hosts(s):
    out = []
    for m in _IN_TEXT_RE.finditer(s):
        authority = m.group(2)
        if "$" in authority or "{" in authority:
            out.append(("dynamic", None))
            continue
        hp = None if _UNSAFE_RE.search(authority) else _hostport(authority.rsplit("@", 1)[-1])
        if hp is None:
            out.append(("unparsed", None))
        elif "@" in authority:
            out.append(("userinfo", "%s://%s" % (m.group(1).lower(), hp)))
        else:
            out.append(("in-text", "%s://%s" % (m.group(1).lower(), hp)))
    return out


def is_url_key(key):
    k = key.lower()
    return k in _URL_KEYS or k.endswith(_URL_SUFFIXES)


def safe_key(key):
    return key if _SAFE_KEY_RE.match(key) else "<key>"


def walk(value, path, url_field, emit):
    """Visit every string under value. path is a list of display parts."""
    stack = [(value, path, url_field)]
    while stack:
        v, p, uf = stack.pop()
        if isinstance(v, dict):
            if uf and v.get("__rl") is True and "value" in v:
                # Resource locator inside a URL-like field: its value is the URL.
                stack.append((v["value"], p, True))
                continue
            for k in sorted(v, reverse=True):
                stack.append((v[k], p + [safe_key(str(k))], is_url_key(str(k))))
        elif isinstance(v, list):
            for i in range(len(v) - 1, -1, -1):
                stack.append((v[i], p + ["[%d]" % i], uf))
        elif isinstance(v, str):
            emit(v, p, uf)


def node_hosts(n):
    found = set()
    name = n["name"]
    # A sticky note never runs; a URL written in it is a comment, not a host.
    if node_type(n) == "n8n-nodes-base.stickyNote":
        return found

    def emit(s, p, uf):
        field = ".".join(p).replace(".[", "[") or "<root>"
        if uf and s.strip():
            if is_expression(s):
                found.add((name, field, "dynamic", ""))
            else:
                kind, host = parse_url_value(s)
                found.add((name, field, kind, host or ""))
                return
        for kind, host in in_text_hosts(s):
            found.add((name, field, kind, host or ""))

    walk(n.get("parameters", {}), [], False, emit)
    return found


# ------------------------------------------------------------------ webhooks

_PATH_NODES = {"webhook", "formtrigger", "chattrigger", "mcptrigger", "wait", "form"}


def is_webhookish(n):
    """Nodes that can be reached at a URL n8n serves (path or webhookId)."""
    short = node_type(n).rsplit(".", 1)[-1].lower()
    if short == "respondtowebhook":
        return False
    if short in _PATH_NODES or "webhook" in short:
        return True
    return short.endswith("trigger") and ("path" in n.get("parameters", {}) or bool(n.get("webhookId")))


def webhook_state(n):
    path = n.get("parameters", {}).get("path")
    if isinstance(path, str) and path.strip():
        p = "dynamic" if is_expression(path) else "present"
    elif path is None or path == "":
        p = "empty"
    else:
        p = "present"
    return p, bool(n.get("webhookId"))


def webhook_fingerprint(n):
    # Compared, never printed.
    return json.dumps([n.get("parameters", {}).get("path"), n.get("webhookId")], sort_keys=True)


# ---------------------------------------------------------------- inventory

def cred_rows(nodes):
    rows = {}
    for n in nodes:
        for ctype, val in sorted((n.get("credentials") or {}).items()):
            cid, cname = val.get("id"), val.get("name")
            rows[(n["name"], str(ctype))] = {
                "node": n["name"], "type": str(ctype),
                "id": cid if isinstance(cid, (str, int)) and not isinstance(cid, bool) else None,
                "name": cname if isinstance(cname, str) else None}
    return rows


def host_rows(nodes):
    found = set()
    for n in nodes:
        found |= node_hosts(n)
    return found


def host_dict(t):
    return {"node": t[0], "field": t[1], "kind": t[2], "host": t[3] or None}


def canon(v):
    return json.dumps(v, sort_keys=True, separators=(",", ":"))


def build(draft_nodes, before_nodes=None):
    node_rows = []
    review = 0
    for n in sorted(draft_nodes, key=lambda x: x["name"]):
        cls, reasons = classify(n)
        needs = cls != "inert" or bool(n.get("credentials"))
        review += needs
        node_rows.append({"name": n["name"], "type": node_type(n), "class": cls,
                          "disabled": n.get("disabled") is True,
                          "expressions": expression_count(n),
                          "review": needs, "reasons": reasons})
    hosts = host_rows(draft_nodes)
    creds = cred_rows(draft_nodes)
    hooks = []
    for n in sorted(draft_nodes, key=lambda x: x["name"]):
        if is_webhookish(n):
            p, wid = webhook_state(n)
            hooks.append({"node": n["name"], "type": node_type(n), "path": p, "webhook_id_set": wid})
    review += len(hosts) + len(creds) + len(hooks)

    inv = {
        "schema": SCHEMA,
        "host_scope": HOST_SCOPE,
        "compared_with_published": before_nodes is not None,
        "nodes": node_rows,
        "hosts": [host_dict(t) for t in sorted(hosts)],
        "credential_bindings": [creds[k] for k in sorted(creds)],
        "webhook_paths": hooks,
        "diff": None,
    }
    if before_nodes is not None:
        diff, diff_review = build_diff(draft_nodes, before_nodes, hosts, creds)
        inv["diff"] = diff
        review += diff_review
    inv["counts"] = {
        "nodes": len(node_rows),
        "nodes_review": sum(r["review"] for r in node_rows),
        "nodes_unclassified": sum(r["class"] == "unclassified" for r in node_rows),
        "nodes_disabled": sum(r["disabled"] for r in node_rows),
        "hosts": len(hosts),
        "hosts_dynamic": sum(t[2] == "dynamic" for t in hosts),
        "hosts_no_scheme": sum(t[2] == "no-scheme" for t in hosts),
        "hosts_unparsed": sum(t[2] == "unparsed" for t in hosts),
        "hosts_userinfo": sum(t[2] == "userinfo" for t in hosts),
        "expressions": sum(expression_count(n) for n in draft_nodes),
        "credential_bindings": len(creds),
        "webhook_paths": len(hooks),
        "review_items": review,
    }
    return inv


def build_diff(after, before, hosts_after, creds_after):
    A = {n["name"]: n for n in after}
    B = {n["name"]: n for n in before}
    review = 0

    def ext(n):
        return classify(n)[0] != "inert" or bool(n.get("credentials"))

    added = sorted(A.keys() - B.keys())
    removed = sorted(B.keys() - A.keys())
    both = sorted(A.keys() & B.keys())
    type_changed = [{"node": k, "before": node_type(B[k]), "after": node_type(A[k])}
                    for k in both if node_type(A[k]) != node_type(B[k])]
    params_changed = [k for k in both if node_type(A[k]) == node_type(B[k])
                      and canon(A[k].get("parameters", {})) != canon(B[k].get("parameters", {}))]
    disabled_changed = [k for k in both
                        if (A[k].get("disabled") is True) != (B[k].get("disabled") is True)]
    review += sum(ext(A[k]) for k in added) + sum(ext(B[k]) for k in removed)
    review += len(type_changed)
    review += sum(ext(A[k]) for k in params_changed + disabled_changed)

    hosts_before = host_rows(before)
    h_added = sorted(hosts_after - hosts_before)
    h_removed = sorted(hosts_before - hosts_after)
    review += len(h_added) + len(h_removed)

    creds_before = cred_rows(before)
    c_added = [creds_after[k] for k in sorted(creds_after.keys() - creds_before.keys())]
    c_removed = [creds_before[k] for k in sorted(creds_before.keys() - creds_after.keys())]
    c_changed = [{"node": k[0], "type": k[1], "before": creds_before[k], "after": creds_after[k]}
                 for k in sorted(creds_after.keys() & creds_before.keys())
                 if creds_after[k] != creds_before[k]]
    for c in c_changed:
        c["before"] = {"id": c["before"]["id"], "name": c["before"]["name"]}
        c["after"] = {"id": c["after"]["id"], "name": c["after"]["name"]}
    review += len(c_added) + len(c_removed) + len(c_changed)

    wa = {k: n for k, n in A.items() if is_webhookish(n)}
    wb = {k: n for k, n in B.items() if is_webhookish(n)}
    w_added = sorted(wa.keys() - wb.keys())
    w_removed = sorted(wb.keys() - wa.keys())
    w_changed = sorted(k for k in wa.keys() & wb.keys()
                       if webhook_fingerprint(wa[k]) != webhook_fingerprint(wb[k]))
    review += len(w_added) + len(w_removed) + len(w_changed)

    return {
        "nodes_added": added,
        "nodes_removed": removed,
        "nodes_type_changed": type_changed,
        "nodes_parameters_changed": params_changed,
        "nodes_disabled_changed": disabled_changed,
        "hosts_added": [host_dict(t) for t in h_added],
        "hosts_removed": [host_dict(t) for t in h_removed],
        "credential_bindings_added": c_added,
        "credential_bindings_removed": c_removed,
        "credential_bindings_changed": c_changed,
        "webhook_paths_added": w_added,
        "webhook_paths_removed": w_removed,
        "webhook_paths_changed": w_changed,
    }, review


# ------------------------------------------------------------------- render

CLASS_LABEL = {"inert": "inert", "external": "can act externally, review",
               "unclassified": "unclassified, review"}
KIND_LABEL = {"literal": "literal URL", "no-scheme": "host without scheme, review",
              "dynamic": "dynamic host, review", "unparsed": "unparsed host, review (value not shown)",
              "userinfo": "URL with userinfo, review (userinfo not shown)",
              "in-text": "URL inside other text, review"}


def cell(v):
    if v is None:
        return "-"
    s = str(v).replace("\r", " ").replace("\n", " ").replace("|", "\\|").replace("`", "'")
    return s if s.strip() else "-"


def table(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    out += ["| " + " | ".join(cell(c) for c in r) + " |" for r in rows]
    return out


def render_json(inv):
    return json.dumps(inv, sort_keys=True, indent=2, ensure_ascii=True) + "\n"


def render_md(inv):
    c = inv["counts"]
    L = ["# Draft inventory", "",
         "Hosts: %s. Generated by draft_inventory.py (%s)%s." % (
             HOST_SCOPE, SCHEMA,
             ", compared with the published version" if inv["compared_with_published"] else ""),
         "Manual runs execute the draft; review this inventory first.", "",
         "Summary: %d nodes (%d need review, %d unclassified, %d disabled; %d expressions, "
         "not checked); %d hosts (%d dynamic, %d without scheme, %d unparsed, %d with userinfo); "
         "%d credential bindings; %d webhook paths. Review items: %d." % (
             c["nodes"], c["nodes_review"], c["nodes_unclassified"], c["nodes_disabled"],
             c["expressions"], c["hosts"], c["hosts_dynamic"], c["hosts_no_scheme"],
             c["hosts_unparsed"], c["hosts_userinfo"],
             c["credential_bindings"], c["webhook_paths"], c["review_items"]), ""]
    L += ["## Nodes", ""]
    L += table(["Node", "Type", "Class", "Disabled", "Why"],
               [(r["name"], r["type"], CLASS_LABEL[r["class"]], "yes" if r["disabled"] else "no",
                 "; ".join(r["reasons"]) or "-") for r in inv["nodes"]])
    L += ["", "## Outbound hosts (%s)" % HOST_SCOPE, ""]
    if inv["hosts"]:
        L += table(["Node", "Field", "Host", "Kind"],
                   [(h["node"], h["field"], h["host"], KIND_LABEL[h["kind"]]) for h in inv["hosts"]])
    else:
        L.append("None the script can see.")
    L += ["", "## Credential bindings", ""]
    if inv["credential_bindings"]:
        L += table(["Node", "Credential type", "Credential name", "Credential id"],
                   [(b["node"], b["type"], b["name"], b["id"]) for b in inv["credential_bindings"]])
    else:
        L.append("None.")
    L += ["", "## Webhook and trigger paths (paths not shown)", ""]
    if inv["webhook_paths"]:
        L += table(["Node", "Type", "Path", "webhookId set"],
                   [(w["node"], w["type"], w["path"], "yes" if w["webhook_id_set"] else "no")
                    for w in inv["webhook_paths"]])
    else:
        L.append("None.")
    d = inv["diff"]
    if d is not None:
        L += ["", "## Changes against the published version", ""]

        def names(xs):
            return ", ".join(cell(x) for x in xs) if xs else "none"

        def hl(xs):
            return ", ".join("%s (%s: %s)" % (cell(h["host"]), cell(h["node"]), h["kind"])
                             for h in xs) if xs else "none"

        def bl(xs):
            return ", ".join("%s / %s (name %s, id %s)" % (cell(b["node"]), cell(b["type"]),
                                                          cell(b["name"]), cell(b["id"]))
                             for b in xs) if xs else "none"
        L += ["- Nodes added: " + names(d["nodes_added"]),
              "- Nodes removed: " + names(d["nodes_removed"]),
              "- Node type changed: " + (", ".join("%s (%s -> %s)" % (cell(t["node"]), cell(t["before"]),
                                                                       cell(t["after"]))
                                                   for t in d["nodes_type_changed"]) or "none"),
              "- Parameters changed (values not shown): " + names(d["nodes_parameters_changed"]),
              "- Disabled flag changed: " + names(d["nodes_disabled_changed"]),
              "- Hosts added: " + hl(d["hosts_added"]),
              "- Hosts removed: " + hl(d["hosts_removed"]),
              "- Credential bindings added (review: the operator never changes bindings): "
              + bl(d["credential_bindings_added"]),
              "- Credential bindings removed (review): " + bl(d["credential_bindings_removed"]),
              "- Credential bindings changed (review): " + (", ".join(
                  "%s / %s (name %s -> %s, id %s -> %s)" % (
                      cell(x["node"]), cell(x["type"]), cell(x["before"]["name"]),
                      cell(x["after"]["name"]), cell(x["before"]["id"]), cell(x["after"]["id"]))
                  for x in d["credential_bindings_changed"]) or "none"),
              "- Webhook paths added: " + names(d["webhook_paths_added"]),
              "- Webhook paths removed: " + names(d["webhook_paths_removed"]),
              "- Webhook paths changed (paths not shown): " + names(d["webhook_paths_changed"])]
    return "\n".join(L) + "\n"


def self_check(text):
    """Return the name of the first token-shaped pattern found, or None."""
    for name, rx in _LEAK_PATTERNS:
        if rx.search(text):
            return name
    for m in _LONG_RUN_RE.finditer(text):
        run = m.group(0)
        if re.search(r"[0-9]", run) and re.search(r"[A-Za-z]", run):
            return "long-run"
    return None


# --------------------------------------------------------------------- main

def fail(msg):
    print("draft_inventory: ERROR %s" % msg, file=sys.stderr)
    return 2


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="draft_inventory.py",
        description="Inventory of what an n8n draft can do (%s)." % HOST_SCOPE)
    ap.add_argument("draft", metavar="DRAFT.json")
    ap.add_argument("--before", metavar="PUBLISHED.json")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--json", action="store_true", help="stable JSON instead of Markdown")
    mode.add_argument("--compare", metavar="INVENTORY.json",
                      help="regenerate and compare with this --json inventory")
    args = ap.parse_args(argv)

    try:
        draft = workflow_nodes(load_json(args.draft, "draft"), "draft")
        before = None
        if args.before is not None:
            before = published_nodes(load_json(args.before, "before"), "before")
        inv = build(draft, before)
        if args.compare is not None:
            given = load_json(args.compare, "inventory")
            if not isinstance(given, dict):
                raise BadInput("inventory: top level is not a JSON object")
    except BadInput as exc:
        return fail(str(exc))
    except RecursionError:
        return fail("input nested too deeply")

    if args.compare is not None:
        fresh = json.loads(render_json(inv))
        keys = sorted(set(fresh) | set(given))
        differ = [k for k in keys if canon(fresh.get(k)) != canon(given.get(k))]
        if differ:
            shown = [k if _SAFE_KEY_RE.match(str(k)) else "<key>" for k in differ]
            print("draft_inventory: MISMATCH the inventory differs from the one regenerated "
                  "from the export in: %s" % ", ".join(shown))
            return 1
        print("draft_inventory: MATCH the inventory equals the one regenerated from the export")
        return 0

    out = render_json(inv) if args.json else render_md(inv)
    hit = self_check(out)
    if hit:
        return fail("self-check matched a token-shaped pattern (%s) in the output; nothing "
                    "printed. A node or credential is probably named like a secret: rename it "
                    "or review the draft by hand" % hit)
    sys.stdout.flush()
    sys.stdout.buffer.write(out.encode("utf-8"))
    sys.stdout.flush()
    return 1 if inv["counts"]["review_items"] else 0


if __name__ == "__main__":
    sys.exit(main())
