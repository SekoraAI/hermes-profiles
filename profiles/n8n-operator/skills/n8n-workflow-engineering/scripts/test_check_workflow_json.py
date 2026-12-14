#!/usr/bin/env python3
"""Tests for check_workflow_json.py. Standard library only (unittest).

Run from anywhere (DeprecationWarning is an error, so a call the next Python
version removes fails here first; every scanner subprocess below, the
pre-commit hook's included, runs under the same setting):
    python3 -W error::DeprecationWarning test_check_workflow_json.py -v

Every token-shaped value is assembled at run time from fragments and random
characters (spec A8.3 "Fixtures"), so this file holds no literal that another
secret scanner would flag. All values are fake.
"""

import base64
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCANNER = os.path.join(HERE, "check_workflow_json.py")
HOOK = os.path.join(os.path.dirname(HERE), "templates", "pre-commit")
HAS_GIT = shutil.which("git") is not None

_rng = random.Random(20261210)
ALNUM = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
UPPER_NUM = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
HEX = "0123456789abcdef"


def rnd(n, alphabet=ALNUM):
    return "".join(_rng.choice(alphabet) for _ in range(n))


def b64(text):
    return base64.b64encode(text.encode()).decode()


def b64url(text):
    return base64.urlsafe_b64encode(text.encode()).decode().rstrip("=")


# Fake tokens, built from fragments so the file has no token-shaped literal.
def fake_github():
    return "gh" + "p_" + rnd(36)


def fake_gitlab():
    return "gl" + "pat-" + rnd(24)


def fake_aws_id():
    return "AK" + "IA" + rnd(16, UPPER_NUM)


def fake_google():
    return "AI" + "za" + rnd(35)


def fake_slack():
    return "xo" + "xb-" + rnd(12, "0123456789") + "-" + rnd(24)


def fake_anthropic():
    return "sk" + "-ant-" + rnd(32)


def fake_stripe():
    return "sk" + "_live_" + rnd(24)


def fake_sendgrid():
    return "S" + "G." + rnd(22) + "." + rnd(43)


def fake_npm():
    return "np" + "m_" + rnd(36)


def fake_jwt():
    head = b64url(json.dumps({"alg": "HS256", "typ": "JWT"}))
    body = b64url(json.dumps({"sub": "fake-" + rnd(8), "iss": "fake-issuer"}))
    return head + "." + body + "." + rnd(32)


def fake_pem():
    return "-----BEGIN " + "RSA PRIVATE KEY-----\n" + rnd(64) + "\n-----END " + "RSA PRIVATE KEY-----"


def fake_n8nenc():
    return "U2FsdGVk" + "X1" + rnd(40)


def fake_email():
    return "person." + rnd(5).lower() + "@" + "corp-" + "fake.co"


def fake_uuid():
    h = rnd(32, HEX)
    return "%s-%s-4%s-a%s-%s" % (h[:8], h[8:12], h[13:16], h[17:20], h[20:32])


def node(name, ntype, params=None, **extra):
    n = {"parameters": params if params is not None else {},
         "id": fake_uuid(), "name": name, "type": ntype, "typeVersion": 1,
         "position": [0, 0]}
    n.update(extra)
    return n


def clean_workflow():
    return {
        "name": "Lead intake to CRM",
        "nodes": [
            node("Lead webhook", "n8n-nodes-base.webhook",
                 {"httpMethod": "POST", "path": "lead-intake", "authentication": "headerAuth",
                  "options": {}},
                 credentials={"httpHeaderAuth": {"id": "abc123XYZ", "name": "Lead intake header auth"}}),
            node("Send to CRM", "n8n-nodes-base.httpRequest",
                 {"method": "POST", "url": "https://api.example.com/v2/leads",
                  "authentication": "predefinedCredentialType",
                  "nodeCredentialType": "httpHeaderAuth", "sendHeaders": True,
                  "headerParameters": {"parameters": [
                      {"name": "Authorization", "value": "=Bearer {{ $json.session }}"},
                      {"name": "X-Request-Source", "value": "n8n"}]},
                  "jsonBody": '={\n  "contact": "{{ $json.contact }}"\n}',
                  "options": {}},
                 credentials={"httpHeaderAuth": {"id": "def456UVW", "name": "CRM API header"}}),
            node("Shape result", "n8n-nodes-base.code",
                 {"jsCode": "const out = [];\nfor (const item of $input.all()) {\n"
                            "  out.push({json: {ok: true}});\n}\nreturn out;"}),
        ],
        "connections": {
            "Lead webhook": {"main": [[{"node": "Send to CRM", "type": "main", "index": 0}]]},
            "Send to CRM": {"main": [[{"node": "Shape result", "type": "main", "index": 0}]]},
        },
        "settings": {"executionOrder": "v1", "errorWorkflow": "DEFAULT"},
        "tags": [],
    }


def http_node(params, auth="predefinedCredentialType"):
    p = {"method": "GET", "url": "https://api.example.com/v1/items", "authentication": auth}
    p.update(params)
    return node("Call API", "n8n-nodes-base.httpRequest", p,
                credentials={"httpHeaderAuth": {"id": "abc123XYZ", "name": "API header"}})


def with_param_value(value, key="note"):
    """Clean workflow whose Set node carries one parameter value."""
    wf = clean_workflow()
    wf["nodes"].append(node("Set fields", "n8n-nodes-base.set", {key: value}))
    return wf


class ScannerCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="cwj-test-")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write(self, rel, content):
        path = os.path.join(self.tmp, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        mode = "wb" if isinstance(content, bytes) else "w"
        with open(path, mode) as fh:
            if isinstance(content, (dict, list)):
                json.dump(content, fh, indent=2)
            else:
                fh.write(content)
        return path

    def run_scanner(self, *args, cwd=None):
        proc = subprocess.run([sys.executable, "-W", "error::DeprecationWarning", SCANNER] + list(args),
                              cwd=cwd or self.tmp,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              universal_newlines=True)
        return proc.returncode, proc.stdout, proc.stderr

    def scan_obj(self, obj, name="wf.json", *extra):
        path = self.write(name, obj)
        return self.run_scanner(path, *extra)

    def rules_in(self, out):
        rules = []
        for line in out.splitlines():
            for part in line.split():
                if part.startswith("rule="):
                    rules.append(part[5:])
        return rules

    def assert_rule(self, out, rule, tier=None, label=None):
        lines = [ln for ln in out.splitlines() if (" rule=%s " % rule) in ln]
        self.assertTrue(lines, "rule %s not reported in:\n%s" % (rule, out))
        if tier:
            self.assertTrue(any(" tier=%s " % tier in ln for ln in lines), out)
        if label:
            self.assertTrue(any(ln.startswith(label + " ") for ln in lines), out)

    def assert_no_rule(self, out, rule):
        self.assertNotIn(" rule=%s " % rule, out)

    def assert_no_leak(self, text, *values):
        for v in values:
            for i in range(0, len(v) - 5):
                chunk = v[i:i + 6]
                self.assertNotIn(chunk, text, "a 6-character piece of a planted value was printed")

    def make_entry(self, wf_path, pointer, rule, cwd):
        code, out, _ = self.run_scanner("--fingerprint", wf_path, pointer, cwd=cwd)
        self.assertEqual(code, 0, out)
        entry = json.loads(out)
        entry["rule"] = rule
        entry["reason"] = "Readable test route generated for the unit test, not a secret"
        entry["card"] = "t_test"
        return entry

    def summary(self, out):
        last = out.strip().splitlines()[-1]
        self.assertTrue(last.startswith("check_workflow_json "), last)
        fields = {}
        for part in last.split():
            if "=" in part:
                k, v = part.split("=", 1)
                fields[k] = v
        return fields


class TestCleanAndBasics(ScannerCase):
    def test_clean_workflow_passes(self):
        code, out, err = self.scan_obj(clean_workflow())
        self.assertEqual(code, 0, out)
        self.assertEqual(out.strip().count("\n"), 0, out)
        s = self.summary(out)
        self.assertEqual(s["exit"], "0")
        self.assertEqual(s["files_skipped"], "0")
        self.assertEqual(s["workflows"], "1")
        self.assertEqual(s["nodes"], "3")
        self.assertNotIn("no secrets found", out.lower())
        self.assertEqual(err, "")

    def test_export_array_of_workflows(self):
        wf2 = clean_workflow()
        wf2["nodes"][2]["parameters"]["jsCode"] = "const k = '" + fake_github() + "';"
        code, out, _ = self.scan_obj([clean_workflow(), wf2])
        self.assertEqual(code, 1)
        self.assert_rule(out, "SC-TOK-GITHUB", "A")
        self.assertIn("/1/nodes/2/parameters/jsCode", out)
        self.assertEqual(self.summary(out)["workflows"], "2")

    def test_list_rules_and_usage(self):
        code, out, _ = self.run_scanner("--list-rules")
        self.assertEqual(code, 0)
        self.assertIn("SC-PIN ", out)
        code, _, _ = self.run_scanner()
        self.assertEqual(code, 2)
        code, _, _ = self.run_scanner("--bogus-flag")
        self.assertEqual(code, 2)

    def test_missing_path_is_exit_2(self):
        code, out, _ = self.run_scanner(os.path.join(self.tmp, "nope.json"))
        self.assertEqual(code, 2)
        self.assertEqual(self.summary(out)["files_skipped"], "1")


class TestPinData(ScannerCase):
    """CEO decision against spec A3.1: absent, null and {} pass; non-empty fails."""

    def test_absent(self):
        code, out, _ = self.scan_obj(clean_workflow())
        self.assertEqual(code, 0, out)

    def test_null(self):
        wf = clean_workflow()
        wf["pinData"] = None
        code, out, _ = self.scan_obj(wf)
        self.assertEqual(code, 0, out)
        self.assert_no_rule(out, "SC-STRUCT-TOP")

    def test_empty_object(self):
        wf = clean_workflow()
        wf["pinData"] = {}
        code, out, _ = self.scan_obj(wf)
        self.assertEqual(code, 0, out)
        self.assert_no_rule(out, "SC-STRUCT-TOP")
        self.assert_no_rule(out, "SC-PIN")

    def test_non_empty(self):
        wf = clean_workflow()
        wf["pinData"] = {"Lead webhook": [{"json": {"lead": "fake row"}}]}
        code, out, _ = self.scan_obj(wf)
        self.assertEqual(code, 1)
        self.assert_rule(out, "SC-PIN", "A")

    def test_non_empty_nested_and_mocked(self):
        wf = with_param_value({"sampleData": [{"a": 1}]}, key="options")
        code, out, _ = self.scan_obj(wf)
        self.assertEqual(code, 1)
        self.assert_rule(out, "SC-PIN", "A")


class TestStructuralRules(ScannerCase):
    def test_dupkey(self):
        wf = json.dumps(clean_workflow())
        wf = wf.replace('"options": {}', '"options": {"token": "x", "token": "y"}', 1)
        path = self.write("dup.json", wf)
        code, out, _ = self.run_scanner(path)
        self.assertEqual(code, 1)
        self.assert_rule(out, "SC-STRUCT-DUPKEY", "A")

    def test_struct_top(self):
        wf = clean_workflow()
        wf["createdAt"] = "2026-01-01T00:00:00.000Z"
        code, out, _ = self.scan_obj(wf)
        self.assertEqual(code, 1)
        self.assert_rule(out, "SC-STRUCT-TOP", "B")
        self.assertIn("key=createdAt", out)

    def test_struct_node(self):
        wf = clean_workflow()
        wf["nodes"][0]["extendsCredential"] = "x"
        code, out, _ = self.scan_obj(wf)
        self.assertEqual(code, 1)
        self.assert_rule(out, "SC-STRUCT-NODE", "B")

    def test_static(self):
        wf = clean_workflow()
        wf["staticData"] = {"node:Lead webhook": {"cursor": 1}}
        code, out, _ = self.scan_obj(wf)
        self.assertEqual(code, 1)
        self.assert_rule(out, "SC-STATIC", "A")

    def test_execution_export(self):
        execution = {"id": "12", "finished": True, "startedAt": "2026-01-01T00:00:00Z",
                     "data": {"resultData": {"runData": {}}}}
        code, out, _ = self.scan_obj(execution, "execution.json")
        self.assertEqual(code, 1)
        self.assert_rule(out, "SC-PIN-EXEC", "A")

    def test_instance_meta(self):
        wf = clean_workflow()
        wf["meta"] = {"instanceId": rnd(64, HEX)}
        code, out, _ = self.scan_obj(wf)
        self.assertEqual(code, 1)
        self.assert_rule(out, "SC-INST-META", "A")

    def test_instance_fields(self):
        wf = clean_workflow()
        wf["homeProject"] = {"id": "p1", "name": "Personal"}
        code, out, _ = self.scan_obj(wf)
        self.assertEqual(code, 1)
        self.assert_rule(out, "SC-INST-FIELDS", "A")

    def test_instance_fields_not_on_connection_names(self):
        wf = clean_workflow()
        wf["nodes"][2]["name"] = "Send email summary"
        wf["connections"]["Send to CRM"]["main"][0][0]["node"] = "Send email summary"
        wf["connections"]["Send email summary"] = {"main": [[]]}
        code, out, _ = self.scan_obj(wf)
        self.assertEqual(code, 0, out)

    def test_error_workflow_id(self):
        wf = clean_workflow()
        wf["settings"]["errorWorkflow"] = "Xk29fA0b1c2D"
        code, out, _ = self.scan_obj(wf)
        self.assertEqual(code, 1)
        self.assert_rule(out, "SC-INST-ERRWF", "B")

    def test_instance_host(self):
        wf = with_param_value("http://192.168.10.20:5678/api/v1/workflows", key="url")
        code, out, _ = self.scan_obj(wf)
        self.assertEqual(code, 1)
        self.assert_rule(out, "SC-INST-HOST", "B")

    def test_cred_shape(self):
        wf = clean_workflow()
        wf["nodes"][0]["credentials"]["httpHeaderAuth"]["accessToken"] = "fake-" + rnd(20)
        code, out, _ = self.scan_obj(wf)
        self.assertEqual(code, 1)
        self.assert_rule(out, "SC-CRED-SHAPE", "A")

    def test_cred_shape_bad_id(self):
        wf = clean_workflow()
        wf["nodes"][0]["credentials"]["httpHeaderAuth"]["id"] = None
        code, out, _ = self.scan_obj(wf)
        self.assertEqual(code, 1)
        self.assert_rule(out, "SC-CRED-SHAPE", "B")

    def test_cred_export(self):
        export = [{"id": "1", "name": "API header", "type": "httpHeaderAuth", "data": fake_n8nenc()}]
        code, out, _ = self.scan_obj(export, "creds-backup.json")
        self.assertEqual(code, 1)
        self.assert_rule(out, "SC-CRED-EXPORT", "A")
        self.assert_rule(out, "SC-TOK-N8NENC", "A")

    def test_cred_name(self):
        wf = clean_workflow()
        wf["nodes"][0]["credentials"]["httpHeaderAuth"]["name"] = "Header for https://intranet.corp-fake.co"
        code, out, _ = self.scan_obj(wf)
        self.assertEqual(code, 1)
        self.assert_rule(out, "SC-CRED-NAME", "B")

    def test_cred_inline(self):
        wf = clean_workflow()
        wf["nodes"].append(http_node({"sendHeaders": True, "headerParameters": {"parameters": [
            {"name": "x-API-KEY", "value": "fake" + rnd(20)}]}}, auth="none"))
        code, out, _ = self.scan_obj(wf)
        self.assertEqual(code, 1)
        self.assert_rule(out, "SC-CRED-INLINE", "A")
        self.assert_rule(out, "SC-KEY-LITERAL")

    def test_hook_path_uuid_and_random(self):
        wf = clean_workflow()
        wf["nodes"][0]["parameters"]["path"] = fake_uuid()
        code, out, _ = self.scan_obj(wf)
        self.assertEqual(code, 1)
        self.assert_rule(out, "SC-HOOK-PATH", "B")
        wf["nodes"][0]["parameters"]["path"] = "intake/" + rnd(20)
        code, out, _ = self.scan_obj(wf)
        self.assert_rule(out, "SC-HOOK-PATH", "B")

    def test_hook_webhook_id(self):
        wf = clean_workflow()
        wf["nodes"][0]["webhookId"] = fake_uuid()
        code, out, _ = self.scan_obj(wf)
        self.assertEqual(code, 1)
        self.assert_rule(out, "SC-HOOK-PATH")
        self.assertIn("/nodes/0/webhookId", out)

    def test_hook_auth_is_advisory(self):
        wf = clean_workflow()
        wf["nodes"][0]["parameters"]["authentication"] = "none"
        code, out, _ = self.scan_obj(wf)
        self.assertEqual(code, 0, out)
        self.assert_rule(out, "SC-HOOK-AUTH", "C", label="WARNING")
        self.assertEqual(self.summary(out)["advisories"], "1")

    def test_hook_url(self):
        wf = with_param_value("https://automation.corp-fake.co/webhook/" + fake_uuid(), key="url")
        code, out, _ = self.scan_obj(wf)
        self.assertEqual(code, 1)
        self.assert_rule(out, "SC-HOOK-URL", "B")

    def test_hook_third_party(self):
        url = "https://hooks.slack" + ".com/services/T" + rnd(8, UPPER_NUM) + "/B" + rnd(8, UPPER_NUM) + "/" + rnd(24)
        wf = with_param_value(url, key="url")
        code, out, _ = self.scan_obj(wf)
        self.assertEqual(code, 1)
        self.assert_rule(out, "SC-HOOK-3P", "A")
        self.assert_no_leak(out, url[30:])

    def test_hook_third_party_shared_link(self):
        wf = with_param_value("https://drive.google" + ".com/file/d/" + rnd(20) + "/view?usp=sharing")
        code, out, _ = self.scan_obj(wf)
        self.assertEqual(code, 1)
        self.assert_rule(out, "SC-HOOK-3P", "B")

    def test_http_request_without_auth_is_advisory(self):
        wf = clean_workflow()
        wf["nodes"].append(http_node({}, auth="none"))
        code, out, _ = self.scan_obj(wf)
        self.assertEqual(code, 0, out)
        self.assert_rule(out, "SC-ADV-NOAUTH", "C", label="WARNING")


class TestSecretContent(ScannerCase):
    def check(self, value, rule, tier="A", key="note", expect_code=1, secret=None):
        wf = with_param_value(value, key=key)
        code, out, err = self.scan_obj(wf)
        self.assertEqual(code, expect_code, out)
        self.assert_rule(out, rule, tier)
        secret = value if secret is None else secret
        self.assert_no_leak(out + err, secret if len(secret) < 200 else secret[:200])
        return out

    def test_key_literal(self):
        self.check("fake" + rnd(7), "SC-KEY-LITERAL", "B", key="password")

    def test_key_literal_long_direct_is_tier_a(self):
        self.check("fake" + rnd(20), "SC-KEY-LITERAL", "A", key="clientSecret")

    def test_key_literal_placeholders_and_references_pass(self):
        for value in ("", "<your password>", "YOUR_API_KEY", "CHANGEME", "={{ $env.CRM_TOKEN }}",
                      "={{ $credentials.apiKey }}", "=Bearer {{ $json.session }}"):
            code, out, _ = self.scan_obj(with_param_value(value, key="apiKey"))
            self.assertEqual(code, 0, (value, out))

    def test_key_name_only_words(self):
        for key in ("tokenizer", "keyboard", "monkey", "maxTokens"):
            code, out, _ = self.scan_obj(with_param_value("plain value", key=key))
            self.assertEqual(code, 0, (key, out))

    def test_placeholder_with_real_suffix(self):
        self.check("<token>" + fake_anthropic(), "SC-TOK-AI", key="apiKey")

    def test_auth_bearer(self):
        secret = rnd(30)
        self.check("Bearer " + secret, "SC-AUTH-BEARER", secret=secret)

    def test_auth_bearer_prose_passes(self):
        code, out, _ = self.scan_obj(with_param_value("Use Bearer authentication here", key="note"))
        self.assertEqual(code, 0, out)

    def test_auth_basic(self):
        encoded = b64("fakeuser:pw")
        self.check("Basic " + encoded, "SC-AUTH-BASIC", secret=encoded)

    def test_auth_digest(self):
        secret = rnd(32, HEX)
        self.check('Digest username="fake", response="' + secret + '"', "SC-AUTH-DIGEST", secret=secret)

    def test_url_userinfo(self):
        self.check("postgres://dbuser:" + rnd(14) + "@db.example.com:5432/app", "SC-URL-USERINFO")

    def test_url_tokenuser(self):
        self.check("https://" + rnd(24) + "@git.example.com/org/repo.git", "SC-URL-TOKENUSER")

    def test_url_query(self):
        self.check("https://api.example.com/v1/x?access_token=" + rnd(10, "abcdefghij"), "SC-URL-QUERY", "B")

    def test_url_cmd(self):
        wf = clean_workflow()
        cmd = "curl -u admin:" + rnd(12) + " https://api.example.com/v1/x"
        wf["nodes"].append(node("Run curl", "n8n-nodes-base.executeCommand", {"command": cmd}))
        code, out, _ = self.scan_obj(wf)
        self.assertEqual(code, 1)
        self.assert_rule(out, "SC-URL-CMD", "B")
        self.assert_rule(out, "SC-ADV-EXEC", "C")

    def test_token_formats(self):
        cases = [
            (fake_gitlab(), "SC-TOK-GITLAB"), (fake_github(), "SC-TOK-GITHUB"),
            (fake_aws_id(), "SC-TOK-AWS"), (fake_google(), "SC-TOK-GOOGLE"),
            (fake_slack(), "SC-TOK-SLACK"), (fake_anthropic(), "SC-TOK-AI"),
            (fake_stripe(), "SC-TOK-PAY"), (fake_sendgrid(), "SC-TOK-MAIL"),
            (fake_npm(), "SC-TOK-SAAS"), (fake_jwt(), "SC-TOK-JWT"),
            (fake_pem(), "SC-TOK-PEM"), (fake_n8nenc(), "SC-TOK-N8NENC"),
        ]
        for value, rule in cases:
            with self.subTest(rule=rule):
                self.check(value, rule, "A")

    def test_aws_secret_under_key_name(self):
        self.check(rnd(40), "SC-TOK-AWS", key="awsSecretAccessKey")

    def test_service_account(self):
        wf = with_param_value({"type": "service_account", "private_key": "fake"}, key="options")
        code, out, _ = self.scan_obj(wf)
        self.assertEqual(code, 1)
        self.assert_rule(out, "SC-TOK-GOOGLE", "A")

    def test_code_decode_and_env(self):
        wf = clean_workflow()
        wf["nodes"][2]["parameters"]["jsCode"] = (
            "const k = atob('" + b64("fake") + "');\nreturn [{json: {e: process.env}}];")
        code, out, _ = self.scan_obj(wf)
        self.assertEqual(code, 1)
        self.assert_rule(out, "SC-CODE-DECODE", "B")
        self.assert_rule(out, "SC-CODE-ENV", "B")

    def test_entropy(self):
        self.check(rnd(44), "SC-ENT", "B", key="documentId")

    def test_entropy_skips_id_keys(self):
        wf = clean_workflow()
        wf["versionId"] = rnd(44)
        code, out, _ = self.scan_obj(wf)
        self.assertEqual(code, 0, out)

    def test_pii_email(self):
        self.check("Send to " + fake_email(), "SC-PII-EMAIL", "B")

    def test_pii_email_example_domain_passes(self):
        code, out, _ = self.scan_obj(with_param_value("ops@example.com"))
        self.assertEqual(code, 0, out)

    def test_pii_phone(self):
        self.check("Call +44 20 7946 0" + rnd(3, "123456789"), "SC-PII-PHONE", "B")

    def test_pii_blob(self):
        self.check("data:image/png;base64," + rnd(40), "SC-PII-BLOB", "B")

    def test_pii_names_deny_list(self):
        allow = self.write("allow.json", {"version": 1, "entries": [], "deny_names": ["Zorblax Ltd"]})
        wf = with_param_value("Report for zorblax ltd team")
        path = self.write("wf.json", wf)
        code, out, _ = self.run_scanner(path, "--allow-file", allow)
        self.assertEqual(code, 1)
        self.assert_rule(out, "SC-PII-NAMES", "B")
        self.assertNotIn("orblax", out.lower())

    def test_advisories(self):
        wf = clean_workflow()
        wf["nodes"][1]["parameters"]["options"] = {"allowUnauthorizedCerts": True}
        wf["nodes"][1]["parameters"]["url"] = "={{ $json.target }}"
        wf["nodes"][2]["parameters"]["jsCode"] = "const cp = require('child_process');\nreturn [];"
        code, out, _ = self.scan_obj(wf)
        self.assertEqual(code, 0, out)
        for rule in ("SC-ADV-TLS", "SC-ADV-SSRF", "SC-ADV-CODE"):
            self.assert_rule(out, rule, "C", label="WARNING")


class TestEvasion(ScannerCase):
    """Spec A11 cases."""

    def test_json_escape_in_token(self):
        tok = fake_anthropic()
        raw = json.dumps(with_param_value("TOKENHERE")).replace(
            "TOKENHERE", "\\u0073\\u006b" + tok[2:])
        path = self.write("esc.json", raw)
        code, out, _ = self.run_scanner(path)
        self.assertEqual(code, 1)
        self.assert_rule(out, "SC-TOK-AI", "A")

    def test_base64_and_double_base64(self):
        tok = fake_github()
        for value in (b64(tok), b64(b64(tok))):
            code, out, _ = self.scan_obj(with_param_value(value))
            self.assertEqual(code, 1)
            self.assert_rule(out, "SC-TOK-GITHUB", "A")
            self.assertIn("decoded base64 layer", out)
            self.assert_no_leak(out, tok, value)

    def test_concatenation_in_expression_and_code(self):
        tok = fake_github()
        expr = "={{ '" + tok[:8] + "' + '" + tok[8:20] + "' + '" + tok[20:] + "' }}"
        code, out, _ = self.scan_obj(with_param_value(expr))
        self.assertEqual(code, 1)
        self.assert_rule(out, "SC-TOK-GITHUB", "A")
        self.assert_rule(out, "SC-CODE-DECODE", "B")
        wf = clean_workflow()
        wf["nodes"][2]["parameters"]["jsCode"] = "const t = \"" + tok[:10] + "\" + \"" + tok[10:] + "\";"
        code, out, _ = self.scan_obj(wf)
        self.assertEqual(code, 1)
        self.assert_rule(out, "SC-TOK-GITHUB", "A")

    def test_token_in_json_body(self):
        body = json.dumps({"auth": {"api_key": "fake" + rnd(20)}})
        code, out, _ = self.scan_obj(with_param_value(body, key="jsonBody"))
        self.assertEqual(code, 1)
        self.assert_rule(out, "SC-KEY-LITERAL")
        self.assertIn("decoded json layer", out)

    def test_url_encoded(self):
        tok = fake_slack()
        value = "https://api.example.com/x?state=" + tok.replace("-", "%2D")
        code, out, _ = self.scan_obj(with_param_value(value))
        self.assertEqual(code, 1)
        self.assert_rule(out, "SC-TOK-SLACK", "A")

    def test_secret_in_key(self):
        tok = fake_github()
        code, out, _ = self.scan_obj(with_param_value({tok: "x"}, key="options"))
        self.assertEqual(code, 1)
        self.assert_rule(out, "SC-TOK-GITHUB", "A")
        self.assertIn("<key#0>", out)
        self.assert_no_leak(out, tok)

    def test_secrets_in_names_notes_tags_credential_names(self):
        tok = fake_github()
        variants = []
        wf = clean_workflow()
        wf["nodes"][0]["notes"] = "see " + tok
        variants.append(wf)
        wf = clean_workflow()
        wf["nodes"][2]["name"] = "Shape " + tok
        wf["connections"]["Send to CRM"]["main"][0][0]["node"] = "Shape " + tok
        variants.append(wf)
        wf = clean_workflow()
        wf["tags"] = [{"id": "1", "name": tok}]
        variants.append(wf)
        wf = clean_workflow()
        wf["nodes"][0]["credentials"]["httpHeaderAuth"]["name"] = tok
        variants.append(wf)
        for i, wf in enumerate(variants):
            with self.subTest(i=i):
                code, out, _ = self.scan_obj(wf)
                self.assertEqual(code, 1)
                self.assert_rule(out, "SC-TOK-GITHUB", "A")
                self.assert_no_leak(out, tok)

    def test_json_renamed_to_txt_and_md(self):
        wf = clean_workflow()
        wf["pinData"] = {"Lead webhook": [{"json": {"x": 1}}]}
        for name in ("renamed.txt", "renamed.md"):
            path = self.write(name, wf)
            code, out, _ = self.run_scanner(path)
            self.assertEqual(code, 1)
            self.assert_rule(out, "SC-PIN", "A")

    def test_authorization_through_query_parameters(self):
        wf = clean_workflow()
        wf["nodes"].append(http_node({"sendQuery": True, "queryParameters": {"parameters": [
            {"name": "Authorization", "value": "fake" + rnd(20)}]}}))
        code, out, _ = self.scan_obj(wf)
        self.assertEqual(code, 1)
        self.assert_rule(out, "SC-KEY-LITERAL", "A")

    def test_header_name_case(self):
        for name in ("X-Api-Key", "x-API-KEY"):
            wf = clean_workflow()
            wf["nodes"].append(http_node({"headerParameters": {"parameters": [
                {"name": name, "value": "fake" + rnd(8)}]}}))
            code, out, _ = self.scan_obj(wf)
            self.assertEqual(code, 1, name)
            self.assert_rule(out, "SC-KEY-LITERAL")

    def test_pointer_with_email_key(self):
        email = fake_email()
        code, out, _ = self.scan_obj(with_param_value({email: "row"}, key="options"))
        self.assertEqual(code, 1)
        self.assert_rule(out, "SC-PII-EMAIL")
        self.assertIn("<key#0>", out)
        self.assert_no_leak(out, email)


class TestLongInputs(ScannerCase):
    """A long string must cost linear time: no rule may stall the hook (review S2).
    Each 500 KB string is scanned as a Code node's source and as a one-line text file."""

    SIZE = 500 * 1024
    LIMIT = 2.0  # seconds per scanner run, process start included

    def long_values(self):
        n = self.SIZE
        return {"letters": ("abcdefghij" * (n // 10 + 1))[:n],
                "base64-like": base64.b64encode(os.urandom(n * 3 // 4)).decode()[:n],
                "a. repeated": ("a." * (n // 2 + 1))[:n]}

    def timed_scan(self, path):
        start = time.monotonic()
        code, out, _ = self.run_scanner(path)
        return time.monotonic() - start, code, out

    def test_500kb_strings_finish_in_under_2_seconds(self):
        for label, value in self.long_values().items():
            wf = clean_workflow()
            wf["nodes"].append(node("Long code", "n8n-nodes-base.code", {"jsCode": value}))
            for kind, path in (("code node", self.write("long.json", wf)),
                               ("text file", self.write("long.txt", value + "\n"))):
                with self.subTest(value=label, kind=kind):
                    took, code, out = self.timed_scan(path)
                    self.assertIn(code, (0, 1), out)
                    self.assertLess(took, self.LIMIT, "%s in a %s took %.2f s" % (label, kind, took))

    def test_bounded_patterns_still_match(self):
        # e-mail after a long run of local-part characters, still reported
        email = "x" * 200 + fake_email()
        code, out, _ = self.scan_obj(with_param_value("Send to " + email))
        self.assertEqual(code, 1, out)
        self.assert_rule(out, "SC-PII-EMAIL")
        # secret-named key in a text file, with and without a leading option dash
        for line in ("--password=fake" + rnd(16), "db.password: fake" + rnd(16),
                     "export API_TOKEN='fake" + rnd(16) + "'"):
            with self.subTest(line=line[:12]):
                path = self.write("conf.txt", "x = 1\n" + line + "\n")
                code, out, _ = self.run_scanner(path)
                self.assertEqual(code, 1, out)
                self.assertTrue({"SC-KEY-LITERAL", "SC-KEY-LITERAL-A"} & set(self.rules_in(out)), out)


class TestInvalidInput(ScannerCase):
    def test_invalid_json_position_only_and_text_rules(self):
        tok = fake_github()
        broken = '{"name": "x", "nodes": [ {"notes": "' + tok + '"}, ,\n]}'
        path = self.write("broken.json", broken)
        code, out, err = self.run_scanner(path)
        self.assertEqual(code, 2)
        self.assert_rule(out, "SC-PARSE", "E", label="ERROR")
        self.assertRegex(out, r"line=\d+ col=\d+")
        for leak in ("Expecting", "delimiter", "char "):
            self.assertNotIn(leak, out + err)
        self.assert_rule(out, "SC-TOK-GITHUB", "A")
        self.assert_no_leak(out + err, tok)

    def test_nan_and_concatenated_documents(self):
        for text in ('{"nodes": [], "connections": {}, "x": NaN}',
                     '{"nodes": [], "connections": {}}\n{"nodes": [], "connections": {}}'):
            path = self.write("odd.json", text)
            code, out, _ = self.run_scanner(path)
            self.assertEqual(code, 2, text)
            self.assert_rule(out, "SC-PARSE")

    def test_bom_accepted(self):
        path = self.write("bom.json", b"\xef\xbb\xbf" + json.dumps(clean_workflow()).encode())
        code, out, _ = self.run_scanner(path)
        self.assertEqual(code, 0, out)

    def test_binary_file(self):
        path = self.write("blob.json", b"\x00\x01\x02binary")
        code, out, _ = self.run_scanner(path)
        self.assertEqual(code, 2)
        self.assert_rule(out, "SC-FILE-BIN", "E")

    def test_nesting_limit(self):
        deep = {"leaf": "x"}
        for _ in range(150):
            deep = {"n": deep}
        wf = with_param_value(deep, key="options")
        code, out, _ = self.scan_obj(wf)
        self.assertEqual(code, 2)
        self.assert_rule(out, "SC-LIMIT", "E")

    def test_file_name_rule(self):
        path = self.write(".env", "LOG_LEVEL=info\n")
        code, out, _ = self.run_scanner(path)
        self.assertEqual(code, 1)
        self.assert_rule(out, "SC-FILE-NAME", "A")

    def test_file_name_review_tier(self):
        path = self.write("export.csv", "id,label\n1,one\n")
        code, out, _ = self.run_scanner(path)
        self.assertEqual(code, 1)
        self.assert_rule(out, "SC-FILE-NAME", "B")


class TestNonWorkflowAndDirectories(ScannerCase):
    def test_non_workflow_json_skipped(self):
        path = self.write("package.json", {"name": "tools", "version": "1.0.0",
                                           "author": {"email": fake_email()}})
        code, out, _ = self.run_scanner(path)
        self.assertEqual(code, 0, out)
        self.assertEqual(len(out.strip().splitlines()), 1, out)
        s = self.summary(out)
        self.assertEqual(s["other_json"], "1")
        self.assertEqual(s["workflows"], "0")

    def test_non_workflow_json_still_gets_tier_a(self):
        tok = fake_gitlab()
        path = self.write("settings.json", {"deploy": {"pat": tok}})
        code, out, _ = self.run_scanner(path)
        self.assertEqual(code, 1)
        self.assert_rule(out, "SC-TOK-GITLAB", "A")

    def test_directory_recursion(self):
        self.write("repo/workflows/a/clean.json", clean_workflow())
        bad = clean_workflow()
        bad["meta"] = {"instanceId": rnd(64, HEX)}
        self.write("repo/workflows/b/deeper/bad.json", bad)
        self.write("repo/README.md", "# notes\n")
        self.write("repo/logo.png", b"\x89PNG\r\n\x1a\n" + bytes(16))
        self.write("repo/.git/config.json", {"nodes": [], "connections": {}, "pinData": {"x": [1]}})
        self.write("repo/package.json", {"name": "x"})
        code, out, _ = self.run_scanner(os.path.join(self.tmp, "repo"))
        self.assertEqual(code, 1)
        self.assertIn("deeper", out)
        self.assert_rule(out, "SC-INST-META", "A")
        s = self.summary(out)
        self.assertEqual(s["files_examined"], "4")
        self.assertEqual(s["workflows"], "2")
        self.assertEqual(s["other_json"], "1")
        self.assertEqual(s["text_files"], "1")
        self.assertEqual(s["not_scanned_non_json"], "1")
        self.assertNotIn(".git", out)


class TestPyramidRescan(ScannerCase):
    """Security S3: the manager's L5 rescan passes the whole pyramid as one
    directory; the Markdown in it (the inventory pasted into L1) must be
    scanned, not only counted."""

    def pyramid(self, l1_text):
        root = os.path.join(self.tmp, "pyr")
        self.write("pyr/00-index.md", "# Index\n\n- [L1](01-summary/handoff.md)\n")
        self.write("pyr/01-summary/handoff.md", l1_text)
        self.write("pyr/02-analysis/inventory.json", {"schema": "draft-inventory/2", "nodes": []})
        self.write("pyr/03-dossiers/call-log.txt", "GET /api/v1/workflows/W 200\n")
        self.write("pyr/03-dossiers/export-w.json", clean_workflow())
        return root

    def inventory_md(self):
        inv_script = os.path.join(HERE, "draft_inventory.py")
        wf = clean_workflow()
        wf["nodes"].append(node("Inventory probe HTTP", "n8n-nodes-base.httpRequest",
                                {"url": "https://api.example.com/v2/leads?x=1"}))
        draft = self.write("draft.json", wf)
        proc = subprocess.run([sys.executable, "-W", "error::DeprecationWarning", inv_script, draft],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
        self.assertIn(proc.returncode, (0, 1), proc.stderr)
        self.assertIn("# Draft inventory", proc.stdout)
        return proc.stdout

    def test_markdown_in_pyramid_is_scanned(self):
        tok = fake_gitlab()
        root = self.pyramid(self.inventory_md() + "\nNote: deploy token " + tok + "\n")
        code, out, _ = self.run_scanner(root)
        self.assertEqual(code, 1, out)
        self.assert_rule(out, "SC-TOK-GITLAB", "A")
        self.assertIn("handoff.md", out)
        self.assert_no_leak(out, tok)
        s = self.summary(out)
        self.assertEqual(s["not_scanned_non_json"], "0")
        self.assertEqual(s["text_files"], "3")

    def test_clean_pyramid_with_real_inventory_passes(self):
        root = self.pyramid(self.inventory_md())
        code, out, _ = self.run_scanner(root)
        self.assertEqual(code, 0, out)
        s = self.summary(out)
        self.assertEqual(s["files_skipped"], "0")
        self.assertEqual(s["not_scanned_non_json"], "0")
        self.assertEqual(s["text_files"], "3")
        self.assertEqual(s["files_examined"], "5")

    def test_markdown_extensions_case_insensitive(self):
        tok = fake_gitlab()
        self.write("d/NOTES.MD", "x " + tok + "\n")
        self.write("d/more.markdown", "y " + fake_gitlab() + "\n")
        code, out, _ = self.run_scanner(os.path.join(self.tmp, "d"))
        self.assertEqual(code, 1, out)
        self.assertEqual(self.summary(out)["text_files"], "2")


class TestAllowList(ScannerCase):
    def test_allow_entry_matches_and_changed_value_returns(self):
        wf = clean_workflow()
        uuid = fake_uuid()
        wf["nodes"][0]["parameters"]["path"] = uuid
        self.write("wf.json", wf)
        entry = self.make_entry("wf.json", "/nodes/0/parameters/path", "SC-HOOK-PATH", self.tmp)
        self.assertNotIn(uuid, json.dumps(entry))
        allow = self.write("allow.json", {"version": 1, "entries": [entry]})
        code, out, _ = self.run_scanner("wf.json", "--allow-file", allow)
        self.assertEqual(code, 0, out)
        self.assert_rule(out, "SC-HOOK-PATH", label="ALLOWED")
        self.assertEqual(self.summary(out)["allow_entries_used"], "1/1")
        wf["nodes"][0]["parameters"]["path"] = fake_uuid()
        self.write("wf.json", wf)
        code, out, _ = self.run_scanner("wf.json", "--allow-file", allow)
        self.assertEqual(code, 1, out)
        self.assert_rule(out, "SC-HOOK-PATH", label="FINDING")
        self.assert_rule(out, "SC-ALLOW-STALE", "C")

    def test_tier_a_cannot_be_allow_listed(self):
        wf = with_param_value(fake_github())
        self.write("wf.json", wf)
        code, out, _ = self.run_scanner("--fingerprint", "wf.json", "/nodes/3/parameters/note")
        self.assertEqual(code, 2)
        self.assertIn("cannot be allow-listed", out)
        entry = {"path": "wf.json", "pointer": "/nodes/3/parameters/note", "rule": "SC-TOK-GITHUB",
                 "salt": "00" * 8, "fingerprint": "0" * 16,
                 "reason": "This should never be accepted by the scanner", "card": "t_test"}
        allow = self.write("allow.json", {"version": 1, "entries": [entry]})
        code, out, _ = self.run_scanner("wf.json", "--allow-file", allow)
        self.assertEqual(code, 2)
        self.assert_rule(out, "SC-ALLOW-INVALID")

    def test_malformed_and_missing_allow_list(self):
        self.write("wf.json", clean_workflow())
        bad = {"version": 1, "entries": [{"path": "wf.json", "pointer": "/x", "rule": "SC-ENT",
                                          "salt": "00" * 8, "fingerprint": "0" * 16,
                                          "reason": "short", "card": "t"}]}
        for content in (bad, {"version": 1, "entries": [{"path": "*.json"}]}, "not json"):
            allow = self.write("allow.json", content)
            code, out, _ = self.run_scanner("wf.json", "--allow-file", allow)
            self.assertEqual(code, 2, out)
        code, out, _ = self.run_scanner("wf.json", "--allow-file", os.path.join(self.tmp, "none.json"))
        self.assertEqual(code, 2)

    def test_expired_entry_does_not_match(self):
        wf = clean_workflow()
        wf["nodes"][0]["parameters"]["path"] = fake_uuid()
        self.write("wf.json", wf)
        entry = self.make_entry("wf.json", "/nodes/0/parameters/path", "SC-HOOK-PATH", self.tmp)
        entry["expires"] = "2000-01-01"
        allow = self.write("allow.json", {"version": 1, "entries": [entry]})
        code, out, _ = self.run_scanner("wf.json", "--allow-file", allow)
        self.assertEqual(code, 1)
        self.assertIn("past its expiry date", out)

    def test_allowed_hosts(self):
        wf = with_param_value("https://n8n.corp-fake.co/api/v1/workflows", key="url")
        self.write("wf.json", wf)
        code, out, _ = self.run_scanner("wf.json")
        self.assert_rule(out, "SC-INST-HOST")
        allow = self.write("allow.json", {"version": 1, "allowed_hosts": ["n8n.corp-fake.co"]})
        code, out, _ = self.run_scanner("wf.json", "--allow-file", allow)
        self.assert_no_rule(out, "SC-INST-HOST")


def git(cwd, *args, env=None):
    base = ["git", "-c", "user.name=Test", "-c", "user.email=test@example.com",
            "-c", "commit.gpgsign=false", "-c", "core.hooksPath=.git/hooks",
            "-c", "init.defaultBranch=main"]
    return subprocess.run(base + list(args), cwd=cwd, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, universal_newlines=True, env=env)


@unittest.skipUnless(HAS_GIT, "git not installed")
class TestStagedAndHook(ScannerCase):
    def setUp(self):
        super().setUp()
        self.repo = os.path.join(self.tmp, "repo")
        os.makedirs(self.repo)
        self.assertEqual(git(self.repo, "init", "-q").returncode, 0)

    def test_staged_content_wins(self):
        bad = clean_workflow()
        bad["meta"] = {"instanceId": rnd(64, HEX)}
        self.write("repo/workflows/w.json", bad)
        git(self.repo, "add", "workflows/w.json")
        self.write("repo/workflows/w.json", clean_workflow())  # working tree clean, index bad
        code, out, _ = self.run_scanner("--staged", cwd=self.repo)
        self.assertEqual(code, 1, out)
        self.assert_rule(out, "SC-INST-META", "A")
        self.assertIn("workflows/w.json", out)
        git(self.repo, "add", "workflows/w.json")
        self.write("repo/workflows/w.json", bad)  # index clean, working tree bad
        code, out, _ = self.run_scanner("--staged", cwd=self.repo)
        self.assertEqual(code, 0, out)

    def test_staged_scans_every_file_type(self):
        tok = fake_github()
        self.write("repo/docs/notes.md", "deploy with " + tok + "\n")
        self.write("repo/.env", "LOG_LEVEL=info\n")
        git(self.repo, "add", "docs/notes.md", ".env")
        code, out, _ = self.run_scanner("--staged", cwd=self.repo)
        self.assertEqual(code, 1)
        self.assert_rule(out, "SC-TOK-GITHUB", "A")
        self.assert_rule(out, "SC-FILE-NAME", "A")
        self.assertIn("#L1", out)
        self.assert_no_leak(out, tok)
        self.assertEqual(self.summary(out)["text_files"], "2")

    def test_staged_outside_git_is_exit_2(self):
        code, _, _ = self.run_scanner("--staged", cwd=self.tmp)
        self.assertEqual(code, 2)

    def test_staged_with_allow_list_from_commit(self):
        wf = clean_workflow()
        wf["nodes"][0]["parameters"]["path"] = fake_uuid()
        self.write("repo/w.json", wf)
        entry = self.make_entry("w.json", "/nodes/0/parameters/path", "SC-HOOK-PATH",
                                         self.repo)
        self.write("repo/allow.json", {"version": 1, "entries": [entry]})
        git(self.repo, "add", "allow.json")
        self.assertEqual(git(self.repo, "commit", "-q", "--no-verify", "-m", "allow").returncode, 0)
        git(self.repo, "add", "w.json")
        code, out, _ = self.run_scanner("--staged", "--allow-file", "git:HEAD:allow.json", cwd=self.repo)
        self.assertEqual(code, 0, out)
        code, out, _ = self.run_scanner("--staged", "--allow-file", "git:HEAD:missing.json", cwd=self.repo)
        self.assertEqual(code, 2)

    @unittest.skipUnless(hasattr(os, "symlink"), "no symlinks")
    def test_staged_type_change_is_scanned(self):
        # a tracked symlink replaced by a regular file is status T in the index (review S3)
        self.write("repo/wf/target.json", clean_workflow())
        os.symlink("target.json", os.path.join(self.repo, "wf", "link.json"))
        git(self.repo, "add", "wf")
        self.assertEqual(git(self.repo, "commit", "-q", "--no-verify", "-m", "link").returncode, 0)
        os.remove(os.path.join(self.repo, "wf", "link.json"))
        tok = fake_github()
        self.write("repo/wf/link.json", with_param_value(tok))
        git(self.repo, "add", "wf/link.json")
        status = git(self.repo, "diff", "--cached", "--name-status").stdout
        self.assertTrue(status.startswith("T"), status)
        code, out, _ = self.run_scanner("--staged", cwd=self.repo)
        self.assertEqual(code, 1, out)
        self.assert_rule(out, "SC-TOK-GITHUB", "A")
        self.assertIn("wf/link.json", out)
        self.assert_no_leak(out, tok)

    def test_git_allow_spec_cannot_pass_options(self):
        # git:--output=<file>:x must not reach git as an option (review S4)
        self.write("repo/w.json", clean_workflow())
        git(self.repo, "add", "w.json")
        self.assertEqual(git(self.repo, "commit", "-q", "--no-verify", "-m", "w").returncode, 0)
        before = sorted(os.listdir(self.tmp))
        target = os.path.join(self.tmp, "pwned.txt")
        for spec in ("git:--output=%s:x" % target, "git:-p:w.json", "git:--help:x"):
            with self.subTest(spec=spec[:12]):
                code, out, _ = self.run_scanner("w.json", "--allow-file", spec, cwd=self.repo)
                self.assertEqual(code, 2, out)
                self.assert_rule(out, "SC-ALLOW-INVALID")
        self.assertEqual(sorted(os.listdir(self.tmp)), before, "git wrote a file")
        # a tree or commit is not a blob: refused, not printed
        code, out, _ = self.run_scanner("w.json", "--allow-file", "git:HEAD:", cwd=self.repo)
        self.assertEqual(code, 2, out)

    def install_hook(self):
        dst = os.path.join(self.repo, ".git", "hooks", "pre-commit")
        shutil.copy(HOOK, dst)
        os.chmod(dst, 0o755)

    def commit(self, env_extra):
        env = dict(os.environ)
        env.update(env_extra)
        env["N8N_WORKFLOW_SCANNER_PYTHON"] = sys.executable
        env["PYTHONWARNINGS"] = "error::DeprecationWarning"
        return git(self.repo, "commit", "-q", "-m", "test", env=env)

    def head(self):
        r = git(self.repo, "rev-parse", "--verify", "-q", "HEAD")
        return r.stdout.strip()

    def test_hook_blocks_findings_and_passes_clean(self):
        self.install_hook()
        env = {"N8N_WORKFLOW_SCANNER": SCANNER}
        bad = clean_workflow()
        bad["pinData"] = {"Lead webhook": [{"json": {"x": 1}}]}
        self.write("repo/w.json", bad)
        git(self.repo, "add", "w.json")
        r = self.commit(env)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("commit blocked", r.stderr)
        self.assertEqual(self.head(), "")
        self.write("repo/w.json", clean_workflow())
        git(self.repo, "add", "w.json")
        r = self.commit(env)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertNotEqual(self.head(), "")

    def test_hook_blocks_exit_2(self):
        self.install_hook()
        self.write("repo/broken.json", '{"nodes": [')
        git(self.repo, "add", "broken.json")
        r = self.commit({"N8N_WORKFLOW_SCANNER": SCANNER})
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("exit 2", r.stderr)

    def test_hook_blocks_without_scanner(self):
        self.install_hook()
        self.write("repo/w.json", clean_workflow())
        git(self.repo, "add", "w.json")
        env = {k: v for k, v in os.environ.items() if not k.startswith("N8N_WORKFLOW_SCANNER")}
        r = git(self.repo, "commit", "-q", "-m", "x", env=env)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("SCANNER is not set", r.stderr)
        r = self.commit({"N8N_WORKFLOW_SCANNER": os.path.join(self.tmp, "missing.py")})
        self.assertNotEqual(r.returncode, 0)

    def test_documented_install_works_in_a_linked_worktree(self):
        # in a linked worktree .git is a file, so ".git/hooks/pre-commit" fails (review N7)
        with open(HOOK) as fh:
            template = fh.read()
        self.assertNotIn(".git/hooks", template)
        install = [ln[1:].strip() for ln in template.splitlines()
                   if ln.startswith("#   ") and ln[1:].strip().split(" ", 1)[0] in ("hook=$(git", "cp", "chmod")]
        self.assertEqual(len(install), 3, install)
        script = "set -e\n" + "\n".join(install).replace("<skill_dir>", os.path.dirname(HERE)) + "\n"
        env = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
                   N8N_WORKFLOW_SCANNER=SCANNER, N8N_WORKFLOW_SCANNER_PYTHON=sys.executable,
                   PYTHONWARNINGS="error::DeprecationWarning")
        env.pop("N8N_WORKFLOW_SCANNER_ALLOW", None)
        self.write("repo/README.md", "test repository\n")
        git(self.repo, "add", "README.md")
        self.assertEqual(git(self.repo, "commit", "-q", "--no-verify", "-m", "init").returncode, 0)
        wt = os.path.join(self.tmp, "wt")
        r = git(self.repo, "worktree", "add", "-q", "-b", "side", wt)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(os.path.isfile(os.path.join(wt, ".git")))
        r = subprocess.run(["sh", "-c", script], cwd=wt, env=env, stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, universal_newlines=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        bad = clean_workflow()
        bad["pinData"] = {"Lead webhook": [{"json": {"x": 1}}]}
        self.write("wt/w.json", bad)
        plain = ["git", "-c", "user.name=Test", "-c", "user.email=test@example.com",
                 "-c", "commit.gpgsign=false"]
        subprocess.run(plain + ["add", "w.json"], cwd=wt, env=env, stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE)
        r = subprocess.run(plain + ["commit", "-q", "-m", "bad"], cwd=wt, env=env,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
        self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("commit blocked", r.stderr)


class TestRedactionAndKnownBad(ScannerCase):
    """Spec A9.7 and the CEO's known-bad fixture: one file that plants a value for every
    content rule; it must fail, and no 6-character piece of any value may be printed."""

    def test_known_bad_fixture_fails_and_nothing_leaks(self):
        planted = {
            "github": fake_github(), "gitlab": fake_gitlab(), "aws": fake_aws_id(),
            "google": fake_google(), "slack": fake_slack(), "anthropic": fake_anthropic(),
            "stripe": fake_stripe(), "sendgrid": fake_sendgrid(), "npm": fake_npm(),
            "jwt": fake_jwt(), "n8nenc": fake_n8nenc(), "bearer": rnd(30),
            "basicpw": rnd(10), "userinfo": rnd(14), "query": rnd(16), "password": rnd(11),
            "secret": rnd(24), "entropy": rnd(44), "email": fake_email(), "instance": rnd(64, HEX),
            "hookpath": fake_uuid(), "keyed": fake_github(), "b64": fake_github(),
        }
        wf = clean_workflow()
        p = wf["nodes"][1]["parameters"]
        p["authentication"] = "none"
        p["headerParameters"]["parameters"] = [
            {"name": "Authorization", "value": "Bearer " + planted["bearer"]},
            {"name": "X-Api-Key", "value": planted["secret"]}]
        p["url"] = "https://api.example.com/v2/leads?api_key=" + planted["query"]
        wf["nodes"][0]["parameters"]["path"] = planted["hookpath"]
        wf["nodes"][0]["credentials"]["httpHeaderAuth"]["password"] = planted["password"]
        wf["nodes"][2]["parameters"]["jsCode"] = "const t = '" + planted["github"] + "';"
        params = {"t%d" % i: planted[k] for i, k in enumerate(
            ("gitlab", "aws", "google", "slack", "anthropic", "stripe", "sendgrid", "npm",
             "jwt", "n8nenc", "entropy"))}
        params["basic"] = "Basic " + b64("fakeuser:" + planted["basicpw"])
        params["dsn"] = "postgres://fakeuser:" + planted["userinfo"] + "@db.example.com/app"
        params["contact"] = planted["email"]
        params["encoded"] = b64(planted["b64"])
        params["options"] = {planted["keyed"]: "x"}
        wf["nodes"].append(node("Set fields", "n8n-nodes-base.set", params))
        wf["meta"] = {"instanceId": planted["instance"]}
        wf["pinData"] = {"Lead webhook": [{"json": {"contact": planted["email"]}}]}
        before = sorted(os.listdir(self.tmp))
        code, out, err = self.scan_obj(wf, "known-bad.json")
        after = sorted(os.listdir(self.tmp))
        self.assertEqual(code, 1, out)
        self.assertEqual(after, sorted(before + ["known-bad.json"]) if "known-bad.json" not in before
                         else before, "the scanner wrote a file")
        expected = {"SC-TOK-GITHUB", "SC-TOK-GITLAB", "SC-TOK-AWS", "SC-TOK-GOOGLE", "SC-TOK-SLACK",
                    "SC-TOK-AI", "SC-TOK-PAY", "SC-TOK-MAIL", "SC-TOK-SAAS", "SC-TOK-JWT",
                    "SC-TOK-N8NENC", "SC-AUTH-BEARER", "SC-AUTH-BASIC", "SC-URL-USERINFO",
                    "SC-URL-QUERY", "SC-KEY-LITERAL", "SC-CRED-SHAPE", "SC-CRED-INLINE", "SC-ENT",
                    "SC-PII-EMAIL", "SC-INST-META", "SC-HOOK-PATH", "SC-PIN"}
        missing = expected - set(self.rules_in(out))
        self.assertFalse(missing, "rules that did not fire: %s" % sorted(missing))
        for name, value in planted.items():
            with self.subTest(value=name):
                self.assert_no_leak(out + err, value)


if __name__ == "__main__":
    unittest.main()
