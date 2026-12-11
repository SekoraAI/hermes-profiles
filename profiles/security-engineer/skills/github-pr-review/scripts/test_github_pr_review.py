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


def b64url_decode(s):
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


class FakeGitHub:
    """Records requests; behaviour is set per test through attributes."""

    def __init__(self):
        self.requests = []
        self.pr_state = "open"
        self.head_sha = SHA
        self.fail = {}  # (method, path-suffix) -> (status, message)
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, format, *args):
                pass

            def _handle(self):
                length = int(self.headers.get("Content-Length") or 0)
                raw = self.rfile.read(length) if length else b""
                body = json.loads(raw) if raw else None
                fake.requests.append({"method": self.command, "path": self.path,
                                      "auth": self.headers.get("Authorization", ""), "body": body})
                for (method, suffix), (status, message) in fake.fail.items():
                    if self.command == method and self.path.endswith(suffix):
                        return self._send(status, {"message": message,
                                                   "documentation_url": "https://docs.github.com/rest"})
                if self.command == "POST" and self.path == f"/app/installations/{INSTALLATION_ID}/access_tokens":
                    return self._send(201, {"token": TOKEN, "expires_at": "2099-01-01T00:00:00Z"})
                if self.headers.get("Authorization") != "Bearer " + TOKEN:
                    return self._send(401, {"message": "Bad credentials"})
                if self.command == "GET" and self.path == f"/repos/{REPO}/pulls/{PR}":
                    return self._send(200, {"number": PR, "state": fake.pr_state, "head": {"sha": fake.head_sha}})
                if self.command == "POST" and self.path == f"/repos/{REPO}/pulls/{PR}/reviews":
                    return self._send(200, {"id": 1, "html_url": REVIEW_URL, "state": (body or {}).get("event")})
                if self.command == "POST" and self.path == f"/repos/{REPO}/check-runs":
                    return self._send(201, {"id": 99, "html_url": CHECK_URL})
                return self._send(404, {"message": "Not Found"})

            def _send(self, status, obj):
                data = json.dumps(obj).encode()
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
        return [r for r in self.requests if r["method"] == method and r["path"].endswith(suffix)]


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
        self.home = os.path.join(self.tmp, "fake-user-home")
        os.makedirs(self.hermes)
        os.makedirs(self.home)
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

    def run_helper(self, *args, env_extra=None):
        env = {
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "HOME": self.home,
            "HERMES_HOME": self.hermes,
            "GITHUB_API_URL": self.fake.url,
            "LC_ALL": "C",
        }
        env.update(env_extra or {})
        proc = subprocess.run([sys.executable, HELPER] + list(args), env=env, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, text=True, timeout=60)
        self.assert_no_secrets(proc.stdout + proc.stderr)
        return proc

    def review_args(self, verdict="pass", sha=SHA, body=None, extra=()):
        return ["--repo", REPO, "--pr", str(PR), "--sha", sha, "--verdict", verdict,
                "--body-file", body or self.body, "--card", "t_review01",
                "--pyramid", "org-workdir/t_root/t_review01/00-index.md"] + list(extra)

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
        self.assertIn("Verdict: pass", b["output"]["summary"])
        self.assertIn("t_review01", b["output"]["summary"])
        self.assertIn("org-workdir/t_root/t_review01/00-index.md", b["output"]["summary"])
        # Order: mint, GET, review, check. All API calls after minting use the installation token.
        order = [(r["method"], r["path"].split("/")[-1]) for r in self.fake.requests]
        self.assertEqual(order, [("POST", "access_tokens"), ("GET", str(PR)), ("POST", "reviews"),
                                 ("POST", "check-runs")])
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

    def test_start_posts_only_in_progress_check(self):
        p = self.run_helper("--start", "--repo", REPO, "--pr", str(PR), "--sha", SHA)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(p.stdout.splitlines(), [CHECK_URL, "in_progress"])
        self.assertEqual(self.fake.find("POST", "/reviews"), [])
        [check] = self.fake.find("POST", "/check-runs")
        self.assertEqual(check["body"]["status"], "in_progress")
        self.assertNotIn("conclusion", check["body"])
        self.assertEqual(check["body"]["name"], "agent-review/reviewer")
        self.assertEqual(check["body"]["head_sha"], SHA)
        self.assertEqual(check["body"]["output"]["title"], "review in progress")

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
                p = subprocess.run([sys.executable, HELPER] + self.review_args("pass", body=body),
                                   env={"PATH": os.environ.get("PATH", ""), "HOME": self.home,
                                        "HERMES_HOME": self.hermes, "GITHUB_API_URL": self.fake.url},
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=60)
                self.assertEqual(p.returncode, 4, p.stderr)
                self.assertEqual(p.stdout, "")
                self.assertNotIn(text, p.stderr)
                self.assertEqual(self.fake.requests, [])

    def test_home_path_in_body_refuses(self):
        body = self.write_file("home.md", f"## Review\n\nSee {self.home}/project/file.py\n")
        p = self.run_helper(*self.review_args("pass", body=body))
        self.assertEqual(p.returncode, 4, p.stderr)
        self.assertEqual(self.fake.requests, [])

    def test_absolute_or_escaping_pyramid_refuses(self):
        for ref in ("/abs/work/t_root/t_card/00-index.md", "~/work/00-index.md",
                    "org-workdir/../../etc/00-index.md", "org-workdir/ghp_x/00-index.md"):
            with self.subTest(pyramid=ref):
                args = self.review_args("pass")
                args[args.index("--pyramid") + 1] = ref
                p = self.run_helper(*args)
                self.assertEqual(p.returncode, 4, p.stderr)
                self.assertEqual(self.fake.requests, [])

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
