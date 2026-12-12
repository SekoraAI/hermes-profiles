#!/usr/bin/env python3
"""Pre-commit scanner for n8n workflow JSON. Standard library only; Python 3.9+.

Usage:
    check_workflow_json.py <file-or-dir>... [--allow-file SPEC]
    check_workflow_json.py --staged [--allow-file SPEC]
    check_workflow_json.py --fingerprint <file> <pointer>
    check_workflow_json.py --list-rules

SPEC is a file path, or git:<rev>:<path> to read the allow-list from a commit
(the hook reads it from the default branch, spec A0.5, so a change cannot
allow its own findings).

Exit codes: 0 nothing in tier A or B and nothing unexaminable; 1 findings in
tier A or B; 2 unexaminable input (invalid JSON, binary or unreadable file,
limit exceeded), invalid allow-list, usage error or internal error. Exit 2
blocks exactly like exit 1. There is no option to skip or downgrade a rule.

What it scans
- Positional files: every file named. A file that parses as JSON and contains
  an n8n workflow (an object with a "nodes" list and a "connections" object, at
  the top level, in a top-level array, or in a wrapper object) gets every rule.
  Other JSON gets the tier A rules only and no per-file message (it is counted
  as other_json on the final line). A non-JSON text file gets the text rules.
- Directories: recursively (".git" is not entered), every *.json file as
  JSON, and every Markdown or plain-text file (*.md, *.markdown, *.txt) with
  the text rules, as if named on the command line. So a pyramid scanned as a
  directory has its Markdown (for example a draft inventory pasted into L1)
  scanned too. Other files in a directory are not scanned and are counted as
  not_scanned_non_json on the final line.
- --staged: every added, copied, modified, renamed or type-changed file in the
  git index (git diff --cached --diff-filter=ACMRT), read from the index with
  "git show :<path>", any type. Staged content wins over the working tree.
  This is what the pre-commit hook runs.

Output (stdout only, nothing written to disk)
- One line per finding: FINDING (tier A or B), WARNING (tier C, advisory, exit
  code unchanged), ERROR (exit 2), ALLOWED (matched an allow-list entry).
  Fields: file, JSON pointer (or #L<line> in a text file), rule id, tier,
  severity, node name and type when inside nodes[], the key name when it is a
  safe schema-like word, a value class ("literal, 41 chars, base64url") and a
  short fixed reason.
- A value is never printed, nor any prefix, suffix or fingerprint of it.
  Object keys that are not schema-like words (node names, e-mail addresses,
  anything a rule matches) are shown in pointers as <key#n>, n being the
  position of the key in its object. Parser errors print line and column only,
  never the parser's message. Internal errors print the exception type only.
- The last line is always the summary: version, rule-set hash (first 12 hex of
  the SHA-256 of this file), files examined and skipped, nodes, strings and
  decoded layers examined, findings per tier, allow-list entries used,
  advisories, exit code. A clean run means "none of these rules matched in
  these files", not "no secrets": this is a regex and structure scanner, not a
  JavaScript parser (spec A12).

Rules (tier A: never allow-listable; B: allow-listable; C: advisory;
E: exit 2). Run --list-rules for the table. The spec is Appendix A of
references/credentials-and-secrets.md; rule ids are the spec's.

Allow-list (JSON object, read only from --allow-file):
    {"version": 1,
     "entries": [{"path": "workflows/orders.json",
                  "pointer": "/nodes/0/parameters/path",
                  "rule": "SC-HOOK-PATH",
                  "salt": "<16+ hex chars>",
                  "fingerprint": "<16 hex: sha256(salt + value)>",
                  "reason": "<20+ characters, in words>",
                  "card": "<card id that approved it>",
                  "expires": "YYYY-MM-DD (optional)"}],
     "allowed_hosts": ["api.example.com"],
     "deny_names": ["<client or instance name>"]}
  An entry matches only on path, pointer, rule and fingerprint together, so a
  changed value brings the finding back. No wildcards, globs or directory
  entries. An entry for a rule that cannot be allow-listed, a malformed entry
  or an unreadable allow-list is exit 2. Expired entries do not match and are
  warned about; entries for scanned files that matched nothing are warned
  about as stale. Inline markers (comments, notes, "_allow" keys, file name
  suffixes) are never honoured. Use --fingerprint to produce salt and
  fingerprint for one location without printing the value; it refuses a
  location that has a tier A finding.
  For a whole-file finding (SC-FILE-NAME, SC-FILE-BIN) the pointer is "" and
  the value is the SHA-256 hex digest of the file content. For any other
  non-string value the value is its canonical JSON (sorted keys, no spaces).

False-positive policy (spec A8.3): a false positive costs a minute, a false
negative costs a rotation. Default to blocking. A tier B false positive is
handled by one allow-list entry with a reason; a rule that produces more than
a few false positives a month is changed by a reviewed change to this script,
never by bulk allow-list entries. Placeholders (spec A8.2) are exact,
whole-value matches only.

Decisions where the spec or the card was ambiguous (stricter reading chosen):
 1. pinData: absent, null or {} is accepted and pinData is an allowed
    top-level key (CEO decision against spec A3.1). Non-empty pinData
    anywhere is SC-PIN (tier A).
 2. Other keys outside the top-level allow-list are SC-STRUCT-TOP even when
    empty (an empty staticData or a meta holding only templateId is still
    reported, tier B), in addition to SC-STATIC / SC-INST-META when those fire.
 3. Non-workflow JSON (card decision: "skipped silently") is not reported as
    an unknown shape, but it is not unexamined either: the tier A rules run
    over it, so a token or an execution export in any JSON file still blocks.
 4. webhookId is treated like parameters.path: a UUID or a random-looking
    string of 16+ characters is SC-HOOK-PATH (the Form and Wait URLs use it).
 5. A credential reference with a null or malformed id or name is
    SC-CRED-SHAPE tier B; any key besides id and name is tier A.
 6. Secret key names match any run of whole words after splitting camelCase
    and separators ("dbPassword", "x-api-key", "tokenUrl" match; "tokenizer",
    "keyboard", "maxTokens" do not).
 7. SC-AUTH-BEARER and SC-AUTH-BASIC are tier A. To keep prose such as
    "Bearer authentication" from blocking, the credential part must look like
    a token (a digit, one of ._~+/=, or an upper-case letter after the first
    character) or, for Basic, decode to text containing ":".
 8. SC-KEY-LITERAL on a Direct-group key with a value of 12+ characters is
    tier A (the spec forbids allow-listing it); otherwise tier B.
 9. SC-CRED-INLINE (HTTP Request with authentication missing or "none" and a
    literal in a secret-named header, query or body field) is tier A.
10. SC-INST-FIELDS applies to keys outside node parameters; inside
    parameters the e-mail and name rules apply to the values instead.
    "owner" and "parentFolderId" are added to the list (workflow-json-format).
11. Entropy candidates (SC-ENT) are runs that mix letters and digits or upper
    and lower case; pure lower-case words are not candidates.
12. JWT payloads are decoded and rescanned, but no claim (iss, aud) is ever
    printed.
"""

from __future__ import annotations

import argparse
import base64
import binascii
import datetime
import fnmatch
import hashlib
import json
import math
import os
import re
import secrets
import subprocess
import sys
import urllib.parse

VERSION = "1.1.0"
MAX_BYTES = 10 * 1024 * 1024
MAX_DEPTH = 100
MAX_STRINGS = 100000
MAX_DECODE_DEPTH = 3
# A directory walk scans these as text (and *.json as JSON); see the docstring.
DIR_TEXT_SUFFIXES = (".md", ".markdown", ".txt")

# Rule registry: id -> (tier, allow-listable, short description)
RULES = {
    "SC-PARSE": ("E", False, "file does not parse as strict JSON"),
    "SC-LIMIT": ("E", False, "size, nesting or string-count limit exceeded"),
    "SC-FILE-BIN": ("E", True, "binary, non-UTF-8 or unreadable file"),
    "SC-FILE-NAME": ("A", False, "file name that must never be committed"),
    "SC-FILE-NAME-B": ("B", True, "file type that needs review (har, log, archive, spreadsheet, csv)"),
    "SC-ALLOW-INVALID": ("E", False, "allow-list unreadable or malformed"),
    "SC-STRUCT-DUPKEY": ("A", False, "duplicate key in a JSON object"),
    "SC-STRUCT-TOP": ("B", True, "top-level workflow key outside the allow-list"),
    "SC-STRUCT-NODE": ("B", True, "node key outside the allow-list"),
    "SC-PIN": ("A", False, "non-empty pinData, mockedNodes, pinned* or sampleData"),
    "SC-STATIC": ("A", False, "non-empty staticData"),
    "SC-PIN-EXEC": ("A", False, "execution data in the file"),
    "SC-INST-META": ("A", False, "meta.instanceId or a meta key outside the allow-list"),
    "SC-INST-FIELDS": ("A", False, "instance, owner or user field"),
    "SC-INST-ERRWF": ("B", True, "instance workflow id (error workflow, caller ids, sub-workflow)"),
    "SC-INST-HOST": ("B", True, "instance, internal, private or tunnel host"),
    "SC-CRED-SHAPE": ("A", False, "credential reference carries more than id and name"),
    "SC-CRED-SHAPE-B": ("B", True, "credential reference id or name malformed"),
    "SC-CRED-EXPORT": ("A", False, "credential export shape"),
    "SC-CRED-NAME": ("B", True, "e-mail, URL or deny-listed name in a name, note or tag"),
    "SC-CRED-INLINE": ("A", False, "credential inline in an HTTP Request without a credential"),
    "SC-HOOK-PATH": ("B", True, "webhook path or webhookId that is a UUID or random-looking"),
    "SC-HOOK-AUTH": ("C", False, "webhook-type node without authentication"),
    "SC-HOOK-URL": ("B", True, "instance webhook, webhook-test or form URL"),
    "SC-HOOK-3P": ("A", False, "third-party capability URL that embeds a token"),
    "SC-HOOK-3P-B": ("B", True, "third-party shared-link URL"),
    "SC-KEY-LITERAL": ("B", True, "secret-named key with a literal value"),
    "SC-KEY-LITERAL-A": ("A", False, "secret-named key (direct group) with a literal of 12+ characters"),
    "SC-AUTH-BEARER": ("A", False, "Bearer/Token/API-key credential literal"),
    "SC-AUTH-BASIC": ("A", False, "HTTP Basic credential literal"),
    "SC-AUTH-DIGEST": ("A", False, "HTTP Digest response literal"),
    "SC-URL-USERINFO": ("A", False, "URL with user and password"),
    "SC-URL-TOKENUSER": ("A", False, "URL with a token as user name"),
    "SC-URL-QUERY": ("B", True, "URL query parameter carrying a credential"),
    "SC-URL-CMD": ("B", True, "credential on a command line"),
    "SC-TOK-GITLAB": ("A", False, "GitLab token format"),
    "SC-TOK-GITHUB": ("A", False, "GitHub token format"),
    "SC-TOK-AWS": ("A", False, "AWS key format"),
    "SC-TOK-GOOGLE": ("A", False, "Google key, token or service-account format"),
    "SC-TOK-SLACK": ("A", False, "Slack token format"),
    "SC-TOK-AI": ("A", False, "AI provider key format"),
    "SC-TOK-PAY": ("A", False, "payment provider key format"),
    "SC-TOK-MAIL": ("A", False, "mail or SMS provider key format"),
    "SC-TOK-SAAS": ("A", False, "SaaS token format"),
    "SC-TOK-JWT": ("A", False, "JSON Web Token"),
    "SC-TOK-PEM": ("A", False, "private key"),
    "SC-TOK-N8NENC": ("A", False, "encrypted n8n credential data"),
    "SC-CODE-DECODE": ("B", True, "decoding call on a literal, or a string built from 3+ fragments"),
    "SC-CODE-ENV": ("B", True, "code reads the environment or the file system"),
    "SC-ENT": ("B", True, "high-entropy string"),
    "SC-PII-EMAIL": ("B", True, "e-mail address"),
    "SC-PII-PHONE": ("B", True, "phone number"),
    "SC-PII-BLOB": ("B", True, "data URL or large record-like blob"),
    "SC-PII-NAMES": ("B", True, "deny-listed client or instance name"),
    "SC-ADV-TLS": ("C", False, "TLS verification turned off"),
    "SC-ADV-EXEC": ("C", False, "Execute Command or SSH node"),
    "SC-ADV-SSRF": ("C", False, "HTTP Request URL built from input data"),
    "SC-ADV-NOAUTH": ("C", False, "HTTP Request without authentication to a host not allow-listed"),
    "SC-ADV-CODE": ("C", False, "Code node uses require, child_process, fs, eval or Function"),
    "SC-ALLOW-STALE": ("C", False, "allow-list entry expired or matched nothing"),
}

SEVERITY = {"A": "block", "B": "block", "C": "warn", "E": "error"}

TOP_KEYS = {"name", "nodes", "connections", "settings", "tags", "active",
            "versionId", "id", "description", "pinData"}
NODE_KEYS = {"id", "name", "type", "typeVersion", "position", "parameters",
             "credentials", "disabled", "notes", "notesInFlow", "webhookId",
             "onError", "retryOnFail", "maxTries", "waitBetweenTries",
             "alwaysOutputData", "executeOnce", "continueOnFail",
             "continueErrorOutput", "color"}
META_KEYS = {"templateId", "templateCredsSetupCompleted"}
INST_FIELD_KEYS = {"homeProject", "shared", "ownedBy", "usedCredentials",
                   "sharedWithProjects", "scopes", "projectId", "ownerId",
                   "createdBy", "updatedBy", "owner", "parentFolderId"}
INST_FIELD_RX = re.compile(r"(?i)email|username|firstname|lastname|userid")
EXEC_KEYS = {"runData", "executionId", "executionData", "resultData"}
ENT_SKIP_KEYS = {"id", "versionId", "typeVersion", "position"}
CODE_KEYS = {"jsCode", "pythonCode", "code", "functionCode", "function", "command"}
DATA_KEYED = {"connections", "credentials", "pinData"}  # keys below these are data
HOOK_TYPES = {"webhook", "formTrigger", "chatTrigger", "mcpTrigger"}

# Secret key names, normalised (lower case, separators removed).
KEY_DIRECT = {"password", "passwd", "pwd", "passphrase", "secret", "clientsecret",
              "token", "accesstoken", "refreshtoken", "idtoken", "authtoken",
              "bearer", "apikey", "apitoken", "authorization",
              "proxyauthorization", "cookie", "setcookie", "sessionid",
              "sessiontoken", "signature", "signingsecret", "webhooksecret",
              "hmac", "salt", "dsn", "connectionstring"}
KEY_OTHER = {"privatekey", "secretkey", "accesskey", "signingkey", "encryptionkey",
             "masterkey", "sharedkey", "licensekey", "subscriptionkey",
             "xapikey", "xauthtoken", "xaccesstoken", "xamzsecuritytoken",
             "xgoogapikey", "ocpapimsubscriptionkey", "privatetoken",
             "awssecretaccesskey", "awssessiontoken", "azureclientsecret",
             "storageaccountkey", "sastoken"}
KEY_ALL = KEY_DIRECT | KEY_OTHER

PLACEHOLDER_CI = re.compile(
    r"(?i)^(?:<[^<>]{1,38}>|REPLACE_ME|CHANGEME|TODO|PLACEHOLDER|example|x{3,}|\*{3,}"
    r"|__n8n_BLANK_VALUE_e5362baf-c777-4d57-a609-6eaf1f9e87f6)$")
PLACEHOLDER_CS = re.compile(r"^(?:YOUR|MY)_[A-Z0-9_]+$")

_TOKEN_SRC = [
    ("SC-TOK-GITLAB", r"\bgl(?:pat|ptt|dt|rt|cbt|imt|agent|oas|soat|ffct)-[0-9A-Za-z_-]{20,}"),
    ("SC-TOK-GITHUB", r"\bgh[pousr]_[A-Za-z0-9]{36,}\b|\bgithub_pat_[A-Za-z0-9_]{50,}"),
    ("SC-TOK-AWS", r"\b(?:AKIA|ASIA|AGPA|AIDA|AROA|ANPA)[A-Z0-9]{16}\b"),
    ("SC-TOK-GOOGLE", r"\bAIza[0-9A-Za-z_-]{35}\b|\bya29\.[0-9A-Za-z_-]{20,}"
                      r"|\bGOCSPX-[0-9A-Za-z_-]{20,}|\b1//[0-9A-Za-z_-]{40,}"),
    ("SC-TOK-SLACK", r"\bxox[abprso]-[0-9A-Za-z-]{10,}|\bxapp-\d-[A-Z0-9]+-\d+-[a-z0-9]+"),
    ("SC-TOK-AI", r"\bsk-ant-[A-Za-z0-9_-]{20,}|\bsk-(?:proj-|svcacct-|admin-)?[A-Za-z0-9_-]{20,}"
                  r"|\bhf_[A-Za-z0-9]{30,}"),
    ("SC-TOK-PAY", r"\b[sr]k_(?:live|test)_[0-9A-Za-z]{20,}|\bwhsec_[0-9A-Za-z]{20,}"
                   r"|\bshp(?:at|ca|pa|ss)_[a-f0-9]{32}"),
    ("SC-TOK-MAIL", r"\bSG\.[\w-]{22}\.[\w-]{43}|\bkey-[0-9a-f]{32}\b|\bSK[0-9a-f]{32}\b"),
    ("SC-TOK-SAAS", r"\b(?:ntn_|secret_)[A-Za-z0-9]{40,}|\bpat[A-Za-z0-9]{14}\.[a-f0-9]{64}"
                    r"|\bpat-(?:na|eu)\d-[0-9a-f-]{36}|\bnpm_[A-Za-z0-9]{36}"
                    r"|\blin_api_[A-Za-z0-9]{30,}|\b\d{8,10}:[A-Za-z0-9_-]{35}\b"),
    ("SC-TOK-JWT", r"\beyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}"),
    ("SC-TOK-PEM", r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY(?: BLOCK)?-----|PuTTY-User-Key-File"),
    ("SC-TOK-N8NENC", r"U2FsdGVkX1[0-9A-Za-z+/=]{20,}"),
]
TOKEN_RULES = [(rid, re.compile(rx)) for rid, rx in _TOKEN_SRC]

BEARER_RX = re.compile(r"(?i)\b(?:bearer|token|apikey|api-key)\s+([A-Za-z0-9._~+/=-]{8,})")
BASIC_RX = re.compile(r"(?i)\bBasic\s+([A-Za-z0-9+/=]{8,})")
DIGEST_RX = re.compile(r"(?i)\bDigest\s+.*response=")
USERINFO_RX = re.compile(r"(?i)\b[a-z][a-z0-9+.-]{1,20}://[^\s/:@'\"{}]+:[^\s/@'\"{}]+@[^\s/'\"]+")
USERINFO_NOUSER_RX = re.compile(r"(?i)\b[a-z][a-z0-9+.-]{1,20}://:[^\s/@'\"{}]+@[^\s/'\"]+")
TOKENUSER_RX = re.compile(r"(?i)https?://[A-Za-z0-9_-]{20,}@")
URLQUERY_RX = re.compile(
    r"(?i)(?:^|[?&;])(api[_-]?key|access[_-]?token|token|key|secret|client[_-]?secret|password|pwd"
    r"|sig|signature|sas|auth|code|X-Amz-Signature|X-Amz-Credential|X-Amz-Security-Token"
    r"|X-Goog-Signature)=([^&\s\"']{6,})")
URLCMD_RX = re.compile(
    r"(?i)\bcurl\b[^\n]*\s-u\s*['\"]?[^\s'\":]+:[^\s'\"]+|-H\s*['\"]?(?:proxy-)?authorization:\s*"
    r"(?:bearer|basic|token)\s+[A-Za-z0-9]|\bwget\b[^\n]*--password[= ]\S+|\bsshpass\s+-p\s*\S+"
    r"|--token[= ]['\"]?[A-Za-z0-9]|\s-p(?=\S*[0-9!@#%^*])[^\s\-'\"$]\S{3,}")
HOOK3P_A = re.compile(
    r"(?i)hooks\.slack\.com/(?:services|workflows|triggers)/[A-Za-z0-9/_-]+"
    r"|discord(?:app)?\.com/api/webhooks/\d+/[A-Za-z0-9_-]+"
    r"|\.webhook\.office\.com/webhookb2/\S+|hooks\.zapier\.com/hooks/catch/\S+"
    r"|hook\.[a-z0-9-]+\.make\.com/[A-Za-z0-9]+|api\.telegram\.org/bot[^/\s]+/"
    r"|docs\.google\.com/\S*/d/\S*[?&](?:key|resourcekey)="
    r"|[?&](?:X-Amz-Signature|X-Goog-Signature|sig)=[^&\s]{6,}")
HOOK3P_B = re.compile(r"(?i)drive\.google\.com/\S*usp=sharing")
HOOKURL_RX = re.compile(r"(?i)/(?:webhook|webhook-test|form)/[A-Za-z0-9][A-Za-z0-9_.-]*")
URL_RX = re.compile(r"(?i)\b(?:https?|wss?|ftp)://([^/\s:'\"?#@]+@)?([^/\s:'\"?#]+)(:\d+)?([^\s'\"]*)")
PRIVATE_IP_RX = re.compile(
    r"\b(?:10\.\d{1,3}\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3}"
    r"|172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3}|169\.254\.\d{1,3}\.\d{1,3})\b")
LOCALHOST_PORT_RX = re.compile(r"(?i)\b(?:localhost|127\.0\.0\.1|0\.0\.0\.0|\[::1\]):\d{2,5}\b")
TUNNEL_RX = re.compile(r"(?i)\.ngrok[a-z0-9.-]*|\.trycloudflare\.com|\.loca\.lt\b|\.app\.n8n\.cloud")
# Quantifiers are bounded (RFC 5321 limits: local part 64, label 63) so a long
# run of letters, base64 or "a." costs linear time, not quadratic.
EMAIL_RX = re.compile(r"[A-Za-z0-9._%+-]{1,64}@([A-Za-z0-9-]{1,63}(?:\.[A-Za-z0-9-]{1,63})*\.[A-Za-z]{2,63})")
EMAIL_OK_DOMAINS = {"example.com", "example.org", "example.net"}
EMAIL_OK_SUFFIX = (".invalid", ".test", ".example", ".localhost")
PHONE_RX = re.compile(r"\+\d[\d\s().-]{8,}")
DATAURL_RX = re.compile(r"(?i)\bdata:[a-z0-9.+-]+/[a-z0-9.+-]+;base64,")
UUID_RX = re.compile(r"(?i)[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
SPLIT_RX = re.compile(r"[\s'\"`=:,;(){}/&]+")
RUN_RX = re.compile(r"[A-Za-z0-9+_-]{20,}")
B64_RUN_RX = re.compile(r"[A-Za-z0-9+/_-]{16,}={0,2}")
CRED_ID_RX = re.compile(r"^[A-Za-z0-9]{1,32}$")
SAFE_KEY_RX = re.compile(r"^[A-Za-z_$][A-Za-z0-9_$-]{0,39}$")
SAFE_NAME_RX = re.compile(r"^[A-Za-z0-9 _.,()#:+-]{1,80}$")

REF_RX = re.compile(
    r"\$(?:env|vars)\.[A-Za-z_]\w*|\$secrets\.\w+\.\w+|\$credentials\b[\w.]*"
    r"|\$(?:json|input|binary|now|today|execution|workflow|prevNode|runIndex|itemIndex)\b"
    r"(?:\.[\w$]+(?:\([^()]*\))?|\[[^\]]*\])*"
    r"|\$node\[[^\]]*\](?:\.[\w$]+|\[[^\]]*\])*"
    r"|\$\(\s*(['\"])[^'\"]*\1\s*\)(?:\.[\w$]+(?:\([^()]*\))?|\[[^\]]*\])*"
    r"|\$item\([^()]*\)(?:\.[\w$]+|\[[^\]]*\])*")
SCHEME_LIT_RX = re.compile(r"(['\"`])\s*(?:Bearer|Basic|Token)\s*\1", re.I)
STR_LIT_RX = re.compile(r"'((?:\\.|[^'\\\n])*)'|\"((?:\\.|[^\"\\\n])*)\"|`((?:\\.|[^`\\])*)`")
CONCAT_RX = re.compile(
    r"(?:'(?:\\.|[^'\\\n])*'|\"(?:\\.|[^\"\\\n])*\")(?:\s*\+\s*(?:'(?:\\.|[^'\\\n])*'|\"(?:\\.|[^\"\\\n])*\"))+")
ASSIGN_RX = re.compile(
    r"(?:^|[\s{,;(])['\"]?([A-Za-z_$][\w$-]*)['\"]?\s*(?::|=(?!=))\s*(['\"`])((?:\\.|(?!\2).){1,4096}?)\2")
DECODE_CALL_RX = re.compile(
    r"\b(?:atob|String\.fromCharCode|decodeURIComponent|unescape)\s*\(\s*['\"`0-9]"
    r"|Buffer\.from\(\s*(['\"`])[^'\"`]*\1\s*,\s*['\"](?:base64|hex)['\"]")
CODE_ENV_RX = re.compile(
    r"process\.env|Object\.(?:keys|values|entries)\(\s*\$env|JSON\.stringify\(\s*\$env"
    r"|require\(\s*['\"](?:fs|node:fs)['\"]|\bos\.environ")
ADV_CODE_RX = re.compile(r"require\s*\(|child_process|\bfs\.|eval\s*\(|\bFunction\s*\(")
# The key starts where no letter or underscore precedes it, is at most 64
# characters and is matched atomically (lookahead plus backreference, as Python
# 3.9 has no atomic groups), so a long word is tried once, not at every offset.
# A key longer than 64 characters is not matched.
TEXT_KV_RX = re.compile(
    r"(?<![A-Za-z_])(?=([A-Za-z_][A-Za-z0-9_.-]{0,63}))\1['\"]?\s*[:=]\s*['\"]?([^\s'\"#,;]+)")

FILE_NAME_A = [".env", ".env.*", "*.pem", "*.key", "*.p12", "*.pfx", "*.jks", "id_rsa*",
               "id_ed25519*", "*.kdbx", "*.sqlite", "*.db", "*credentials*.json",
               "*.decrypted.json"]
FILE_NAME_B = ["*.har", "*.log", "*.zip", "*.tar", "*.tar.*", "*.tgz", "*.gz", "*.xlsx", "*.csv"]


NOVALUE = object()


class LimitExceeded(Exception):
    pass


class AllowListError(Exception):
    pass


class PairsDict(dict):
    """dict that also keeps every (key, value) pair, duplicates included."""
    pairs = []  # type: list


def _pairs_hook(pairs):
    d = PairsDict(pairs)
    d.pairs = list(pairs)
    return d


def _reject_constant(name):
    raise ValueError("non-standard constant")


def strict_loads(text):
    return json.loads(text, object_pairs_hook=_pairs_hook, parse_constant=_reject_constant)


def entropy(s):
    if not s:
        return 0.0
    counts = {}
    for ch in s:
        counts[ch] = counts.get(ch, 0) + 1
    n = float(len(s))
    return -sum((c / n) * math.log2(c / n) for c in counts.values())


def words_of(key):
    k = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", key)
    k = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1 \2", k)
    return [w for w in re.split(r"[\s_.\-]+", k.lower()) if w]


def secret_key_group(key):
    """Return 'direct', 'other' or None for a key name."""
    if not isinstance(key, str) or not key:
        return None
    w = words_of(key)
    best = None
    for i in range(len(w)):
        for j in range(i + 1, len(w) + 1):
            joined = "".join(w[i:j])
            if joined in KEY_DIRECT:
                return "direct"
            if joined in KEY_OTHER:
                best = "other"
    return best


def is_placeholder(v):
    return v == "" or bool(PLACEHOLDER_CI.match(v)) or bool(PLACEHOLDER_CS.match(v))


def is_reference_only(v):
    """True when an expression only references data, variables or credentials."""
    if not isinstance(v, str) or not v.startswith("="):
        return False
    body = v[1:]
    blocks = re.findall(r"\{\{(.*?)\}\}", body, re.S)
    if not blocks:
        return False
    static = re.sub(r"\{\{.*?\}\}", " ", body, flags=re.S)
    static = re.sub(r"(?i)\b(?:bearer|basic|token)\b", " ", static)
    if static.strip():
        return False
    for b in blocks:
        rest = REF_RX.sub(" ", b)
        rest = SCHEME_LIT_RX.sub(" ", rest)
        rest = re.sub(r"[\s+()?:|&!]", "", rest)
        if rest:
            return False
    return True


def value_class(v):
    if isinstance(v, bool) or v is None:
        return "literal, boolean or null"
    if isinstance(v, (int, float)):
        return "literal, number"
    if isinstance(v, (dict, list)):
        return "%s, %d entries" % ("object" if isinstance(v, dict) else "array", len(v))
    s = v
    if s.startswith("="):
        kind = "expression"
    elif UUID_RX.fullmatch(s):
        kind = "uuid"
    elif re.fullmatch(r"[0-9a-fA-F]+", s):
        kind = "hex"
    elif re.fullmatch(r"[A-Za-z0-9_-]+", s):
        kind = "base64url"
    elif re.fullmatch(r"[A-Za-z0-9+/]+=*", s):
        kind = "base64"
    elif "://" in s:
        kind = "url"
    elif re.search(r"\s", s):
        kind = "text"
    else:
        kind = "mixed"
    return "literal, %d chars, %s" % (len(s), kind)


def fp_value(v):
    if isinstance(v, str):
        return v
    return json.dumps(v, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def fingerprint(salt, value):
    return hashlib.sha256((salt + fp_value(value)).encode("utf-8", "surrogatepass")).hexdigest()[:16]


def tokenlike(cand):
    return bool(re.search(r"[0-9._~+/=]", cand)) or bool(re.search(r"[A-Z]", cand[1:]))


def b64_decode_text(s):
    """Decode base64/base64url to printable text, or None."""
    t = s.strip().rstrip("=")
    if len(t) < 12:
        return None
    t = t + "=" * (-len(t) % 4)
    try:
        raw = base64.urlsafe_b64decode(t.replace("+", "-").replace("/", "_"))
    except (binascii.Error, ValueError):
        return None
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return None
    if not text or "\x00" in text:
        return None
    printable = sum(1 for ch in text if ch.isprintable() or ch in "\r\n\t")
    if printable / len(text) < 0.95:
        return None
    return text


class Finding(object):
    __slots__ = ("path", "pointer", "rule", "tier", "reason", "vclass", "node",
                 "ntype", "key", "value", "line", "col", "allowed_by")

    def __init__(self, path, pointer, rule, reason, value=NOVALUE, vclass="", node=None,
                 ntype=None, key=None, line=None, col=None):
        self.path = path
        self.pointer = pointer
        self.rule = rule
        self.tier = RULES[rule][0]
        self.reason = reason
        self.value = value
        self.vclass = vclass
        self.node = node
        self.ntype = ntype
        self.key = key
        self.line = line
        self.col = col
        self.allowed_by = None

    @property
    def public_rule(self):
        return self.rule[:-2] if self.rule.endswith(("-A", "-B")) else self.rule

    def render(self):
        if self.allowed_by is not None:
            label = "ALLOWED"
        else:
            label = {"A": "FINDING", "B": "FINDING", "C": "WARNING", "E": "ERROR"}[self.tier]
        parts = [label, self.path]
        if self.line is not None:
            parts.append("line=%d col=%d" % (self.line, self.col))
        else:
            parts.append(self.pointer if self.pointer else "(file)")
        parts.append("rule=%s tier=%s severity=%s" % (self.public_rule, self.tier, SEVERITY[self.tier]))
        if self.node is not None:
            parts.append("node=%s type=%s" % (json.dumps(self.node), self.ntype or "?"))
        if self.key:
            parts.append("key=%s" % self.key)
        if self.vclass:
            parts.append('value="%s"' % self.vclass)
        parts.append('reason="%s"' % self.reason)
        if self.allowed_by is not None:
            parts.append("allow_entry=%d" % self.allowed_by)
        return " ".join(parts)


class Config(object):
    def __init__(self):
        self.entries = []
        self.allowed_hosts = set()
        self.deny_names = []
        self.loaded = False


def load_allow(spec):
    cfg = Config()
    if spec is None:
        return cfg
    try:
        if spec.startswith("git:"):
            rest = spec[4:]
            if ":" not in rest or rest.startswith("-"):
                # a leading "-" would reach git as an option (git show --output=...)
                raise AllowListError("git spec must be git:<rev>:<path>, rev not starting with -")
            # cat-file blob takes one object name, reads one blob and writes nothing
            proc = subprocess.run(["git", "cat-file", "blob", rest], stdout=subprocess.PIPE,
                                  stderr=subprocess.DEVNULL)
            if proc.returncode != 0:
                raise AllowListError("allow-list not readable from git")
            raw = proc.stdout
        else:
            with open(spec, "rb") as fh:
                raw = fh.read()
        data = strict_loads(raw.decode("utf-8-sig"))
    except AllowListError:
        raise
    except (OSError, ValueError, UnicodeDecodeError):
        raise AllowListError("allow-list unreadable or not valid JSON")
    if not isinstance(data, dict) or data.get("version") != 1:
        raise AllowListError('allow-list must be an object with "version": 1')
    if set(data) - {"version", "entries", "allowed_hosts", "deny_names"}:
        raise AllowListError("allow-list has an unknown top-level key")
    entries = data.get("entries", [])
    if not isinstance(entries, list):
        raise AllowListError("entries must be a list")
    today = datetime.date.today()
    for i, e in enumerate(entries):
        where = "entry %d: " % i
        if not isinstance(e, dict):
            raise AllowListError(where + "not an object")
        need = {"path", "pointer", "rule", "salt", "fingerprint", "reason", "card"}
        if need - set(e) or set(e) - need - {"expires"}:
            raise AllowListError(where + "keys must be path, pointer, rule, salt, fingerprint, reason, card, expires")
        if not all(isinstance(e[k], str) for k in e):
            raise AllowListError(where + "values must be strings")
        if not e["path"] or any(c in e["path"] for c in "*?[") or e["path"].endswith("/"):
            raise AllowListError(where + "path must be one file, no globs")
        if e["pointer"] and not e["pointer"].startswith(("/", "#L")) or "*" in e["pointer"]:
            raise AllowListError(where + "pointer must be an exact JSON pointer")
        rule = e["rule"]
        internal = [r for r in RULES if r == rule or r[:-2] == rule and r.endswith(("-A", "-B"))]
        if not any(RULES[r][1] for r in internal):
            raise AllowListError(where + "rule unknown or not allow-listable")
        if not re.fullmatch(r"[0-9a-f]{16,64}", e["salt"]):
            raise AllowListError(where + "salt must be 16 to 64 lower-case hex characters")
        if not re.fullmatch(r"[0-9a-f]{16}", e["fingerprint"]):
            raise AllowListError(where + "fingerprint must be 16 lower-case hex characters")
        if len(e["reason"].strip()) < 20 or len(e["reason"].split()) < 3:
            raise AllowListError(where + "reason must be at least 20 characters, in words")
        if not e["card"].strip():
            raise AllowListError(where + "card is required")
        expired = False
        if "expires" in e:
            try:
                expired = datetime.datetime.strptime(e["expires"], "%Y-%m-%d").date() < today
            except ValueError:
                raise AllowListError(where + "expires must be YYYY-MM-DD")
        cfg.entries.append({"e": e, "expired": expired, "used": 0, "index": i})
    hosts = data.get("allowed_hosts", [])
    names = data.get("deny_names", [])
    if not isinstance(hosts, list) or not all(isinstance(h, str) and h for h in hosts):
        raise AllowListError("allowed_hosts must be a list of host names")
    if not isinstance(names, list) or not all(isinstance(n, str) and len(n) >= 3 for n in names):
        raise AllowListError("deny_names must be a list of strings of 3+ characters")
    cfg.allowed_hosts = set(h.lower() for h in hosts)
    cfg.deny_names = [n.lower() for n in names]
    cfg.loaded = True
    return cfg


class Ctx(object):
    """Where a string sits: used for node labels and rule selection."""
    __slots__ = ("node", "ntype", "in_params", "key", "code", "name_field", "in_workflow")

    def __init__(self, node=None, ntype=None, in_params=False, key=None, code=False,
                 name_field=False, in_workflow=False):
        self.node = node
        self.ntype = ntype
        self.in_params = in_params
        self.key = key
        self.code = code
        self.name_field = name_field
        self.in_workflow = in_workflow

    def child(self, **kw):
        c = Ctx(self.node, self.ntype, self.in_params, self.key, self.code, self.name_field,
                self.in_workflow)
        for k, v in kw.items():
            setattr(c, k, v)
        return c


class Scanner(object):
    def __init__(self, cfg):
        self.cfg = cfg
        self.findings = []
        self.stats = {"files_examined": 0, "files_skipped": 0, "workflows": 0,
                      "other_json": 0, "text_files": 0, "not_scanned_non_json": 0,
                      "nodes": 0, "strings": 0, "decoded_layers": 0}
        self.scanned_paths = set()
        self._key_cache = {}

    # ---- helpers -------------------------------------------------------
    def add(self, path, pointer, rule, reason, value=NOVALUE, ctx=None, key=None, line=None,
            col=None, vclass=None):
        node = ntype = None
        if ctx is not None and ctx.node is not None:
            node, ntype = ctx.node, ctx.ntype
        if vclass is None:
            vclass = value_class(value) if value is not NOVALUE else ""
        self.findings.append(Finding(path, pointer, rule, reason, value=value, vclass=vclass,
                                     node=node, ntype=ntype, key=key, line=line, col=col))

    def safe_word(self, k):
        """True if a key or name can be printed: schema-like and matched by no rule."""
        if k in self._key_cache:
            return self._key_cache[k]
        ok = bool(SAFE_KEY_RX.match(k)) and not self.content_hits(k, Ctx(), 0)
        self._key_cache[k] = ok
        return ok

    def disp_key(self, k, idx):
        if self.safe_word(k):
            return k.replace("~", "~0").replace("/", "~1")
        return "<key#%d>" % idx

    def node_label(self, name, idx):
        if isinstance(name, str) and SAFE_NAME_RX.match(name) and not self.content_hits(name, Ctx(name_field=True), 0):
            return name
        return "<node#%d>" % idx

    def host_allowed(self, host):
        host = host.lower()
        return any(host == h or host.endswith("." + h) for h in self.cfg.allowed_hosts)

    # ---- string content rules ------------------------------------------
    def content_hits(self, s, ctx, depth):
        """Return a list of (rule, reason) for one string. Never stores the value."""
        hits = []
        for rid, rx in TOKEN_RULES:
            if rx.search(s):
                hits.append((rid, RULES[rid][2]))
        for m in BEARER_RX.finditer(s):
            cand = m.group(1)
            tail = s[m.end():m.end() + 2]
            if tokenlike(cand) and "{{" not in tail:
                hits.append(("SC-AUTH-BEARER", RULES["SC-AUTH-BEARER"][2]))
                break
        for m in BASIC_RX.finditer(s):
            dec = b64_decode_text(m.group(1)) if len(m.group(1)) >= 8 else None
            if (dec is not None and ":" in dec) or tokenlike(m.group(1)):
                hits.append(("SC-AUTH-BASIC", RULES["SC-AUTH-BASIC"][2]))
                break
            if dec is None:
                try:
                    raw = base64.b64decode(m.group(1) + "=" * (-len(m.group(1)) % 4))
                    if b":" in raw:
                        hits.append(("SC-AUTH-BASIC", RULES["SC-AUTH-BASIC"][2]))
                        break
                except (binascii.Error, ValueError):
                    pass
        if DIGEST_RX.search(s):
            hits.append(("SC-AUTH-DIGEST", RULES["SC-AUTH-DIGEST"][2]))
        if USERINFO_RX.search(s) or USERINFO_NOUSER_RX.search(s):
            hits.append(("SC-URL-USERINFO", RULES["SC-URL-USERINFO"][2]))
        if TOKENUSER_RX.search(s):
            hits.append(("SC-URL-TOKENUSER", RULES["SC-URL-TOKENUSER"][2]))
        for part in re.split(r"[\s'\"]+", s):
            qs = part.split("?", 1)[1] if "?" in part else (part if "=" in part and "://" not in part else "")
            for m in URLQUERY_RX.finditer(qs):
                val = m.group(2)
                if "{{" not in val and not val.startswith("$") and not is_placeholder(val):
                    hits.append(("SC-URL-QUERY", RULES["SC-URL-QUERY"][2]))
                    break
        if HOOK3P_A.search(s):
            hits.append(("SC-HOOK-3P", RULES["SC-HOOK-3P"][2]))
        elif HOOK3P_B.search(s):
            hits.append(("SC-HOOK-3P-B", RULES["SC-HOOK-3P-B"][2]))
        if HOOKURL_RX.search(s) and ("://" in s or s.startswith("/")):
            hits.append(("SC-HOOK-URL", RULES["SC-HOOK-URL"][2]))
        if self.inst_host(s):
            hits.append(("SC-INST-HOST", RULES["SC-INST-HOST"][2]))
        url_user = None
        for m in (EMAIL_RX.finditer(s) if "@" in s else ()):
            dom = m.group(1).lower()
            if dom in EMAIL_OK_DOMAINS or dom.endswith(EMAIL_OK_SUFFIX):
                continue
            if m.start() > 0 and s[m.start() - 1] == "/" or "://" in s[max(0, m.start() - 40):m.start()]:
                # user@host inside a URL is handled by the URL rules
                if url_user is None:  # the same for every match, so search s once
                    url_user = bool(USERINFO_RX.search(s) or TOKENUSER_RX.search(s))
                if url_user:
                    continue
            hits.append(("SC-PII-EMAIL", RULES["SC-PII-EMAIL"][2]))
            if ctx.name_field:
                hits.append(("SC-CRED-NAME", "e-mail address in a name, note or tag"))
            break
        for m in PHONE_RX.finditer(s):
            digits = re.sub(r"\D", "", m.group(0))
            if 8 <= len(digits) <= 15 and not re.search(r"555\d{4}$|0{6,}|(\d)\1{7,}", digits):
                hits.append(("SC-PII-PHONE", RULES["SC-PII-PHONE"][2]))
                break
        if DATAURL_RX.search(s) or self.record_blob(s):
            hits.append(("SC-PII-BLOB", RULES["SC-PII-BLOB"][2]))
        low = s.lower()
        for name in self.cfg.deny_names:
            if name in low:
                hits.append(("SC-PII-NAMES", RULES["SC-PII-NAMES"][2]))
                if ctx.name_field:
                    hits.append(("SC-CRED-NAME", "deny-listed name in a name, note or tag"))
                break
        if ctx.name_field and re.search(r"(?i)\b(?:https?|ftp|wss?)://|\bwww\.", s):
            hits.append(("SC-CRED-NAME", "URL in a name, note or tag"))
        if ctx.code or s.startswith("="):
            hits.extend(self.code_hits(s, ctx, depth))
        if ctx.key not in ENT_SKIP_KEYS and self.high_entropy(s):
            hits.append(("SC-ENT", RULES["SC-ENT"][2]))
        return hits

    def inst_host(self, s):
        if PRIVATE_IP_RX.search(s) or LOCALHOST_PORT_RX.search(s):
            return True
        for m in URL_RX.finditer(s):
            host = m.group(2).lower()
            path = m.group(4) or ""
            if self.host_allowed(host):
                continue
            if TUNNEL_RX.search("." + host):
                return True
            if re.search(r"/(?:webhook|webhook-test|rest|api/v1)/", path + "/"):
                return True
        if TUNNEL_RX.search(s) and re.search(r"(?i)[a-z0-9-]+(?:\.ngrok|\.trycloudflare\.com|\.loca\.lt|\.app\.n8n\.cloud)", s):
            hosts = re.findall(r"(?i)([a-z0-9.-]+(?:\.ngrok[a-z0-9.-]*|\.trycloudflare\.com|\.loca\.lt|\.app\.n8n\.cloud))", s)
            return any(not self.host_allowed(h) for h in hosts)
        return False

    @staticmethod
    def record_blob(s):
        if len(s) <= 4096:
            return False
        if "\x00" in s:
            return True
        lines = [ln for ln in s.splitlines() if ln.strip()]
        shapes = {}
        for ln in lines:
            shape = (ln.count(","), ln.count(";"), ln.count("\t"), ln.count("|"), ln.count(":"))
            if sum(shape):
                shapes[shape] = shapes.get(shape, 0) + 1
        return any(c > 5 for c in shapes.values())

    @staticmethod
    def high_entropy(s):
        natural = len(s) > 200 and re.search(r"\s", s)
        minlen = 32 if natural else 20
        for piece in SPLIT_RX.split(s):
            for m in RUN_RX.finditer(piece):
                c = m.group(0)
                if len(c) < minlen:
                    continue
                if re.fullmatch(r"[0-9a-f]{32,}|[0-9A-F]{32,}", c):
                    if entropy(c) >= 3.0:
                        return True
                    continue
                mixed = (re.search(r"[A-Z]", c) and re.search(r"[a-z]", c)) or \
                        (re.search(r"[0-9]", c) and re.search(r"[A-Za-z]", c))
                if mixed and entropy(c) >= 4.0:
                    return True
        return False

    def code_hits(self, s, ctx, depth):
        """Spec A4.5 (4.9): literals in expressions and code, after removing references."""
        hits = []
        if s.startswith("="):
            code = " ; ".join(re.findall(r"\{\{(.*?)\}\}", s[1:], re.S))
        else:
            code = s
        if not code:
            return hits
        stripped = REF_RX.sub(" ", code)
        literals = []
        for m in CONCAT_RX.finditer(stripped):
            frags = re.findall(r"'((?:\\.|[^'\\\n])*)'|\"((?:\\.|[^\"\\\n])*)\"", m.group(0))
            joined = "".join(a or b for a, b in frags)
            literals.append(joined)
            if len(frags) >= 3:
                hits.append(("SC-CODE-DECODE", "string assembled from three or more fragments"))
        for m in STR_LIT_RX.finditer(stripped):
            lit = m.group(1) if m.group(1) is not None else (m.group(2) if m.group(2) is not None else m.group(3))
            if lit:
                literals.append(lit)
        for lit in literals:
            if lit == s:
                continue
            for rid, reason in self.content_hits(lit, Ctx(key=ctx.key), depth + 1):
                if rid not in ("SC-CODE-DECODE", "SC-CODE-ENV"):
                    hits.append((rid, reason + " (in a code or expression literal)"))
        for m in ASSIGN_RX.finditer(stripped):
            key, val = m.group(1), m.group(3)
            grp = secret_key_group(key)
            if grp and not is_placeholder(val) and not val.startswith("$"):
                if grp == "direct" and len(val) >= 12:
                    hits.append(("SC-KEY-LITERAL-A", "secret-named key assigned a literal in code"))
                else:
                    hits.append(("SC-KEY-LITERAL", "secret-named key assigned a literal in code"))
        if DECODE_CALL_RX.search(code):
            hits.append(("SC-CODE-DECODE", "decoding call on a literal"))
        if CODE_ENV_RX.search(code):
            hits.append(("SC-CODE-ENV", RULES["SC-CODE-ENV"][2]))
        if ctx.key in ("command",) or ctx.code:
            if URLCMD_RX.search(code):
                hits.append(("SC-URL-CMD", RULES["SC-URL-CMD"][2]))
        return hits

    # ---- decoded layers ------------------------------------------------
    def decoded_layers(self, s):
        """Yield (kind, decoded) for the first-level decodings of s."""
        t = s.strip()
        if t[:1] in "{[" and len(t) >= 2:
            try:
                yield "json", strict_loads(t)
            except (ValueError, RecursionError):
                pass
        if re.search(r"%[0-9A-Fa-f]{2}", s):
            dec = urllib.parse.unquote_plus(s)
            if dec != s:
                yield "url-encoded", dec
        seen = set()
        for m in re.finditer(r"\beyJ[A-Za-z0-9_-]{8,}\.(eyJ[A-Za-z0-9_-]{8,})\.[A-Za-z0-9_-]{8,}", s):
            dec = b64_decode_text(m.group(1))
            if dec is not None:
                seen.add(m.group(1))
                yield "jwt-payload", dec
        for m in B64_RUN_RX.finditer(s):
            c = m.group(0)
            if c in seen or c.startswith("eyJ") and "." in s[m.end():m.end() + 1]:
                continue
            dec = b64_decode_text(c)
            if dec is not None and dec != c:
                yield "base64", dec

    # ---- tree walk -----------------------------------------------------
    def scan_string(self, path, ptr, s, ctx, report, depth=0, layer=None):
        self.stats["strings"] += 1
        if self.stats["strings"] > MAX_STRINGS:
            raise LimitExceeded()
        suffix = "" if layer is None else " (in a decoded %s layer)" % layer
        for rid, reason in self.content_hits(s, ctx, depth):
            report(rid, reason + suffix)
        if depth >= MAX_DECODE_DEPTH:
            return
        for kind, dec in self.decoded_layers(s):
            self.stats["decoded_layers"] += 1
            if isinstance(dec, str):
                self.scan_string(path, ptr, dec, ctx.child(code=ctx.code), report, depth + 1,
                                 layer or kind)
            else:
                def layer_report(rid, reason, _k=kind):
                    report(rid, reason + " (in a decoded %s layer)" % (layer or _k))
                self.walk_value(path, ptr, dec, ctx.child(), report_override=layer_report,
                                depth=0, decode_depth=depth + 1, layer=None)

    def walk_value(self, path, ptr, v, ctx, report_override=None, depth=0, decode_depth=0,
                   layer=None):
        if depth > MAX_DEPTH:
            raise LimitExceeded()

        def reporter_for(p, key=None, value=NOVALUE, c=ctx):
            if report_override is not None:
                return report_override

            def rep(rid, reason):
                self.add(path, p, rid, reason, value=value, ctx=c, key=key)
            return rep

        if isinstance(v, str):
            self.scan_string(path, ptr, v, ctx, reporter_for(ptr, value=v), decode_depth, layer)
            return
        if isinstance(v, list):
            self.check_cred_export(path, ptr, v, ctx, reporter_for(ptr, value=v))
            for i, item in enumerate(v):
                self.walk_value(path, "%s/%d" % (ptr, i), item, ctx, report_override, depth + 1,
                                decode_depth, layer)
            return
        if not isinstance(v, dict):
            return
        pairs = getattr(v, "pairs", None) or list(v.items())
        seen = set()
        for idx, (k, val) in enumerate(pairs):
            dk = self.disp_key(k, idx)
            cptr = "%s/%s" % (ptr, dk)
            rep_here = reporter_for(cptr, key=dk if self.safe_word(k) else None, value=val)
            if k in seen:
                reporter_for(cptr)("SC-STRUCT-DUPKEY", RULES["SC-STRUCT-DUPKEY"][2])
            seen.add(k)
            # the key itself is a string
            self.stats["strings"] += 1
            for rid, reason in self.content_hits(k, Ctx(), decode_depth):
                reporter_for(cptr, value=k)(rid, reason + " (in an object key)")
            self.check_key_rules(k, val, v, rep_here, ctx)
            cctx = ctx.child(key=k, code=ctx.code or k in CODE_KEYS,
                             in_workflow=ctx.in_workflow and k not in DATA_KEYED,
                             in_params=ctx.in_params or (k == "parameters" and ctx.node is not None),
                             name_field=k in ("name", "notes") and ctx.node is not None and not ctx.in_params)
            self.walk_value(path, cptr, val, cctx, report_override, depth + 1, decode_depth, layer)
        # n8n name/value pairs: the sibling "name" is the key
        if isinstance(v.get("name"), str) and "value" in v and ctx.in_params:
            val = v.get("value")
            vptr = "%s/value" % ptr
            nk = v.get("name")
            key_disp = nk if self.safe_word(nk.replace("-", "_")) else None
            self.check_key_literal(nk, val, reporter_for(vptr, key=key_disp, value=val), ctx)
        if v.get("type") == "service_account" and "private_key" in v:
            reporter_for(ptr, value=v)("SC-TOK-GOOGLE", "Google service-account object with a private key")

    def check_cred_export(self, path, ptr, lst, ctx, report):
        if lst and all(isinstance(x, dict) for x in lst) and \
                any("type" in x and "data" in x for x in lst):
            report("SC-CRED-EXPORT", "credential export shape (objects with type and data)")

    def check_key_literal(self, key, val, report, ctx):
        grp = secret_key_group(key)
        if grp is None:
            return False
        if isinstance(val, bool) or val is None or isinstance(val, (dict, list)):
            return False
        if isinstance(val, (int, float)):
            sval = str(val)
        else:
            sval = val
        if is_placeholder(sval.strip()) or is_reference_only(sval):
            return False
        norm = "".join(words_of(key))
        if "secretaccesskey" in norm and re.fullmatch(r"[A-Za-z0-9/+=]{40}", sval):
            report("SC-TOK-AWS", "40-character value under an AWS secret key name")
        if grp == "direct" and len(sval) >= 12:
            report("SC-KEY-LITERAL-A", "secret-named key with a literal value")
        else:
            report("SC-KEY-LITERAL", "secret-named key with a literal value")
        return True

    def check_key_rules(self, k, val, parent, report, ctx):
        self.check_key_literal(k, val, report, ctx)
        if k in ("pinData", "mockedNodes", "sampleData") or k.startswith("pinned"):
            if val not in (None, {}, [], ""):
                report("SC-PIN", RULES["SC-PIN"][2])
        if k == "staticData" and val not in (None, {}):
            report("SC-STATIC", RULES["SC-STATIC"][2])
        if k in EXEC_KEYS or (k == "startedAt" and "finished" in parent):
            report("SC-PIN-EXEC", RULES["SC-PIN-EXEC"][2])
        if k == "instanceId":
            report("SC-INST-META", "instanceId (instance fingerprint)")
        if ctx.in_workflow and not ctx.in_params:
            if k in INST_FIELD_KEYS or INST_FIELD_RX.search(k):
                report("SC-INST-FIELDS", RULES["SC-INST-FIELDS"][2])
        if k == "data" and isinstance(val, str) and val.startswith("U2FsdGVkX1"):
            report("SC-CRED-EXPORT", "encrypted credential data")
        if k in ("allowUnauthorizedCerts", "ignoreSSLIssues") and val is True:
            report("SC-ADV-TLS", RULES["SC-ADV-TLS"][2])

    # ---- workflow structure -------------------------------------------
    def find_workflows(self, doc, ptr="", depth=0):
        out = []
        if depth > 3:
            return out
        if isinstance(doc, dict):
            if isinstance(doc.get("nodes"), list) and isinstance(doc.get("connections"), dict):
                return [(ptr, doc)]
            pairs = getattr(doc, "pairs", None) or list(doc.items())
            for idx, (k, v) in enumerate(pairs):
                out.extend(self.find_workflows(v, "%s/%s" % (ptr, self.disp_key(k, idx)), depth + 1))
        elif isinstance(doc, list):
            for i, v in enumerate(doc):
                out.extend(self.find_workflows(v, "%s/%d" % (ptr, i), depth + 1))
        return out

    def check_workflow(self, path, wptr, wf):
        self.stats["workflows"] += 1
        pairs = getattr(wf, "pairs", None) or list(wf.items())
        for idx, (k, v) in enumerate(pairs):
            p = "%s/%s" % (wptr, self.disp_key(k, idx))
            if k not in TOP_KEYS:
                self.add(path, p, "SC-STRUCT-TOP", "top-level key outside the allow-list",
                         value=v, key=k if self.safe_word(k) else None)
            if k == "meta" and isinstance(v, dict):
                for j, (mk, mv) in enumerate(getattr(v, "pairs", None) or list(v.items())):
                    if mk not in META_KEYS and mk != "instanceId":
                        self.add(path, "%s/%s" % (p, self.disp_key(mk, j)), "SC-INST-META",
                                 "meta key outside the allow-list", value=mv)
        settings = wf.get("settings")
        if isinstance(settings, dict):
            ew = settings.get("errorWorkflow")
            if isinstance(ew, str) and ew not in ("", "DEFAULT"):
                self.add(path, wptr + "/settings/errorWorkflow", "SC-INST-ERRWF",
                         "error workflow id is instance-specific", value=ew)
            ci = settings.get("callerIds")
            if ci not in (None, "", []):
                self.add(path, wptr + "/settings/callerIds", "SC-INST-ERRWF",
                         "caller workflow ids are instance-specific", value=ci)
        for i, node in enumerate(wf.get("nodes", [])):
            if isinstance(node, dict):
                self.check_node(path, "%s/nodes/%d" % (wptr, i), node, i)

    def check_node(self, path, nptr, node, idx):
        self.stats["nodes"] += 1
        ntype = node.get("type") if isinstance(node.get("type"), str) else "?"
        if not re.fullmatch(r"[@A-Za-z0-9_./-]{1,100}", ntype):
            ntype = "<unprintable>"
        label = self.node_label(node.get("name"), idx)
        ctx = Ctx(node=label, ntype=ntype, in_workflow=True)
        short = ntype.rsplit(".", 1)[-1]
        params = node.get("parameters") if isinstance(node.get("parameters"), dict) else {}
        for j, (k, v) in enumerate(getattr(node, "pairs", None) or list(node.items())):
            if k not in NODE_KEYS:
                self.add(path, "%s/%s" % (nptr, self.disp_key(k, j)), "SC-STRUCT-NODE",
                         "node key outside the allow-list", value=v, ctx=ctx,
                         key=k if self.safe_word(k) else None)
        creds = node.get("credentials")
        if creds is not None:
            self.check_creds(path, nptr + "/credentials", creds, ctx)
        # webhook-type nodes
        if short in HOOK_TYPES or "webhookId" in node:
            for where, val in (("/parameters/path", params.get("path")), ("/webhookId", node.get("webhookId"))):
                if isinstance(val, str) and self.random_path(val):
                    self.add(path, nptr + where, "SC-HOOK-PATH",
                             "path or webhookId is a UUID or random-looking (the URL is the capability)",
                             value=val, ctx=ctx)
            auth = params.get("authentication")
            if short in HOOK_TYPES and (auth is None or auth == "none"):
                self.add(path, nptr + "/parameters", "SC-HOOK-AUTH",
                         "authentication missing or none; answer it in the MR description", ctx=ctx)
        if short in ("executeWorkflow", "executeWorkflowTrigger") or short == "toolWorkflow":
            wid = params.get("workflowId")
            if isinstance(wid, dict):
                wid = wid.get("value")
            if isinstance(wid, str) and wid and not wid.startswith("="):
                self.add(path, nptr + "/parameters/workflowId", "SC-INST-ERRWF",
                         "sub-workflow id is instance-specific", value=wid, ctx=ctx)
        if short in ("executeCommand", "ssh"):
            self.add(path, nptr, "SC-ADV-EXEC", RULES["SC-ADV-EXEC"][2], ctx=ctx)
        if short == "httpRequest":
            auth = params.get("authentication")
            url = params.get("url")
            if isinstance(url, str) and url.startswith("=") and re.search(r"\$(?:json|input|\()", url):
                self.add(path, nptr + "/parameters/url", "SC-ADV-SSRF", RULES["SC-ADV-SSRF"][2], ctx=ctx)
            if auth in (None, "none"):
                hosts = [m.group(2) for m in URL_RX.finditer(url)] if isinstance(url, str) else []
                if not hosts or any(not self.host_allowed(h) for h in hosts):
                    self.add(path, nptr + "/parameters", "SC-ADV-NOAUTH", RULES["SC-ADV-NOAUTH"][2], ctx=ctx)
        for ck in ("jsCode", "pythonCode", "functionCode"):
            code = params.get(ck)
            if isinstance(code, str) and ADV_CODE_RX.search(code):
                self.add(path, "%s/parameters/%s" % (nptr, ck), "SC-ADV-CODE", RULES["SC-ADV-CODE"][2], ctx=ctx)
        # content walk of the node with its context
        before = len(self.findings)
        self.walk_value(path, nptr, node, ctx, depth=2)
        # SC-CRED-INLINE: a secret literal in an HTTP Request with no credential
        if short == "httpRequest" and params.get("authentication") in (None, "none"):
            for f in self.findings[before:]:
                if f.rule in ("SC-KEY-LITERAL", "SC-KEY-LITERAL-A", "SC-AUTH-BEARER", "SC-AUTH-BASIC") \
                        and "/parameters/" in f.pointer:
                    self.add(path, f.pointer, "SC-CRED-INLINE", RULES["SC-CRED-INLINE"][2],
                             value=f.value, ctx=ctx)
                    break
        # names, notes and tags: SC-CRED-NAME through name_field context
        for fld in ("name", "notes"):
            val = node.get(fld)
            if isinstance(val, str):
                for rid, reason in self.content_hits(val, Ctx(name_field=True), 0):
                    if rid == "SC-CRED-NAME":
                        self.add(path, "%s/%s" % (nptr, fld), rid, reason, value=val, ctx=ctx)

    def check_creds(self, path, cptr, creds, ctx):
        if not isinstance(creds, dict):
            self.add(path, cptr, "SC-CRED-SHAPE", "credentials is not an object", value=creds, ctx=ctx)
            return
        for j, (ctype, ref) in enumerate(getattr(creds, "pairs", None) or list(creds.items())):
            rptr = "%s/%s" % (cptr, self.disp_key(ctype, j))
            if not isinstance(ref, dict):
                self.add(path, rptr, "SC-CRED-SHAPE", "credential reference is not an object", value=ref, ctx=ctx)
                continue
            for i, (k, v) in enumerate(getattr(ref, "pairs", None) or list(ref.items())):
                if k not in ("id", "name"):
                    self.add(path, "%s/%s" % (rptr, self.disp_key(k, i)), "SC-CRED-SHAPE",
                             "credential reference has a key besides id and name", value=v, ctx=ctx)
            cid, cname = ref.get("id"), ref.get("name")
            if not (isinstance(cid, str) and CRED_ID_RX.match(cid)):
                self.add(path, rptr + "/id", "SC-CRED-SHAPE-B", "credential id missing, null or malformed",
                         value=cid, ctx=ctx)
            if not (isinstance(cname, str) and 0 < len(cname) <= 100 and cname.isprintable()):
                self.add(path, rptr + "/name", "SC-CRED-SHAPE-B", "credential name missing or malformed",
                         value=cname, ctx=ctx)
            elif isinstance(cname, str):
                for rid, reason in self.content_hits(cname, Ctx(name_field=True), 0):
                    if rid == "SC-CRED-NAME":
                        self.add(path, rptr + "/name", rid, reason, value=cname, ctx=ctx)

    @staticmethod
    def random_path(val):
        if val.startswith("="):
            return False
        if UUID_RX.search(val):
            return True
        for seg in re.split(r"[/:?&=.]+", val):
            if len(seg) >= 16 and re.fullmatch(r"[A-Za-z0-9_-]+", seg):
                mixed = (re.search(r"[A-Z]", seg) and re.search(r"[a-z]", seg)) or \
                        (re.search(r"[0-9]", seg) and re.search(r"[A-Za-z]", seg))
                if mixed and entropy(seg) >= 3.5:
                    return True
        return False

    def check_tags(self, path, wptr, wf):
        tags = wf.get("tags")
        if not isinstance(tags, list):
            return
        for i, t in enumerate(tags):
            name = t.get("name") if isinstance(t, dict) else t
            if isinstance(name, str):
                for rid, reason in self.content_hits(name, Ctx(name_field=True), 0):
                    if rid == "SC-CRED-NAME":
                        p = "%s/tags/%d%s" % (wptr, i, "/name" if isinstance(t, dict) else "")
                        self.add(path, p, rid, reason, value=name)

    # ---- files ---------------------------------------------------------
    def check_name(self, path, raw):
        base = os.path.basename(path)
        parts = path.replace("\\", "/").split("/")
        digest = hashlib.sha256(raw).hexdigest() if raw is not None else ""
        if ".n8n" in parts[:-1]:
            self.add(path, "", "SC-FILE-NAME", "file inside a .n8n directory", value=digest, vclass="file")
            return
        if base == ".env.example":
            return
        for pat in FILE_NAME_A:
            if fnmatch.fnmatchcase(base.lower(), pat):
                self.add(path, "", "SC-FILE-NAME", "file name that must never be committed",
                         value=digest, vclass="file")
                return
        for pat in FILE_NAME_B:
            if fnmatch.fnmatchcase(base.lower(), pat):
                self.add(path, "", "SC-FILE-NAME-B", RULES["SC-FILE-NAME-B"][2], value=digest, vclass="file")
                return

    def scan_bytes(self, path, raw, json_candidate, from_dir=False):
        """Scan one file's content. json_candidate: .json name or directory walk."""
        self.scanned_paths.add(path)
        self.stats["files_examined"] += 1
        self.check_name(path, raw)
        digest = hashlib.sha256(raw).hexdigest()
        if len(raw) > MAX_BYTES:
            self.add(path, "", "SC-LIMIT", "file larger than 10 MB", vclass="file")
            return
        if b"\x00" in raw:
            self.add(path, "", "SC-FILE-BIN", "binary file", value=digest, vclass="file")
            return
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            self.add(path, "", "SC-FILE-BIN", "file is not valid UTF-8", value=digest, vclass="file")
            return
        if text.startswith("\ufeff"):
            text = text[1:]
        looks_json = text.lstrip()[:1] in ("{", "[")
        if json_candidate or looks_json:
            try:
                doc = strict_loads(text)
            except json.JSONDecodeError as exc:
                if json_candidate:
                    self.add(path, "", "SC-PARSE", "invalid JSON (position only, parser message withheld)",
                             line=exc.lineno, col=exc.colno, vclass="")
                    self.scan_text(path, text, count=False)
                    return
                doc = None
            except ValueError:
                if json_candidate:
                    self.add(path, "", "SC-PARSE", "NaN or Infinity is not JSON", vclass="")
                    self.scan_text(path, text, count=False)
                    return
                doc = None
            except RecursionError:
                self.add(path, "", "SC-LIMIT", "nesting too deep", vclass="")
                return
            if doc is not None or json_candidate:
                self.scan_doc(path, doc)
                return
        self.scan_text(path, text)

    def scan_doc(self, path, doc):
        before = len(self.findings)
        try:
            workflows = self.find_workflows(doc)
            if workflows:
                for wptr, wf in workflows:
                    self.check_workflow(path, wptr, wf)
                    self.check_tags(path, wptr, wf)
                wf_ptrs = {wptr for wptr, _ in workflows}
                # content walk of everything outside node objects (nodes were walked with context)
                self.walk_doc_outside_nodes(path, doc, "", wf_ptrs, 0)
            else:
                self.stats["other_json"] += 1
                self.walk_value(path, "", doc, Ctx())
                # non-workflow JSON: keep tier A only (card decision 1 and spec A10)
                keep = [f for f in self.findings[before:] if f.tier in ("A", "E")]
                del self.findings[before:]
                self.findings.extend(keep)
        except LimitExceeded:
            del self.findings[before:]
            self.add(path, "", "SC-LIMIT", "nesting deeper than 100 or more than 100000 strings", vclass="")
        except RecursionError:
            del self.findings[before:]
            self.add(path, "", "SC-LIMIT", "nesting too deep", vclass="")

    def walk_doc_outside_nodes(self, path, v, ptr, wf_ptrs, depth):
        if depth > MAX_DEPTH:
            raise LimitExceeded()
        if ptr in wf_ptrs and isinstance(v, dict):
            pairs = getattr(v, "pairs", None) or list(v.items())
            seen = set()
            ctx = Ctx(in_workflow=True)
            for idx, (k, val) in enumerate(pairs):
                cptr = "%s/%s" % (ptr, self.disp_key(k, idx))
                if k in seen:
                    self.add(path, cptr, "SC-STRUCT-DUPKEY", RULES["SC-STRUCT-DUPKEY"][2])
                seen.add(k)
                self.stats["strings"] += 1
                for rid, reason in self.content_hits(k, Ctx(), 0):
                    self.add(path, cptr, rid, reason + " (in an object key)", value=k)

                def rep(rid, reason, p=cptr, val=val, k=k):
                    self.add(path, p, rid, reason, value=val, key=k if self.safe_word(k) else None)
                self.check_key_rules(k, val, v, rep, ctx)
                if k == "nodes" and isinstance(val, list):
                    for i, n in enumerate(val):
                        if not isinstance(n, dict):
                            self.walk_value(path, "%s/%d" % (cptr, i), n, ctx, depth=depth + 2)
                    continue
                self.walk_value(path, cptr, val, ctx.child(key=k, in_workflow=k not in DATA_KEYED),
                                depth=depth + 1)
            return
        if isinstance(v, dict):
            pairs = getattr(v, "pairs", None) or list(v.items())
            for idx, (k, val) in enumerate(pairs):
                cptr = "%s/%s" % (ptr, self.disp_key(k, idx))
                if cptr in wf_ptrs or any(w.startswith(cptr + "/") for w in wf_ptrs):
                    self.walk_doc_outside_nodes(path, val, cptr, wf_ptrs, depth + 1)
                else:
                    self.walk_value(path, cptr, val, Ctx(key=k), depth=depth + 1)
        elif isinstance(v, list):
            if not any(w.startswith(ptr + "/") for w in wf_ptrs):
                self.walk_value(path, ptr, v, Ctx(), depth=depth)
                return
            for i, item in enumerate(v):
                self.walk_doc_outside_nodes(path, item, "%s/%d" % (ptr, i), wf_ptrs, depth + 1)
        else:
            self.walk_value(path, ptr, v, Ctx(), depth=depth)

    def scan_text(self, path, text, count=True):
        if count:
            self.stats["text_files"] += 1
        ctx = Ctx(code=True)
        try:
            for n, line in enumerate(text.splitlines(), 1):
                p = "#L%d" % n

                def rep(rid, reason, p=p, line=line):
                    self.add(path, p, rid, reason, value=line, vclass="line, %d chars" % len(line))
                self.scan_string(path, p, line, ctx, rep)
                for m in TEXT_KV_RX.finditer(line):
                    key, val = m.group(1), m.group(2)
                    if secret_key_group(key) and not is_placeholder(val) and \
                            not re.match(r"^(?:\$\{?|\{\{|=\{\{|<)", val):
                        rid = "SC-KEY-LITERAL-A" if secret_key_group(key) == "direct" and len(val) >= 12 \
                            else "SC-KEY-LITERAL"
                        rep(rid, "secret-named key with a literal value")
                        break
        except LimitExceeded:
            self.add(path, "", "SC-LIMIT", "more than 100000 strings", vclass="")

    def scan_path_arg(self, arg):
        if os.path.isdir(arg):
            for root, dirs, files in os.walk(arg):
                dirs[:] = sorted(d for d in dirs if d != ".git")
                for f in sorted(files):
                    fp = os.path.join(root, f)
                    if f.lower().endswith(".json"):
                        self.scan_file(fp, json_candidate=True)
                    elif f.lower().endswith(DIR_TEXT_SUFFIXES):
                        self.scan_file(fp, json_candidate=False)
                    else:
                        self.stats["not_scanned_non_json"] += 1
            return
        self.scan_file(arg, json_candidate=arg.lower().endswith(".json"))

    def scan_file(self, fp, json_candidate):
        disp = os.path.normpath(fp)
        try:
            with open(fp, "rb") as fh:
                raw = fh.read(MAX_BYTES + 1)
        except OSError:
            self.stats["files_skipped"] += 1
            self.add(disp, "", "SC-FILE-BIN", "file could not be read", vclass="file")
            return
        self.scan_bytes(disp, raw, json_candidate)

    # ---- allow-list and result ----------------------------------------
    def apply_allow(self):
        for f in self.findings:
            if not RULES[f.rule][1]:
                continue
            for ent in self.cfg.entries:
                e = ent["e"]
                if ent["expired"]:
                    continue
                if e["path"] != f.path.replace("\\", "/") or e["pointer"] != f.pointer:
                    continue
                if e["rule"] != f.public_rule:
                    continue
                if f.value is NOVALUE or fingerprint(e["salt"], f.value) != e["fingerprint"]:
                    continue
                f.allowed_by = ent["index"]
                ent["used"] += 1
                break
        for ent in self.cfg.entries:
            e = ent["e"]
            if ent["expired"]:
                self.add(e["path"], e["pointer"], "SC-ALLOW-STALE",
                         "allow-list entry %d is past its expiry date" % ent["index"], vclass="")
            elif ent["used"] == 0 and e["path"] in self.scanned_paths:
                self.add(e["path"], e["pointer"], "SC-ALLOW-STALE",
                         "allow-list entry %d matched nothing (stale)" % ent["index"], vclass="")

    def dedupe(self):
        seen = set()
        out = []
        for f in self.findings:
            k = (f.path, f.pointer, f.rule, f.line)
            if k in seen:
                continue
            seen.add(k)
            out.append(f)
        self.findings = out


def ruleset_hash():
    try:
        with open(os.path.abspath(__file__), "rb") as fh:
            return hashlib.sha256(fh.read()).hexdigest()[:12]
    except OSError:
        return "unknown"


def staged_files():
    proc = subprocess.run(["git", "diff", "--cached", "--name-only", "--diff-filter=ACMRT", "-z"],
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    if proc.returncode != 0:
        return None
    return [p for p in proc.stdout.decode("utf-8", "surrogateescape").split("\0") if p]


def read_staged(path):
    proc = subprocess.run(["git", "show", ":" + path], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    if proc.returncode != 0:
        return None
    return proc.stdout


def resolve_pointer(doc, pointer):
    cur = doc
    if pointer in ("", "/"):
        return True, cur
    for seg in pointer.split("/")[1:]:
        seg = seg.replace("~1", "/").replace("~0", "~")
        m = re.fullmatch(r"<key#(\d+)>", seg)
        if isinstance(cur, dict):
            pairs = getattr(cur, "pairs", None) or list(cur.items())
            if m:
                i = int(m.group(1))
                if i >= len(pairs):
                    return False, None
                cur = pairs[i][1]
            elif seg in cur:
                cur = cur[seg]
            else:
                return False, None
        elif isinstance(cur, list) and seg.isdigit() and int(seg) < len(cur):
            cur = cur[int(seg)]
        else:
            return False, None
    return True, cur


def cmd_fingerprint(path, pointer, cfg):
    sc = Scanner(cfg)
    sc.scan_file(path, json_candidate=path.lower().endswith(".json"))
    disp = os.path.normpath(path)
    if any(f.tier == "E" for f in sc.findings):
        print("ERROR %s rule=SC-PARSE severity=error reason=\"file cannot be examined; no fingerprint\"" % disp)
        return 2
    for f in sc.findings:
        if f.tier == "A" and (f.pointer == pointer or f.pointer.startswith(pointer + "/") or f.pointer == ""):
            print("ERROR %s %s rule=%s tier=A severity=error reason=\"tier A finding at this location; "
                  "it cannot be allow-listed\"" % (disp, pointer, f.public_rule))
            return 2
    with open(path, "rb") as fh:
        raw = fh.read()
    if pointer == "":
        value = hashlib.sha256(raw).hexdigest()
    elif re.fullmatch(r"#L\d+", pointer):
        lines = raw.decode("utf-8-sig", "replace").splitlines()
        n = int(pointer[2:])
        if not 1 <= n <= len(lines):
            print("ERROR %s %s severity=error reason=\"line does not exist\"" % (disp, pointer))
            return 2
        value = lines[n - 1]
    else:
        try:
            doc = strict_loads(raw.decode("utf-8-sig"))
        except (ValueError, UnicodeDecodeError):
            print("ERROR %s rule=SC-PARSE severity=error reason=\"not JSON\"" % disp)
            return 2
        ok, value = resolve_pointer(doc, pointer)
        if not ok:
            print("ERROR %s %s severity=error reason=\"pointer does not resolve\"" % (disp, pointer))
            return 2
    salt = secrets.token_hex(8)
    entry = {"path": disp.replace("\\", "/"), "pointer": pointer, "rule": "<rule id>",
             "salt": salt, "fingerprint": fingerprint(salt, value),
             "reason": "<why this is not a secret, 20+ characters>", "card": "<card id>"}
    print(json.dumps(entry, indent=2))
    return 0


def list_rules():
    for rid in sorted(RULES):
        tier, allow, desc = RULES[rid]
        print("%-18s tier=%s allow-listable=%s  %s" % (
            rid[:-2] if rid.endswith(("-A", "-B")) else rid, tier, "yes" if allow else "no", desc))


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="check_workflow_json.py",
        description="Pre-commit scanner for n8n workflow JSON. Never prints a value.")
    ap.add_argument("paths", nargs="*", help="files or directories")
    ap.add_argument("--allow-file", metavar="SPEC", help="allow-list path, or git:<rev>:<path>")
    ap.add_argument("--staged", action="store_true", help="scan every file staged in git")
    ap.add_argument("--fingerprint", nargs=2, metavar=("FILE", "POINTER"),
                    help="print salt and fingerprint for one location (no value)")
    ap.add_argument("--list-rules", action="store_true", help="print the rule table")
    try:
        args = ap.parse_args(argv)
    except SystemExit as exc:
        return 2 if exc.code else 0
    if args.list_rules:
        list_rules()
        return 0
    try:
        cfg = load_allow(args.allow_file)
    except AllowListError as exc:
        print("ERROR %s rule=SC-ALLOW-INVALID severity=error reason=\"%s\"" % (
            "allow-list", str(exc).replace('"', "'")))
        print(summary_line(Scanner(Config()), 2))
        return 2
    if args.fingerprint:
        return cmd_fingerprint(args.fingerprint[0], args.fingerprint[1], cfg)
    if args.staged == bool(args.paths):
        print("ERROR usage severity=error reason=\"give paths, or --staged without paths\"", file=sys.stderr)
        return 2
    sc = Scanner(cfg)
    if args.staged:
        files = staged_files()
        if files is None:
            print("ERROR git severity=error reason=\"not a git repository or git failed\"")
            print(summary_line(sc, 2))
            return 2
        for p in files:
            raw = read_staged(p)
            if raw is None:
                sc.stats["files_skipped"] += 1
                sc.add(p, "", "SC-FILE-BIN", "staged content could not be read", vclass="file")
                continue
            sc.scan_bytes(p, raw[:MAX_BYTES + 1] if len(raw) > MAX_BYTES else raw,
                          json_candidate=p.lower().endswith(".json"))
    else:
        for p in args.paths:
            if not os.path.exists(p):
                sc.stats["files_skipped"] += 1
                sc.add(os.path.normpath(p), "", "SC-FILE-BIN", "path does not exist or cannot be read",
                       vclass="file")
                continue
            sc.scan_path_arg(p)
    sc.dedupe()
    sc.apply_allow()
    code = 0
    for f in sc.findings:
        if f.allowed_by is not None:
            continue
        if f.tier == "E":
            code = 2
        elif f.tier in ("A", "B") and code == 0:
            code = 1
    order = {"E": 0, "A": 1, "B": 2, "C": 3}
    for f in sorted(sc.findings, key=lambda x: (x.path, order[x.tier] if x.allowed_by is None else 4,
                                                x.pointer, x.rule)):
        print(f.render())
    print(summary_line(sc, code))
    return code


def summary_line(sc, code):
    live = [f for f in sc.findings if f.allowed_by is None]
    count = lambda t: sum(1 for f in live if f.tier == t)  # noqa: E731
    used = sum(1 for e in sc.cfg.entries if e["used"])
    s = sc.stats
    return ("check_workflow_json %s ruleset=%s exit=%d files_examined=%d files_skipped=%d "
            "workflows=%d other_json=%d text_files=%d not_scanned_non_json=%d nodes=%d "
            "strings=%d decoded_layers=%d findings_A=%d findings_B=%d errors=%d advisories=%d "
            "allowed=%d allow_entries_used=%d/%d note=\"regex and structure rules only, not a "
            "JavaScript parser; clean means no rule matched\"" % (
                VERSION, ruleset_hash(), code, s["files_examined"], s["files_skipped"],
                s["workflows"], s["other_json"], s["text_files"], s["not_scanned_non_json"],
                s["nodes"], s["strings"], s["decoded_layers"], count("A"), count("B"),
                count("E"), count("C"), sum(1 for f in sc.findings if f.allowed_by is not None),
                used, len(sc.cfg.entries)))


if __name__ == "__main__":
    try:
        rc = main()
    except KeyboardInterrupt:
        rc = 2
    except Exception as exc:  # fail closed, never echo the message (it may quote input)
        print("ERROR internal severity=error reason=\"%s\"" % type(exc).__name__)
        rc = 2
    sys.exit(rc)
