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
- Hosts: every host the script can see; expressions flagged. From URL-like
  parameters (keys named url, uri, endpoint, host, hostname, server, domain,
  proxy, baseUrl and the like, at any depth) it keeps scheme://host[:port]
  only. An expression (starts with "=" or contains "{{") is "dynamic host,
  review" and never counts as zero. A host without a scheme is recorded as
  host[:port] and marked review. A value that is not a host is marked
  "unparsable" and its value is not shown. scheme://host[:port] forms written
  inside any other string (for example in Code) are listed as "in-text".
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
"""

import argparse
import json
import os
import re
import sys
from urllib.parse import urlsplit

SCHEMA = "draft-inventory/1"
HOST_SCOPE = "every host the script can see; expressions flagged"
MAX_BYTES = 50 * 1024 * 1024
MAX_DEPTH = 64

# Allow-list of node types known to be inert: they only reshape or route items
# already in the run, open no connection, run no user code, touch no file and
# cannot start or resume a run. Keep it short; every other type needs review.
INERT_TYPES = {
    # Edit Fields: sets or removes fields on items (values may be expressions,
    # which are evaluated in n8n's expression sandbox, not as a Code node).
    "n8n-nodes-base.set",
    # If / Switch / Filter: route or drop items by a condition.
    "n8n-nodes-base.if",
    "n8n-nodes-base.switch",
    "n8n-nodes-base.filter",
    # Merge: joins two input streams in memory.
    "n8n-nodes-base.merge",
    # No Op: passes items through unchanged.
    "n8n-nodes-base.noOp",
    # Sticky note: canvas comment, never executes.
    "n8n-nodes-base.stickyNote",
    # Sort / Limit / Split Out / Aggregate / Rename Keys: in-memory reshaping
    # of the current items, no options that reach outside the run.
    "n8n-nodes-base.sort",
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
_IN_TEXT_RE = re.compile(r"(?i)\b([a-z][a-z0-9+.-]{1,15})://([^\s/?#\"'<>\\`|,;)\]}]+)")
_HOSTPORT_RE = re.compile(r"^(\[[0-9A-Fa-f:.]+\]|[A-Za-z0-9_.-]+)(?::(\d{1,5}))?$")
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
    if n.get("credentials"):
        reasons.append("credential binding")
    return cls, sorted(set(reasons))


# --------------------------------------------------------------------- hosts

def is_expression(s):
    return s.startswith("=") or "{{" in s


def _hostport(authority):
    """host[:port] from an authority string without userinfo, or None."""
    authority = authority.rsplit("@", 1)[-1]
    m = _HOSTPORT_RE.match(authority)
    if not m:
        return None
    host = m.group(1).lower().strip(".")
    if not host or host.strip("[]") == "":
        return None
    port = m.group(2)
    if port is not None and not 0 < int(port) < 65536:
        return None
    return host + (":" + str(int(port)) if port else "")


def parse_url_value(s):
    """(kind, host) for a literal value of a URL-like field."""
    s = s.strip()
    m = _SCHEME_RE.match(s)
    if m:
        scheme = m.group(1).lower()
        try:
            parts = urlsplit(s)
            hostname = parts.hostname
            port = parts.port
        except ValueError:
            return "unparsable", None
        if not hostname:
            return "unparsable", None
        hp = _hostport(("[%s]" % hostname if ":" in hostname else hostname)
                       + (":%d" % port if port else ""))
        if hp is None:
            return "unparsable", None
        return "literal", "%s://%s" % (scheme, hp)
    authority = re.split(r"[/?#]", s, maxsplit=1)[0]
    hp = _hostport(authority)
    if hp is None:
        return "unparsable", None
    return "no-scheme", hp


def in_text_hosts(s):
    out = []
    for m in _IN_TEXT_RE.finditer(s):
        hp = _hostport(m.group(2))
        if hp is None:
            out.append(("dynamic", None))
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
        "hosts_unparsable": sum(t[2] == "unparsable" for t in hosts),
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
              "dynamic": "dynamic host, review", "unparsable": "not a host (value not shown), review",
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
         "Summary: %d nodes (%d need review, %d unclassified, %d disabled); %d hosts "
         "(%d dynamic, %d without scheme, %d not a host); %d credential bindings; "
         "%d webhook paths. Review items: %d." % (
             c["nodes"], c["nodes_review"], c["nodes_unclassified"], c["nodes_disabled"],
             c["hosts"], c["hosts_dynamic"], c["hosts_no_scheme"], c["hosts_unparsable"],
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
