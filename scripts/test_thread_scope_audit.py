#!/usr/bin/env python3
"""Tests for thread_scope_audit.py. Fake board, no hermes call. Run: python3 test_thread_scope_audit.py

Every id, channel, thread and tenant below is invented for the tests.
"""
import io
import contextlib
import json
import os
import stat
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import thread_scope_audit as tsa  # noqa: E402

CUT = 1797739200.0  # 2026-12-20 00:00 UTC-05:00
OLD = CUT - 86400 * 10
NEW = CUT + 3600
THREAD_NEW = "1790000000.000100"
THREAD_OLD = "1780000000.000200"
THREAD_CLIENT = "1790000000.000900"
CHAT = "C_TEST"
CHAT_CLIENT = "C_CLIENTTEST"
MARKER = "ZZ-MARKER-must-not-appear-ZZ"
run_cmd = getattr(tsa, "hermes_cmd")


def card(tid, status="running", body="", title="t", parents=(), children=(), tenant=None):
    return {"task": {"id": tid, "title": title, "body": body, "status": status, "tenant": tenant},
            "parents": list(parents), "children": list(children)}


class FakeBoard:
    def __init__(self, cards, subs, fail=()):
        self.cards, self.subs, self.fail = cards, subs, set(fail)
        self.calls = []

    def fetch(self, *args):
        self.calls.append(args)
        if args[0] == "notify-list":
            return self.subs
        if args[0] == "show":
            if args[1] in self.fail or args[1] not in self.cards:
                raise tsa.BoardError(f"show {args[1]}: no such task {MARKER}")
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


def run_binary(script_text, argv):
    """Run main() against a fake hermes executable; returns (code, stdout, stderr, the temp dir path)."""
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "fake-cli")
        with open(path, "w") as f:
            f.write(script_text)
        os.chmod(path, stat.S_IRUSR | stat.S_IWUSR | stat.S_IXUSR)
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = tsa.main(argv + ["--hermes", path])
        return code, out.getvalue(), err.getvalue(), d


class Scope(unittest.TestCase):
    def test_clean_thread_exits_0(self):
        cards = {"r": card("r", "running", ROOT, parents=["p"]), "s": card("s", "todo", SERVES),
                 "p": card("p", "done", "x", children=["r"])}
        b = FakeBoard(cards, [sub("r", NEW), sub("s", NEW)])
        code, out = run(b, ["--all-threads", "--json"])
        rep = json.loads(out)
        self.assertEqual(code, 0, out)
        self.assertEqual(rep["metrics"]["marked_share"], 1.0)

    def test_failure_case_shape_counts_open_off(self):
        cards = {"r": card("r", "running", "no mark here"), "a": card("a", "done", SERVES, parents=["r"]),
                 "x": card("x", "todo", "spin-off")}
        cards["r"]["children"] = ["a"]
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

    def _dup(self, rows):
        cards = {"o": card("o", "todo", "leaked, inherited"), "n": card("n", "todo", ROOT)}
        b = FakeBoard(cards, rows)
        code, out = run(b, ["--all-threads", "--json"])
        rep = json.loads(out)
        self.assertEqual(code, 1, out)
        self.assertEqual(rep["metrics"]["in_scope_threads"], 1)
        self.assertEqual(rep["out_of_scope_threads"], 0)
        self.assertEqual(rep["metrics"]["open_off_total"], 1)

    def test_old_thread_with_new_subscription_is_in_scope(self):
        self._dup([sub("o", OLD, thread=THREAD_OLD), sub("o", NEW, thread=THREAD_OLD)])

    def test_duplicate_rows_new_then_old_still_in_scope(self):
        # Row order must not matter: the latest subscription of a card decides scope.
        self._dup([sub("o", NEW, thread=THREAD_OLD), sub("o", OLD, thread=THREAD_OLD)])

    def test_duplicate_rows_old_then_new_with_root(self):
        self._dup([sub("o", OLD, thread=THREAD_OLD), sub("o", NEW, thread=THREAD_OLD),
                   sub("n", OLD, thread=THREAD_OLD)])

    def test_duplicate_rows_new_then_old_with_root(self):
        self._dup([sub("n", OLD, thread=THREAD_OLD), sub("o", NEW, thread=THREAD_OLD),
                   sub("o", OLD, thread=THREAD_OLD)])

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
        cards = {"r": card("r", "done", "no mark, created before the rule", children=["s"]),
                 "s": card("s", "todo", SERVES, parents=["r"])}
        b = FakeBoard(cards, [sub("r", NEW), sub("s", NEW)])
        code, out = run(b, ["--all-threads", "--root-for", f"{THREAD_NEW}=r"])
        self.assertEqual(code, 0, out)
        self.assertIn("r (given, not marked)", out)

    def test_root_for_plus_new_marked_root_is_two_roots(self):
        # The mapping adds the pre-mark root; it does not hide a card that now carries the mark.
        cards = {"r": card("r", "done", "no mark, created before the rule"), "q": card("q", "running", ROOT)}
        b = FakeBoard(cards, [sub("r", NEW), sub("q", NEW)])
        code, out = run(b, ["--all-threads", "--root-for", f"{THREAD_NEW}=r", "--json"])
        rep = json.loads(out)
        self.assertEqual(code, 1, out)
        self.assertEqual(rep["threads"][0]["roots"], ["q", "r"])
        self.assertEqual(rep["threads"][0]["root_given"], "r")
        self.assertTrue(any("two root cards" in f for f in rep["threads"][0]["findings"]))
        code, out = run(b, ["--all-threads", "--root-for", f"{THREAD_NEW}=r"])
        self.assertIn("roots q, r (given, not marked)", out)

    def test_root_for_on_marked_root_is_one_root_not_labelled(self):
        cards = {"q": card("q", "running", ROOT)}
        b = FakeBoard(cards, [sub("q", NEW)])
        code, out = run(b, ["--all-threads", "--root-for", f"{THREAD_NEW}=q"])
        self.assertEqual(code, 0, out)
        self.assertNotIn("given", out)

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


class ClientBoundary(unittest.TestCase):
    """Synthetic client cards: tenant client-examplecorp, invented ids. None of them may appear in output."""

    SECRET_IDS = ("clientroot", "clientchild", "clientfollowup", "clientsub")
    SECRET_TEXT = ("Example Corp ledger", "examplecorp", CHAT_CLIENT, THREAD_CLIENT)

    def board(self):
        cards = {
            # company thread, clean
            "r": card("r", "running", ROOT),
            # client tree: root with tenant, a sub-card created under it (inherits the tenant in practice; here it
            # does NOT, to prove the link alone excludes it), and a follow-up linked as a child
            "clientroot": card("clientroot", "running", "Thread goal: Example Corp ledger fix", title="Example Corp ledger",
                               tenant="client-examplecorp", parents=["clientsub"], children=["clientfollowup"]),
            "clientsub": card("clientsub", "todo", "spin-off about Example Corp ledger", title="Example Corp ledger 2",
                              children=["clientroot"]),
            "clientfollowup": card("clientfollowup", "todo", "follow-up", title="Example Corp ledger 3",
                                   parents=["clientroot"]),
            # a client card subscribed to the company thread too
            "clientchild": card("clientchild", "todo", "off goal", title="Example Corp ledger 4",
                                tenant="client-examplecorp"),
        }
        subs = [sub("r", NEW),
                sub("clientchild", NEW),
                sub("clientroot", NEW, thread=THREAD_CLIENT, chat=CHAT_CLIENT),
                sub("clientsub", NEW, thread=THREAD_CLIENT, chat=CHAT_CLIENT),
                sub("clientfollowup", NEW, thread=THREAD_CLIENT, chat=CHAT_CLIENT)]
        return FakeBoard(cards, subs)

    def assert_clean_of_client(self, out):
        for s in self.SECRET_IDS + self.SECRET_TEXT:
            self.assertNotIn(s, out)

    def test_client_cards_and_descendants_excluded_text(self):
        code, out = run(self.board(), ["--all-threads", "--titles"])
        self.assert_clean_of_client(out)
        self.assertEqual(code, 0, out)
        self.assertIn("client cards excluded (not listed): 4", out)

    def test_client_cards_and_descendants_excluded_json(self):
        for extra in ([], ["--titles"]):
            code, out = run(self.board(), ["--all-threads", "--json"] + extra)
            self.assert_clean_of_client(out)
            rep = json.loads(out)
            self.assertEqual(rep["excluded_client_cards"], 4)
            self.assertEqual([th["thread"] for th in rep["threads"]], [THREAD_NEW])
            self.assertEqual(code, 0, out)

    def test_client_thread_given_by_thread_flag_is_not_reported(self):
        code, out = run(self.board(), ["--thread", THREAD_CLIENT, "--json"])
        self.assertEqual(code, 2)
        self.assert_clean_of_client(out)
        self.assertEqual(json.loads(out)["excluded_client_cards"], 3)

    def test_given_root_that_is_a_client_card_is_dropped(self):
        for argv in (["--all-threads", "--root-for", f"{THREAD_NEW}=clientchild"],
                     ["--all-threads", "--root-for", f"{THREAD_NEW}=clientroot"],
                     ["--thread", THREAD_NEW, "--root", "clientroot"]):
            code, out = run(self.board(), argv)
            self.assertEqual(code, 2, argv)
            self.assertIn("BOARD/READ ERROR: a given root card is a client card or could not be read; "
                          "it is not used", out)
            self.assert_clean_of_client(out)

    def test_unreadable_ancestry_fails_closed(self):
        # The card's parent cannot be read: tenant of the tree unknown, so the card is not reported, exit 2.
        cards = {"r": card("r", "running", ROOT), "u": card("u", "todo", "x", parents=["gone"])}
        b = FakeBoard(cards, [sub("r", NEW), sub("u", NEW)])
        code, out = run(b, ["--all-threads", "--json"])
        rep = json.loads(out)
        self.assertEqual(code, 2)
        self.assertEqual(rep["unreadable_cards"], 1)
        self.assertNotIn('"u"', out)
        self.assertNotIn("gone", out)
        self.assertNotIn(MARKER, out)

    def test_missing_tenant_field_fails_closed(self):
        c = card("u", "todo", "x")
        del c["task"]["tenant"]
        b = FakeBoard({"r": card("r", "running", ROOT), "u": c}, [sub("r", NEW), sub("u", NEW)])
        code, out = run(b, ["--all-threads"])
        self.assertEqual(code, 2)
        self.assertIn("ok   r", out)
        self.assertNotIn("  u  [", out)

    def test_json_titles_only_with_flag(self):
        cards = {"r": card("r", "running", ROOT, title="Company title text")}
        b = FakeBoard(cards, [sub("r", NEW)])
        _, out = run(b, ["--all-threads", "--json"])
        self.assertNotIn("Company title text", out)
        self.assertNotIn('"title"', out)
        _, out = run(b, ["--all-threads", "--json", "--titles"])
        self.assertIn("Company title text", out)


class Errors(unittest.TestCase):
    def test_unknown_card_is_exit_2_not_clean(self):
        cards = {"r": card("r", "running", ROOT)}
        b = FakeBoard(cards, [sub("r", NEW), sub("ghost", NEW)])
        code, out = run(b, ["--all-threads"])
        self.assertEqual(code, 2)
        self.assertIn("BOARD/READ ERROR", out)
        self.assertNotIn("ghost", out)
        self.assertNotIn(MARKER, out)

    def test_notify_list_failure_is_exit_2(self):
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

    def test_parse_json_malformed_value_then_valid_value_raises(self):
        with self.assertRaises(tsa.BoardError):
            tsa.parse_json('{"bad": }\n[]\n', "notify-list")

    def test_parse_json_non_standard_constants_raise(self):
        for const in ("NaN", "Infinity", "-Infinity"):
            text = '[{"task_id": "r", "created_at": %s}]\n' % const
            with self.assertRaises(tsa.BoardError) as cm:
                tsa.parse_json(text, "notify-list")
            self.assertEqual(str(cm.exception), "notify-list: non-standard number in the output")

    def test_parse_json_large_integer_is_a_number(self):
        big = int("9" * 400)
        self.assertEqual(tsa.parse_json("[%d]\n" % big, "x"), [big])
        self.assertTrue(tsa._num(big))

    def test_unexpected_exception_is_one_fixed_line_exit_2(self):
        text = ("Thread-scope audit: internal error, the audit did not finish. Exit 2.\n"
                "  BOARD/READ ERROR: internal error\n")
        as_json = json.dumps({"errors": ["internal error: the audit did not finish"], "threads": []}) + "\n"
        with mock.patch.object(tsa, "main", side_effect=RuntimeError(MARKER)):
            for mode, expected in (([], text), (["--json"], as_json)):
                out, err = io.StringIO(), io.StringIO()
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                    code = tsa.run_safe(["--all-threads"] + mode)
                self.assertEqual(code, 2)
                self.assertEqual(out.getvalue(), expected)
                self.assertEqual(err.getvalue(), "")

    def test_parse_json_no_json_raises(self):
        with self.assertRaises(tsa.BoardError):
            tsa.parse_json("no such task: x\n", "show")

    def test_parse_json_trailing_text_raises(self):
        with self.assertRaises(tsa.BoardError):
            tsa.parse_json("[\n  {\"a\": 1}\n]\nwarning after the value\n", "notify-list")
        with self.assertRaises(tsa.BoardError):
            tsa.parse_json("{\"a\": 1}\n{\"b\": 2}\n", "show")

    def test_missing_binary_raises_board_error(self):
        with self.assertRaises(tsa.BoardError) as cm:
            run_cmd("/nonexistent/fake-cli-binary", "notify-list", "--json")
        self.assertNotIn("nonexistent", str(cm.exception))

    def test_present_but_not_executable_binary_is_exit_2(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "fake-cli")
            with open(path, "w") as f:
                f.write("#!/bin/sh\necho '[]'\n")
            os.chmod(path, stat.S_IRUSR | stat.S_IWUSR)  # no execute bit
            with self.assertRaises(tsa.BoardError) as cm:
                run_cmd(path, "notify-list", "--json")
            self.assertNotIn(d, str(cm.exception))
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = tsa.main(["--all-threads", "--hermes", path])
            self.assertEqual(code, 2)
            self.assertIn("could not be run", out.getvalue())
            self.assertNotIn(d, out.getvalue() + err.getvalue())

    def test_cli_error_output_is_never_relayed(self):
        script = f"#!/bin/sh\necho '{MARKER} stdout'\necho '{MARKER} stderr' >&2\nexit 3\n"
        for mode in ([], ["--json"]):
            code, out, err, d = run_binary(script, ["--all-threads"] + mode)
            self.assertEqual(code, 2)
            self.assertNotIn(MARKER, out)
            self.assertNotIn(MARKER, err)
            self.assertIn("exit 3", out)

    def test_cli_trailing_text_after_json_is_exit_2(self):
        script = "#!/bin/sh\necho '[]'\necho 'trailing text'\n"
        code, out, err, d = run_binary(script, ["--all-threads"])
        self.assertEqual(code, 2, out)
        self.assertNotIn("trailing text", out)


class Shapes(unittest.TestCase):
    def run_subs(self, subs, cards=None):
        return run(FakeBoard(cards or {"r": card("r", "running", ROOT)}, subs), ["--all-threads"])

    def test_notify_list_object_is_exit_2(self):
        code, out = self.run_subs({})
        self.assertEqual(code, 2)
        self.assertIn("unexpected output shape", out)

    def test_notify_list_incomplete_rows_are_exit_2(self):
        for broken in ({"platform": "slack", "chat_id": CHAT, "thread_id": THREAD_NEW, "created_at": NEW},  # no task_id
                       {"task_id": "r", "platform": "slack", "chat_id": CHAT, "thread_id": THREAD_NEW},    # no created_at
                       {"task_id": "r", "platform": "slack", "chat_id": CHAT, "created_at": NEW},          # no thread_id
                       dict(sub("r", NEW), created_at="2026-12-21"),                                       # timestamp type
                       dict(sub("r", NEW), created_at=True),
                       dict(sub("r", NEW), chat_id=None),
                       "not an object"):
            code, out = self.run_subs([sub("r", NEW), broken])
            self.assertEqual(code, 2, broken)

    def test_non_finite_timestamps_are_exit_2(self):
        for bad in (float("nan"), float("inf"), float("-inf")):
            for rows in ([dict(sub("r", NEW), created_at=bad)],
                         [dict(sub("r", NEW), created_at=bad), sub("r", NEW)],
                         [sub("r", NEW), dict(sub("r", NEW), created_at=bad)]):
                code, out = self.run_subs(rows)
                self.assertEqual(code, 2, (bad, rows))

    def test_malformed_show_is_exit_2(self):
        good = card("r", "running", ROOT)
        bad_shows = [
            [],                                                   # not an object
            {"parents": [], "children": []},                      # no task
            dict(good, task=dict(good["task"], id="other")),      # not the card asked for
            dict(good, task={k: v for k, v in good["task"].items() if k != "status"}),
            dict(good, parents="r2"),                             # links not a list
            {k: v for k, v in good.items() if k != "children"},  # child links missing
            dict(good, task=dict(good["task"], tenant=5)),        # tenant unreadable
        ]
        for bad in bad_shows:
            code, out = self.run_subs([sub("r", NEW)], cards={"r": bad})
            self.assertEqual(code, 2, bad)
            self.assertIn("BOARD/READ ERROR", out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
