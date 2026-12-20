#!/usr/bin/env python3
"""Tests for plugins/org-human-channels, the `kanban_task_claimed` hook that subscribes the
assignee's human channels and keeps Slack threads to the cards their goal needs.

Two backends, same tests:

- Default (standard library only, as in CI): a small stand-in for Hermes's `hermes_cli`
  subscription functions over an in-memory SQLite table with the same primary key and
  insert-or-ignore semantics.
- Against a real Hermes checkout: set HERMES_AGENT_DIR to its directory. The tests then use the
  real `kanban_db` (a fresh board in a temporary directory) and `kanban_db_notify`.

The profile directories are temporary too; nothing here reads or writes a live board.

    python3 scripts/test_org_human_channels.py
    HERMES_AGENT_DIR=/path/to/hermes-agent python3 scripts/test_org_human_channels.py
"""
from __future__ import annotations

import contextlib
import importlib.util
import logging
import os
import sqlite3
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

PLUGIN = Path(__file__).resolve().parent.parent / "plugins" / "org-human-channels" / "__init__.py"
AGENT_DIR = os.environ.get("HERMES_AGENT_DIR", "").strip()

# Made-up ids in Slack's shapes.
THREAD_CHAT = "C0TESTBLOG1"
THREAD_TS = "1700000000.000100"
OTHER_TS = "1700000000.000200"
DECISIONS = "C0TESTDECIDE"
DECISIONS_2 = "G0TESTPRIVATE"
DM_CHAT = "D0TESTDM01"
try:  # the plugin reads a profile's config.yaml with PyYAML; without it every subscription is unowned
    import yaml  # noqa: F401
    CEO_OWNER = "ceo"
except ImportError:
    CEO_OWNER = None

MARKED = [
    "Thread goal: one article",
    "Serves thread goal: one article",
    "THREAD GOAL: one article",
    "serves Thread Goal: one article",
    "## Thread goal: one article",
    "### Serves thread goal: one article",
    "#Thread goal: one article",
    "  Thread goal: indented",
    "Intro line\n\n## Request\nWrite it.\n\nServes thread goal: later in the body",
]
UNMARKED = [
    "",
    "Write the article.",
    "The thread goal: is mid-line",
    "Thread goals: plural",
    "- Thread goal: a list item is not a heading",
    "**Thread goal:** bold is not a heading mark",
    "> Thread goal: quoted",
    "Threadgoal: no space",
]


# --- backends ----------------------------------------------------------------------------------

_SCHEMA = """
CREATE TABLE tasks (id TEXT PRIMARY KEY, title TEXT, body TEXT, assignee TEXT);
CREATE TABLE kanban_notify_subs (
    task_id TEXT NOT NULL, platform TEXT NOT NULL, chat_id TEXT NOT NULL,
    thread_id TEXT NOT NULL DEFAULT '', chat_type TEXT, notifier_profile TEXT,
    delivery_mode TEXT NOT NULL DEFAULT 'notify',
    PRIMARY KEY (task_id, platform, chat_id, thread_id));
"""


def _install_fake_hermes() -> None:
    """Stand-ins for the three hermes_cli modules the plugin imports."""
    pkg = types.ModuleType("hermes_cli")
    pkg.__path__ = []
    notify = types.ModuleType("hermes_cli.kanban_db_notify")

    def add_notify_sub(conn, *, task_id, platform, chat_id, thread_id=None, chat_type=None,
                       notifier_profile=None, delivery_mode=None, **_):
        key = (task_id, platform, chat_id, thread_id or "")
        conn.execute("INSERT OR IGNORE INTO kanban_notify_subs (task_id, platform, chat_id, thread_id, chat_type,"
                     " notifier_profile, delivery_mode) VALUES (?,?,?,?,?,?,?)",
                     (*key, chat_type or "dm", notifier_profile, delivery_mode or "notify"))
        if delivery_mode:  # last-write-wins, as in Hermes
            conn.execute("UPDATE kanban_notify_subs SET delivery_mode=? WHERE task_id=? AND platform=? AND chat_id=?"
                         " AND thread_id=?", (delivery_mode, *key))
        if chat_type:
            conn.execute("UPDATE kanban_notify_subs SET chat_type=? WHERE task_id=? AND platform=? AND chat_id=?"
                         " AND thread_id=?", (chat_type, *key))
        conn.commit()

    def list_notify_subs(conn, task_id=None, **_):
        sql, args = "SELECT * FROM kanban_notify_subs", ()
        if task_id is not None:
            sql, args = sql + " WHERE task_id = ?", (task_id,)
        return [dict(r) for r in conn.execute(sql, args).fetchall()]

    def remove_notify_sub(conn, *, task_id, platform, chat_id, thread_id=None):
        cur = conn.execute("DELETE FROM kanban_notify_subs WHERE task_id=? AND platform=? AND chat_id=? AND thread_id=?",
                           (task_id, platform, chat_id, thread_id or ""))
        conn.commit()
        return cur.rowcount > 0

    notify.add_notify_sub, notify.list_notify_subs, notify.remove_notify_sub = (
        add_notify_sub, list_notify_subs, remove_notify_sub)
    connect = types.ModuleType("hermes_cli.kanban_db_connect")
    connect.connect_closing = None  # the tests always patch the plugin's _open_board
    profiles = types.ModuleType("hermes_cli.profiles")
    profiles.get_profile_dir = profiles.profile_exists = None  # patched through _profile_dir
    sys.modules.update({"hermes_cli": pkg, "hermes_cli.kanban_db_notify": notify,
                        "hermes_cli.kanban_db_connect": connect, "hermes_cli.profiles": profiles})


class FakeBoard:
    real = False

    def __init__(self, tmp: Path):
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(_SCHEMA)
        self._n = 0

    def create(self, body: str, assignee: str = "cmo") -> str:
        self._n += 1
        task_id = f"card-{self._n:02d}"
        self.conn.execute("INSERT INTO tasks (id, title, body, assignee) VALUES (?,?,?,?)",
                          (task_id, f"card {self._n}", body, assignee))
        self.conn.commit()
        return task_id

    @contextlib.contextmanager
    def open(self, board=""):
        yield self.conn

    def close(self):
        self.conn.close()


class RealBoard:
    real = True

    def __init__(self, tmp: Path):
        from hermes_cli import kanban_db
        from hermes_cli.kanban_db_connect import connect, connect_closing

        self.kb, self.connect_closing = kanban_db, connect_closing
        self.path = tmp / "kanban.db"
        self.conn = connect(db_path=self.path)

    def create(self, body: str, assignee: str = "cmo") -> str:
        return self.kb.create_task(self.conn, title="test card", body=body, assignee=assignee,
                                   workspace_kind="scratch")

    @contextlib.contextmanager
    def open(self, board=""):
        with self.connect_closing(db_path=self.path) as conn:
            yield conn

    def close(self):
        self.conn.close()


if AGENT_DIR:
    sys.path.insert(0, AGENT_DIR)
    import hermes_cli.kanban_db_notify  # noqa: F401  (the real module the plugin imports)
    Board = RealBoard
else:
    _install_fake_hermes()
    Board = FakeBoard

_spec = importlib.util.spec_from_file_location("org_human_channels", PLUGIN)
plugin = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(plugin)
notify = sys.modules["hermes_cli.kanban_db_notify"]


# --- helpers -----------------------------------------------------------------------------------

class Base(unittest.TestCase):
    ceo_channels = f"# test\nslack {DECISIONS} - channel\n"
    ceo_own_slack = True

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        tmp = Path(self._tmp.name)
        self.profiles = tmp / "profiles"
        self.board = Board(tmp)
        self.addCleanup(self.board.close)
        self.addCleanup(self._tmp.cleanup)
        for name in ("ceo", "cmo", "cto", "platform-engineer"):
            (self.profiles / name).mkdir(parents=True)
        if self.ceo_channels is not None:
            self.write_channels("ceo", self.ceo_channels)
        if self.ceo_own_slack:
            (self.profiles / "ceo" / "config.yaml").write_text("platforms:\n  slack:\n    enabled: true\n")
        for target, value in ((plugin, ("_profile_dir", self._profile_dir)), (plugin, ("_open_board", self.board.open))):
            patcher = mock.patch.object(target, value[0], value[1])
            patcher.start()
            self.addCleanup(patcher.stop)

    def _profile_dir(self, name):
        path = self.profiles / name
        return path if name and path.is_dir() else None

    def write_channels(self, profile: str, text: str) -> None:
        (self.profiles / profile / "human-channels.txt").write_text(text)

    def subscribe(self, task_id, platform="slack", chat_id=THREAD_CHAT, thread_id=THREAD_TS,
                  chat_type="thread", mode="notify+wake", owner="ceo"):
        with self.board.open() as conn:
            notify.add_notify_sub(conn, task_id=task_id, platform=platform, chat_id=chat_id, thread_id=thread_id,
                                  chat_type=chat_type, notifier_profile=owner, delivery_mode=mode)

    def subs(self, task_id) -> dict:
        with self.board.open() as conn:
            rows = notify.list_notify_subs(conn, task_id)
        return {(r["platform"], r["chat_id"], r["thread_id"] or ""): r for r in rows}

    def keys(self, task_id) -> set:
        return set(self.subs(task_id))

    def claim(self, task_id, assignee="cmo"):
        self.assertIsNone(plugin.on_task_claimed(task_id=task_id, assignee=assignee, board="default"))

    def scope(self, task_id, assignee="cmo") -> str:
        with self.board.open() as conn:
            return plugin.scope_thread_subscriptions(conn, task_id, assignee)


THREAD_KEY = ("slack", THREAD_CHAT, THREAD_TS)
DECISIONS_KEY = ("slack", DECISIONS, "")


# --- tests -------------------------------------------------------------------------------------

class MarkTest(unittest.TestCase):
    def test_marked_bodies(self):
        for body in MARKED:
            with self.subTest(body=body):
                self.assertTrue(plugin.has_thread_goal_mark(body))

    def test_unmarked_bodies(self):
        for body in UNMARKED + [None]:
            with self.subTest(body=body):
                self.assertFalse(plugin.has_thread_goal_mark(body))


class RetargetTest(Base):
    def test_unmarked_card_moves_from_thread_to_decisions_channel(self):
        card = self.board.create("Fix an unrelated skill.")
        self.subscribe(card)
        self.claim(card)
        subs = self.subs(card)
        self.assertNotIn(THREAD_KEY, subs)
        self.assertIn(DECISIONS_KEY, subs)
        dest = subs[DECISIONS_KEY]
        self.assertEqual(dest["chat_type"], "channel")
        self.assertEqual(dest["delivery_mode"], "notify")
        self.assertEqual(dest["notifier_profile"], CEO_OWNER)  # the CEO runs its own Slack bot

    def test_each_unmarked_variant_moves(self):
        for body in UNMARKED:
            with self.subTest(body=body):
                card = self.board.create(body)
                self.subscribe(card)
                self.assertEqual(self.scope(card), "moved")
                self.assertEqual(self.keys(card), {DECISIONS_KEY})

    def test_each_mark_variant_keeps_the_thread(self):
        for body in MARKED:
            with self.subTest(body=body):
                card = self.board.create(body)
                self.subscribe(card)
                self.claim(card)
                self.assertEqual(self.keys(card), {THREAD_KEY})

    def test_every_thread_row_of_the_card_moves(self):
        card = self.board.create("unmarked")
        self.subscribe(card)
        self.subscribe(card, thread_id=OTHER_TS)
        self.subscribe(card, platform="Slack", chat_id="C0TESTOTHER", thread_id=OTHER_TS)
        self.claim(card)
        self.assertEqual(self.keys(card), {DECISIONS_KEY})

    def test_dm_channel_and_other_platforms_untouched(self):
        card = self.board.create("unmarked")
        self.subscribe(card)
        self.subscribe(card, chat_id=DM_CHAT, thread_id=None, chat_type="dm", mode="notify+wake")
        self.subscribe(card, chat_id="C0TESTOTHER", thread_id=None, chat_type="channel", mode="notify+wake")
        self.subscribe(card, platform="telegram", chat_id="-100123", thread_id="77", chat_type="thread")
        self.subscribe(card, platform="discord", chat_id="9001", thread_id="9002", chat_type="thread")
        before = self.subs(card)
        self.claim(card)
        after = self.subs(card)
        self.assertNotIn(THREAD_KEY, after)
        for key, row in before.items():
            if key == THREAD_KEY:
                continue
            self.assertIn(key, after)
            for col in ("chat_type", "delivery_mode", "notifier_profile"):
                self.assertEqual(after[key][col], row[col], (key, col))

    def test_non_slack_threads_only_are_untouched(self):
        card = self.board.create("unmarked")
        self.subscribe(card, platform="telegram", chat_id="-100123", thread_id="77")
        self.assertEqual(self.scope(card), "none")
        self.assertEqual(self.keys(card), {("telegram", "-100123", "77")})

    def test_existing_decisions_row_is_kept_as_it_is(self):
        card = self.board.create("unmarked")
        self.subscribe(card)
        self.subscribe(card, chat_id=DECISIONS, thread_id=None, chat_type="channel", mode="notify+wake", owner="ceo")
        self.claim(card)
        subs = self.subs(card)
        self.assertEqual(set(subs), {DECISIONS_KEY})
        self.assertEqual(subs[DECISIONS_KEY]["delivery_mode"], "notify+wake")

    def test_reclaim_is_idempotent(self):
        card = self.board.create("unmarked")
        self.subscribe(card)
        self.claim(card)
        first = {k: (r["chat_type"], r["delivery_mode"], r["notifier_profile"]) for k, r in self.subs(card).items()}
        self.claim(card)
        self.assertEqual(self.scope(card), "none")
        second = {k: (r["chat_type"], r["delivery_mode"], r["notifier_profile"]) for k, r in self.subs(card).items()}
        self.assertEqual(first, second)
        marked = self.board.create("Thread goal: the article")
        self.subscribe(marked)
        for _ in range(2):
            self.claim(marked)
            self.assertEqual(self.keys(marked), {THREAD_KEY})

    def test_no_thread_no_change(self):
        card = self.board.create("unmarked")
        self.assertEqual(self.scope(card), "none")
        self.assertEqual(self.keys(card), set())


class OwnerTest(Base):
    ceo_own_slack = False

    def test_unowned_when_ceo_has_no_own_slack_bot(self):
        card = self.board.create("unmarked")
        self.subscribe(card)
        self.claim(card)
        self.assertIsNone(self.subs(card)[DECISIONS_KEY]["notifier_profile"])


class TwoDestinationsTest(Base):
    ceo_channels = f"slack {DECISIONS} - channel\nslack {DECISIONS_2} - group\n"

    def test_every_valid_destination_is_subscribed(self):
        card = self.board.create("unmarked")
        self.subscribe(card)
        self.claim(card)
        self.assertEqual(self.keys(card), {DECISIONS_KEY, ("slack", DECISIONS_2, "")})

    def test_one_failed_add_leaves_the_thread(self):
        card = self.board.create("unmarked")
        self.subscribe(card)
        real_add = notify.add_notify_sub

        def flaky(conn, **kw):
            if kw.get("chat_id") == DECISIONS_2:
                raise sqlite3.OperationalError("database is locked")
            return real_add(conn, **kw)

        with mock.patch.object(notify, "add_notify_sub", flaky), self.assertLogs(plugin.logger, logging.WARNING):
            self.claim(card)
        self.assertIn(THREAD_KEY, self.keys(card))


class MissingDestinationTest(Base):
    ceo_channels = None

    def test_missing_ceo_file_leaves_the_thread(self):
        card = self.board.create("unmarked")
        self.subscribe(card)
        with self.assertLogs(plugin.logger, logging.WARNING) as logs:
            self.claim(card)
        self.assertEqual(self.keys(card), {THREAD_KEY})
        self.assertIn("left in place", "\n".join(logs.output))

    def test_invalid_ceo_entries_leave_the_thread(self):
        invalid = {
            "dm": f"slack {DM_CHAT} - dm\n",
            "dm id": f"slack {DM_CHAT} - channel\n",
            "thread": f"slack {DECISIONS} {THREAD_TS} thread\n",
            "no chat type": f"slack {DECISIONS}\n",
            "other platform": "telegram -100123 - group\n",
            "lower-case id": "slack c0testdecide - channel\n",
            "comments only": "# nothing here\n\n",
        }
        for name, text in invalid.items():
            with self.subTest(name=name):
                self.write_channels("ceo", text)
                card = self.board.create("unmarked")
                self.subscribe(card)
                with self.assertLogs(plugin.logger, logging.WARNING):
                    self.assertEqual(self.scope(card), "no-destination")
                self.assertEqual(self.keys(card), {THREAD_KEY})

    def test_one_valid_among_invalid_is_used(self):
        self.write_channels("ceo", f"slack {DM_CHAT} - dm\ntelegram -100123 - group\nslack {DECISIONS} - channel\n")
        card = self.board.create("unmarked")
        self.subscribe(card)
        self.assertEqual(self.scope(card), "moved")
        self.assertEqual(self.keys(card), {DECISIONS_KEY})


class FailureTest(Base):
    def test_add_raises_leaves_the_thread(self):
        card = self.board.create("unmarked")
        self.subscribe(card)
        with mock.patch.object(notify, "add_notify_sub", side_effect=sqlite3.OperationalError("locked")), \
                self.assertLogs(plugin.logger, logging.WARNING):
            self.claim(card)
        self.assertEqual(self.keys(card), {THREAD_KEY})

    def test_add_that_does_not_persist_leaves_the_thread(self):
        card = self.board.create("unmarked")
        self.subscribe(card)
        with mock.patch.object(notify, "add_notify_sub", lambda conn, **kw: None), \
                self.assertLogs(plugin.logger, logging.WARNING) as logs:
            self.claim(card)
        self.assertEqual(self.keys(card), {THREAD_KEY})
        self.assertIn("missing after add", "\n".join(logs.output))

    def test_remove_raises_after_destination_confirmed(self):
        card = self.board.create("unmarked")
        self.subscribe(card)
        with mock.patch.object(notify, "remove_notify_sub", side_effect=sqlite3.OperationalError("locked")), \
                self.assertLogs(plugin.logger, logging.ERROR):
            self.claim(card)
        self.assertEqual(self.keys(card), {THREAD_KEY, DECISIONS_KEY})  # never a black hole

    def test_board_open_failure_never_raises(self):
        card = self.board.create("unmarked")
        with mock.patch.object(plugin, "_open_board", side_effect=RuntimeError("no board")), \
                self.assertLogs(plugin.logger, logging.ERROR):
            self.claim(card, assignee="ceo")

    def test_empty_task_id_is_ignored(self):
        self.assertIsNone(plugin.on_task_claimed(task_id="", assignee="ceo"))


class AssigneeChannelsTest(Base):
    def test_assignee_channels_still_subscribed_without_threads(self):
        card = self.board.create("unmarked", assignee="ceo")
        self.claim(card, assignee="ceo")
        subs = self.subs(card)
        self.assertEqual(set(subs), {DECISIONS_KEY})
        self.assertEqual(subs[DECISIONS_KEY]["notifier_profile"], CEO_OWNER)

    def test_assignee_channels_still_subscribed_on_marked_card(self):
        card = self.board.create("Thread goal: the article", assignee="ceo")
        self.subscribe(card)
        self.claim(card, assignee="ceo")
        self.assertEqual(self.keys(card), {THREAD_KEY, DECISIONS_KEY})

    def test_assignee_step_runs_when_scope_fails(self):
        card = self.board.create("unmarked", assignee="ceo")
        self.subscribe(card)
        with mock.patch.object(notify, "list_notify_subs", side_effect=sqlite3.OperationalError("locked")), \
                self.assertLogs(plugin.logger, logging.ERROR):
            self.claim(card, assignee="ceo")
        self.assertEqual(self.keys(card), {THREAD_KEY, DECISIONS_KEY})

    def test_scope_runs_when_assignee_step_fails(self):
        self.write_channels("cmo", "slack C0TESTCMO - channel\n")
        card = self.board.create("unmarked")
        self.subscribe(card)
        real_add = notify.add_notify_sub

        def fail_cmo(conn, **kw):
            if kw.get("chat_id") == "C0TESTCMO":
                raise sqlite3.OperationalError("locked")
            return real_add(conn, **kw)

        with mock.patch.object(notify, "add_notify_sub", fail_cmo), self.assertLogs(plugin.logger, logging.ERROR):
            self.claim(card)
        self.assertEqual(self.keys(card), {DECISIONS_KEY})

    def test_thread_listed_for_the_assignee_is_kept(self):
        self.write_channels("cmo", f"slack {THREAD_CHAT} {THREAD_TS} thread\n")
        card = self.board.create("unmarked")
        self.claim(card)
        self.assertEqual(self.keys(card), {THREAD_KEY})


@unittest.skipUnless(AGENT_DIR, "needs a real Hermes checkout (HERMES_AGENT_DIR)")
class RealClaimTest(Base):
    """Hermes's own claim_task fires kanban_task_claimed after the claim commits; the plugin's hook
    receives that payload (task_id, assignee, board, run_id, profile_name) unchanged."""

    def test_claim_task_fires_the_hook(self):
        from hermes_cli import kanban_db, lifecycle

        calls = []

        def invoke(event, **kw):
            calls.append((event, sorted(kw)))
            if event == "kanban_task_claimed":
                plugin.on_task_claimed(**kw)
            return []

        card = self.board.create("unmarked", assignee="cmo")
        self.subscribe(card)
        with mock.patch.object(lifecycle, "invoke_hook", invoke):
            claimed = kanban_db.claim_task(self.board.conn, card)
        self.assertIsNotNone(claimed)
        self.assertIn("kanban_task_claimed", [e for e, _ in calls])
        self.assertEqual(self.keys(card), {DECISIONS_KEY})


class FailureCaseReplayTest(Base):
    """The case that prompted the safeguard: one article thread, 15 cards subscribed to it, of
    which 4 serve its goal (the article root and three cards marked as serving it) and 11 do
    not (spin-off role, rule, review and fix cards that inherited the subscription)."""

    def test_replay_fifteen_cards(self):
        serving = [
            ("cmo", "Thread goal: one blog article on the memory integration and its benefits"),
            ("cmo", "## Serves thread goal: one blog article\nSEO recommendations for the article."),
            ("cto", "Serves thread goal: one blog article\nTechnical fact check of the article."),
            ("cmo", "### serves thread goal: one blog article\nEdit the article."),
        ]
        off_goal = [
            ("ceo", "Align the CEO profile: communicate and delegate only."),
            ("cto", "Delegation-conformance check for managers."),
            ("cto", "Apply the delegation rule to every manager."),
            ("cto", "Security review of a snapshot script."),
            ("cto", "Draft PR: CEO delegate-only."),
            ("platform-engineer", "Build the draft PR."),
            ("platform-engineer", "Disable toolsets for the CEO profile."),
            ("cto", "Security check of a public-copy skill."),
            ("cto", "Legal review of the public-copy rules."),
            ("platform-engineer", "Fix two exposure rules in the skill."),
            ("cto", "The owner's follow-up about the thread. Reports to the decisions channel."),
        ]
        cards = [(self.board.create(body, assignee=a), a, True) for a, body in serving]
        cards += [(self.board.create(body, assignee=a), a, False) for a, body in off_goal]
        for card, _, _ in cards:
            self.subscribe(card)

        def on_thread():
            return [c for c, _, _ in cards if THREAD_KEY in self.keys(c)]

        self.assertEqual(len(on_thread()), 15)
        for card, assignee, _ in cards:
            self.claim(card, assignee=assignee)
        remaining = on_thread()
        self.assertEqual(len(remaining), 4)
        self.assertEqual(set(remaining), {c for c, _, serves in cards if serves})
        moved = [c for c, _, serves in cards if not serves]
        self.assertEqual(len(moved), 11)
        for card in moved:
            self.assertIn(DECISIONS_KEY, self.keys(card))
        # A second claim of every card changes nothing.
        before = {c: self.keys(c) for c, _, _ in cards}
        for card, assignee, _ in cards:
            self.claim(card, assignee=assignee)
        self.assertEqual(before, {c: self.keys(c) for c, _, _ in cards})


if __name__ == "__main__":
    print(f"backend: {'real Hermes (HERMES_AGENT_DIR)' if AGENT_DIR else 'stand-in'}", file=sys.stderr)
    unittest.main(verbosity=1)
