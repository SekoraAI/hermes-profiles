#!/usr/bin/env python3
"""Tests for thread_scope_audit.py. Fake board, no hermes call. Run: python3 test_thread_scope_audit.py"""
import io
import contextlib
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import thread_scope_audit as tsa  # noqa: E402

CUT = 1797739200.0  # 2026-12-20 00:00 UTC-05:00
OLD = CUT - 86400 * 10
NEW = CUT + 3600
THREAD_NEW = "1790000000.000100"
THREAD_OLD = "1780000000.000200"
CHAT = "C_TEST"


def card(tid, status="running", body="", title="t", parents=()):
    return {"task": {"id": tid, "title": title, "body": body, "status": status}, "parents": list(parents)}


class FakeBoard:
    def __init__(self, cards, subs, fail=()):
        self.cards, self.subs, self.fail = cards, subs, set(fail)
        self.calls = []

    def __call__(self, binary, *args, **kw):
        raise AssertionError("not used")

    def fetch(self, *args):
        self.calls.append(args)
        if args[0] == "notify-list":
            return self.subs
        if args[0] == "show":
            if args[1] in self.fail or args[1] not in self.cards:
                raise tsa.BoardError(f"show {args[1]}: no such task")
            return self.cards[args[1]]
        raise AssertionError(args)


def sub(task, created, thread=THREAD_NEW, chat=CHAT, platform="slack"):
    return {"task_id": task, "platform": platform, "chat_id": chat, "thread_id": thread, "created_at": created}


ROOT = "Thread goal: one article on the topic\n\n## Request\nwrite it"
SERVES = "Serves thread goal: fact check the article\n\n## Request\nfact check"


def run(board, argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = tsa.main(argv, fetch=board.fetch)
    return code, out.getvalue()


class Scope(unittest.TestCase):
    def test_clean_thread_exits_0(self):
        cards = {"r": card("r", "running", ROOT), "s": card("s", "todo", SERVES, parents=["p"]), "p": card("p", "done", "x")}
        b = FakeBoard(cards, [sub("r", NEW), sub("s", NEW)])
        code, out = run(b, ["--all-threads", "--json"])
        rep = json.loads(out)
        self.assertEqual(code, 0, out)
        self.assertEqual(rep["metrics"]["marked_share"], 1.0)

    def test_failure_case_shape_counts_open_off(self):
        cards = {"r": card("r", "running", "no mark here"), "a": card("a", "done", SERVES, parents=["r"]),
                 "x": card("x", "todo", "spin-off")}
        b = FakeBoard(cards, [sub("r", NEW), sub("a", NEW), sub("x", NEW)])
        code, out = run(b, ["--thread", THREAD_NEW, "--chat", CHAT, "--root", "r", "--json"])
        rep = json.loads(out)
        self.assertEqual(code, 1)
        self.assertEqual(rep["metrics"]["open_off_total"], 1)

    def test_done_off_goal_is_history_not_finding(self):
        cards = {"r": card("r", "running", ROOT), "d": card("d", "done", "spin-off")}
        b = FakeBoard(cards, [sub("r", NEW), sub("d", NEW)])
        code, out = run(b, ["--all-threads", "--json"])
        rep = json.loads(out)
        self.assertEqual(code, 0)
        self.assertEqual(rep["metrics"]["delivered_off_total"], 1)
        self.assertEqual(rep["metrics"]["open_off_total"], 0)

    def test_pre_rule_thread_out_of_scope(self):
        cards = {"o": card("o", "done", "old")}
        b = FakeBoard(cards, [sub("o", OLD, thread=THREAD_OLD)])
        code, out = run(b, ["--all-threads", "--json"])
        rep = json.loads(out)
        self.assertEqual(code, 0)
        self.assertEqual(rep["out_of_scope_threads"], 1)
        self.assertEqual(rep["threads"], [])

    def test_old_thread_with_new_subscription_is_in_scope(self):
        cards = {"o": card("o", "todo", "leaked, inherited"), "n": card("n", "todo", ROOT)}
        b = FakeBoard(cards, [sub("o", OLD, thread=THREAD_OLD), sub("o", NEW, thread=THREAD_OLD), sub("n", NEW, thread=THREAD_OLD)])
        code, out = run(b, ["--all-threads", "--json"])
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(out)["metrics"]["in_scope_threads"], 1)

    def test_no_root_is_a_finding(self):
        cards = {"a": card("a", "todo", "no marks")}
        b = FakeBoard(cards, [sub("a", NEW)])
        code, out = run(b, ["--all-threads", "--json"])
        self.assertEqual(code, 1)
        self.assertIn("no root", out)


class Marks(unittest.TestCase):
    def test_mark_quoted_inside_request_does_not_count(self):
        # A child whose request quotes the root's line must not become a second root or pass as served.
        body = "## Request\nThread goal: copied from the root\n"
        cards = {"r": card("r", "running", ROOT), "c": card("c", "todo", body)}
        b = FakeBoard(cards, [sub("r", NEW), sub("c", NEW)])
        code, out = run(b, ["--all-threads", "--json"])
        rep = json.loads(out)
        self.assertEqual(rep["threads"][0]["roots"], ["r"])
        self.assertEqual(code, 1)

    def test_heading_marks_accepted(self):
        cards = {"r": card("r", "running", "## Thread goal: heading form\n"), "s": card("s", "todo", "### Serves thread goal: ok")}
        b = FakeBoard(cards, [sub("r", NEW), sub("s", NEW)])
        code, _ = run(b, ["--all-threads"])
        self.assertEqual(code, 0)

    def test_root_for_names_unmarked_pre_rule_root(self):
        # Root predates the mark: given explicitly, counted as root, and labelled as given.
        cards = {"r": card("r", "done", "no mark, created before the rule"), "s": card("s", "todo", SERVES, parents=["r"])}
        b = FakeBoard(cards, [sub("r", NEW), sub("s", NEW)])
        code, out = run(b, ["--all-threads", "--root-for", f"{THREAD_NEW}=r"])
        self.assertEqual(code, 0, out)
        self.assertIn("(given, not marked)", out)

    def test_root_for_needs_all_threads(self):
        with self.assertRaises(SystemExit):
            with contextlib.redirect_stderr(io.StringIO()):
                tsa.main(["--thread", "1.1", "--root-for", "1.1=r"], fetch=lambda *a: [])

    def test_two_roots_is_a_finding(self):
        cards = {"r": card("r", "running", ROOT), "q": card("q", "running", ROOT)}
        b = FakeBoard(cards, [sub("r", NEW), sub("q", NEW)])
        code, out = run(b, ["--all-threads"])
        self.assertEqual(code, 1)
        self.assertIn("two root cards", out)


class Errors(unittest.TestCase):
    def test_unknown_card_is_exit_2_not_clean(self):
        cards = {"r": card("r", "running", ROOT)}
        b = FakeBoard(cards, [sub("r", NEW), sub("ghost", NEW)])
        code, out = run(b, ["--all-threads"])
        self.assertEqual(code, 2)
        self.assertIn("BOARD/READ ERROR", out)

    def test_notify_list_failure_is_exit_2(self):
        b = FakeBoard({}, [])

        def boom(*args):
            raise tsa.BoardError("hermes kanban notify-list: exit 1")
        code, out = run(type("B", (), {"fetch": staticmethod(boom)})(), ["--all-threads"])
        self.assertEqual(code, 2)

    def test_thread_matching_nothing_is_exit_2(self):
        b = FakeBoard({}, [sub("r", NEW)])
        code, out = run(b, ["--thread", "9.9", "--root", "r"])
        self.assertEqual(code, 2)

    def test_root_needs_thread(self):
        with self.assertRaises(SystemExit):
            with contextlib.redirect_stderr(io.StringIO()):
                tsa.main(["--all-threads", "--root", "r"], fetch=lambda *a: [])

    def test_parse_json_skips_warning_text(self):
        text = "⚠ update pulled code [see docs]\n  Run `hermes update` {now}\n[\n  {\"a\": 1}\n]\n"
        self.assertEqual(tsa.parse_json(text, "x"), [{"a": 1}])

    def test_parse_json_no_json_raises(self):
        with self.assertRaises(tsa.BoardError):
            tsa.parse_json("no such task: t_x\n", "show")

    def test_missing_binary_raises_board_error(self):
        with self.assertRaises(tsa.BoardError):
            getattr(tsa, "hermes_cmd")("/nonexistent/hermes-binary", "notify-list", "--json")


if __name__ == "__main__":
    unittest.main(verbosity=2)
