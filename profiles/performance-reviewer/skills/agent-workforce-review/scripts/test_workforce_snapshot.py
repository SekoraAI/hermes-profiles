#!/usr/bin/env python3
"""Tests for workforce_snapshot.py. Standard library only (unittest).

Run from the repo root:
    python3 -m unittest discover -s skills/agent-workforce-review/scripts

Every fixture is synthetic and built in a temporary directory. Secret-shaped
values are assembled at run time from fragments and random characters, so
this file holds no literal another secret scanner would flag. All values are
fake.
"""

import ast
import hashlib
import io
import json
import os
import random
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stderr, redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "workforce_snapshot.py")
sys.path.insert(0, HERE)
import workforce_snapshot as ws  # noqa: E402

_rng = random.Random(20261211)
ALNUM = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"


def rnd(n, alphabet=ALNUM):
    # Guarantee the mixed classes a real token has.
    return "aB3" + "".join(_rng.choice(alphabet) for _ in range(n - 3))


def fake_openai():
    return "s" + "k-" + "proj-" + rnd(40)


def fake_slack():
    return "xo" + "xb-" + "1234567890-" + rnd(24)


def fake_github():
    return "gh" + "p_" + rnd(36)


def fake_hex():
    return "".join(_rng.choice("0123456789abcdef") for _ in range(40))


def fake_b64():
    return rnd(44) + "=="


NOW = int(time.time())
DAY = 86400

SCHEMA = """
CREATE TABLE tasks (
    id TEXT PRIMARY KEY, title TEXT NOT NULL, body TEXT, assignee TEXT,
    status TEXT NOT NULL, created_by TEXT, created_at INTEGER NOT NULL,
    started_at INTEGER, completed_at INTEGER, tenant TEXT, result TEXT,
    last_heartbeat_at INTEGER);
CREATE TABLE task_comments (id INTEGER PRIMARY KEY AUTOINCREMENT, task_id TEXT NOT NULL,
    author TEXT NOT NULL, body TEXT NOT NULL, created_at INTEGER NOT NULL);
CREATE TABLE task_events (id INTEGER PRIMARY KEY AUTOINCREMENT, task_id TEXT NOT NULL,
    run_id INTEGER, kind TEXT NOT NULL, payload TEXT, created_at INTEGER NOT NULL);
CREATE TABLE task_runs (id INTEGER PRIMARY KEY AUTOINCREMENT, task_id TEXT NOT NULL,
    profile TEXT, status TEXT NOT NULL, started_at INTEGER NOT NULL, ended_at INTEGER,
    outcome TEXT, summary TEXT, metadata TEXT, error TEXT);
"""


def write(path, text, mode=None):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


class Fixture(object):
    """A synthetic Hermes home with two profiles, private files and a board."""

    def __init__(self, base):
        self.home = os.path.join(base, "hermes")
        self.secrets = {
            "env": fake_openai(), "auth": fake_github(), "cfg_key": fake_openai(),
            "cfg_env": fake_slack(), "cfg_header": rnd(32), "cfg_url_pw": "pw" + rnd(20),
            "title": fake_github(), "needs": fake_slack(), "body": "BODY-" + rnd(30),
            "comment": "COMMENT-" + rnd(30), "summary": "SUMMARY-" + rnd(30),
            "client_title": "CLIENTCARD-" + rnd(20), "hex": fake_hex(), "b64": fake_b64(),
            "model_secret": fake_openai(), "event_reason": "REASON-" + rnd(30),
        }
        s = self.secrets
        p = os.path.join(self.home, "profiles")
        self.alpha = os.path.join(p, "alpha")
        write(os.path.join(self.alpha, "config.yaml"), "\n".join([
            "model:",
            "  default: model-a",
            "  provider: provider-a",
            "  base_url: https://user:%s@example.invalid/v1" % s["cfg_url_pw"],
            "  api_key: %s" % s["cfg_key"],
            "_config_version: 3",
            "platform_toolsets:",
            "  cli:",
            "  - terminal",
            "  - web",
            "  slack: [kanban, memory]",
            "agent:",
            "  disabled_toolsets:",
            "    - browser",
            "plugins:",
            "  enabled:",
            "  - org-handoff-check",
            "  - org-memory  # trailing comment",
            "  disabled: []",
            "mcp_servers:",
            "  github:",
            "    command: npx",
            "    args: [\"-y\", \"server\", \"--token\", \"%s\"]" % s["auth"],
            "    env:",
            "      GITHUB_TOKEN: %s" % s["cfg_env"],
            "    headers:",
            "      Authorization: Bearer %s" % s["cfg_header"],
            "  docs-search:",
            "    url: https://example.invalid/mcp",
            "note: |",
            "  hex %s and b64 %s" % (s["hex"], s["b64"]),
            "",
        ]))
        write(os.path.join(self.alpha, "profile.yaml"), "\n".join([
            "description: Alpha test profile",
            "skills:",
            "  required:",
            "    - skill-one",
            "    - skill-missing",
            "  recommended:",
            "    - architecture",
            "org:",
            "  division: Technology",
            "  reports_to: beta",
            "",
        ]))
        write(os.path.join(self.alpha, "skills", "skill-one", "SKILL.md"),
              "---\nname: skill-one\ndescription: x\nversion: 1.2.0\n---\n\nbody\n")
        write(os.path.join(self.alpha, "skills", "architecture", "adr", "SKILL.md"),
              "---\nname: adr\ndescription: x\nmetadata:\n  version: 0.3.0\n---\n\nbody\n")
        write(os.path.join(self.alpha, "skills", "a", "b", "c", "d", "SKILL.md"),
              "---\nname: too-deep\nversion: 9.9.9\n---\n")
        # Private files that must never be read.
        write(os.path.join(self.alpha, ".env"), "OPENAI_API_KEY=%s\n" % s["env"])
        write(os.path.join(self.alpha, "auth.json"), json.dumps({"token": s["auth"]}))
        write(os.path.join(self.alpha, "auth.lock"), s["auth"])
        write(os.path.join(self.alpha, "github_token"), s["auth"])
        write(os.path.join(self.alpha, "state.db"), s["env"])
        write(os.path.join(self.alpha, "sessions", "s1.json"), s["env"])
        write(os.path.join(self.alpha, "memories", "MEMORY.md"), s["env"])
        write(os.path.join(self.alpha, "memories", "SKILL.md"), s["env"])

        self.beta = os.path.join(p, "beta")
        write(os.path.join(self.beta, "config.yaml"),
              "model:\n  default: model-b\n  provider: provider-b\n")
        write(os.path.join(self.beta, "profile.yaml"), "description: Beta\n")
        write(os.path.join(self.beta, ".env"), "X=%s\n" % s["env"])
        self.db = os.path.join(self.home, "kanban.db")
        self._db()

    def _db(self):
        s = self.secrets
        conn = sqlite3.connect(self.db)
        conn.executescript(SCHEMA)
        tasks = [
            # id, title, body, assignee, status, created_at, started, completed, tenant, hb
            ("t_a1", "Done card", s["body"], "alpha", "done", NOW - 2 * DAY, NOW - 2 * DAY, NOW - DAY, None, None),
            ("t_a2", "Returned card\x1b[31m with \x07bell\nnewline token=%s %s" % (s["title"], "x" * 200),
             s["body"], "alpha", "done", NOW - 3 * DAY, None, NOW - 2 * DAY, None, None),
            ("t_a3", "Blocked card", s["body"], "alpha", "blocked", NOW - DAY, None, None, None, None),
            ("t_old", "Old card", s["body"], "alpha", "done", NOW - 90 * DAY, None, NOW - 89 * DAY, None, None),
            ("t_un", "Unowned card", s["body"], None, "todo", NOW - DAY, None, None, None, None),
            ("t_ghost", "Ghost owner", s["body"], "nobody-here", "ready", NOW - DAY, None, None, None, None),
            ("t_run", "Stale running", s["body"], "beta", "running", NOW - 3 * DAY, NOW - 3 * DAY, None, None, NOW - 5 * 3600),
            ("t_cl", s["client_title"], s["body"], "alpha", "blocked", NOW - DAY, None, None, "client-acme", None),
            ("t_rv", "Review card", s["body"], "alpha", "done", NOW - DAY, None, NOW, None, None),
        ]
        conn.executemany(
            "INSERT INTO tasks (id,title,body,assignee,status,created_at,started_at,completed_at,tenant,last_heartbeat_at)"
            " VALUES (?,?,?,?,?,?,?,?,?,?)", tasks)
        runs = [
            # task, profile, status, started, ended, outcome, metadata
            ("t_a1", "alpha", "done", NOW - 2 * DAY, NOW - 2 * DAY + 100, "completed", json.dumps({"status": "done"})),
            ("t_a2", "alpha", "done", NOW - 2 * DAY, NOW - 2 * DAY + 300, "completed",
             json.dumps({"status": "returned", "needs": "needs\tsecret " + s["needs"] + " " + "y" * 300})),
            ("t_a3", "alpha", "blocked", NOW - DAY, NOW - DAY + 200, "blocked", None),
            ("t_a3", "alpha", "running", NOW - 100, None, None, None),
            ("t_old", "alpha", "done", NOW - 90 * DAY, NOW - 90 * DAY + 50, "completed",
             json.dumps({"status": "returned", "needs": "old"})),
            ("t_cl", "alpha", "done", NOW - DAY, NOW - DAY + 10, "completed",
             json.dumps({"status": "reroute", "needs": s["client_title"]})),
            ("t_rv", "beta", "done", NOW - DAY, NOW - DAY + 60, "changes_requested", "not json"),
            ("t_run", "beta", "done", NOW - DAY, NOW - DAY + 30, "completed",
             json.dumps({"status": "reroute", "needs": "route to gamma"})),
        ]
        conn.executemany(
            "INSERT INTO task_runs (task_id,profile,status,started_at,ended_at,outcome,metadata,summary,error)"
            " VALUES (?,?,?,?,?,?,?,?,?)", [r + (s["summary"], s["summary"]) for r in runs])
        conn.execute("INSERT INTO task_comments (task_id,author,body,created_at) VALUES (?,?,?,?)",
                     ("t_a1", "alpha", s["comment"], NOW))
        events = [
            ("t_rv", "changes_requested", json.dumps({"reason": s["event_reason"], "implementer": "alpha", "reviewer": "beta"}), NOW - DAY),
            ("t_cl", "changes_requested", json.dumps({"reason": s["event_reason"], "implementer": "alpha", "reviewer": "beta"}), NOW - DAY),
            ("t_old", "changes_requested", json.dumps({"implementer": "alpha", "reviewer": "beta"}), NOW - 90 * DAY),
        ]
        conn.executemany("INSERT INTO task_events (task_id,kind,payload,created_at) VALUES (?,?,?,?)", events)
        conn.commit()
        conn.close()


def sha256(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def tree(root):
    out = set()
    for d, dirs, files in os.walk(root):
        for f in files + dirs:
            out.add(os.path.relpath(os.path.join(d, f), root))
    return out


def run_main(args):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = ws.main(args)
    return code, out.getvalue(), err.getvalue()


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="wfsnap-")
        self.fx = Fixture(self.tmp)
        self.home = self.fx.home

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def snapshot(self, *extra):
        code, out, err = run_main(["--home", self.home, "--all"] + list(extra))
        return code, json.loads(out), err

    def assertNoSecrets(self, text):
        for name, value in self.fx.secrets.items():
            self.assertNotIn(value, text, "secret %s leaked" % name)


class TestOpenAllowed(Base):
    def p(self, *parts):
        return os.path.join(self.fx.alpha, *parts)

    def test_allowed_files_open(self):
        self.assertIn("model-a", ws.open_allowed(self.p("config.yaml"), self.home))
        self.assertIn("Alpha", ws.open_allowed(self.p("profile.yaml"), self.home))
        self.assertIn("1.2.0", ws.open_allowed(self.p("skills", "skill-one", "SKILL.md"), self.home))
        self.assertIn("0.3.0", ws.open_allowed(self.p("skills", "architecture", "adr", "SKILL.md"), self.home))

    def test_private_files_refused(self):
        for rel in (".env", "auth.json", "auth.lock", "github_token", "state.db",
                    os.path.join("sessions", "s1.json"), os.path.join("memories", "MEMORY.md"),
                    os.path.join("memories", "SKILL.md"), "SOUL.md", "skills"):
            with self.assertRaises(ws.Refused, msg=rel):
                ws.open_allowed(self.p(rel), self.home)

    def test_root_and_db_files_refused(self):
        for path in (self.fx.db, os.path.join(self.home, "config.yaml"),
                     os.path.join(self.home, "profiles", "config.yaml"),
                     os.path.join(self.fx.alpha, "skills", "SKILL.md"),
                     os.path.join(self.fx.alpha, "skills", "a", "b", "c", "d", "SKILL.md")):
            with self.assertRaises(ws.Refused, msg=path):
                ws.open_allowed(path, self.home)

    def test_dotdot_escape_refused(self):
        for rel in (os.path.join("skills", "..", ".env"),
                    os.path.join("skills", "skill-one", "..", "..", "..", "..", "kanban.db"),
                    os.path.join("..", "..", "..", "outside.txt")):
            with self.assertRaises(ws.Refused):
                ws.open_allowed(self.p(rel), self.home)

    def test_symlink_to_private_file_refused(self):
        targets = {".env": self.p(".env"), "auth.json": self.p("auth.json"),
                   "state.db": self.p("state.db"), "memory": self.p("memories", "MEMORY.md"),
                   "session": self.p("sessions", "s1.json")}
        for i, (label, target) in enumerate(sorted(targets.items())):
            link = self.p("skills", "evil%d" % i, "SKILL.md")
            os.makedirs(os.path.dirname(link))
            os.symlink(target, link)
            with self.assertRaises(ws.Refused, msg=label) as cm:
                ws.open_allowed(link, self.home)
            self.assertNotIn(self.fx.secrets["env"], str(cm.exception))

    def test_symlinked_config_refused(self):
        os.remove(os.path.join(self.fx.beta, "config.yaml"))
        os.symlink(os.path.join(self.fx.beta, ".env"), os.path.join(self.fx.beta, "config.yaml"))
        with self.assertRaises(ws.Refused):
            ws.open_allowed(os.path.join(self.fx.beta, "config.yaml"), self.home)

    def test_symlink_outside_home_refused(self):
        outside = os.path.join(self.tmp, "outside.yaml")
        write(outside, "model:\n  default: leaked\n")
        link = os.path.join(self.home, "profiles", "gamma")
        os.makedirs(link)
        os.symlink(outside, os.path.join(link, "config.yaml"))
        with self.assertRaises(ws.Refused):
            ws.open_allowed(os.path.join(link, "config.yaml"), self.home)

    def test_symlink_into_other_profile_refused(self):
        os.remove(os.path.join(self.fx.beta, "config.yaml"))
        os.symlink(self.p("config.yaml"), os.path.join(self.fx.beta, "config.yaml"))
        with self.assertRaises(ws.Refused):
            ws.open_allowed(os.path.join(self.fx.beta, "config.yaml"), self.home)

    def test_non_regular_file_refused(self):
        if not hasattr(os, "mkfifo"):
            self.skipTest("no mkfifo")
        fifo = self.p("skills", "fifo", "SKILL.md")
        os.makedirs(os.path.dirname(fifo))
        os.mkfifo(fifo)
        with self.assertRaises(ws.Refused):
            ws.open_allowed(fifo, self.home)

    def test_oversized_file_refused(self):
        write(self.p("skills", "big", "SKILL.md"), "x" * (ws.MAX_FILE_BYTES + 1))
        with self.assertRaises(ws.Refused):
            ws.open_allowed(self.p("skills", "big", "SKILL.md"), self.home)

    def test_only_allowed_functions_open_files(self):
        """open/os.open/sqlite3.connect appear only in the three gate functions."""
        with open(SCRIPT, encoding="utf-8") as fh:
            tree_ = ast.parse(fh.read())
        gates = {"open_allowed": {"os.open"}, "_connect_ro": {"sqlite3.connect"},
                 "write_output": {"os.open", "os.fdopen"}}
        risky = {"open", "os.open", "os.fdopen", "io.open", "sqlite3.connect", "read_text",
                 "read_bytes", "write_text", "write_bytes", "Path", "shutil.copy", "os.system",
                 "subprocess.run", "subprocess.Popen", "os.popen"}

        def name_of(node):
            f = node.func
            if isinstance(f, ast.Name):
                return f.id
            if isinstance(f, ast.Attribute):
                base = f.value.id if isinstance(f.value, ast.Name) else ""
                return (base + "." + f.attr) if base else f.attr
            return ""

        found = []
        for fn in ast.walk(tree_):
            if isinstance(fn, ast.FunctionDef):
                for node in ast.walk(fn):
                    if isinstance(node, ast.Call) and name_of(node) in risky:
                        found.append((fn.name, name_of(node)))
        for fname, call in found:
            self.assertIn(fname, gates, "%s calls %s" % (fname, call))
            self.assertIn(call, gates[fname], "%s calls %s" % (fname, call))
        self.assertNotIn("subprocess", [n.names[0].name for n in ast.walk(tree_) if isinstance(n, ast.Import)])


class TestRedaction(unittest.TestCase):
    def test_value_patterns(self):
        for secret in (fake_openai(), fake_slack(), fake_github(), fake_hex(), fake_b64(),
                       "Bearer " + rnd(30), "AKIA" + "ABCDEFGHIJKLMNOP"):
            text = "before %s after" % secret
            red = ws.redact(text)
            self.assertNotIn(secret, red)
            self.assertIn(ws.REDACTED, red)
            self.assertTrue(red.startswith("before"))

    def test_pairs_and_url_creds(self):
        pw = "pw" + rnd(10)
        self.assertNotIn(pw, ws.redact("api_key=%s and password: %s" % (pw, pw)))
        self.assertNotIn(pw, ws.redact("https://me:%s@host.invalid/x" % pw))

    def test_names_stay_readable(self):
        for text in ("org-handoff-check", "Qwen/Qwen3-Coder-480B-A35B-Instruct-FP8",
                     "risk-assessment for t_a1", "claude-sonnet-4-5", "agent-workforce-review"):
            self.assertEqual(ws.redact(text), text)

    def test_key_names_redact_values(self):
        self.assertEqual(ws.redact_value(["providers", "x", "api_key"], "plain"), ws.REDACTED)
        self.assertEqual(ws.redact_value(["model", "default"], "model-a"), "model-a")
        self.assertEqual(ws.redact_name("auth-token-server"), ws.REDACTED)

    def test_redact_before_truncate(self):
        secret = fake_openai()
        out = ws.clean_untrusted("x" * 100 + " " + secret, 120)
        self.assertNotIn(secret[:15], out)

    def test_control_chars_stripped(self):
        out = ws.clean_untrusted("a\x1b[31mb\x07c\u202ed\nnext\x00", 50)
        self.assertEqual(out, "a[31mbcd next")


class TestYamlReader(unittest.TestCase):
    def test_config_fields(self):
        text = ("model:\n  default: m\n  provider: 'p'\nplatform_toolsets:\n  cli:\n    - a\n    - b\n"
                "  slack: [c, \"d\"]\nplugins:\n  enabled:\n  - x\n  disabled: []\nmcp_servers:\n"
                "  one:\n    args: [z]\n  two: {}\nconnectors:\n  - gdrive\n")
        cfg = ws.parse_config(text)
        self.assertEqual(cfg["model"], {"default": "m", "provider": "p"})
        self.assertEqual(cfg["toolsets"], {"cli": ["a", "b"], "slack": ["c", "d"]})
        self.assertEqual(cfg["plugins"], {"enabled": ["x"], "disabled": []})
        self.assertEqual(cfg["mcp_servers"], ["one", "two"])
        self.assertEqual(cfg["connectors"], ["gdrive"])

    def test_block_scalar_skipped(self):
        scalars, lists, children = ws.read_yaml_lines("a: |\n  b: 1\n  - c\nd: 2\n")
        self.assertEqual(scalars, {"d": "2"})
        self.assertEqual(lists, {})

    def test_frontmatter_versions(self):
        self.assertEqual(ws.parse_skill_frontmatter("---\nname: n\nversion: 1.0\n---\n")["version"], "1.0")
        self.assertEqual(ws.parse_skill_frontmatter("---\nname: n\nmetadata:\n  version: 2\n---\n")["version"], "2")
        self.assertEqual(ws.parse_skill_frontmatter("no frontmatter"), {})


class TestSnapshot(Base):
    def test_profile_fields(self):
        code, snap, err = self.snapshot()
        self.assertEqual(code, 0, err)
        alpha = {p["name"]: p for p in snap["profiles"]}["alpha"]
        self.assertEqual(alpha["model"], {"default": "model-a", "provider": "provider-a"})
        self.assertEqual(alpha["toolsets"], {"cli": ["terminal", "web"], "slack": ["kanban", "memory"]})
        self.assertEqual(alpha["disabled_toolsets"], ["browser"])
        self.assertEqual(alpha["plugins"]["enabled"], ["org-handoff-check", "org-memory"])
        self.assertEqual(alpha["mcp_servers"], ["github", "docs-search"])
        self.assertEqual(alpha["org"], {"division": "Technology", "reports_to": "beta"})
        skills = {s["name"]: s for s in alpha["skills"]}
        self.assertEqual(skills["skill-one"]["version"], "1.2.0")
        self.assertEqual(skills["adr"]["version"], "0.3.0")
        self.assertEqual(skills["adr"]["path"], "architecture/adr")
        self.assertNotIn("too-deep", skills)
        self.assertEqual(alpha["declared_skills_not_installed"], ["skill-missing"])
        self.assertEqual(sorted(p["name"] for p in snap["profiles"]), ["alpha", "beta"])

    def test_metrics(self):
        _, snap, _ = self.snapshot("--since-days", "30")
        prof = {p["name"]: p["kanban"] for p in snap["profiles"]}
        a = prof["alpha"]
        # t_old (90 days) and the client card run are excluded.
        self.assertEqual(a["runs"]["total"], 4)
        self.assertEqual(a["runs"]["ended"], 3)
        self.assertEqual(a["runs"]["by_outcome"], {"blocked": 1, "completed": 2, "none": 1})
        self.assertEqual(a["runs"]["by_status"], {"blocked": 1, "done": 2, "running": 1})
        self.assertEqual(a["returned"], {"count": 1, "rate": 0.333})
        self.assertEqual(a["reroute"], {"count": 0, "rate": 0.0})
        self.assertEqual(a["blocked"], {"count": 1, "rate": 0.333})
        self.assertEqual(a["runs"]["duration_seconds"], {"n": 3, "mean": 200.0, "median": 200.0})
        self.assertEqual(a["changes_requested"], {"received": 1, "issued": 0})
        self.assertEqual(a["cards"]["by_status"], {"blocked": 1, "done": 3})
        b = prof["beta"]
        self.assertEqual(b["changes_requested"], {"received": 0, "issued": 1})
        self.assertEqual(b["reroute"]["count"], 1)
        self.assertEqual(b["runs"]["by_outcome"], {"changes_requested": 1, "completed": 1})

    def test_window(self):
        _, snap, _ = self.snapshot("--since-days", "120")
        a = {p["name"]: p["kanban"] for p in snap["profiles"]}["alpha"]
        self.assertEqual(a["returned"]["count"], 2)
        self.assertEqual(a["changes_requested"]["received"], 2)

    def test_board_lists(self):
        _, snap, _ = self.snapshot()
        b = snap["board"]
        ret = {r["card_id"]: r for r in b["returned_or_rerouted"]}
        self.assertEqual(sorted(ret), ["t_a2", "t_run"])
        r = ret["t_a2"]
        self.assertEqual(r["handoff_status"], "returned")
        self.assertEqual(r["assignee"], "alpha")
        self.assertLessEqual(len(r["untrusted_title"]), ws.TITLE_MAX)
        self.assertLessEqual(len(r["untrusted_needs"]), ws.NEEDS_MAX)
        self.assertNotRegex(r["untrusted_title"], "[\x00-\x1f\x7f]")
        self.assertTrue(r["untrusted_title"].startswith("Returned card[31m with bell newline"))
        self.assertEqual(ret["t_run"]["handoff_status"], "reroute")
        unowned = {u["card_id"]: u["reason"] for u in b["unowned"]}
        self.assertEqual(unowned, {"t_un": "no assignee", "t_ghost": "assignee is not a profile in this home"})
        stuck = {s["card_id"]: s["reason"] for s in b["stuck"]}
        self.assertEqual(stuck["t_a3"], "status blocked")
        self.assertTrue(stuck["t_run"].startswith("running, no heartbeat"))
        self.assertNotIn("t_un", stuck)

    def test_client_cards_excluded(self):
        for fmt in ("json", "markdown"):
            code, out, err = run_main(["--home", self.home, "--all", "--format", fmt, "--since-days", "365"])
            self.assertEqual(code, 0)
            self.assertNotIn("t_cl", out)
            self.assertNotIn(self.fx.secrets["client_title"], out + err)
        _, snap, _ = self.snapshot()
        self.assertEqual(snap["client_cards_excluded"], 1)
        self.assertNotIn("client-acme", json.dumps(snap))

    def test_no_secret_or_private_text_in_any_output(self):
        outputs = []
        for fmt in ("json", "markdown"):
            code, out, err = run_main(["--home", self.home, "--all", "--format", fmt, "--since-days", "365"])
            outputs.append(out + err)
        # a refusal path and a partial path, so error messages are covered too
        os.remove(os.path.join(self.fx.beta, "config.yaml"))
        os.symlink(os.path.join(self.fx.beta, ".env"), os.path.join(self.fx.beta, "config.yaml"))
        outputs.append("".join(run_main(["--home", self.home, "--all"])[1:]))
        outputs.append("".join(run_main(["--home", self.home, "--profile", self.fx.secrets["cfg_key"]])[1:]))
        text = "\n".join(outputs)
        self.assertNoSecrets(text)
        for word in ("BODY-", "COMMENT-", "SUMMARY-", "REASON-", "example.invalid", "npx"):
            self.assertNotIn(word, text)

    def test_markdown_render(self):
        code, out, _ = run_main(["--home", self.home, "--profile", "alpha", "--format", "markdown"])
        self.assertEqual(code, 0)
        self.assertIn("# Workforce snapshot", out)
        self.assertIn("### alpha", out)
        self.assertIn("untrusted title `Returned card", out)
        self.assertIn("skill-one 1.2.0", out)
        self.assertNotIn("### beta", out)

    def test_profile_selection(self):
        code, out, _ = run_main(["--home", self.home, "--profile", "beta", "--profile", "beta"])
        self.assertEqual(code, 0)
        self.assertEqual([p["name"] for p in json.loads(out)["profiles"]], ["beta"])


class TestInputsAndExitCodes(Base):
    def test_invalid_profile_names(self):
        for name in ("../alpha", "Alpha", "-x", "a/b", "", ".env", "alpha/../beta"):
            code, out, err = run_main(["--home", self.home, "--profile=" + name])
            self.assertEqual(code, 2, name)
            self.assertEqual(out, "")
            self.assertIn("refused", err)

    def test_unknown_profile(self):
        code, _, err = run_main(["--home", self.home, "--profile", "gamma"])
        self.assertEqual(code, 2)
        self.assertIn("unknown profile", err)

    def test_usage_errors(self):
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as cm:
            ws.main(["--home", self.home])
        self.assertEqual(cm.exception.code, 2)
        self.assertEqual(run_main(["--home", self.home, "--all", "--since-days", "0"])[0], 2)
        self.assertEqual(run_main(["--home", os.path.join(self.tmp, "nope"), "--all"])[0], 2)

    def test_missing_db(self):
        os.remove(self.fx.db)
        code, _, err = run_main(["--home", self.home, "--all"])
        self.assertEqual(code, 2)
        self.assertIn("kanban.db", err)

    def test_symlinked_db_refused(self):
        real = os.path.join(self.tmp, "elsewhere.db")
        os.rename(self.fx.db, real)
        os.symlink(real, self.fx.db)
        self.assertEqual(run_main(["--home", self.home, "--all"])[0], 2)

    def test_partial_exit_and_skipped_line(self):
        os.remove(os.path.join(self.fx.beta, "config.yaml"))
        os.symlink(os.path.join(self.fx.beta, ".env"), os.path.join(self.fx.beta, "config.yaml"))
        code, out, err = run_main(["--home", self.home, "--all"])
        self.assertEqual(code, 3)
        self.assertIn("skipped", err)
        self.assertIn("profiles/beta/config.yaml", err)
        snap = json.loads(out)
        self.assertIsNone({p["name"]: p for p in snap["profiles"]}["beta"]["model"])
        self.assertTrue(any("beta/config.yaml" in s["what"] for s in snap["skipped"]))
        self.assertNotIn(self.tmp, out + err)

    def test_symlinked_skill_dir_not_followed(self):
        os.symlink(os.path.join(self.fx.alpha, "memories"), os.path.join(self.fx.alpha, "skills", "mem"))
        code, out, err = run_main(["--home", self.home, "--profile", "alpha"])
        self.assertEqual(code, 0)
        self.assertIn("symlinked directory not followed", err)
        self.assertNotIn(self.fx.secrets["env"], out + err)

    def test_internal_error_prints_type_only(self):
        secret = fake_openai()
        original = ws.build_snapshot

        def boom(*a, **k):
            raise ValueError("leak " + secret)
        ws.build_snapshot = boom
        try:
            err = io.StringIO()
            with redirect_stderr(err), redirect_stdout(io.StringIO()):
                code = ws._safe_main(["--home", self.home, "--all"])
        finally:
            ws.build_snapshot = original
        self.assertEqual(code, 2)
        self.assertIn("internal error: ValueError", err.getvalue())
        self.assertNotIn(secret, err.getvalue())

    def test_default_home(self):
        self.assertEqual(ws.default_home({"HERMES_HOME": "/x/hh/profiles/alpha"}), os.path.abspath("/x/hh"))
        self.assertEqual(ws.default_home({"HERMES_HOME": "/x/hh"}), os.path.abspath("/x/hh"))
        self.assertIsNone(ws.default_home({}))
        env = dict(os.environ, HERMES_HOME=self.fx.alpha)
        proc = subprocess.run([sys.executable, SCRIPT, "--profile", "alpha"], env=env,
                              capture_output=True, text=True, cwd=self.tmp)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(json.loads(proc.stdout)["profiles"][0]["name"], "alpha")


class TestReadOnly(Base):
    def test_db_hash_unchanged(self):
        before = sha256(self.fx.db)
        for fmt in ("json", "markdown"):
            run_main(["--home", self.home, "--all", "--format", fmt])
        self.assertEqual(sha256(self.fx.db), before)

    def test_db_hash_unchanged_wal(self):
        conn = sqlite3.connect(self.fx.db)
        conn.execute("PRAGMA journal_mode=WAL")
        conn.close()
        before = sha256(self.fx.db)
        code, _, err = run_main(["--home", self.home, "--all"])
        self.assertEqual(code, 0, err)
        self.assertEqual(sha256(self.fx.db), before)

    def test_db_hash_unchanged_wal_with_live_writer(self):
        writer = sqlite3.connect(self.fx.db)
        try:
            writer.execute("PRAGMA journal_mode=WAL")
            writer.execute("UPDATE tasks SET title='Renamed' WHERE id='t_a1'")
            writer.commit()  # the change sits in -wal and -shm exists
            names = [n for n in os.listdir(self.home)
                     if n.startswith("kanban.db") and n != "kanban.db-shm"]
            before = {n: sha256(os.path.join(self.home, n)) for n in names}
            files_before = tree(self.home)
            code, out, err = run_main(["--home", self.home, "--all", "--since-days", "365"])
            self.assertEqual(code, 0, err)
            self.assertEqual({n: sha256(os.path.join(self.home, n)) for n in names}, before)
            self.assertEqual(tree(self.home), files_before)
        finally:
            writer.close()

    def test_write_through_connection_raises(self):
        conn = ws.open_db(self.home)
        try:
            for sql in ("INSERT INTO tasks (id,title,status,created_at) VALUES ('x','x','todo',0)",
                        "UPDATE tasks SET status='done'", "DELETE FROM tasks",
                        "CREATE TABLE evil (x)"):
                with self.assertRaises(sqlite3.Error, msg=sql):
                    conn.execute(sql)
            with self.assertRaises(sqlite3.Error):
                conn.execute("PRAGMA query_only=OFF")
                conn.execute("DELETE FROM tasks")
        finally:
            conn.close()
        check = sqlite3.connect(self.fx.db)
        self.assertEqual(check.execute("SELECT count(*) FROM tasks").fetchone()[0], 9)
        check.close()

    def test_no_files_created_without_out(self):
        cwd = os.path.join(self.tmp, "cwd")
        os.makedirs(cwd)
        before_home, before_cwd = tree(self.home), tree(cwd)
        for fmt in ("json", "markdown"):
            proc = subprocess.run([sys.executable, "-B", SCRIPT, "--home", self.home, "--all",
                                   "--format", fmt], capture_output=True, text=True, cwd=cwd)
            self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(tree(self.home), before_home)
        self.assertEqual(tree(cwd), before_cwd)

    def test_out_creates_only_that_file(self):
        cwd = os.path.join(self.tmp, "cwd")
        os.makedirs(cwd)
        before_home, before_cwd = tree(self.home), tree(cwd)
        out = os.path.join(cwd, "snap.md")
        proc = subprocess.run([sys.executable, "-B", SCRIPT, "--home", self.home, "--all",
                               "--format", "markdown", "--out", out],
                              capture_output=True, text=True, cwd=cwd)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout, "")
        self.assertEqual(tree(self.home), before_home)
        self.assertEqual(tree(cwd), before_cwd | {"snap.md"})
        with open(out, encoding="utf-8") as fh:
            self.assertIn("# Workforce snapshot", fh.read())

    def test_out_refuses_inputs_and_private_files(self):
        targets = [self.fx.db, self.fx.db + "-wal",
                   os.path.join(self.fx.alpha, "config.yaml"),
                   os.path.join(self.fx.alpha, "profile.yaml"),
                   os.path.join(self.fx.alpha, "skills", "skill-one", "SKILL.md"),
                   os.path.join(self.fx.alpha, "skills", "new.md"),
                   os.path.join(self.fx.alpha, "memories", "x.md"),
                   os.path.join(self.fx.alpha, ".env"),
                   os.path.join(self.fx.alpha, "auth.json"),
                   os.path.join(self.tmp, "state.db"),
                   self.fx.alpha]
        for target in targets:
            existed = os.path.exists(target)
            before = sha256(target) if os.path.isfile(target) else None
            code, out, err = run_main(["--home", self.home, "--all", "--out", target])
            self.assertEqual(code, 2, target)
            self.assertIn("refused --out", err)
            self.assertEqual(os.path.exists(target), existed, target)
            if before:
                self.assertEqual(sha256(target), before, target)

    def test_out_does_not_follow_symlink(self):
        victim = os.path.join(self.tmp, "victim.txt")
        write(victim, "keep")
        link = os.path.join(self.tmp, "link.md")
        os.symlink(victim, link)
        code, _, _ = run_main(["--home", self.home, "--all", "--out", link])
        self.assertEqual(code, 2)
        with open(victim, encoding="utf-8") as fh:
            self.assertEqual(fh.read(), "keep")


if __name__ == "__main__":
    unittest.main()
