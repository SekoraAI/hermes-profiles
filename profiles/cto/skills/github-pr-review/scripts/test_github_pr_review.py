#!/usr/bin/env python3
"""Offline tests for github-pr-review. Standard library unittest only (Python 3.9 or newer).

A fake GitHub API (http.server on 127.0.0.1, ephemeral port, in a thread) serves the App,
the installation-token endpoints, the repository, the pull request, the comparison, the
reviews and the check runs, and records every request. A throwaway RSA key is generated
with openssl in a temp dir. The helper runs as a subprocess with HERMES_HOME pointing at a
temp dir and GITHUB_API_URL at the fake.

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

try:
    import pwd
except ImportError:  # not on POSIX
    pwd = None

HELPER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "github-pr-review")
REPO = "ExampleOrg/example-repo"
PR = 7
SHA = "0123456789abcdef0123456789abcdef01234567"
OTHER_SHA = "fedcba9876543210fedcba9876543210fedcba98"
THIRD_SHA = "c" * 40
# What a pass on SHA writes on each stale CHANGES_REQUESTED review of its own App it dismisses.
DISMISS_MESSAGE = "Superseded by the passing review at 0123456."
BASE_SHA = "a" * 40
APP_ID = "424242"
APP_SLUG = "example-review-app"
BOT_LOGIN = APP_SLUG + "[bot]"
INSTALLATION_ID = "777"
TOKEN = "ghs" + "_fake-installation-token-for-tests"  # not a real token format; built so scanners do not flag it
REVIEW_URL = f"https://github.example/{REPO}/pull/{PR}#pullrequestreview-1"
# The id of the review the fake posts: higher than every review a test seeds, as on GitHub,
# where a later review has a higher id. (Its URL stays REVIEW_URL.)
POSTED_REVIEW_ID = 5000
# The one stderr line of a pass that finds nothing to dismiss.
NO_STALE_LINE = "github-pr-review: no stale CHANGES_REQUESTED review of this App to dismiss\n"
OLD_REVIEW_URL = f"https://github.example/{REPO}/pull/{PR}#pullrequestreview-5"
CHECK_URL = f"https://github.example/{REPO}/runs/99"
OTHER_APP_ID = 515151
# What the helper asks for: contents:read only on the docs-only path (the comparison).
TOKEN_PERMISSIONS = {"pull_requests": "write", "checks": "write"}
DOCS_ONLY_TOKEN_PERMISSIONS = {"contents": "read", "pull_requests": "write", "checks": "write"}
# The OS user name and home directory the helper sees in every test (LOGNAME/USER/HOME).
FAKE_USER = "revtester"
FAKE_HOME = "/srv/gpr-home-q7z"
# Made-up identifiers in the shapes the hygiene check refuses, built at run time so a
# scan of this file for real ones stays clean.
CARD = "t" + "_" + "0a1b2c3d"
SESSION_LOCAL = "local" + "-" + "5e" * 32
SESSION_STAMPED = "20990101" + "_" + "000000" + "_" + "a1b2c3"


def b64url_decode(s):
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def check_url(run_id):
    return f"https://github.example/{REPO}/runs/{run_id}"


def doc_file(filename, status="modified", previous=None):
    """One entry of the files list of GET /repos/<repo>/compare/<base>...<head>."""
    entry = {"sha": "1" * 40, "filename": filename, "status": status, "additions": 1, "deletions": 0,
             "changes": 1}
    if previous is not None:
        entry["previous_filename"] = previous
    return entry


def make_run(run_id, status="in_progress", app_id=int(APP_ID), name="agent-review/reviewer", sha=SHA,
             conclusion=None):
    if status == "completed" and conclusion is None:
        conclusion = "success"
    return {"id": run_id, "name": name, "head_sha": sha, "status": status, "conclusion": conclusion,
            "app": {"id": app_id, "slug": "some-app"}, "html_url": check_url(run_id)}


def make_review(review_id=5, state="COMMENTED", login=BOT_LOGIN, sha=SHA, url=OLD_REVIEW_URL):
    return {"id": review_id, "user": {"login": login, "type": "Bot"}, "commit_id": sha, "state": state,
            "html_url": url}


class FakeGitHub:
    """Records requests and keeps the reviews and check runs on the fake repo; behaviour is set per test."""

    EVENT_STATE = {"COMMENT": "COMMENTED", "APPROVE": "APPROVED", "REQUEST_CHANGES": "CHANGES_REQUESTED"}

    def __init__(self):
        self.requests = []
        self.pr_state = "open"
        self.head_sha = SHA
        self.base_ref = "main"
        self.default_branch = "main"
        self.app = {"id": int(APP_ID), "slug": APP_SLUG}
        self.fail = {}  # (method, path-suffix without query) -> (status, message)
        # (method, path-suffix) -> (n, status, message): fail that request from its n-th call on
        # (1-based), e.g. only the second listing of the reviews.
        self.fail_from = {}
        self.dismiss_state = None  # if set, the state a dismissal answers with (and does not apply)
        self.review_answer_without_id = False  # answer a posted review without its id
        self.redirect = {}  # (method, path-suffix without query) -> Location
        self.truncate = set()  # (method, path-suffix): send a cut-off body
        self.check_runs = []  # what GET .../commits/<sha>/check-runs returns (it ignores the filters)
        self.next_run_id = 99
        self.reviews = []  # what GET .../pulls/<n>/reviews returns (per_page and page honoured)
        # GET .../compare/<base>...<head> serves self.files as the comparison's files.
        self.files = []
        self.pr_files = None  # what the PR-level GET .../pulls/<n>/files would serve (must not be used)
        self.changed_files = None  # what the PR reports; None means len(self.files)
        self.compare_raw = None  # bytes served as the compare response instead of JSON, if set
        # Applied once the comparison has been served (a change between the two PR reads):
        self.head_after_compare = None
        self.base_ref_after_compare = None
        self.changed_files_after_compare = None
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
                for (method, suffix), (nth, status, message) in fake.fail_from.items():
                    if self.command == method and path.endswith(suffix) and len(fake.find(method, suffix)) >= nth:
                        return self._send(status, {"message": message,
                                                   "documentation_url": "https://docs.github.com/rest"})
                for (method, suffix), location in fake.redirect.items():
                    if self.command == method and path.endswith(suffix):
                        self.send_response(302)
                        self.send_header("Location", location)
                        self.send_header("Content-Length", "0")
                        self.end_headers()
                        return None
                for (method, suffix) in fake.truncate:
                    if self.command == method and path.endswith(suffix):
                        self.send_response(201)
                        self.send_header("Content-Type", "application/json")
                        self.send_header("Content-Length", "500")
                        self.end_headers()
                        self.wfile.write(b'{"id": 1')
                        self.close_connection = True
                        return None
                if self.command == "GET" and path == "/app":  # JWT auth
                    return self._send(200, fake.app)
                if self.command == "POST" and path == f"/app/installations/{INSTALLATION_ID}/access_tokens":
                    return self._send(201, {"token": TOKEN, "expires_at": "2099-01-01T00:00:00Z"})
                if self.headers.get("Authorization") != "Bearer " + TOKEN:
                    return self._send(401, {"message": "Bad credentials"})
                if self.command == "DELETE" and path == "/installation/token":
                    return self._send_raw(204, b"")
                if self.command == "GET" and path == f"/repos/{REPO}":
                    return self._send(200, {"full_name": REPO, "default_branch": fake.default_branch})
                if self.command == "GET" and path == f"/repos/{REPO}/pulls/{PR}":
                    changed = len(fake.files) if fake.changed_files is None else fake.changed_files
                    return self._send(200, {"number": PR, "state": fake.pr_state, "head": {"sha": fake.head_sha},
                                            "base": {"ref": fake.base_ref, "sha": BASE_SHA},
                                            "changed_files": changed})
                if self.command == "GET" and path == f"/repos/{REPO}/pulls/{PR}/files":
                    return self._send(200, fake.pr_files if fake.pr_files is not None else fake.files)
                if self.command == "GET" and path.startswith(f"/repos/{REPO}/compare/"):
                    if fake.head_after_compare:
                        fake.head_sha = fake.head_after_compare
                    if fake.base_ref_after_compare:
                        fake.base_ref = fake.base_ref_after_compare
                    if fake.changed_files_after_compare is not None:
                        fake.changed_files = fake.changed_files_after_compare
                    if fake.compare_raw is not None:
                        return self._send_raw(200, fake.compare_raw)
                    return self._send(200, {"status": "ahead", "files": fake.files})
                if self.command == "GET" and path == f"/repos/{REPO}/pulls/{PR}/reviews":
                    q = parse_qs(self.path.split("?", 1)[1] if "?" in self.path else "")
                    per_page = int(q.get("per_page", ["30"])[0])
                    page = int(q.get("page", ["1"])[0])
                    return self._send(200, fake.reviews[(page - 1) * per_page:page * per_page])
                if self.command == "POST" and path == f"/repos/{REPO}/pulls/{PR}/reviews":
                    b = body or {}
                    review = make_review(POSTED_REVIEW_ID, state=fake.EVENT_STATE.get(b.get("event")),
                                         sha=b.get("commit_id"), url=REVIEW_URL)
                    fake.reviews.append(review)
                    if fake.review_answer_without_id:
                        return self._send(200, {k: v for k, v in review.items() if k != "id"})
                    return self._send(200, review)
                if self.command == "PUT" and path.startswith(f"/repos/{REPO}/pulls/{PR}/reviews/") \
                        and path.endswith("/dismissals"):
                    review_id = int(path.split("/")[-2])
                    for review in fake.reviews:
                        if review["id"] == review_id:
                            # GitHub dismisses only a review that changed the PR's state.
                            if review["state"] not in ("CHANGES_REQUESTED", "APPROVED"):
                                return self._send(422, {"message": "Can not dismiss a "
                                                        f"{review['state'].lower()} pull request review"})
                            if fake.dismiss_state is not None:
                                return self._send(200, dict(review, state=fake.dismiss_state))
                            review["state"] = "DISMISSED"
                            return self._send(200, review)
                    return self._send(404, {"message": "Not Found"})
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

            do_GET = do_POST = do_PATCH = do_PUT = do_DELETE = _handle

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def stop(self):
        self.server.shutdown()
        self.server.server_close()

    def writes(self):
        """Write requests other than minting and revoking the token."""
        return [r for r in self.requests if r["method"] != "GET" and "/access_tokens" not in r["path"]
                and r["path"] != "/installation/token"]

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
        self.key_path = os.path.join(self.hermes, "github-app.pem")
        shutil.copy(self.key, self.key_path)
        os.chmod(self.key_path, 0o600)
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
        with open(path, "w", encoding="utf-8") as f:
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

    def check_only_args(self, verdict="pass", extra=()):
        return ["--check-only", "--repo", REPO, "--pr", str(PR), "--sha", SHA, "--verdict", verdict] + list(extra)

    def order(self):
        return [(r["method"], r["path"].split("?", 1)[0].split("/")[-1]) for r in self.fake.requests]

    def jwts_sent(self):
        return [r["auth"][len("Bearer "):] for r in self.fake.requests
                if "/access_tokens" in r["path"] or r["path"] == "/app"]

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

    def assert_token_revoked_last(self):
        last = self.fake.requests[-1]
        self.assertEqual((last["method"], last["path"]), ("DELETE", "/installation/token"))
        self.assertEqual(last["auth"], "Bearer " + TOKEN)

    # -- happy paths -----------------------------------------------------------------

    def test_pass_posts_comment_review_and_success_check(self):
        p = self.run_helper(*self.review_args("pass"))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(p.stdout.splitlines(), [REVIEW_URL, CHECK_URL, "success"])
        self.assertEqual(p.stderr, NO_STALE_LINE)  # the only stderr line: nothing to dismiss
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
                         f"Verdict: pass\nReviewed sha: {SHA}\nBase: main\nReview: {REVIEW_URL}")
        self.assertNotIn("Card:", b["output"]["summary"])
        self.assertNotIn("Pyramid:", b["output"]["summary"])
        # Order: App (JWT), mint (JWT), PR, own runs, own reviews, review, check, the reviews
        # again (stale CHANGES_REQUESTED to dismiss: none here, so no PUT), revoke.
        self.assertEqual(self.order(), [("GET", "app"), ("POST", "access_tokens"), ("GET", str(PR)),
                                        ("GET", "check-runs"), ("GET", "reviews"), ("POST", "reviews"),
                                        ("POST", "check-runs"), ("GET", "reviews"), ("DELETE", "token")])
        [listing] = self.fake.find("GET", "/check-runs")
        self.assertEqual(listing["path"].split("?", 1)[0], f"/repos/{REPO}/commits/{SHA}/check-runs")
        self.assertIn("check_name=agent-review%2Freviewer", listing["path"])
        for r in self.fake.requests[2:]:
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
                         f"Verdict: pass (approved)\nReviewed sha: {SHA}\nBase: main\nReview: {REVIEW_URL}")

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
        self.assertEqual(self.order(), [("POST", "access_tokens"), ("GET", str(PR)), ("GET", "check-runs"),
                                        ("POST", "check-runs"), ("DELETE", "token")])

    # -- idempotent --start --------------------------------------------------------------

    def test_start_twice_reuses_own_open_run(self):
        p = self.run_helper(*self.start_args())
        self.assertEqual(p.returncode, 0, p.stderr)
        p = self.run_helper(*self.start_args())
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(p.stdout.splitlines(), [CHECK_URL, "in_progress"])
        self.assertIn("nothing new posted", p.stderr)
        self.assertEqual(len(self.fake.find("POST", "/check-runs")), 1)
        p = self.run_helper(*self.review_args("pass"))
        self.assertEqual(p.returncode, 0, p.stderr)
        runs = [r for r in self.fake.check_runs if r["name"] == "agent-review/reviewer" and r["head_sha"] == SHA]
        self.assertEqual([(r["status"], r["conclusion"]) for r in runs], [("completed", "success")])

    def test_start_after_completed_run_posts_nothing(self):
        self.fake.check_runs[:] = [make_run(55, status="completed", conclusion="failure")]
        p = self.run_helper(*self.start_args())
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(p.stdout.splitlines(), [check_url(55), "failure"])
        self.assertEqual(self.fake.writes(), [])

    def test_start_ignores_other_apps_and_other_shas(self):
        self.fake.check_runs[:] = [make_run(55, app_id=OTHER_APP_ID), make_run(56, sha=OTHER_SHA),
                                   make_run(57, name="agent-review/cto")]
        p = self.run_helper(*self.start_args())
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(p.stdout.splitlines(), [CHECK_URL, "in_progress"])
        self.assertEqual(len(self.fake.find("POST", "/check-runs")), 1)

    # -- finishing the --start run in place (PATCH) or creating a run (POST) ------------

    def test_final_post_patches_own_in_progress_run(self):
        for status in ("in_progress", "queued"):
            with self.subTest(status=status):
                self.fake.requests.clear()
                self.fake.reviews[:] = []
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
                                 f"Verdict: changes\nReviewed sha: {SHA}\nBase: main\nReview: {REVIEW_URL}")
                self.assertNotIn("name", b)
                self.assertNotIn("head_sha", b)
                self.assertEqual(self.order(), [("GET", "app"), ("POST", "access_tokens"), ("GET", str(PR)),
                                                ("GET", "check-runs"), ("GET", "reviews"), ("POST", "reviews"),
                                                ("PATCH", "55"), ("DELETE", "token")])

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
            "own run already completed with another conclusion": [make_run(55, status="completed",
                                                                           conclusion="failure")],
            "own in_progress run of another name": [make_run(55, name="agent-review/security")],
            "own in_progress run on another sha": [make_run(55, sha=OTHER_SHA)],
        }
        for label, runs in cases.items():
            with self.subTest(case=label):
                self.fake.requests.clear()
                self.fake.reviews[:] = []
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
        for suffix, needle in (("/check-runs", "listing the check runs failed: HTTP 403"),
                               ("/reviews", "listing the reviews failed: HTTP 403")):
            with self.subTest(listing=suffix):
                self.fake.requests.clear()
                self.fake.fail = {("GET", suffix): (403, "Resource not accessible by integration")}
                p = self.run_helper(*self.review_args("pass"))
                self.assertEqual(p.returncode, 5, p.stderr)
                self.assertEqual(p.stdout, "")
                self.assertIn(needle, p.stderr)
                self.assertEqual(self.fake.writes(), [])
                self.assert_token_revoked_last()

    def test_patch_failure_after_review_prints_review_url(self):
        self.fake.check_runs[:] = [make_run(55)]
        self.fake.fail[("PATCH", "/check-runs/55")] = (422, "Invalid conclusion")
        p = self.run_helper(*self.review_args("pass"))
        self.assertEqual(p.returncode, 5, p.stderr)
        self.assertEqual(p.stdout.splitlines(), [REVIEW_URL])
        self.assertIn("HTTP 422: Invalid conclusion", p.stderr)
        self.assertIn("WAS posted", p.stderr)
        self.assertIn(f"--check-only --repo {REPO} --pr {PR} --sha {SHA} --verdict pass", p.stderr)

    def test_uppercase_sha_is_normalised(self):
        p = self.run_helper(*self.review_args("pass", sha=SHA.upper()))
        self.assertEqual(p.returncode, 0, p.stderr)
        [check] = self.fake.find("POST", "/check-runs")
        self.assertEqual(check["body"]["head_sha"], SHA)

    # -- idempotent re-runs of the full post, and --check-only ------------------------------

    def test_rerun_after_check_failure_posts_only_the_missing_check(self):
        self.fake.fail[("POST", "/check-runs")] = (502, "Bad Gateway")
        p = self.run_helper(*self.review_args("pass"))
        self.assertEqual(p.returncode, 5, p.stderr)
        self.assertEqual(p.stdout.splitlines(), [REVIEW_URL])
        self.assertIn("--check-only", p.stderr)
        self.fake.fail.clear()
        p = self.run_helper(*self.review_args("pass"))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(p.stdout.splitlines(), [REVIEW_URL, CHECK_URL, "success"])
        self.assertIn("not posting a second one", p.stderr)
        self.assertEqual(len(self.fake.find("POST", "/reviews")), 1)
        self.assertEqual(len(self.fake.check_runs), 1)
        self.assertEqual(self.fake.find("POST", "/check-runs")[-1]["body"]["details_url"], REVIEW_URL)

    def test_rerun_with_review_present_and_check_missing_posts_only_the_check(self):
        self.fake.reviews[:] = [make_review(5, "COMMENTED")]
        p = self.run_helper(*self.review_args("pass"))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(p.stdout.splitlines(), [OLD_REVIEW_URL, CHECK_URL, "success"])
        self.assertEqual(self.fake.find("POST", "/reviews"), [])
        [check] = self.fake.find("POST", "/check-runs")
        self.assertEqual(check["body"]["details_url"], OLD_REVIEW_URL)
        self.assertEqual(check["body"]["output"]["summary"],
                         f"Verdict: pass\nReviewed sha: {SHA}\nBase: main\nReview: {OLD_REVIEW_URL}")

    def test_rerun_with_review_and_check_present_posts_nothing(self):
        self.fake.reviews[:] = [make_review(5, "CHANGES_REQUESTED")]
        self.fake.check_runs[:] = [make_run(55, status="completed", conclusion="failure")]
        p = self.run_helper(*self.review_args("changes"))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(p.stdout.splitlines(), [OLD_REVIEW_URL, check_url(55), "failure"])
        self.assertIn("nothing new posted", p.stderr)
        self.assertEqual(self.fake.writes(), [])

    def test_rerun_with_review_present_completes_open_start_run(self):
        self.fake.reviews[:] = [make_review(5, "COMMENTED")]
        self.fake.check_runs[:] = [make_run(55)]
        p = self.run_helper(*self.review_args("pass"))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(self.fake.find("POST", "/reviews"), [])
        [patch] = self.fake.find("PATCH", "/check-runs/55")
        self.assertEqual(patch["body"]["details_url"], OLD_REVIEW_URL)

    def test_reviews_that_do_not_match_are_not_reused(self):
        cases = {
            "another app's review": make_review(5, "COMMENTED", login="someone-else[bot]"),
            "own review on another sha": make_review(5, "COMMENTED", sha=OTHER_SHA),
            "own review with another verdict": make_review(5, "CHANGES_REQUESTED"),
            "own approval for a plain pass": make_review(5, "APPROVED"),
            "own latest review differs from an older match": None,
        }
        for label, review in cases.items():
            with self.subTest(case=label):
                self.fake.requests.clear()
                self.fake.check_runs[:] = []
                self.fake.reviews[:] = ([review] if review else
                                        [make_review(4, "COMMENTED"), make_review(5, "CHANGES_REQUESTED")])
                p = self.run_helper(*self.review_args("pass"))
                self.assertEqual(p.returncode, 0, p.stderr)
                self.assertEqual(len(self.fake.find("POST", "/reviews")), 1)
                self.assertEqual(p.stdout.splitlines()[0], REVIEW_URL)

    def test_own_review_found_on_a_later_page(self):
        others = [make_review(1000 + i, "COMMENTED", login="someone-else[bot]") for i in range(100)]
        self.fake.reviews[:] = others + [make_review(5, "COMMENTED")]
        p = self.run_helper(*self.review_args("pass"))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(self.fake.find("POST", "/reviews"), [])
        pages = [r["path"] for r in self.fake.find("GET", "/reviews")]
        self.assertEqual(len(pages), 4)  # two pages before posting, two for the stale-review step
        self.assertIn("page=2", pages[1])

    def test_check_only_posts_the_check_for_an_existing_review(self):
        self.write_env(role="security")
        self.fake.reviews[:] = [make_review(5, "CHANGES_REQUESTED")]
        p = self.run_helper(*self.check_only_args("changes"))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(p.stdout.splitlines(), [OLD_REVIEW_URL, CHECK_URL, "failure"])
        self.assertEqual(self.fake.find("POST", "/reviews"), [])
        [check] = self.fake.find("POST", "/check-runs")
        b = check["body"]
        self.assertEqual((b["name"], b["head_sha"], b["conclusion"]), ("agent-review/security", SHA, "failure"))
        self.assertEqual(b["details_url"], OLD_REVIEW_URL)
        self.assertEqual(self.order(), [("GET", "app"), ("POST", "access_tokens"), ("GET", str(PR)),
                                        ("GET", "check-runs"), ("GET", "reviews"), ("POST", "check-runs"),
                                        ("DELETE", "token")])

    def test_check_only_with_approve_matches_an_approval(self):
        self.fake.reviews[:] = [make_review(5, "APPROVED")]
        p = self.run_helper(*self.check_only_args("pass", extra=["--approve"]))
        self.assertEqual(p.returncode, 0, p.stderr)
        [check] = self.fake.find("POST", "/check-runs")
        self.assertIn("Verdict: pass (approved)", check["body"]["output"]["summary"])

    def test_check_only_completes_an_open_start_run(self):
        self.fake.reviews[:] = [make_review(5, "COMMENTED")]
        self.fake.check_runs[:] = [make_run(55)]
        p = self.run_helper(*self.check_only_args("pass"))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(p.stdout.splitlines(), [OLD_REVIEW_URL, check_url(55), "success"])
        self.assertEqual(self.fake.find("POST", "/check-runs"), [])
        self.assertEqual(len(self.fake.find("PATCH", "/check-runs/55")), 1)

    def test_check_only_refuses_without_a_matching_review(self):
        cases = {
            "no review": [],
            "another app's review": [make_review(5, "COMMENTED", login="someone-else[bot]")],
            "own review on another sha": [make_review(5, "COMMENTED", sha=OTHER_SHA)],
            "own review with another verdict": [make_review(5, "CHANGES_REQUESTED")],
            "own approval without --approve": [make_review(5, "APPROVED")],
        }
        for label, reviews in cases.items():
            with self.subTest(case=label):
                self.fake.requests.clear()
                self.fake.reviews[:] = reviews
                p = self.run_helper(*self.check_only_args("pass"))
                self.assertEqual(p.returncode, 3, p.stderr)
                self.assertEqual(p.stdout, "")
                self.assertIn("--check-only needs this App's COMMENTED review", p.stderr)
                self.assertEqual(self.fake.writes(), [])

    def test_check_only_usage_errors(self):
        cases = [
            ["--check-only", "--repo", REPO, "--pr", str(PR), "--sha", SHA],
            self.check_only_args("pass", extra=["--body-file", self.body]),
            self.check_only_args("changes", extra=["--approve"]),
            self.check_only_args("pass", extra=["--start"]),
            self.check_only_args("pass", extra=["--docs-only"]),
        ]
        for args in cases:
            with self.subTest(args=args):
                p = self.run_helper(*args)
                self.assertEqual(p.returncode, 2, p.stderr)
                self.assertEqual(self.fake.requests, [])

    def test_unexpected_error_after_review_still_says_how_to_recover(self):
        self.fake.truncate.add(("POST", "/check-runs"))
        p = self.run_helper(*self.review_args("pass"))
        self.assertEqual(p.returncode, 5, p.stderr)
        self.assertEqual(p.stdout.splitlines(), [REVIEW_URL])
        self.assertIn("unexpected error", p.stderr)
        self.assertIn("WAS posted", p.stderr)
        self.assertIn("--check-only", p.stderr)
        self.assertNotIn("Traceback", p.stderr)

    def test_app_identity_must_be_readable(self):
        with self.subTest(case="GET /app fails"):
            self.fake.fail[("GET", "/app")] = (401, "Bad credentials")
            p = self.run_helper(*self.review_args("pass"))
            self.assertEqual(p.returncode, 5, p.stderr)
            self.assertEqual(self.fake.writes(), [])
            self.assertEqual(self.fake.find("POST", "/access_tokens"), [])
            self.fake.fail.clear()
        with self.subTest(case="another App answers"):
            self.fake.requests.clear()
            self.fake.app = {"id": OTHER_APP_ID, "slug": "other"}
            p = self.run_helper(*self.review_args("pass"))
            self.assertEqual(p.returncode, 5, p.stderr)
            self.assertIn("not the App of GITHUB_APP_ID", p.stderr)
            self.assertEqual(self.fake.writes(), [])

    # -- JWT and token ---------------------------------------------------------------

    def test_jwt_is_valid_rs256_signed_by_app_key(self):
        p = self.run_helper(*self.review_args("pass"))
        self.assertEqual(p.returncode, 0, p.stderr)
        jwts = self.jwts_sent()
        self.assertEqual(len(jwts), 2)  # GET /app and minting, same JWT
        self.assertEqual(jwts[0], jwts[1])
        header_b64, payload_b64, sig_b64 = jwts[0].split(".")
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

    def test_token_request_is_narrowed_to_app_repos_and_permissions(self):
        p = self.run_helper(*self.review_args("pass"))
        self.assertEqual(p.returncode, 0, p.stderr)
        [mint] = self.fake.find("POST", "/access_tokens")
        self.assertEqual(mint["path"], f"/app/installations/{INSTALLATION_ID}/access_tokens")
        self.assertEqual(mint["body"], {"repositories": ["example-repo", "other-repo"],
                                        "permissions": TOKEN_PERMISSIONS})

    def test_token_asks_for_contents_read_only_with_docs_only(self):
        self.fake.files = [doc_file("README.md")]
        cases = {
            "full post": (self.review_args("pass"), "reviewer", TOKEN_PERMISSIONS),
            "check-only": (self.check_only_args("pass"), "reviewer", TOKEN_PERMISSIONS),
            "start": (self.start_args(), "reviewer", TOKEN_PERMISSIONS),
            "docs-only": (["--docs-only", "--repo", REPO, "--pr", str(PR), "--sha", SHA], "cto",
                          DOCS_ONLY_TOKEN_PERMISSIONS),
        }
        for label, (args, role, permissions) in cases.items():
            with self.subTest(mode=label):
                self.fake.requests.clear()
                self.fake.check_runs[:] = []
                self.fake.reviews[:] = [make_review(5, "COMMENTED")] if label == "check-only" else []
                self.write_env(role=role)
                p = self.run_helper(*args)
                self.assertEqual(p.returncode, 0, p.stderr)
                [mint] = self.fake.find("POST", "/access_tokens")
                self.assertEqual(mint["body"]["permissions"], permissions)
                self.assertEqual("contents" in mint["body"]["permissions"], label == "docs-only")

    def test_token_is_revoked_at_the_end_of_every_run(self):
        self.fake.files = [doc_file("README.md")]
        cases = {
            "full post": (self.review_args("pass"), "reviewer", 0),
            "start": (self.start_args(), "reviewer", 0),
            "docs-only": (["--docs-only", "--repo", REPO, "--pr", str(PR), "--sha", SHA], "cto", 0),
            "refusal after minting": (["--docs-only", "--repo", REPO, "--pr", str(PR), "--sha", OTHER_SHA],
                                      "cto", 3),
        }
        for label, (args, role, code) in cases.items():
            with self.subTest(case=label):
                self.fake.requests.clear()
                self.fake.reviews[:] = []
                self.fake.check_runs[:] = []
                self.write_env(role=role)
                p = self.run_helper(*args)
                self.assertEqual(p.returncode, code, p.stderr)
                self.assert_token_revoked_last()
                self.assertEqual(len(self.fake.find("DELETE", "/installation/token")), 1)

    def test_failed_revocation_does_not_change_the_result(self):
        self.fake.fail[("DELETE", "/installation/token")] = (500, "Server Error")
        p = self.run_helper(*self.review_args("pass"))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(p.stdout.splitlines(), [REVIEW_URL, CHECK_URL, "success"])

    def test_key_open_to_group_or_others_is_config_error(self):
        for mode in (0o640, 0o644, 0o604):
            with self.subTest(mode=oct(mode)):
                os.chmod(self.key_path, mode)
                p = self.run_helper(*self.review_args("pass"))
                self.assertEqual(p.returncode, 2, p.stderr)
                self.assertIn("chmod 600", p.stderr)
                self.assertEqual(self.fake.requests, [])

    # -- the role comes from the profile's .env only ------------------------------------

    def test_env_role_does_not_override_dotenv_role(self):
        p = self.run_helper(*self.review_args("pass"), env_extra={"GITHUB_REVIEW_ROLE": "cto"})
        self.assertEqual(p.returncode, 0, p.stderr)
        [check] = self.fake.find("POST", "/check-runs")
        self.assertEqual(check["body"]["name"], "agent-review/reviewer")

    def test_env_role_cannot_unlock_docs_only_for_the_reviewer(self):
        self.fake.files = [doc_file("README.md")]
        for role in ("security", "cto"):
            with self.subTest(env_role=role):
                p = self.run_helper("--docs-only", "--repo", REPO, "--pr", str(PR), "--sha", SHA,
                                    env_extra={"GITHUB_REVIEW_ROLE": role})
                self.assertEqual(p.returncode, 3, p.stderr)
                self.assertIn("not available to the reviewer role", p.stderr)
                self.assertEqual(self.fake.requests, [])

    def test_env_role_alone_is_not_enough(self):
        self.write_env(role=None)
        p = self.run_helper(*self.review_args("pass"), env_extra={"GITHUB_REVIEW_ROLE": "reviewer"})
        self.assertEqual(p.returncode, 2, p.stderr)
        self.assertIn("GITHUB_REVIEW_ROLE is not set in $HERMES_HOME/.env", p.stderr)
        self.assertEqual(self.fake.requests, [])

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
        p = self.run_helper(*self.start_args())
        self.assertEqual(p.returncode, 3, p.stderr)
        self.assertEqual(self.fake.writes(), [])

    def test_closed_pr_refuses_without_writes(self):
        for state in ("closed", "merged"):
            with self.subTest(state=state):
                self.fake.requests.clear()
                self.fake.pr_state = state
                p = self.run_helper(*self.review_args("pass"))
                self.assertEqual(p.returncode, 3, p.stderr)
                self.assertIn(f"refused: PR #{PR} is not open (state: {state}); nothing posted", p.stderr)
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

    def assert_hygiene_refused(self, text, needle="refused: the review body contains", check_output=True):
        body = self.write_file("bad.md", "## Review\n\n" + text + "\n")
        p = self.run_helper(*self.review_args("pass", body=body), check_output=check_output)
        self.assertEqual(p.returncode, 4, p.stderr)
        self.assertEqual(p.stdout, "")
        self.assertIn(needle, p.stderr)
        self.assertNotIn(text, p.stderr)
        self.assertEqual(self.fake.requests, [])

    def test_secret_patterns_in_body_refuse_before_any_request(self):
        samples = [
            "token ghs" + "_abc",
            "ghp" + "_abc",
            "github_pat" + "_11ABCDEF",
            "glpat" + "-abc",
            "-----BEGIN RSA PRIVATE KEY-----",
            "-----BEGIN OPENSSH PRIVATE KEY-----",
            "xoxb-1234-5678",
            "xoxp-1234-5678",
            "xoxa-1234-5678",
            "see /Users/someone/notes.md",
            # Normalised forms: zero-width space, fullwidth letters, upper case.
            "ghs\u200b" + "_abc",
            "\uff47\uff48\uff53" + "_abc",
            "GHS" + "_ABC",
        ]
        for text in samples:
            with self.subTest(text=text):
                self.assert_hygiene_refused(text, check_output=False)

    def test_local_markers_in_body_refuse_before_any_request(self):
        samples = {
            "card id": f"Follow-up is on card {CARD}.",
            "card id in a path": f"see work/{CARD}/{CARD}/00-index.md",
            "org-workdir": "Pyramid: org-workdir/root/card/00-index.md",
            "Google Drive": "Notes are in Google Drive.",
            ".hermes/": "the key is under .hermes/profiles/reviewer",
            "~/": "cloned to ~/git/example-repo",
            ".localdomain": "built on laptop.localdomain",
        }
        for label, text in samples.items():
            with self.subTest(marker=label):
                self.assert_hygiene_refused(text)

    def test_card_id_bypasses_are_refused(self):
        hexpart = CARD[2:]
        samples = {
            "Markdown-escaped underscore": "t\\_" + hexpart,
            "prefixed with a word and underscore": "pr_" + CARD,
            "prefixed card_": "card_" + CARD,
            "upper case": CARD.upper(),
            "zero-width space inside": "t\u200b_" + hexpart,
            "zero-width joiner inside": CARD[:5] + "\u200d" + CARD[5:],
            "fullwidth characters": "".join(chr(ord(c) + 0xFEE0) for c in CARD),
            "HTML entity underscore": "t&#95;" + hexpart,
            "nine hex digits": CARD + "4",
            "ten hex digits": CARD + "45",
        }
        for label, text in samples.items():
            with self.subTest(case=label):
                self.assert_hygiene_refused(text, needle="a Kanban card id")

    def test_session_ids_are_refused(self):
        samples = {
            "local session id": SESSION_LOCAL,
            "timestamped session id": SESSION_STAMPED,
            "upper-case local session id": SESSION_LOCAL.upper(),
            "escaped timestamped session id": SESSION_STAMPED.replace("_", "\\_"),
        }
        for label, text in samples.items():
            with self.subTest(case=label):
                self.assert_hygiene_refused(text, needle="a session id")

    def test_user_name_in_body_refuses(self):
        for text in (f"Thanks {FAKE_USER}!", f"Reviewed by {FAKE_USER.upper()}.", f"({FAKE_USER.title()})",
                     FAKE_USER[:3] + "\u200b" + FAKE_USER[3:]):
            with self.subTest(text=text):
                body = self.write_file("user.md", "## Review\n\n" + text + "\n")
                p = self.run_helper(*self.review_args("pass", body=body))
                self.assertEqual(p.returncode, 4, p.stderr)
                self.assertIn("local user name", p.stderr)
                self.assertNotIn(FAKE_USER, p.stderr.lower())
                self.assertEqual(self.fake.requests, [])

    @unittest.skipIf(pwd is None, "no passwd database")
    def test_passwd_user_name_refused_when_user_env_differs(self):
        real = pwd.getpwuid(os.getuid()).pw_name
        if real.lower() == FAKE_USER:
            self.skipTest("the passwd name equals the fake user name")
        body = self.write_file("user.md", f"## Review\n\nReviewed by {real}.\n")
        p = self.run_helper(*self.review_args("pass", body=body))
        self.assertEqual(p.returncode, 4, p.stderr)
        self.assertIn("local user name", p.stderr)
        self.assertEqual(self.fake.requests, [])

    @unittest.skipIf(pwd is None, "no passwd database")
    def test_passwd_home_refused_when_home_env_differs(self):
        real = pwd.getpwuid(os.getuid()).pw_dir.rstrip("/")
        if not real or real == FAKE_HOME:
            self.skipTest("no usable passwd home")
        body = self.write_file("home.md", f"## Review\n\nSee {real}/project/file.py\n")
        p = self.run_helper(*self.review_args("pass", body=body))
        self.assertEqual(p.returncode, 4, p.stderr)
        self.assertIn("home directory", p.stderr)
        self.assertNotIn(real, p.stderr)
        self.assertEqual(self.fake.requests, [])

    def test_user_name_inside_a_longer_word_is_allowed(self):
        body = self.write_file("ok.md", f"## Review\n\nThe {FAKE_USER}s fixture and pre{FAKE_USER} are fine.\n")
        p = self.run_helper(*self.review_args("pass", body=body))
        self.assertEqual(p.returncode, 0, p.stderr)

    def test_text_that_only_looks_close_is_allowed(self):
        body = self.write_file("ok.md", "## Review\n\nThe t_test helper, t_0a1b2c3 (7 hex) and the API path "
                                        "https://api.github.com/users/octocat are fine.\n")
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

    def test_abbreviated_flags_are_refused(self):
        cases = [
            ["--docs", "--repo", REPO, "--pr", str(PR), "--sha", SHA],
            self.review_args("pass", extra=["--app"]),
            ["--repo", REPO, "--pr", str(PR), "--sha", SHA, "--verd", "pass", "--body-file", self.body],
            ["--check", "--repo", REPO, "--pr", str(PR), "--sha", SHA, "--verdict", "pass"],
        ]
        for args in cases:
            with self.subTest(args=args):
                p = self.run_helper(*args)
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
                # Add, edit and delete of the four paths all qualify.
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
                                               "summary": "not required: docs-only",
                                               "text": f"Verified 4 changed files from {BASE_SHA[:7]} to "
                                                       f"{SHA[:7]}: README.md, LICENSE, CONTRIBUTING.md, "
                                                       "INSTALL.md"})
                # Order: mint, PR, repository (default branch), compare base...sha, PR again,
                # own runs, post, revoke. No App lookup and no PR-level file list.
                self.assertEqual(self.order(), [("POST", "access_tokens"), ("GET", str(PR)),
                                                ("GET", "example-repo"), ("GET", f"{BASE_SHA}...{SHA}"),
                                                ("GET", str(PR)), ("GET", "check-runs"), ("POST", "check-runs"),
                                                ("DELETE", "token")])
                [compare] = self.fake.find("GET", f"{BASE_SHA}...{SHA}")
                self.assertEqual(compare["path"], f"/repos/{REPO}/compare/{BASE_SHA}...{SHA}")
                self.assertEqual(self.fake.find("GET", "/files"), [])

    def test_docs_only_deleting_license_alone_qualifies(self):
        self.write_env(role="cto")
        self.fake.files = [doc_file("LICENSE", "removed")]
        p = self.run_helper(*self.docs_args())
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(p.stdout.splitlines(), [CHECK_URL, "success"])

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

    def test_docs_only_rerun_posts_nothing_new(self):
        self.write_env(role="security")
        self.fake.files = [doc_file("README.md")]
        p = self.run_helper(*self.docs_args())
        self.assertEqual(p.returncode, 0, p.stderr)
        p = self.run_helper(*self.docs_args())
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(p.stdout.splitlines(), [CHECK_URL, "success"])
        self.assertEqual(len(self.fake.find("POST", "/check-runs")), 1)

    def test_docs_only_refused_for_reviewer_before_any_request(self):
        self.write_env(role="reviewer")
        self.fake.files = [doc_file("README.md")]
        p = self.run_helper(*self.docs_args())
        self.assert_refused_nothing_posted(p, 3, "not available to the reviewer role")
        self.assertEqual(self.fake.requests, [])

    def test_docs_only_refuses_base_other_than_default_branch(self):
        self.write_env(role="security")
        self.fake.files = [doc_file("README.md")]
        for base, default in (("release", "main"), ("main", "trunk"), ("", "main")):
            with self.subTest(base=base, default=default):
                self.fake.requests.clear()
                self.fake.base_ref, self.fake.default_branch = base, default
                p = self.run_helper(*self.docs_args())
                self.assert_refused_nothing_posted(p, 3, "not the default branch")
                self.assertEqual(self.fake.find("GET", f"{BASE_SHA}...{SHA}"), [])

    def test_docs_only_uses_the_comparison_not_the_pr_file_list(self):
        self.write_env(role="security")
        self.fake.pr_files = [doc_file("README.md")]  # a stale PR-level list
        self.fake.files = [doc_file("README.md"), doc_file("src/app.py")]
        p = self.run_helper(*self.docs_args())
        self.assert_refused_nothing_posted(p, 3, "'src/app.py' is not one of the top-level docs-only paths")
        self.assertEqual(self.fake.find("GET", "/files"), [])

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

    def test_docs_only_refuses_incomplete_or_ambiguous_list(self):
        self.write_env(role="security")
        cases = {
            "fewer files than changed_files": dict(files=[doc_file("README.md")], changed=2),
            "more files than changed_files": dict(files=[doc_file("README.md"), doc_file("LICENSE")], changed=1),
            "no changed_files count": dict(files=[doc_file("README.md")], changed="many"),
            "at the comparison's 300-file limit": dict(files=[doc_file("README.md")] * 300, changed=300),
        }
        for label, c in cases.items():
            with self.subTest(case=label):
                self.fake.requests.clear()
                self.fake.files = c["files"]
                self.fake.changed_files = c["changed"]
                p = self.run_helper(*self.docs_args())
                self.assert_refused_nothing_posted(p, 5, "listing the changed files failed")

    def test_docs_only_refuses_at_the_3000_file_limit_before_listing(self):
        self.write_env(role="security")
        self.fake.files = [doc_file("README.md")]
        for changed in (3000, 3001):
            with self.subTest(changed_files=changed):
                self.fake.requests.clear()
                self.fake.changed_files = changed
                p = self.run_helper(*self.docs_args())
                self.assert_refused_nothing_posted(p, 5, "reach GitHub's listing limit")
                self.assertEqual(self.fake.find("GET", f"{BASE_SHA}...{SHA}"), [])
        with self.subTest(changed_files=2999):
            self.fake.requests.clear()
            self.fake.changed_files = 2999
            p = self.run_helper(*self.docs_args())
            self.assertNotIn("reach GitHub's listing limit", p.stderr)
            self.assertEqual(len(self.fake.find("GET", f"{BASE_SHA}...{SHA}")), 1)

    def test_docs_only_refuses_when_files_cannot_be_fetched(self):
        self.write_env(role="cto")
        self.fake.files = [doc_file("README.md")]
        for suffix, needle in ((f"{BASE_SHA}...{SHA}", "listing the changed files failed: HTTP 500"),
                               (f"/repos/{REPO}", "reading the repository failed: HTTP 500")):
            with self.subTest(case=f"HTTP error on {suffix}"):
                self.fake.requests.clear()
                self.fake.fail = {("GET", suffix): (500, "Server Error")}
                p = self.run_helper(*self.docs_args())
                self.assert_refused_nothing_posted(p, 5, needle)
        self.fake.fail = {}
        bad = {
            "not JSON": (b"<html>oops</html>", "response is not JSON"),
            "truncated JSON": (b'{"files": [{"filename": "README.md"}', "response is not JSON"),
            "a list instead of an object": (b'[{"filename": "README.md"}]', "has no list of files"),
            "no files key": (b'{"status": "ahead"}', "has no list of files"),
            "files not a list": (b'{"files": {"filename": "README.md"}}', "has no list of files"),
            "an entry without a file name": (b'{"files": [{"status": "modified"}]}', "without a file name"),
            "a file name that is not a string": (b'{"files": [{"filename": ["README.md"]}]}', "without a file name"),
        }
        for label, (raw, needle) in bad.items():
            with self.subTest(case=label):
                self.fake.requests.clear()
                self.fake.compare_raw = raw
                p = self.run_helper(*self.docs_args())
                self.assert_refused_nothing_posted(p, 5, needle)
        with self.subTest(case="unreachable API"):
            port = self.fake.server.server_address[1]
            self.fake.stop()
            p = self.run_helper(*self.docs_args(), env_extra={"GITHUB_API_URL": f"http://127.0.0.1:{port}"})
            self.fake = FakeGitHub()  # tearDown stops it again
            self.assertEqual(p.returncode, 5, p.stderr)
            self.assertEqual(p.stdout, "")

    def test_docs_only_refuses_when_head_moves_while_reading(self):
        self.write_env(role="security")
        self.fake.files = [doc_file("README.md")]
        self.fake.head_after_compare = OTHER_SHA
        p = self.run_helper(*self.docs_args())
        self.assert_refused_nothing_posted(p, 3, f"head moved to {OTHER_SHA}")
        self.assertEqual(len(self.fake.find("GET", f"{BASE_SHA}...{SHA}")), 1)
        self.assertEqual(self.fake.find("GET", "/check-runs"), [])

    def test_docs_only_refuses_when_changed_files_changes_between_reads(self):
        self.write_env(role="security")
        self.fake.files = [doc_file("README.md")]
        self.fake.changed_files_after_compare = 2
        p = self.run_helper(*self.docs_args())
        self.assert_refused_nothing_posted(p, 3, "changed while its files were read")
        self.assertEqual(self.fake.find("GET", "/check-runs"), [])

    def test_docs_only_refuses_when_base_changes_between_reads(self):
        self.write_env(role="security")
        self.fake.files = [doc_file("README.md")]
        self.fake.base_ref_after_compare = "release"
        p = self.run_helper(*self.docs_args())
        self.assert_refused_nothing_posted(p, 3, "changed while its files were read")

    def test_docs_only_refuses_when_head_already_moved(self):
        self.write_env(role="security")
        self.fake.files = [doc_file("README.md")]
        self.fake.head_sha = OTHER_SHA
        p = self.run_helper(*self.docs_args())
        self.assert_refused_nothing_posted(p, 3, "head moved")
        self.assertEqual(self.fake.find("GET", f"{BASE_SHA}...{SHA}"), [])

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
        # No variable can assert docs-only: the helper always reads the files itself.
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
        os.remove(self.key_path)
        p = self.run_helper(*self.review_args("pass"))
        self.assertEqual(p.returncode, 2, p.stderr)
        self.assertEqual(self.fake.requests, [])

    def test_invalid_key_is_config_error(self):
        with open(self.key_path, "w") as f:
            f.write("not a key\n")
        os.chmod(self.key_path, 0o600)
        p = self.run_helper(*self.review_args("pass"))
        self.assertEqual(p.returncode, 2, p.stderr)
        self.assertIn("could not sign", p.stderr)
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

    def test_api_url_other_than_loopback_is_refused(self):
        for url in ("http://example.com", "https://api.example.invalid", "https://127.0.0.1.example.invalid",
                    "ftp://127.0.0.1"):
            with self.subTest(url=url):
                p = self.run_helper(*self.review_args("pass"), env_extra={"GITHUB_API_URL": url})
                self.assertEqual(p.returncode, 2, p.stderr)
                self.assertIn("offline tests only", p.stderr)
                self.assertEqual(self.fake.requests, [])

    # -- API errors (exit 5) -------------------------------------------------------------

    def test_redirects_are_refused(self):
        target = FakeGitHub()
        try:
            self.fake.redirect[("GET", f"/pulls/{PR}")] = target.url + f"/repos/{REPO}/pulls/{PR}"
            p = self.run_helper(*self.review_args("pass"))
            self.assertEqual(p.returncode, 5, p.stderr)
            self.assertIn("redirect refused", p.stderr)
            self.assertEqual(target.requests, [])
            self.assertEqual(self.fake.writes(), [])
        finally:
            target.stop()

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
        self.assertIn("WAS posted", p.stderr)
        self.assertIn("--check-only", p.stderr)

    def test_mint_failure_is_api_error_without_writes(self):
        self.fake.fail[("POST", "/access_tokens")] = (401, "A JSON web token could not be decoded")
        p = self.run_helper(*self.review_args("pass"))
        self.assertEqual(p.returncode, 5, p.stderr)
        self.assertIn("HTTP 401", p.stderr)
        self.assertEqual(self.fake.writes(), [])
        self.assertEqual(self.fake.find("GET", f"/pulls/{PR}"), [])
        self.assertEqual(self.fake.find("DELETE", "/installation/token"), [])

    def test_unreachable_api_is_network_error(self):
        port = self.fake.server.server_address[1]
        self.fake.stop()
        p = self.run_helper(*self.review_args("pass"), env_extra={"GITHUB_API_URL": f"http://127.0.0.1:{port}"})
        self.fake = FakeGitHub()  # tearDown stops it again
        self.assertEqual(p.returncode, 5, p.stderr)

    # -- stale CHANGES_REQUESTED reviews of this App (dismissed on a pass; exit 6) ----------

    def stale(self, review_id, sha=OTHER_SHA, login=BOT_LOGIN, state="CHANGES_REQUESTED"):
        return make_review(review_id, state, login=login, sha=sha,
                           url=f"https://github.example/{REPO}/pull/{PR}#pullrequestreview-{review_id}")

    def dismissals(self):
        """(review id, body) of every dismissal request, in order."""
        return [(int(r["path"].split("?", 1)[0].split("/")[-2]), r["body"])
                for r in self.fake.find("PUT", "/dismissals")]

    def state_of(self, review_id):
        [r] = [r for r in self.fake.reviews if r["id"] == review_id]
        return r["state"]

    def test_pass_dismisses_own_stale_changes_requested_reviews(self):
        self.fake.reviews[:] = [self.stale(10), self.stale(11, sha=THIRD_SHA)]
        p = self.run_helper(*self.review_args("pass"))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(p.stdout.splitlines(), [REVIEW_URL, CHECK_URL, "success"])
        self.assertEqual(self.dismissals(), [(10, {"message": DISMISS_MESSAGE, "event": "DISMISS"}),
                                             (11, {"message": DISMISS_MESSAGE, "event": "DISMISS"})])
        self.assertEqual((self.state_of(10), self.state_of(11), self.state_of(POSTED_REVIEW_ID)),
                         ("DISMISSED", "DISMISSED", "COMMENTED"))
        for rid, sha in ((10, OTHER_SHA), (11, THIRD_SHA)):
            self.assertIn(f"dismissed this App's stale CHANGES_REQUESTED review {rid} (on {sha[:7]}): "
                          f"https://github.example/{REPO}/pull/{PR}#pullrequestreview-{rid}", p.stderr)
        # Dismissal comes after the review and the check, and before the token is revoked.
        self.assertEqual(self.order()[-6:], [("POST", "reviews"), ("POST", "check-runs"), ("GET", "reviews"),
                                             ("PUT", "dismissals"), ("PUT", "dismissals"), ("DELETE", "token")])
        [path] = {r["path"] for r in self.fake.find("PUT", "/reviews/10/dismissals")}
        self.assertEqual(path, f"/repos/{REPO}/pulls/{PR}/reviews/10/dismissals")

    def test_pass_leaves_other_authors_and_states_alone(self):
        others = [
            self.stale(30, login="example-security-app[bot]"),  # another review App
            self.stale(31, login="example-cto-app[bot]"),
            self.stale(32, login="octocat"),  # a person
            self.stale(33, login=APP_SLUG),  # the slug without [bot]: not the App's login
            self.stale(34, login=APP_SLUG + "-v2[bot]"),  # same prefix, another App
            self.stale(35, login=BOT_LOGIN.upper()),
            self.stale(40, state="COMMENTED"),
            self.stale(41, state="APPROVED"),
            self.stale(42, state="DISMISSED"),
            self.stale(43, state="PENDING"),
        ]
        # Own CHANGES_REQUESTED reviews older than the pass are dismissed on any sha, the
        # current head included (a changes-then-pass on the same sha).
        self.fake.reviews[:] = others + [self.stale(20), self.stale(44, sha=SHA)]
        before = {r["id"]: r["state"] for r in others}
        p = self.run_helper(*self.review_args("pass"))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(p.stdout.splitlines(), [REVIEW_URL, CHECK_URL, "success"])
        self.assertEqual([rid for rid, _ in self.dismissals()], [20, 44])
        self.assertEqual({r["id"]: r["state"] for r in self.fake.reviews if r["id"] in before}, before)

    def test_pass_with_nothing_stale_makes_no_dismissal(self):
        self.fake.reviews[:] = [self.stale(30, login="example-security-app[bot]"), self.stale(40, state="COMMENTED"),
                                self.stale(42, state="DISMISSED")]
        p = self.run_helper(*self.review_args("pass"))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(p.stdout.splitlines(), [REVIEW_URL, CHECK_URL, "success"])
        self.assertEqual(p.stderr, NO_STALE_LINE)
        self.assertEqual(self.fake.find("PUT", "/dismissals"), [])

    def test_dismissal_failure_exits_6_after_trying_every_review(self):
        self.fake.reviews[:] = [self.stale(10), self.stale(11), self.stale(12)]
        self.fake.fail[("PUT", "/reviews/11/dismissals")] = (403, "Resource not accessible by integration")
        self.fake.fail[("PUT", "/reviews/12/dismissals")] = (422, "Validation Failed")
        p = self.run_helper(*self.review_args("pass"))
        self.assertEqual(p.returncode, 6, p.stderr)
        self.assertEqual(p.stdout.splitlines(), [REVIEW_URL, CHECK_URL, "success"])
        self.assertEqual([rid for rid, _ in self.dismissals()], [10, 11, 12])
        self.assertEqual([self.state_of(i) for i in (10, 11, 12)], ["DISMISSED", "CHANGES_REQUESTED",
                                                                    "CHANGES_REQUESTED"])
        self.assertIn("dismissing review 11 failed: HTTP 403: Resource not accessible by integration", p.stderr)
        self.assertIn("dismissing review 12 failed: HTTP 422: Validation Failed", p.stderr)
        self.assertNotIn("dismissing review 10 failed", p.stderr)
        self.assertIn("the verdict and the check above ARE posted", p.stderr)
        self.assertIn(f"--check-only --repo {REPO} --pr {PR} --sha {SHA} --verdict pass ", p.stderr)
        self.assertEqual(p.stderr.count("dismissing this App's stale CHANGES_REQUESTED review(s) failed"), 1)
        self.assertEqual(len(self.fake.find("POST", "/reviews")), 1)
        self.assertEqual([(r["status"], r["conclusion"]) for r in self.fake.check_runs], [("completed", "success")])
        self.assert_token_revoked_last()

    def test_listing_failure_after_the_check_exits_6(self):
        self.fake.reviews[:] = [self.stale(10)]
        # The first listing (before posting) works; the second (the stale reviews) fails.
        self.fake.fail_from[("GET", "/reviews")] = (2, 502, "Server Error")
        p = self.run_helper(*self.review_args("pass"))
        self.assertEqual(p.returncode, 6, p.stderr)
        self.assertEqual(p.stdout.splitlines(), [REVIEW_URL, CHECK_URL, "success"])
        self.assertIn("listing the reviews to dismiss failed: HTTP 502: Server Error", p.stderr)
        self.assertIn("no stale review was dismissed", p.stderr)
        self.assertIn("ARE posted", p.stderr)
        self.assertEqual(self.fake.find("PUT", "/dismissals"), [])
        self.assertEqual(len(self.fake.find("POST", "/check-runs")), 1)
        self.assert_token_revoked_last()

    def test_dismissal_answer_that_is_not_dismissed_is_a_failure(self):
        self.fake.reviews[:] = [self.stale(10)]
        self.fake.dismiss_state = "CHANGES_REQUESTED"
        p = self.run_helper(*self.review_args("pass"))
        self.assertEqual(p.returncode, 6, p.stderr)
        self.assertIn("dismissing review 10 failed: GitHub answered with state 'CHANGES_REQUESTED'", p.stderr)

    def test_no_dismissal_when_review_or_check_fails(self):
        self.fake.reviews[:] = [self.stale(10)]
        for method, suffix in (("POST", f"/pulls/{PR}/reviews"), ("POST", "/check-runs")):
            with self.subTest(failing=(method, suffix)):
                self.fake.requests.clear()
                self.fake.check_runs[:] = []
                self.fake.fail = {(method, suffix): (502, "Bad Gateway")}
                p = self.run_helper(*self.review_args("pass"))
                self.assertEqual(p.returncode, 5, p.stderr)
                self.assertEqual(self.fake.find("PUT", "/dismissals"), [])
                self.assertEqual(len(self.fake.find("GET", "/reviews")), 1)
                self.assertEqual(self.state_of(10), "CHANGES_REQUESTED")

    def test_rerun_after_dismissal_failure_repairs_then_does_nothing(self):
        self.fake.reviews[:] = [self.stale(10), self.stale(11)]
        self.fake.fail[("PUT", "/reviews/11/dismissals")] = (403, "Resource not accessible by integration")
        p = self.run_helper(*self.review_args("pass"))
        self.assertEqual(p.returncode, 6, p.stderr)
        self.fake.fail.clear()
        # Repair: the same full command posts nothing new and dismisses only review 11.
        p = self.run_helper(*self.review_args("pass"))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(p.stdout.splitlines(), [REVIEW_URL, CHECK_URL, "success"])
        self.assertIn("not posting a second one", p.stderr)
        self.assertIn("nothing new posted", p.stderr)
        self.assertIn("stale CHANGES_REQUESTED review 11", p.stderr)
        self.assertEqual([rid for rid, _ in self.dismissals()], [10, 11, 11])
        self.assertEqual((self.state_of(10), self.state_of(11)), ("DISMISSED", "DISMISSED"))
        self.assertEqual(len(self.fake.find("POST", "/reviews")), 1)
        self.assertEqual(len(self.fake.check_runs), 1)
        # A second re-run finds nothing to dismiss and sends no write at all.
        self.fake.requests.clear()
        p = self.run_helper(*self.review_args("pass"))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertNotIn("dismissed", p.stderr)
        self.assertIn(NO_STALE_LINE, p.stderr)
        self.assertEqual(self.fake.writes(), [])

    def test_check_only_pass_dismisses_too(self):
        self.fake.reviews[:] = [self.stale(50, sha=SHA, state="COMMENTED"), self.stale(10)]
        p = self.run_helper(*self.check_only_args("pass"))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(p.stdout.splitlines()[1:], [CHECK_URL, "success"])
        self.assertEqual(self.fake.find("POST", "/reviews"), [])
        self.assertEqual([rid for rid, _ in self.dismissals()], [10])
        self.assertEqual(self.state_of(10), "DISMISSED")

    def test_changes_verdict_never_dismisses(self):
        self.fake.reviews[:] = [self.stale(10)]
        p = self.run_helper(*self.review_args("changes"))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(p.stdout.splitlines(), [REVIEW_URL, CHECK_URL, "failure"])
        self.assertEqual(self.fake.find("PUT", "/dismissals"), [])
        self.assertEqual(len(self.fake.find("GET", "/reviews")), 1)  # only the lookup before posting
        self.assertEqual(self.state_of(10), "CHANGES_REQUESTED")
        # --check-only with changes: no dismissal either.
        self.fake.check_runs[:] = []
        p = self.run_helper(*self.check_only_args("changes"))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(self.fake.find("PUT", "/dismissals"), [])

    def test_approve_dismisses_and_keeps_the_approval(self):
        self.write_env(role="security")
        self.fake.reviews[:] = [self.stale(10)]
        p = self.run_helper(*self.review_args("pass", extra=["--approve"]))
        self.assertEqual(p.returncode, 0, p.stderr)
        [review] = self.fake.find("POST", f"/pulls/{PR}/reviews")
        self.assertEqual(review["body"]["event"], "APPROVE")
        self.assertEqual([rid for rid, _ in self.dismissals()], [10])
        self.assertEqual((self.state_of(10), self.state_of(POSTED_REVIEW_ID)), ("DISMISSED", "APPROVED"))

    def test_start_and_docs_only_never_list_or_dismiss(self):
        self.fake.reviews[:] = [self.stale(10)]
        self.fake.files = [doc_file("README.md")]
        for label, args, role in (("start", self.start_args(), "reviewer"),
                                  ("docs-only", ["--docs-only", "--repo", REPO, "--pr", str(PR), "--sha", SHA],
                                   "cto")):
            with self.subTest(mode=label):
                self.fake.requests.clear()
                self.fake.check_runs[:] = []
                self.write_env(role=role)
                p = self.run_helper(*args)
                self.assertEqual(p.returncode, 0, p.stderr)
                self.assertEqual(self.fake.find("GET", "/reviews"), [])
                self.assertEqual(self.fake.find("PUT", "/dismissals"), [])

    def test_own_stale_review_found_on_a_later_page(self):
        others = [make_review(1000 + i, "CHANGES_REQUESTED", login="someone-else[bot]", sha=OTHER_SHA)
                  for i in range(100)]
        self.fake.reviews[:] = others + [self.stale(10)]
        p = self.run_helper(*self.review_args("pass"))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual([rid for rid, _ in self.dismissals()], [10])
        listings = [r["path"] for r in self.fake.find("GET", "/reviews")]
        self.assertEqual(len(listings), 4)  # two pages before posting, two after
        self.assertIn("page=2", listings[3])

    def test_own_changes_requested_with_a_higher_id_is_left_alone(self):
        # 60: a later run of this App (e.g. on a newer head) requested changes after this pass.
        self.fake.reviews[:] = [self.stale(10), self.stale(50, sha=SHA, state="COMMENTED"),
                                self.stale(60, sha=THIRD_SHA)]
        p = self.run_helper(*self.check_only_args("pass"))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual([rid for rid, _ in self.dismissals()], [10])
        self.assertEqual([self.state_of(i) for i in (10, 50, 60)],
                         ["DISMISSED", "COMMENTED", "CHANGES_REQUESTED"])
        # Full post: the new review's id is higher than every seeded one; a later own
        # CHANGES_REQUESTED (posted after it) still stays.
        self.fake.reviews[:] = [self.stale(10), self.stale(POSTED_REVIEW_ID + 1, sha=THIRD_SHA)]
        self.fake.requests.clear()
        self.fake.check_runs[:] = []
        p = self.run_helper(*self.review_args("pass"))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual([rid for rid, _ in self.dismissals()], [10])
        self.assertEqual(self.state_of(POSTED_REVIEW_ID + 1), "CHANGES_REQUESTED")

    def test_same_sha_changes_then_pass_is_dismissed(self):
        # Changes requested on the head, then a pass on the same head: the older review goes.
        self.fake.reviews[:] = [self.stale(10, sha=SHA), self.stale(50, sha=SHA, state="COMMENTED")]
        p = self.run_helper(*self.check_only_args("pass"))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual([rid for rid, _ in self.dismissals()], [10])
        self.assertEqual(self.state_of(10), "DISMISSED")
        self.assertIn(f"dismissed this App's stale CHANGES_REQUESTED review 10 (on {SHA[:7]})", p.stderr)

    def test_a_review_listed_twice_is_dismissed_once(self):
        # GitHub's pages can shift while they are read; the same review then appears twice.
        self.fake.reviews[:] = [self.stale(10), self.stale(10), self.stale(11)]
        p = self.run_helper(*self.review_args("pass"))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual([rid for rid, _ in self.dismissals()], [10, 11])
        self.assertEqual(p.stderr.count("stale CHANGES_REQUESTED review 10 "), 1)

    def test_rerun_after_a_successful_dismissal_is_a_no_op(self):
        self.fake.reviews[:] = [self.stale(10)]
        p = self.run_helper(*self.review_args("pass"))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(self.state_of(10), "DISMISSED")
        for args in (self.review_args("pass"), self.check_only_args("pass")):
            with self.subTest(args=args[0]):
                self.fake.requests.clear()
                p = self.run_helper(*args)
                self.assertEqual(p.returncode, 0, p.stderr)
                self.assertEqual(p.stdout.splitlines()[1:], [CHECK_URL, "success"])
                self.assertIn(NO_STALE_LINE, p.stderr)
                self.assertEqual(self.fake.writes(), [])

    def test_posted_review_without_an_id_exits_6_and_a_rerun_repairs(self):
        self.fake.reviews[:] = [self.stale(10)]
        self.fake.review_answer_without_id = True
        p = self.run_helper(*self.review_args("pass"))
        self.assertEqual(p.returncode, 6, p.stderr)
        self.assertEqual(p.stdout.splitlines(), [REVIEW_URL, CHECK_URL, "success"])
        self.assertIn("did not give the passing review's id, so no stale review was dismissed", p.stderr)
        self.assertIn("ARE posted", p.stderr)
        self.assertEqual(self.fake.find("PUT", "/dismissals"), [])
        # The re-run finds the passing review in the list and dismisses the stale one.
        p = self.run_helper(*self.review_args("pass"))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual([rid for rid, _ in self.dismissals()], [10])
        self.assertEqual(len(self.fake.find("POST", "/reviews")), 1)

    def test_dismissal_message_goes_through_the_hygiene_check(self):
        # An OS user name that is a word of the message must refuse it, before any request.
        # Only the guard is tested here: the message is a constant.
        env = {"USER": "superseded", "LOGNAME": "superseded"}
        self.fake.reviews[:] = [self.stale(50, sha=SHA, state="COMMENTED"), self.stale(10)]
        p = self.run_helper(*self.check_only_args("pass"), env_extra=env)
        self.assertEqual(p.returncode, 4, p.stderr)
        self.assertIn("refused: the dismissal message contains the local user name", p.stderr)
        self.assertEqual(p.stdout, "")
        self.assertEqual(self.fake.requests, [])
        # A changes verdict posts no dismissal, so the message is not checked.
        p = self.run_helper(*self.review_args("changes"), env_extra=env)
        self.assertEqual(p.returncode, 0, p.stderr)

    # -- 1.4.0: more local-path markers (H1) ---------------------------------------------

    def test_more_local_path_markers_refuse(self):
        samples = {
            "/Volumes/": "the disk is at /Volumes/Backup/work",
            "/private/var/": "a temp file in /private/var/tmp/x",
            "/var/folders/": "see /var/folders/xy/abc/T/file",
            "/Library/CloudStorage/": "synced under /Library/CloudStorage/Drive/x",
            "/kanban/workspaces/": "the scratch dir /kanban/workspaces/abc/x",
            ".hermes without a slash": "the profile lives in .hermes",
            ".hermes upper case": "under ~ in .HERMES too",
            "Windows path": "C:\\Users\\someone\\notes.md",
            "Windows path, forward slashes": "d:/users/someone/notes.md",
            "Windows path, Markdown-escaped": "C:\\\\Users\\\\someone\\\\notes.md",
        }
        for label, text in samples.items():
            with self.subTest(marker=label):
                self.assert_hygiene_refused(text)

    def test_path_lookalikes_are_allowed(self):
        # /tmp/, /home/ and HERMES_HOME are named by reviews of this very helper.
        body = self.write_file("ok.md", "## Review\n\nWrites to /tmp/x, reads /home/user/x and "
                                        "$HERMES_HOME/.env; the hermes_home flag, a .hermes_x name, "
                                        "https://example.com/volumes/1 and file.hermesrc are fine.\n")
        p = self.run_helper(*self.review_args("pass", body=body))
        self.assertEqual(p.returncode, 0, p.stderr)

    # -- 1.4.0: generic secret shapes (H2) -----------------------------------------------

    def test_generic_secret_shapes_refuse(self):
        # Built at run time, so a scan of this file for real secrets stays clean.
        q = "q7z3"
        samples = {
            "AWS key id": "AKIA" + "Q7Z3" * 4,
            "AWS session key id": "key ASIA" + "Q7Z3" * 4 + " here",
            "sk- key": "sk-" + q * 6,
            "sk- project key": "OPENAI=sk-proj-" + q * 5,
            "JWT": "eyJ" + "hbGciOiJub25lIn0" + "." + "eyJzdWIiOiJ4In0x" + "." + "c2lnbmF0dXJlLXg",
            "bearer token": "Authorization: Bear" + "er " + q * 6,
            "bearer token, lower case": "bear" + "er " + q * 6,
            "api_key=": "api_key=" + q * 5,
            "API-KEY:": "X-API-KEY: " + q * 5,
            "client_secret, quoted": "client_secret = '" + q * 5 + "'",
            "password:": "password: " + q * 5,
            "DB_PASSWORD=": "DB_PASSWORD=" + q * 5,
        }
        for label, text in samples.items():
            with self.subTest(shape=label):
                self.assert_hygiene_refused(text, check_output=False)

    def test_secret_shape_near_misses_are_allowed(self):
        q = "q7z3"
        texts = [
            "token = mint_token(cfg, jwt)",
            "The password must never appear in a review, and the secret stays in the profile.",
            "password: see the vault entry; secret: none",
            "secret=read_secret_from_vault(path) is a call, not a value",
            "password: ******************** (redacted)",
            "api_key=<your key here>",
            "the task-scheduler-configuration-file and disk-usage-report-generator jobs",
            "AKIA" + "Q7Z3" * 3 + "Q7Z",  # 15 characters after AKIA
            "Bearer tokens are minted per run; the header is \"Bearer \" + token.",
            "eyJ is how a JSON web token starts",
            "git@github.com:" + "Example/repo.git and 12345+someone@users.noreply.github.com",
            "sk-" + q,  # too short
        ]
        body = self.write_file("ok.md", "## Review\n\n" + "\n\n".join(texts) + "\n")
        p = self.run_helper(*self.review_args("pass", body=body))
        self.assertEqual(p.returncode, 0, p.stderr)

    # -- 1.4.0: exact values of the profile's .env and key (H3) ----------------------------

    ENV_SECRET = "throwaway-env-value-" + "q7z3"
    ENV_QUOTED = "another-throwaway-" + "5e5e"

    def write_env_with_secrets(self, role="reviewer"):
        self.write_env(role=role, extra=f"SOME_API_TOKEN={self.ENV_SECRET}\n"
                                        f"OTHER_KEY='{self.ENV_QUOTED}'\nSHORT_ONE=abcdefghijk\n")

    def test_env_values_in_body_refuse_before_any_request(self):
        self.write_env_with_secrets()
        for value in (self.ENV_SECRET, self.ENV_QUOTED):
            with self.subTest(value=value[:7]):
                self.assert_hygiene_refused(f"the value is {value}.",
                                            needle="refused: the review body contains a value from the "
                                                   "profile's .env")

    def test_public_and_short_env_values_are_allowed(self):
        self.write_env_with_secrets()
        body = self.write_file("ok.md", f"## Review\n\nApp {APP_ID}, installation {INSTALLATION_ID}, "
                                        "repos example-repo,other-repo, role reviewer; "
                                        "abcdefghijk is short.\n")
        p = self.run_helper(*self.review_args("pass", body=body))
        self.assertEqual(p.returncode, 0, p.stderr)

    def test_key_text_in_body_refuses_before_any_request(self):
        line = self.key_text.splitlines()[1]
        self.assertGreaterEqual(len(line), 32)
        body = self.write_file("key.md", f"## Review\n\nOops: {line}\n")
        p = self.run_helper(*self.review_args("pass", body=body))
        self.assertEqual(p.returncode, 4, p.stderr)
        self.assertIn("refused: the review body contains key text", p.stderr)
        self.assertEqual(self.fake.requests, [])

    def test_env_value_in_dismissal_message_refuses(self):
        # Only the guard is tested: the message is a constant, so the value is made to fit it.
        self.write_env(extra="NOTE_X=passing review at\n")
        self.fake.reviews[:] = [make_review(50, "COMMENTED")]
        p = self.run_helper(*self.check_only_args("pass"))
        self.assertEqual(p.returncode, 4, p.stderr)
        self.assertIn("refused: the dismissal message contains a value from the profile's .env", p.stderr)
        self.assertEqual(self.fake.requests, [])

    def test_env_scan_keeps_exit_codes_for_bad_config(self):
        # A bad configuration with a clean body is still exit 2; a body with an .env value is
        # refused (exit 4) before the configuration is checked, as every hygiene refusal is.
        self.write_env(role=None, extra=f"SOME_API_TOKEN={self.ENV_SECRET}\n")
        p = self.run_helper(*self.review_args("pass"))
        self.assertEqual(p.returncode, 2, p.stderr)
        self.assertIn("GITHUB_REVIEW_ROLE is not set", p.stderr)
        self.assertEqual(self.fake.requests, [])
        body = self.write_file("bad.md", f"## Review\n\n{self.ENV_SECRET}\n")
        p = self.run_helper(*self.review_args("pass", body=body))
        self.assertEqual(p.returncode, 4, p.stderr)
        self.assertNotIn(self.ENV_SECRET, p.stderr)
        self.assertEqual(self.fake.requests, [])
        os.remove(self.key_path)
        p = self.run_helper(*self.review_args("pass"))
        self.assertEqual(p.returncode, 2, p.stderr)

    # -- 1.4.0: base branch in the summary (H4) ---------------------------------------------

    def test_summary_names_the_base_branch(self):
        self.fake.base_ref = "release/2"
        p = self.run_helper(*self.review_args("pass"))
        self.assertEqual(p.returncode, 0, p.stderr)
        [check] = self.fake.find("POST", "/check-runs")
        self.assertEqual(check["body"]["output"]["summary"],
                         f"Verdict: pass\nReviewed sha: {SHA}\nBase: release/2\nReview: {REVIEW_URL}")

    # -- 1.4.0: docs-only file statuses (H5) and what was verified (H6) ----------------------

    def test_docs_only_refuses_other_file_statuses(self):
        missing = doc_file("README.md")
        del missing["status"]
        cases = {
            "changed (mode only)": (doc_file("README.md", "changed"), "status 'changed'"),
            "unchanged": (doc_file("LICENSE", "unchanged"), "status 'unchanged'"),
            "no status": (missing, "no file status"),
            "null status": (doc_file("README.md", None), "no file status"),
        }
        self.write_env(role="security")
        for label, (f, needle) in cases.items():
            with self.subTest(case=label):
                self.fake.requests.clear()
                self.fake.files = [doc_file("INSTALL.md"), f]
                p = self.run_helper(*self.docs_args())
                self.assert_refused_nothing_posted(p, 3, "only added, modified or removed files qualify")
                self.assertIn(needle, p.stderr)
                self.assertEqual(self.fake.find("GET", "/check-runs"), [])

    def test_docs_only_records_the_verified_files(self):
        self.write_env(role="cto")
        self.fake.files = [doc_file("LICENSE", "removed")]
        p = self.run_helper(*self.docs_args())
        self.assertEqual(p.returncode, 0, p.stderr)
        [check] = self.fake.find("POST", "/check-runs")
        self.assertEqual(check["body"]["output"]["summary"], "not required: docs-only")
        self.assertEqual(check["body"]["output"]["text"],
                         f"Verified 1 changed file from {BASE_SHA[:7]} to {SHA[:7]}: LICENSE")

    # -- 1.4.0: every open run on the sha is completed (H7) ----------------------------------

    def test_final_post_completes_every_open_run_on_the_sha(self):
        self.fake.check_runs[:] = [make_run(55), make_run(56, status="queued"),
                                   make_run(57, status="completed", conclusion="failure"),
                                   make_run(58, sha=OTHER_SHA)]
        p = self.run_helper(*self.review_args("pass"))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(p.stdout.splitlines(), [REVIEW_URL, check_url(56), "success"])
        self.assertEqual(self.fake.find("POST", "/check-runs"), [])
        self.assertEqual([r["path"].rsplit("/", 1)[1] for r in self.fake.find("PATCH", "/check-runs/55")
                          + self.fake.find("PATCH", "/check-runs/56")], ["55", "56"])
        self.assertEqual(len(self.fake.find("PATCH", "")), 2)  # 57 (completed) and 58 (other sha) untouched
        state = {r["id"]: (r["status"], r["conclusion"]) for r in self.fake.check_runs}
        self.assertEqual(state, {55: ("completed", "success"), 56: ("completed", "success"),
                                 57: ("completed", "failure"), 58: ("in_progress", None)})

    def test_docs_only_completes_every_open_run_on_the_sha(self):
        self.write_env(role="security")
        self.fake.files = [doc_file("README.md")]
        self.fake.check_runs[:] = [make_run(55, name="agent-review/security"),
                                   make_run(56, name="agent-review/security", status="queued"),
                                   make_run(58, name="agent-review/security", sha=OTHER_SHA)]
        p = self.run_helper(*self.docs_args())
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(p.stdout.splitlines(), [check_url(56), "success"])
        self.assertEqual(self.fake.find("POST", "/check-runs"), [])
        state = {r["id"]: (r["status"], r["conclusion"]) for r in self.fake.check_runs}
        self.assertEqual(state, {55: ("completed", "success"), 56: ("completed", "success"),
                                 58: ("in_progress", None)})

    # -- 1.4.0: the user-name rule and underscores (H11) -------------------------------------

    def test_user_name_joined_by_an_underscore_is_allowed(self):
        # The rule uses \b, and '_' is a word character: <user>_x and x_<user> are one word.
        body = self.write_file("ok.md", f"## Review\n\nThe {FAKE_USER}_x fixture and x_{FAKE_USER} are fine.\n")
        p = self.run_helper(*self.review_args("pass", body=body))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.fake.requests.clear()
        body = self.write_file("bad.md", f"## Review\n\nThanks, {FAKE_USER}.\n")
        p = self.run_helper(*self.review_args("pass", body=body))
        self.assertEqual(p.returncode, 4, p.stderr)
        self.assertIn("local user name", p.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
