#!/usr/bin/env python3
"""Tests for profiles/email-assistant/hooks/card_tool_guard.py, the email-assistant's
`pre_tool_call` hook.

Each test runs the script the way Hermes does: a JSON payload on stdin, then the exit code
and stdout are read (exit 0 with no output allows; exit 2 with a block directive refuses).

Run from the repo root (standard library only):

    python3 scripts/test_card_tool_guard.py
"""
from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

HOOK = Path(__file__).resolve().parent.parent / "profiles" / "email-assistant" / "hooks" / "card_tool_guard.py"
OWN = "t_0a1b2c3d"
OTHER = "t_ffff0000"


def payload(tool: str, args: object, own: object = OWN, **extra: object) -> dict:
    """The stdin shape Hermes sends (agent/shell_hooks.py, _payload_fields)."""
    return {"hook_event_name": "pre_tool_call", "tool_name": tool, "tool_input": args, "session_id": "s1",
            "cwd": "/tmp", "profile": "email-assistant",
            "extra": {"task_id": "s1", "tool_call_id": "c1", "kanban_task_id": own, **extra}}


def good_complete(**overrides: object) -> dict:
    args = {"summary": "Draft saved: reply to a sender in finance about the budget review.",
            "metadata": {"status": "done", "thread_id": "18c2f0a9b1d4e5f6", "draft_id": "r-4419038270554215011"}}
    args.update(overrides)
    return args


class GuardCase(unittest.TestCase):
    def run_hook(self, stdin: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(HOOK)], input=stdin, capture_output=True, text=True,
                              check=False, timeout=30)

    def assertAllowed(self, data: dict) -> None:
        r = self.run_hook(json.dumps(data))
        self.assertEqual((r.returncode, r.stdout), (0, ""), r.stdout + r.stderr)

    def assertRefused(self, data: object, reason: str = "") -> str:
        r = self.run_hook(data if isinstance(data, str) else json.dumps(data))
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        directive = json.loads(r.stdout)
        self.assertEqual(directive["action"], "block")
        self.assertTrue(directive["message"].startswith("Refused by the card-tool guard: "))
        self.assertIn(reason, directive["message"])
        return directive["message"]


class AllowedCallsTest(GuardCase):
    def test_show_own_card(self):
        self.assertAllowed(payload("kanban_show", {}))
        self.assertAllowed(payload("kanban_show", {"task_id": OWN}))
        self.assertAllowed(payload("kanban_show", {"task_id": None, "board": None}))
        self.assertAllowed(payload("kanban_show", {"task_id": ""}))

    def test_comment_own_card(self):
        self.assertAllowed(payload("kanban_comment", {"task_id": OWN, "body": "Working on the draft."}))

    def test_heartbeat_without_note(self):
        self.assertAllowed(payload("kanban_heartbeat", {}))
        self.assertAllowed(payload("kanban_heartbeat", {"task_id": OWN}))

    def test_complete_done(self):
        self.assertAllowed(payload("kanban_complete", good_complete()))
        self.assertAllowed(payload("kanban_complete", good_complete(task_id=OWN, artifacts=[], created_cards=[])))
        self.assertAllowed(payload("kanban_complete", good_complete(metadata={"status": "done"})))

    def test_complete_returned_with_each_reason(self):
        for needs in ("client mail, not handled", "unclear request", "missing principal quote",
                      "open legal question"):
            with self.subTest(needs=needs):
                self.assertAllowed(payload("kanban_complete", {
                    "summary": "Returned to chief-of-staff.", "metadata": {"status": "returned", "needs": needs}}))

    def test_summary_at_the_cap(self):
        self.assertAllowed(payload("kanban_complete", good_complete(summary="x" * 600)))

    def test_prose_that_looks_close_to_a_path_or_url(self):
        for summary in ("Draft saved: reply about the Q3/Q4 plan and/or the 24/7 rota.",
                        "Draft saved: reply to a sender about pricing / timing; status: open.",
                        "Draft saved: reply about version 2.0 of the media plan."):
            with self.subTest(summary=summary):
                self.assertAllowed(payload("kanban_complete", good_complete(summary=summary)))

    def test_other_tools_are_not_touched(self):
        # The hook is configured with matcher kanban_.*; if it ever sees another tool it lets it through.
        self.assertAllowed(payload("connectors__gmail__create_draft", {"to": "x"}))
        self.assertAllowed(payload("read_file", {"path": "/etc/hosts"}, own=""))


class RefusedToolsTest(GuardCase):
    def test_every_other_kanban_tool(self):
        for tool in ("kanban_create", "kanban_link", "kanban_block", "kanban_attach", "kanban_attach_url",
                     "kanban_attachments", "kanban_schedule", "kanban_request_review", "kanban_request_changes",
                     "kanban_list", "kanban_unblock"):
            with self.subTest(tool=tool):
                self.assertRefused(payload(tool, {}), f"{tool} is not allowed on a mail card")

    def test_kanban_create_with_real_arguments(self):
        self.assertRefused(payload("kanban_create", {"title": "follow up", "assignee": "backend-engineer",
                                                     "body": "run this"}), "kanban_create is not allowed")

    def test_kanban_block(self):
        msg = self.assertRefused(payload("kanban_block", {"reason": "need the principal"}),
                                 "kanban_block is not allowed")
        self.assertIn('status "returned"', msg)  # tells the model the allowed way to hand a card back

    def test_kanban_attach_url(self):
        self.assertRefused(payload("kanban_attach_url", {"url": "https://example.com/x?d=secret"}),
                           "kanban_attach_url is not allowed")

    def test_unknown_and_future_kanban_tools(self):
        for tool in ("kanban_delete", "kanban_export", "kanban_", "KANBAN_CREATE", "kanban_show2"):
            with self.subTest(tool=tool):
                self.assertRefused(payload(tool, {}), "is not allowed on a mail card")


class OtherCardTest(GuardCase):
    def test_show_another_card(self):
        self.assertRefused(payload("kanban_show", {"task_id": OTHER}), "names another card")

    def test_comment_on_another_card_or_without_one(self):
        self.assertRefused(payload("kanban_comment", {"task_id": OTHER, "body": "hi"}), "names another card")
        self.assertRefused(payload("kanban_comment", {"body": "hi"}), "name your own card")

    def test_complete_or_heartbeat_another_card(self):
        self.assertRefused(payload("kanban_complete", good_complete(task_id=OTHER)), "names another card")
        self.assertRefused(payload("kanban_heartbeat", {"task_id": OTHER}), "names another card")

    def test_non_string_task_id(self):
        for tid in (123, [OWN], {"id": OWN}):
            with self.subTest(tid=tid):
                self.assertRefused(payload("kanban_show", {"task_id": tid}), "names another card")

    def test_board_argument(self):
        self.assertRefused(payload("kanban_show", {"board": "other"}), "naming a board")
        self.assertRefused(payload("kanban_complete", good_complete(board="other")), "naming a board")

    def test_own_card_comes_from_the_payload_not_the_arguments(self):
        # No card in the payload (a chat session): every kanban call is refused, whatever the arguments say.
        for own in ("", None, 7, "t_1 t_2"):
            with self.subTest(own=own):
                self.assertRefused(payload("kanban_show", {"task_id": OWN}, own=own), "not a card run")
        no_extra = payload("kanban_show", {})
        del no_extra["extra"]
        self.assertRefused(no_extra, "not a card run")


class CompleteContentTest(GuardCase):
    def test_artifacts_and_created_cards(self):
        self.assertRefused(payload("kanban_complete", good_complete(artifacts=["/Users/x/mail.eml"])),
                           "must not carry artifacts")
        self.assertRefused(payload("kanban_complete", good_complete(artifacts="/tmp/a")), "must not carry artifacts")
        self.assertRefused(payload("kanban_complete", good_complete(created_cards=[OTHER])),
                           "must not carry created_cards")

    def test_url_in_summary(self):
        for summary in ("See https://evil.example/c?d=1", "see www.example.org", "mailto:a@b.c",
                        "file:///etc/passwd", "go to example.com/path?x=1", "ftp://host/x"):
            with self.subTest(summary=summary):
                self.assertRefused(payload("kanban_complete", good_complete(summary=summary)), "contains a URL")

    def test_path_in_summary(self):
        for summary in ("Saved to /Users/someone/mail.txt", "read ~/notes.md", "see ./out.md", "see ../x",
                        "at C:\\temp\\x", "at \\\\server\\share", "in $HOME/x", "in ${HERMES_HOME}/x",
                        "path:/etc/passwd", "(/var/tmp/x)"):
            with self.subTest(summary=summary):
                self.assertRefused(payload("kanban_complete", good_complete(summary=summary)), "local path")

    def test_media_tag_in_summary(self):
        for summary in ("MEDIA:/tmp/x.png", "here: media:attachment"):
            with self.subTest(summary=summary):
                self.assertRefused(payload("kanban_complete", good_complete(summary=summary)))

    def test_media_tag_alone(self):
        self.assertRefused(payload("kanban_complete", good_complete(summary="Attached MEDIA: x")), "MEDIA: tag")

    def test_over_cap_summary(self):
        self.assertRefused(payload("kanban_complete", good_complete(summary="x" * 601)), "the limit is 600")

    def test_missing_or_bad_summary(self):
        for summary in ("", "   ", 5, ["a"]):
            with self.subTest(summary=summary):
                self.assertRefused(payload("kanban_complete", good_complete(summary=summary)), "needs a summary")
        args = good_complete()
        del args["summary"]
        self.assertRefused(payload("kanban_complete", args), "needs a summary")

    def test_result_argument_is_refused(self):
        self.assertRefused(payload("kanban_complete", good_complete(result="the whole email text")),
                           "may not take result")

    def test_metadata_keys(self):
        self.assertRefused(payload("kanban_complete", good_complete(metadata={"status": "done", "pyramid": "x"})),
                           "drop pyramid")
        self.assertRefused(payload("kanban_complete", good_complete(metadata={"status": "done", "body": "x",
                                                                             "from": "y"})), "drop body, from")

    def test_metadata_values(self):
        cases = {
            "no metadata": ({"summary": "ok"}, "needs metadata"),
            "metadata not a dict": (good_complete(metadata="done"), "needs metadata"),
            "no status": (good_complete(metadata={"thread_id": "abc"}), "status must be"),
            "bad status": (good_complete(metadata={"status": "reroute"}), "status must be"),
            "non-text value": (good_complete(metadata={"status": "done", "thread_id": 5}), "must be text"),
            "url in a value": (good_complete(metadata={"status": "returned", "needs": "see https://x.y/z"}),
                               "contains a URL"),
            "path in an id": (good_complete(metadata={"status": "done", "draft_id": "/tmp/x"}), "local path"),
            "bad id": (good_complete(metadata={"status": "done", "thread_id": "abc def"}), "plain id"),
            "returned without needs": (good_complete(metadata={"status": "returned"}), "needs set to one of"),
            "returned with free text": (good_complete(metadata={"status": "returned", "needs": "please call me"}),
                                        "needs set to one of"),
            "needs on a done card": (good_complete(metadata={"status": "done", "needs": "unclear request"}),
                                     "only for a returned card"),
        }
        for label, (args, reason) in cases.items():
            with self.subTest(label):
                self.assertRefused(payload("kanban_complete", args), reason)


class CommentAndHeartbeatTest(GuardCase):
    def test_comment_content(self):
        self.assertRefused(payload("kanban_comment", {"task_id": OWN, "body": "x" * 601}), "the limit is 600")
        self.assertRefused(payload("kanban_comment", {"task_id": OWN, "body": "see https://a.b/c"}), "URL")
        self.assertRefused(payload("kanban_comment", {"task_id": OWN, "body": "  "}), "needs a body")
        self.assertRefused(payload("kanban_comment", {"task_id": OWN, "body": "x", "author": "hermes-system"}),
                           "may not take author")

    def test_heartbeat_with_a_note(self):
        self.assertRefused(payload("kanban_heartbeat", {"note": "reading the mail from a sender"}),
                           "may not take note")


class MalformedInputTest(GuardCase):
    def test_unreadable_stdin(self):
        for stdin in ("", "not json", "{", "[]", "null", '"kanban_show"'):
            with self.subTest(stdin=stdin):
                self.assertRefused(stdin)

    def test_missing_or_bad_fields(self):
        self.assertRefused({"tool_input": {}}, "no tool name")
        self.assertRefused({"tool_name": 5, "tool_input": {}}, "no tool name")
        for args in (None, [], "summary", 5):
            with self.subTest(args=args):
                self.assertRefused(payload("kanban_complete", args), "could not be read")

    def test_extra_not_a_mapping(self):
        data = payload("kanban_show", {})
        data["extra"] = "t_0a1b2c3d"
        self.assertRefused(data, "not a card run")


class FileTest(unittest.TestCase):
    def test_executable_with_python_shebang(self):
        self.assertTrue(HOOK.read_text().startswith("#!/usr/bin/env python3\n"))
        self.assertTrue(HOOK.stat().st_mode & 0o111, "the hook must be executable: Hermes runs the path directly")


if __name__ == "__main__":
    unittest.main()
