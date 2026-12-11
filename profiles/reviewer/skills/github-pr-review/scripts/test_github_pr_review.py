#!/usr/bin/env python3
"""Offline tests for github-pr-review. Standard library unittest only.

A fake GitHub API (http.server on 127.0.0.1, ephemeral port, in a thread) serves the
installation-token endpoint, the pull request and the write endpoints, and records every
request. A throwaway RSA key is generated with openssl in a temp dir. The helper runs as a
subprocess with HERMES_HOME pointing at a temp dir and GITHUB_API_URL at the fake.

Run from the repository root:
  python3 -m unittest -v skills/github-pr-review/scripts/test_github_pr_review.py
"""

import base64
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

HELPER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "github-pr-review")
REPO = "ExampleOrg/example-repo"
PR = 7
SHA = "0123456789abcdef0123456789abcdef01234567"
OTHER_SHA = "fedcba9876543210fedcba9876543210fedcba98"
APP_ID = "424242"
INSTALLATION_ID = "777"
TOKEN = "ghs" + "_fake-installation-token-for-tests"  # not a real token format; built so scanners do not flag it
REVIEW_URL = f"https://github.example/{REPO}/pull/{PR}#pullrequestreview-1"
CHECK_URL = f"https://github.example/{REPO}/runs/99"
OTHER_APP_ID = 515151
# The OS user name and home directory the helper sees in every test (LOGNAME/USER/HOME).
FAKE_USER = "revtester"
FAKE_HOME = "/srv/gpr-home-q7z"


def b64url_decode(s):
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def check_url(run_id):
    return f"https://github.example/{REPO}/runs/{run_id}"


def doc_file(filename, status="modified", previous=None):
    """One entry of GET /repos/<repo>/pulls/<n>/files, as GitHub shapes it."""
    entry = {"sha": "1" * 40, "filename": filename, "status": status, "additions": 1, "deletions": 0,
             "changes": 1}
    if previous is not None:
        entry["previous_filename"] = previous
    return entry


def make_run(run_id, status="in_progress", app_id=int(APP_ID), name="agent-review/reviewer", sha=SHA):
    return {"id": run_id, "name": name, "head_sha": sha, "status": status,
            "conclusion": None if status != "completed" else "success",
            "app": {"id": app_id, "slug": "some-app"}, "html_url": check_url(run_id)}


class FakeGitHub:
    """Records requests and keeps the check runs on the fake repo; behaviour is set per test."""

    def __init__(self):
        self.requests = []
        self.pr_state = "open"
        self.head_sha = SHA
        self.fail = {}  # (method, path-suffix without query) -> (status, message)
        self.check_runs = []  # what GET .../commits/<sha>/check-runs returns (it ignores the filters)
        self.next_run_id = 99
        # GET .../pulls/<n>/files serves self.files page by page (per_page and page honoured).
        self.files = []
        self.changed_files = None  # what the PR reports; None means len(self.files)
        self.files_raw = None  # bytes served as the files response instead of JSON, if set
        self.head_after_files = None  # if set, the PR head moves to this sha once files are listed
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, format, *args):
                pass

            def _handle(self):
                length = int(self.headers.get("Content-Length") or 0)
                raw = self.rfile.read(length) if length else b""
                body = json.loads(raw) if raw else None
                path = self.path.split("?", 1)[0]
                fake.requests.append({"method": self.command, "path": self.path,
                                      "auth": self.headers.get("Authorization", ""), "body": body})
                for (method, suffix), (status, message) in fake.fail.items():
                    if self.command == method and path.endswith(suffix):
                        return self._send(status, {"message": message,
                                                   "documentation_url": "https://docs.github.com/rest"})
                if self.command == "POST" and path == f"/app/installations/{INSTALLATION_ID}/access_tokens":
                    return self._send(201, {"token": TOKEN, "expires_at": "2099-01-01T00:00:00Z"})
                if self.headers.get("Authorization") != "Bearer " + TOKEN:
                    return self._send(401, {"message": "Bad credentials"})
                if self.command == "GET" and path == f"/repos/{REPO}/pulls/{PR}":
                    changed = len(fake.files) if fake.changed_files is None else fake.changed_files
                    return self._send(200, {"number": PR, "state": fake.pr_state, "head": {"sha": fake.head_sha},
                                            "changed_files": changed})
                if self.command == "GET" and path == f"/repos/{REPO}/pulls/{PR}/files":
                    if fake.head_after_files:
                        fake.head_sha = fake.head_after_files
                    if fake.files_raw is not None:
                        return self._send_raw(200, fake.files_raw)
                    q = parse_qs(self.path.split("?", 1)[1] if "?" in self.path else "")
                    per_page = int(q.get("per_page", ["30"])[0])
                    page = int(q.get("page", ["1"])[0])
                    return self._send(200, fake.files[(page - 1) * per_page:page * per_page])
                if self.command == "POST" and path == f"/repos/{REPO}/pulls/{PR}/reviews":
                    return self._send(200, {"id": 1, "html_url": REVIEW_URL, "state": (body or {}).get("event")})
                if self.command == "GET" and path.startswith(f"/repos/{REPO}/commits/") and path.endswith("/check-runs"):
                    return self._send(200, {"total_count": len(fake.check_runs), "check_runs": fake.check_runs})
                if self.command == "POST" and path == f"/repos/{REPO}/check-runs":
                    b = body or {}
                    run = make_run(fake.next_run_id, status=b.get("status", "queued"),
                                   name=b.get("name"), sha=b.get("head_sha"))
                    run["conclusion"] = b.get("conclusion")
                    fake.next_run_id += 1
                    fake.check_runs.append(run)
                    return self._send(201, run)
                if self.command == "PATCH" and path.startswith(f"/repos/{REPO}/check-runs/"):
                    run_id = int(path.rsplit("/", 1)[1])
                    for run in fake.check_runs:
                        if run["id"] == run_id:
                            run.update({k: v for k, v in (body or {}).items() if k in ("status", "conclusion")})
                            return self._send(200, run)
                    return self._send(404, {"message": "Not Found"})
                return self._send(404, {"message": "Not Found"})

            def _send(self, status, obj):
                self._send_raw(status, json.dumps(obj).encode())

            def _send_raw(self, status, data):
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            do_GET = do_POST = do_PATCH = _handle

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def stop(self):
        self.server.shutdown()
        self.server.server_close()

    def writes(self):
        """Write requests other than minting the token."""
        return [r for r in self.requests if r["method"] != "GET" and "/access_tokens" not in r["path"]]

    def find(self, method, suffix):
        """Requests by method whose path, without the query string, ends with suffix."""
        return [r for r in self.requests if r["method"] == method and r["path"].split("?", 1)[0].endswith(suffix)]


class HelperTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.keydir = tempfile.mkdtemp(prefix="gpr-key-")
        cls.key = os.path.join(cls.keydir, "key.pem")
        cls.pub = os.path.join(cls.keydir, "pub.pem")
        subprocess.run(["openssl", "genrsa", "-out", cls.key, "2048"], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run(["openssl", "rsa", "-in", cls.key, "-pubout", "-out", cls.pub], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        with open(cls.key) as f:
            cls.key_text = f.read()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.keydir, ignore_errors=True)

    def setUp(self):
        self.fake = FakeGitHub()
        self.tmp = tempfile.mkdtemp(prefix="gpr-test-")
        self.hermes = os.path.join(self.tmp, "hermes-home")
        os.makedirs(self.hermes)
        shutil.copy(self.key, os.path.join(self.hermes, "github-app.pem"))
        self.write_env(role="reviewer")
        self.body = self.write_file("review.md", "## Review\n\nLooks good. No blockers.\n")

    def tearDown(self):
        self.fake.stop()
        shutil.rmtree(self.tmp, ignore_errors=True)

    # -- helpers ---------------------------------------------------------------------

    def write_env(self, role="reviewer", repos="example-repo,other-repo", extra=""):
        lines = [
            "# profile env",
            f'GITHUB_APP_ID="{APP_ID}"',
            f"GITHUB_APP_INSTALLATION_ID='{INSTALLATION_ID}'",
            f"GITHUB_APP_REPOS={repos}",
        ]
        if role is not None:
            lines.append(f"GITHUB_REVIEW_ROLE={role}")
        with open(os.path.join(self.hermes, ".env"), "w") as f:
            f.write("\n".join(lines) + "\n" + extra)

    def write_file(self, name, text):
        path = os.path.join(self.tmp, name)
        with open(path, "w") as f:
            f.write(text)
        return path

    def run_helper(self, *args, env_extra=None, check_output=True):
        env = {
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "HOME": FAKE_HOME,
            "LOGNAME": FAKE_USER,
            "USER": FAKE_USER,
            "HERMES_HOME": self.hermes,
            "GITHUB_API_URL": self.fake.url,
            "LC_ALL": "C",
        }
        env.update(env_extra or {})
        proc = subprocess.run([sys.executable, HELPER] + list(args), env=env, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, text=True, timeout=60)
        if check_output:  # off only where stderr must name the refused marker (e.g. 'ghs_')
            self.assert_no_secrets(proc.stdout + proc.stderr)
        return proc

    def review_args(self, verdict="pass", sha=SHA, body=None, extra=()):
        return ["--repo", REPO, "--pr", str(PR), "--sha", sha, "--verdict", verdict,
                "--body-file", body or self.body] + list(extra)

    def start_args(self):
        return ["--start", "--repo", REPO, "--pr", str(PR), "--sha", SHA]

    def order(self):
        return [(r["method"], r["path"].split("?", 1)[0].split("/")[-1]) for r in self.fake.requests]

    def jwts_sent(self):
        return [r["auth"][len("Bearer "):] for r in self.fake.requests if "/access_tokens" in r["path"]]

    def assert_no_secrets(self, text):
        self.assertNotIn(TOKEN, text)
        self.assertNotIn("ghs_", text)
        self.assertNotIn("BEGIN", text)
        self.assertNotIn(self.key_text.splitlines()[1][:20], text)
        self.assertNotIn("Authorization", text)
        self.assertNotIn("Bearer", text)
        for jwt in self.jwts_sent():
            self.assertNotIn(jwt, text)
            self.assertNotIn(jwt.split(".")[2], text)

    # -- happy paths -----------------------------------------------------------------

    def test_pass_posts_comment_review_and_success_check(self):
        p = self.run_helper(*self.review_args("pass"))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(p.stdout.splitlines(), [REVIEW_URL, CHECK_URL, "success"])
        self.assertEqual(p.stderr, "")
        [review] = self.fake.find("POST", f"/pulls/{PR}/reviews")
        self.assertEqual(review["body"]["event"], "COMMENT")
        self.assertEqual(review["body"]["commit_id"], SHA)
        self.assertIn("Looks good", review["body"]["body"])
        [check] = self.fake.find("POST", "/check-runs")
        b = check["body"]
        self.assertEqual(b["name"], "agent-review/reviewer")
        self.assertEqual(b["head_sha"], SHA)
        self.assertEqual(b["status"], "completed")
        self.assertEqual(b["conclusion"], "success")
        self.assertEqual(b["details_url"], REVIEW_URL)
        self.assertEqual(b["output"]["title"], "reviewer: pass")
        self.assertEqual(b["output"]["summary"],
                         f"Verdict: pass\nReviewed sha: {SHA}\nReview: {REVIEW_URL}")
        self.assertNotIn("Card:", b["output"]["summary"])
        self.assertNotIn("Pyramid:", b["output"]["summary"])
        # Order: mint, GET PR, list check runs, review, check. All calls after minting use the token.
        self.assertEqual(self.order(), [("POST", "access_tokens"), ("GET", str(PR)), ("GET", "check-runs"),
                                        ("POST", "reviews"), ("POST", "check-runs")])
        [listing] = self.fake.find("GET", "/check-runs")
        self.assertEqual(listing["path"].split("?", 1)[0], f"/repos/{REPO}/commits/{SHA}/check-runs")
        self.assertIn("check_name=agent-review%2Freviewer", listing["path"])
        for r in self.fake.requests[1:]:
            self.assertEqual(r["auth"], "Bearer " + TOKEN)

    def test_changes_posts_request_changes_and_failure_check(self):
        self.write_env(role="security")
        p = self.run_helper(*self.review_args("changes"))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(p.stdout.splitlines(), [REVIEW_URL, CHECK_URL, "failure"])
        [review] = self.fake.find("POST", "/reviews")
        self.assertEqual(review["body"]["event"], "REQUEST_CHANGES")
        [check] = self.fake.find("POST", "/check-runs")
        self.assertEqual(check["body"]["name"], "agent-review/security")
        self.assertEqual(check["body"]["conclusion"], "failure")
        self.assertEqual(check["body"]["output"]["title"], "security: changes requested")

    def test_approve_posts_approve(self):
        self.write_env(role="cto")
        p = self.run_helper(*self.review_args("pass", extra=["--approve"]))
        self.assertEqual(p.returncode, 0, p.stderr)
        [review] = self.fake.find("POST", "/reviews")
        self.assertEqual(review["body"]["event"], "APPROVE")
        [check] = self.fake.find("POST", "/check-runs")
        self.assertEqual(check["body"]["name"], "agent-review/cto")
        self.assertEqual(check["body"]["conclusion"], "success")
        self.assertEqual(check["body"]["output"]["summary"],
                         f"Verdict: pass (approved)\nReviewed sha: {SHA}\nReview: {REVIEW_URL}")

    def test_start_posts_only_in_progress_check(self):
        p = self.run_helper(*self.start_args())
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(p.stdout.splitlines(), [CHECK_URL, "in_progress"])
        self.assertEqual(self.fake.find("POST", "/reviews"), [])
        [check] = self.fake.find("POST", "/check-runs")
        self.assertEqual(check["body"]["status"], "in_progress")
        self.assertNotIn("conclusion", check["body"])
        self.assertEqual(check["body"]["name"], "agent-review/reviewer")
        self.assertEqual(check["body"]["head_sha"], SHA)
        self.assertEqual(check["body"]["output"]["title"], "review in progress")
        self.assertEqual(check["body"]["output"]["summary"], f"reviewer review in progress on {SHA}")

    # -- finishing the --start run in place (PATCH) or creating a run (POST) ------------

    def test_final_post_patches_own_in_progress_run(self):
        for status in ("in_progress", "queued"):
            with self.subTest(status=status):
                self.fake.requests.clear()
                self.fake.check_runs[:] = [make_run(55, status=status)]
                p = self.run_helper(*self.review_args("changes"))
                self.assertEqual(p.returncode, 0, p.stderr)
                self.assertEqual(p.stdout.splitlines(), [REVIEW_URL, check_url(55), "failure"])
                self.assertEqual(self.fake.find("POST", "/check-runs"), [])
                [patch] = self.fake.find("PATCH", "/check-runs/55")
                b = patch["body"]
                self.assertEqual(b["status"], "completed")
                self.assertEqual(b["conclusion"], "failure")
                self.assertEqual(b["details_url"], REVIEW_URL)
                self.assertEqual(b["output"]["title"], "reviewer: changes requested")
                self.assertEqual(b["output"]["summary"],
                                 f"Verdict: changes\nReviewed sha: {SHA}\nReview: {REVIEW_URL}")
                self.assertNotIn("name", b)
                self.assertNotIn("head_sha", b)
                self.assertEqual(self.order(), [("POST", "access_tokens"), ("GET", str(PR)),
                                                ("GET", "check-runs"), ("POST", "reviews"), ("PATCH", "55")])

    def test_start_then_final_leaves_one_completed_run(self):
        p = self.run_helper(*self.start_args())
        self.assertEqual(p.returncode, 0, p.stderr)
        p = self.run_helper(*self.review_args("pass"))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(p.stdout.splitlines(), [REVIEW_URL, CHECK_URL, "success"])
        self.assertEqual(len(self.fake.find("POST", "/check-runs")), 1)
        self.assertEqual(len(self.fake.find("PATCH", "/check-runs/99")), 1)
        runs = [r for r in self.fake.check_runs if r["name"] == "agent-review/reviewer" and r["head_sha"] == SHA]
        self.assertEqual(len(runs), 1)
        self.assertEqual((runs[0]["status"], runs[0]["conclusion"]), ("completed", "success"))

    def test_final_post_creates_run_when_no_own_open_run(self):
        cases = {
            "no runs": [],
            "another app's in_progress run": [make_run(55, app_id=OTHER_APP_ID)],
            "own run already completed": [make_run(55, status="completed")],
            "own in_progress run of another name": [make_run(55, name="agent-review/security")],
            "own in_progress run on another sha": [make_run(55, sha=OTHER_SHA)],
        }
        for label, runs in cases.items():
            with self.subTest(case=label):
                self.fake.requests.clear()
                self.fake.check_runs[:] = runs
                self.fake.next_run_id = 99
                p = self.run_helper(*self.review_args("pass"))
                self.assertEqual(p.returncode, 0, p.stderr)
                self.assertEqual(p.stdout.splitlines(), [REVIEW_URL, CHECK_URL, "success"])
                self.assertEqual(self.fake.find("PATCH", "/check-runs/55"), [])
                [post] = self.fake.find("POST", "/check-runs")
                self.assertEqual(post["body"]["name"], "agent-review/reviewer")
                self.assertEqual(post["body"]["head_sha"], SHA)
                self.assertEqual(post["body"]["status"], "completed")

    def test_listing_failure_posts_nothing(self):
        self.fake.fail[("GET", "/check-runs")] = (403, "Resource not accessible by integration")
        p = self.run_helper(*self.review_args("pass"))
        self.assertEqual(p.returncode, 5, p.stderr)
        self.assertEqual(p.stdout, "")
        self.assertIn("listing the check runs failed: HTTP 403", p.stderr)
        self.assertEqual(self.fake.writes(), [])

    def test_patch_failure_after_review_prints_review_url(self):
        self.fake.check_runs[:] = [make_run(55)]
        self.fake.fail[("PATCH", "/check-runs/55")] = (422, "Invalid conclusion")
        p = self.run_helper(*self.review_args("pass"))
        self.assertEqual(p.returncode, 5, p.stderr)
        self.assertEqual(p.stdout.splitlines(), [REVIEW_URL])
        self.assertIn("HTTP 422: Invalid conclusion", p.stderr)
        self.assertIn("do not re-run", p.stderr)

    def test_uppercase_sha_is_normalised(self):
        p = self.run_helper(*self.review_args("pass", sha=SHA.upper()))
        self.assertEqual(p.returncode, 0, p.stderr)
        [check] = self.fake.find("POST", "/check-runs")
        self.assertEqual(check["body"]["head_sha"], SHA)

    # -- JWT and token ---------------------------------------------------------------

    def test_jwt_is_valid_rs256_signed_by_app_key(self):
        p = self.run_helper(*self.review_args("pass"))
        self.assertEqual(p.returncode, 0, p.stderr)
        [jwt] = self.jwts_sent()
        header_b64, payload_b64, sig_b64 = jwt.split(".")
        header = json.loads(b64url_decode(header_b64))
        payload = json.loads(b64url_decode(payload_b64))
        self.assertEqual(header, {"alg": "RS256", "typ": "JWT"})
        self.assertEqual(payload["iss"], APP_ID)
        self.assertEqual(payload["exp"] - payload["iat"], 600)
        data = os.path.join(self.tmp, "signing-input")
        sig = os.path.join(self.tmp, "sig.bin")
        with open(data, "wb") as f:
            f.write(f"{header_b64}.{payload_b64}".encode())
        with open(sig, "wb") as f:
            f.write(b64url_decode(sig_b64))
        v = subprocess.run(["openssl", "dgst", "-sha256", "-verify", self.pub, "-signature", sig, data],
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        self.assertEqual(v.returncode, 0, v.stdout + v.stderr)
        self.assertIn("Verified OK", v.stdout)

    def test_token_request_is_narrowed_to_app_repos(self):
        p = self.run_helper(*self.review_args("pass"))
        self.assertEqual(p.returncode, 0, p.stderr)
        [mint] = self.fake.find("POST", "/access_tokens")
        self.assertEqual(mint["path"], f"/app/installations/{INSTALLATION_ID}/access_tokens")
        self.assertEqual(mint["body"], {"repositories": ["example-repo", "other-repo"]})

    def test_real_env_overrides_dotenv(self):
        p = self.run_helper(*self.review_args("pass"), env_extra={"GITHUB_REVIEW_ROLE": "cto"})
        self.assertEqual(p.returncode, 0, p.stderr)
        [check] = self.fake.find("POST", "/check-runs")
        self.assertEqual(check["body"]["name"], "agent-review/cto")

    # -- refusals: PR state (exit 3) ---------------------------------------------------

    def test_head_moved_refuses_without_writes(self):
        self.fake.head_sha = OTHER_SHA
        p = self.run_helper(*self.review_args("pass"))
        self.assertEqual(p.returncode, 3, p.stderr)
        self.assertEqual(p.stdout, "")
        self.assertIn("head moved", p.stderr)
        self.assertEqual(self.fake.writes(), [])

    def test_head_moved_refuses_start_without_writes(self):
        self.fake.head_sha = OTHER_SHA
        p = self.run_helper("--start", "--repo", REPO, "--pr", str(PR), "--sha", SHA)
        self.assertEqual(p.returncode, 3, p.stderr)
        self.assertEqual(self.fake.writes(), [])

    def test_closed_pr_refuses_without_writes(self):
        for state in ("closed", "merged"):
            self.fake.requests.clear()
            self.fake.pr_state = state
            p = self.run_helper(*self.review_args("pass"))
            self.assertEqual(p.returncode, 3, p.stderr)
            self.assertEqual(self.fake.writes(), [])

    def test_malformed_sha_refuses_before_any_request(self):
        for bad in ("0123456", SHA[:-1], SHA + "0", "g" * 40, "HEAD", ""):
            with self.subTest(sha=bad):
                p = self.run_helper(*self.review_args("pass", sha=bad))
                self.assertEqual(p.returncode, 3, p.stderr)
                self.assertEqual(self.fake.requests, [])
        p = self.run_helper("--start", "--repo", REPO, "--pr", str(PR), "--sha", "abc123")
        self.assertEqual(p.returncode, 3, p.stderr)
        self.assertEqual(self.fake.requests, [])

    # -- refusals: hygiene (exit 4) ----------------------------------------------------

    def test_secret_patterns_in_body_refuse_before_any_request(self):
        samples = [
            "token ghs_abcdefghijklmnop",
            "ghp_0123456789abcdef",
            "github_pat_11ABCDEF",
            "glpat-abcdefghij",
            "-----BEGIN RSA PRIVATE KEY-----",
            "-----BEGIN OPENSSH PRIVATE KEY-----",
            "xoxb-1234-5678",
            "xoxp-1234-5678",
            "xoxa-1234-5678",
            "see /Users/someone/notes.md",
        ]
        for text in samples:
            with self.subTest(text=text):
                body = self.write_file("bad.md", "## Review\n\n" + text + "\n")
                p = self.run_helper(*self.review_args("pass", body=body), check_output=False)
                self.assertEqual(p.returncode, 4, p.stderr)
                self.assertEqual(p.stdout, "")
                self.assertNotIn(text, p.stderr)
                self.assertEqual(self.fake.requests, [])

    def test_local_markers_in_body_refuse_before_any_request(self):
        samples = {
            "card id": "Follow-up is on card t_0a1b2c3d.",
            "card id in a path": "see work/t_1234abcd/t_0a1b2c3d/00-index.md",
            "org-workdir": "Pyramid: org-workdir/root/card/00-index.md",
            "Google Drive": "Notes are in Google Drive.",
            ".hermes/": "the key is under .hermes/profiles/reviewer",
            "~/": "cloned to ~/git/example-repo",
            ".localdomain": "built on laptop.localdomain",
        }
        for label, text in samples.items():
            with self.subTest(marker=label):
                body = self.write_file("bad.md", "## Review\n\n" + text + "\n")
                p = self.run_helper(*self.review_args("pass", body=body))
                self.assertEqual(p.returncode, 4, p.stderr)
                self.assertEqual(p.stdout, "")
                self.assertIn("refused: the review body contains", p.stderr)
                self.assertEqual(self.fake.requests, [])

    def test_user_name_in_body_refuses(self):
        for text in (f"Thanks {FAKE_USER}!", f"Reviewed by {FAKE_USER.upper()}.", f"({FAKE_USER.title()})"):
            with self.subTest(text=text):
                body = self.write_file("user.md", "## Review\n\n" + text + "\n")
                p = self.run_helper(*self.review_args("pass", body=body))
                self.assertEqual(p.returncode, 4, p.stderr)
                self.assertIn("local user name", p.stderr)
                self.assertNotIn(FAKE_USER, p.stderr.lower())
                self.assertEqual(self.fake.requests, [])

    def test_user_name_inside_a_longer_word_is_allowed(self):
        body = self.write_file("ok.md", f"## Review\n\nThe {FAKE_USER}s fixture and pre{FAKE_USER} are fine.\n")
        p = self.run_helper(*self.review_args("pass", body=body))
        self.assertEqual(p.returncode, 0, p.stderr)

    def test_short_t_prefix_that_is_not_a_card_id_is_allowed(self):
        body = self.write_file("ok.md", "## Review\n\nThe t_test helper and t_0a1b2c3d4 are fine.\n")
        p = self.run_helper(*self.review_args("pass", body=body))
        self.assertEqual(p.returncode, 0, p.stderr)

    def test_home_path_in_body_refuses(self):
        body = self.write_file("home.md", f"## Review\n\nSee {FAKE_HOME}/project/file.py\n")
        p = self.run_helper(*self.review_args("pass", body=body))
        self.assertEqual(p.returncode, 4, p.stderr)
        self.assertIn("home directory", p.stderr)
        self.assertNotIn(FAKE_HOME, p.stderr)
        self.assertEqual(self.fake.requests, [])

    def test_card_and_pyramid_flags_no_longer_exist(self):
        for extra in (["--card", "x1"], ["--pyramid", "x/00-index.md"]):
            with self.subTest(flag=extra[0]):
                p = self.run_helper(*self.review_args("pass", extra=extra))
                self.assertEqual(p.returncode, 2, p.stderr)
                self.assertEqual(self.fake.requests, [])
                p = self.run_helper(*(self.start_args() + extra))
                self.assertEqual(p.returncode, 2, p.stderr)
                self.assertEqual(self.fake.requests, [])

    # -- docs-only fast path ------------------------------------------------------------

    def docs_args(self, sha=SHA):
        return ["--docs-only", "--repo", REPO, "--pr", str(PR), "--sha", sha]

    def assert_refused_nothing_posted(self, p, code, needle):
        self.assertEqual(p.returncode, code, p.stderr)
        self.assertEqual(p.stdout, "")
        self.assertIn(needle, p.stderr)
        self.assertEqual(self.fake.writes(), [])

    def test_docs_only_passes_for_security_and_cto(self):
        for role in ("security", "cto"):
            with self.subTest(role=role):
                self.fake.requests.clear()
                self.fake.check_runs[:] = []
                self.fake.next_run_id = 99
                self.write_env(role=role)
                self.fake.files = [doc_file("README.md"), doc_file("LICENSE", "added"),
                                   doc_file("CONTRIBUTING.md"), doc_file("INSTALL.md", "removed")]
                p = self.run_helper(*self.docs_args())
                self.assertEqual(p.returncode, 0, p.stderr)
                self.assertEqual(p.stdout.splitlines(), [CHECK_URL, "success"])
                self.assertEqual(p.stderr, "")
                self.assertEqual(self.fake.find("POST", "/reviews"), [])
                [check] = self.fake.find("POST", "/check-runs")
                b = check["body"]
                self.assertEqual(b["name"], f"agent-review/{role}")
                self.assertEqual(b["head_sha"], SHA)
                self.assertEqual((b["status"], b["conclusion"]), ("completed", "success"))
                self.assertEqual(b["output"], {"title": f"{role}: not required",
                                               "summary": "not required: docs-only"})
                # Order: mint, PR, files, PR again (head re-read before posting), list runs, post.
                self.assertEqual(self.order(), [("POST", "access_tokens"), ("GET", str(PR)), ("GET", "files"),
                                                ("GET", str(PR)), ("GET", "check-runs"), ("POST", "check-runs")])
                [files] = self.fake.find("GET", "/files")
                self.assertIn("per_page=100", files["path"])
                self.assertIn("page=1", files["path"])

    def test_docs_only_completes_own_start_run_in_place(self):
        self.write_env(role="security")
        self.fake.files = [doc_file("README.md")]
        self.fake.check_runs[:] = [make_run(55, name="agent-review/security")]
        p = self.run_helper(*self.docs_args())
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(p.stdout.splitlines(), [check_url(55), "success"])
        self.assertEqual(self.fake.find("POST", "/check-runs"), [])
        [patch] = self.fake.find("PATCH", "/check-runs/55")
        self.assertEqual(patch["body"]["conclusion"], "success")
        self.assertEqual(patch["body"]["output"]["summary"], "not required: docs-only")

    def test_docs_only_refused_for_reviewer_before_any_request(self):
        self.write_env(role="reviewer")
        self.fake.files = [doc_file("README.md")]
        p = self.run_helper(*self.docs_args())
        self.assert_refused_nothing_posted(p, 3, "not available to the reviewer role")
        self.assertEqual(self.fake.requests, [])

    def test_docs_only_refuses_non_docs_files(self):
        cases = {
            "one extra file": [doc_file("README.md"), doc_file("scripts/tool.py")],
            "nested README": [doc_file("docs/README.md")],
            "nested LICENSE": [doc_file("README.md"), doc_file("sub/LICENSE")],
            "lower case": [doc_file("readme.md")],
            "suffix": [doc_file("README.md.bak")],
            "prefix": [doc_file("OLD_README.md")],
            "leading slash": [doc_file("/README.md")],
            "dot segment": [doc_file("./README.md")],
            "trailing space": [doc_file("README.md ")],
        }
        for label, files in cases.items():
            for role in ("security", "cto"):
                with self.subTest(case=label, role=role):
                    self.fake.requests.clear()
                    self.write_env(role=role)
                    self.fake.files = files
                    p = self.run_helper(*self.docs_args())
                    self.assert_refused_nothing_posted(p, 3, "not docs-only")
                    self.assertIn("is not one of the top-level docs-only paths", p.stderr)
                    self.assertEqual(self.fake.find("GET", "/check-runs"), [])

    def test_docs_only_refuses_renames_and_copies(self):
        cases = {
            "renamed from a code path to README.md": doc_file("README.md", "renamed", "setup.py"),
            "renamed from README.md to another path": doc_file("docs/intro.md", "renamed", "README.md"),
            "renamed between allowed paths": doc_file("INSTALL.md", "renamed", "README.md"),
            "copied to README.md": doc_file("README.md", "copied", "LICENSE"),
            "previous_filename without a rename status": doc_file("README.md", "modified", "run.sh"),
        }
        self.write_env(role="security")
        for label, f in cases.items():
            with self.subTest(case=label):
                self.fake.requests.clear()
                self.fake.files = [doc_file("LICENSE"), f]
                p = self.run_helper(*self.docs_args())
                self.assert_refused_nothing_posted(p, 3, "renames and copies always need a review")

    def test_docs_only_refuses_empty_file_list(self):
        self.write_env(role="cto")
        self.fake.files = []
        p = self.run_helper(*self.docs_args())
        self.assert_refused_nothing_posted(p, 3, "the PR has no changed files")

    def test_docs_only_reads_every_page(self):
        self.write_env(role="security")
        allowed = sorted(("README.md", "LICENSE", "CONTRIBUTING.md", "INSTALL.md"))
        page1 = [doc_file(allowed[i % 4]) for i in range(100)]
        with self.subTest(case="extra file on page 2 refuses"):
            self.fake.files = page1 + [doc_file("README.md"), doc_file("src/app.py")]
            p = self.run_helper(*self.docs_args())
            self.assert_refused_nothing_posted(p, 3, "'src/app.py' is not one of the top-level docs-only paths")
            pages = [r["path"] for r in self.fake.find("GET", "/files")]
            self.assertEqual(len(pages), 2)
            self.assertIn("page=2", pages[1])
        with self.subTest(case="all pages allowed passes"):
            self.fake.requests.clear()
            self.fake.files = page1 * 2 + [doc_file("LICENSE")]
            p = self.run_helper(*self.docs_args())
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertEqual(len(self.fake.find("GET", "/files")), 3)
        with self.subTest(case="exactly 100 files reads an empty page 2"):
            self.fake.requests.clear()
            self.fake.check_runs[:] = []
            self.fake.files = page1
            p = self.run_helper(*self.docs_args())
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertEqual(len(self.fake.find("GET", "/files")), 2)

    def test_docs_only_refuses_incomplete_or_ambiguous_list(self):
        self.write_env(role="security")
        cases = {
            "fewer files than changed_files": dict(files=[doc_file("README.md")], changed=2),
            "more files than changed_files": dict(files=[doc_file("README.md"), doc_file("LICENSE")], changed=1),
            "no changed_files count": dict(files=[doc_file("README.md")], changed="many"),
            "at GitHub's 3000-file listing limit": dict(files=[doc_file("README.md")], changed=3000),
        }
        for label, c in cases.items():
            with self.subTest(case=label):
                self.fake.requests.clear()
                self.fake.files = c["files"]
                self.fake.changed_files = c["changed"]
                p = self.run_helper(*self.docs_args())
                self.assert_refused_nothing_posted(p, 5, "listing the pull request files failed")

    def test_docs_only_refuses_when_files_cannot_be_fetched(self):
        self.write_env(role="cto")
        self.fake.files = [doc_file("README.md")]
        with self.subTest(case="HTTP error"):
            self.fake.fail[("GET", "/files")] = (500, "Server Error")
            p = self.run_helper(*self.docs_args())
            self.assert_refused_nothing_posted(p, 5, "listing the pull request files failed: HTTP 500")
            self.fake.fail.clear()
        bad = {
            "not JSON": (b"<html>oops</html>", "response is not JSON"),
            "truncated JSON": (b'[{"filename": "README.md"', "response is not JSON"),
            "an object instead of a list": (b'{"filename": "README.md"}', "is not a JSON list"),
            "an entry without a file name": (b'[{"status": "modified"}]', "without a file name"),
            "a file name that is not a string": (b'[{"filename": ["README.md"]}]', "without a file name"),
        }
        for label, (raw, needle) in bad.items():
            with self.subTest(case=label):
                self.fake.requests.clear()
                self.fake.files_raw = raw
                p = self.run_helper(*self.docs_args())
                self.assert_refused_nothing_posted(p, 5, needle)
        with self.subTest(case="unreachable API"):
            port = self.fake.server.server_address[1]
            self.fake.stop()
            p = self.run_helper(*self.docs_args(), env_extra={"GITHUB_API_URL": f"http://127.0.0.1:{port}"})
            self.fake = FakeGitHub()  # tearDown stops it again
            self.assertEqual(p.returncode, 5, p.stderr)
            self.assertEqual(p.stdout, "")

    def test_docs_only_refuses_when_head_moves_while_listing(self):
        self.write_env(role="security")
        self.fake.files = [doc_file("README.md")]
        self.fake.head_after_files = OTHER_SHA
        p = self.run_helper(*self.docs_args())
        self.assert_refused_nothing_posted(p, 3, f"head moved to {OTHER_SHA}")
        self.assertEqual(len(self.fake.find("GET", "/files")), 1)
        self.assertEqual(self.fake.find("GET", "/check-runs"), [])

    def test_docs_only_refuses_when_head_already_moved(self):
        self.write_env(role="security")
        self.fake.files = [doc_file("README.md")]
        self.fake.head_sha = OTHER_SHA
        p = self.run_helper(*self.docs_args())
        self.assert_refused_nothing_posted(p, 3, "head moved")
        self.assertEqual(self.fake.find("GET", "/files"), [])

    def test_docs_only_takes_no_review_arguments_and_no_file_list(self):
        self.write_env(role="security")
        cases = [
            ["--verdict", "pass"], ["--approve"], ["--body-file", "x.md"], ["--start"],
            ["--files", "README.md"], ["--docs-only-files", "README.md"],
        ]
        for extra in cases:
            with self.subTest(extra=extra):
                p = self.run_helper(*(self.docs_args() + extra))
                self.assertEqual(p.returncode, 2, p.stderr)
                self.assertEqual(self.fake.requests, [])

    def test_docs_only_ignores_caller_environment(self):
        # No variable can assert docs-only: the helper always lists the files itself.
        self.write_env(role="security", extra="GITHUB_DOCS_ONLY=1\nDOCS_ONLY=true\n")
        self.fake.files = [doc_file("README.md"), doc_file("Makefile")]
        p = self.run_helper(*self.docs_args(), env_extra={"GITHUB_DOCS_ONLY": "1", "DOCS_ONLY": "true",
                                                          "GITHUB_PR_FILES": "README.md"})
        self.assert_refused_nothing_posted(p, 3, "'Makefile' is not one of the top-level docs-only paths")

    def test_docs_only_check_failure_reports_api_error(self):
        self.write_env(role="cto")
        self.fake.files = [doc_file("README.md")]
        self.fake.fail[("POST", "/check-runs")] = (422, "Invalid head_sha")
        p = self.run_helper(*self.docs_args())
        self.assertEqual(p.returncode, 5, p.stderr)
        self.assertEqual(p.stdout, "")
        self.assertIn("HTTP 422: Invalid head_sha", p.stderr)
        self.assertEqual(self.fake.find("POST", "/reviews"), [])

    # -- usage and configuration (exit 2) ----------------------------------------------

    def test_approve_with_changes_is_usage_error(self):
        p = self.run_helper(*self.review_args("changes", extra=["--approve"]))
        self.assertEqual(p.returncode, 2, p.stderr)
        self.assertEqual(self.fake.requests, [])

    def test_missing_role_is_config_error(self):
        self.write_env(role=None)
        p = self.run_helper(*self.review_args("pass"))
        self.assertEqual(p.returncode, 2, p.stderr)
        self.assertIn("GITHUB_REVIEW_ROLE", p.stderr)
        self.assertEqual(self.fake.requests, [])

    def test_role_outside_allowed_set_is_config_error(self):
        for role in ("security-engineer", "platform-engineer", "admin", "Reviewer"):
            with self.subTest(role=role):
                self.write_env(role=role)
                p = self.run_helper(*self.review_args("pass"))
                self.assertEqual(p.returncode, 2, p.stderr)
                self.assertEqual(self.fake.requests, [])

    def test_no_role_flag_exists(self):
        p = self.run_helper(*self.review_args("pass", extra=["--role", "cto"]))
        self.assertEqual(p.returncode, 2, p.stderr)
        self.assertEqual(self.fake.requests, [])

    def test_missing_key_is_config_error(self):
        os.remove(os.path.join(self.hermes, "github-app.pem"))
        p = self.run_helper(*self.review_args("pass"))
        self.assertEqual(p.returncode, 2, p.stderr)
        self.assertEqual(self.fake.requests, [])

    def test_invalid_key_is_config_error(self):
        with open(os.path.join(self.hermes, "github-app.pem"), "w") as f:
            f.write("not a key\n")
        p = self.run_helper(*self.review_args("pass"))
        self.assertEqual(p.returncode, 2, p.stderr)
        self.assertEqual(self.fake.requests, [])

    def test_missing_body_file_is_usage_error(self):
        p = self.run_helper(*self.review_args("pass", body=os.path.join(self.tmp, "nope.md")))
        self.assertEqual(p.returncode, 2, p.stderr)
        self.assertEqual(self.fake.requests, [])

    def test_repo_outside_app_repos_is_config_error(self):
        self.write_env(repos="other-repo")
        p = self.run_helper(*self.review_args("pass"))
        self.assertEqual(p.returncode, 2, p.stderr)
        self.assertEqual(self.fake.requests, [])

    def test_missing_required_review_args_is_usage_error(self):
        p = self.run_helper("--repo", REPO, "--pr", str(PR), "--sha", SHA, "--verdict", "pass")
        self.assertEqual(p.returncode, 2, p.stderr)
        p = self.run_helper("--start", "--repo", REPO, "--pr", str(PR), "--sha", SHA, "--verdict", "pass")
        self.assertEqual(p.returncode, 2, p.stderr)
        self.assertEqual(self.fake.requests, [])

    def test_plain_http_to_non_local_api_is_refused(self):
        p = self.run_helper(*self.review_args("pass"), env_extra={"GITHUB_API_URL": "http://example.com"})
        self.assertEqual(p.returncode, 2, p.stderr)
        self.assertEqual(self.fake.requests, [])

    # -- API errors (exit 5) -------------------------------------------------------------

    def test_review_422_reports_status_and_message_only(self):
        self.fake.fail[("POST", "/reviews")] = (422, "Validation Failed")
        p = self.run_helper(*self.review_args("pass"))
        self.assertEqual(p.returncode, 5, p.stderr)
        self.assertEqual(p.stdout, "")
        self.assertIn("HTTP 422", p.stderr)
        self.assertIn("Validation Failed", p.stderr)
        self.assertNotIn("documentation_url", p.stderr)
        self.assertNotIn("commit_id", p.stderr)
        self.assertEqual(self.fake.find("POST", "/check-runs"), [])

    def test_check_failure_after_review_prints_review_url(self):
        self.fake.fail[("POST", "/check-runs")] = (422, "Invalid head_sha")
        p = self.run_helper(*self.review_args("pass"))
        self.assertEqual(p.returncode, 5, p.stderr)
        self.assertEqual(p.stdout.splitlines(), [REVIEW_URL])
        self.assertIn("HTTP 422: Invalid head_sha", p.stderr)
        self.assertIn("do not re-run", p.stderr)

    def test_mint_failure_is_api_error_without_writes(self):
        self.fake.fail[("POST", "/access_tokens")] = (401, "A JSON web token could not be decoded")
        p = self.run_helper(*self.review_args("pass"))
        self.assertEqual(p.returncode, 5, p.stderr)
        self.assertIn("HTTP 401", p.stderr)
        self.assertEqual(self.fake.writes(), [])
        self.assertEqual(self.fake.find("GET", f"/pulls/{PR}"), [])

    def test_unreachable_api_is_network_error(self):
        port = self.fake.server.server_address[1]
        self.fake.stop()
        p = self.run_helper(*self.review_args("pass"), env_extra={"GITHUB_API_URL": f"http://127.0.0.1:{port}"})
        self.fake = FakeGitHub()  # tearDown stops it again
        self.assertEqual(p.returncode, 5, p.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
