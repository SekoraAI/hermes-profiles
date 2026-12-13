#!/usr/bin/env python3
"""Tests for the org-handoff-check plugin: link check, follow-up marker, PR URLs in comments.

Run from the repo root with the standard library only:

    python3 -m unittest discover -s plugins/org-handoff-check

The board is stubbed (`_parent_ids`), and HERMES_HOME points at a temporary directory, so no
Hermes install, board or profile credentials are read.
"""
from __future__ import annotations

import importlib.util
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("org_handoff_check", HERE / "__init__.py")
plugin = importlib.util.module_from_spec(_spec)  # type: ignore[arg-type]
_spec.loader.exec_module(plugin)  # type: ignore[union-attr]

ME = "t_manager1"
CHILD = "t_child001"
OTHER = "t_other001"


class BoardStub:
    """Stand-in for the board: card id -> set of parent ids; None means the board cannot be read."""

    def __init__(self, parents: dict[str, set[str]] | None):
        self.parents = parents

    def __call__(self, task_id: str, board: str = ""):
        if self.parents is None:
            return None
        return set(self.parents.get(task_id, set()))


class PluginTest(unittest.TestCase):
    def setUp(self):
        self.home = Path(tempfile.mkdtemp(prefix="org-handoff-check-test-"))
        self.work = self.home / "work"
        self.work.mkdir()
        (self.home / "org-workdir").write_text(str(self.work) + "\n")
        self.env = {k: os.environ.get(k) for k in ("HERMES_HOME", "HERMES_KANBAN_TASK")}
        os.environ["HERMES_HOME"] = str(self.home)
        os.environ["HERMES_KANBAN_TASK"] = ME
        self.saved_parent_ids = plugin._parent_ids
        plugin._created.clear()
        plugin._follow_ups.clear()
        plugin._refusals.clear()
        plugin._work_cache = plugin._UNSET
        self.board({})

    def tearDown(self):
        plugin._parent_ids = self.saved_parent_ids
        plugin._work_cache = plugin._UNSET
        for key, value in self.env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        shutil.rmtree(self.home, ignore_errors=True)

    # helpers
    def board(self, parents):
        plugin._parent_ids = BoardStub(parents)

    def create(self, new_id: str, parents=None, body: str = "## Request\nDo it.\n"):
        args = {"title": "x", "assignee": "someone", "body": body}
        if parents is not None:
            args["parents"] = parents
        plugin.on_post_tool_call("kanban_create", args, json.dumps({"ok": True, "task_id": new_id}))

    def follow_up_body(self, card: str = ME) -> str:
        return f"## Request\nFix it.\n\n## Context\n{plugin.FOLLOW_UP_MARKER.format(card=card)}\n"

    def block(self, **args):
        return plugin.on_pre_tool_call("kanban_block", {"kind": "dependency", "reason": "waiting", **args})

    def done(self):
        pyramid = self.work / "t_root0000" / ME / "00-index.md"
        pyramid.parent.mkdir(parents=True)
        pyramid.write_text("# Index\n")
        return plugin.on_pre_tool_call("kanban_complete", {
            "summary": f"Done. Pyramid: {pyramid}",
            "metadata": {"status": "done", "pyramid": str(pyramid)},
        })

    def comment(self, body: str):
        return plugin.on_pre_tool_call("kanban_comment", {"task_id": ME, "body": body})

    # link check
    def test_unlinked_child_refused_on_block_and_done(self):
        self.create(CHILD)
        refused = self.block()
        self.assertIsNotNone(refused)
        self.assertIn(f'kanban_link(parent_id="{CHILD}", child_id="{ME}")', refused["message"])
        refused = self.done()
        self.assertIsNotNone(refused)
        self.assertIn(CHILD, refused["message"])

    def test_linked_child_passes(self):
        self.create(CHILD)
        self.board({ME: {CHILD}})
        self.assertIsNone(self.block())
        self.assertIsNone(self.done())

    def test_marked_follow_up_exempt_on_done(self):
        self.create(CHILD, parents=[ME], body=self.follow_up_body())
        self.board({CHILD: {ME}})
        self.assertIsNone(self.done())

    def test_marked_follow_up_exempt_on_block_with_a_real_linked_parent(self):
        self.create(OTHER)
        self.create(CHILD, parents=[ME], body=self.follow_up_body())
        self.board({ME: {OTHER}, CHILD: {ME}})
        self.assertIsNone(self.block())

    def test_unmarked_child_with_this_card_as_parent_refused(self):
        self.create(CHILD, parents=[ME])
        self.board({CHILD: {ME}})
        refused = self.block()
        self.assertIsNotNone(refused)
        self.assertIn("not marked as a follow-up", refused["message"])
        self.assertIn("replacement card", refused["message"])
        self.assertIsNotNone(self.done())

    def test_marker_without_exact_parents_is_not_a_follow_up(self):
        for parents in (None, [ME, OTHER], [OTHER]):
            with self.subTest(parents=parents):
                plugin._created.clear()
                plugin._follow_ups.clear()
                self.create(CHILD, parents=parents, body=self.follow_up_body())
                self.assertEqual(plugin.unlinked_children(ME), [CHILD])

    def test_marker_for_another_card_or_inline_is_not_a_follow_up(self):
        for body in (self.follow_up_body(card=OTHER), f"Text with Follow-up of: {ME} inside a sentence.\n"):
            with self.subTest(body=body):
                plugin._created.clear()
                plugin._follow_ups.clear()
                self.create(CHILD, parents=[ME], body=body)
                self.assertEqual(plugin.unlinked_children(ME), [CHILD])

    def test_parents_as_json_string_is_read(self):
        self.create(CHILD, parents=json.dumps([ME]), body=self.follow_up_body())
        self.assertEqual(plugin._follow_ups[ME], {CHILD})

    def test_block_with_only_follow_ups_refused(self):
        self.create(CHILD, parents=[ME], body=self.follow_up_body())
        self.board({CHILD: {ME}})
        refused = self.block()
        self.assertIsNotNone(refused)
        self.assertIn("follow-ups", refused["message"])
        self.assertIn("wait on nothing", refused["message"])

    def test_unreadable_board_treats_parents_as_unlinked(self):
        self.create(CHILD)
        self.board(None)
        self.assertEqual(plugin.unlinked_children(ME), [CHILD])
        self.assertFalse(plugin._waits_for(CHILD, ME))
        self.assertIsNotNone(self.block())
        self.assertIsNotNone(self.done())

    def test_unreadable_board_with_only_follow_ups_refuses_block_but_not_done(self):
        self.create(CHILD, parents=[ME], body=self.follow_up_body())
        self.board(None)
        self.assertEqual(plugin.unlinked_children(ME), [])
        self.assertIsNotNone(self.block())
        self.assertIsNone(self.done())

    def test_no_created_cards_block_passes(self):
        self.assertIsNone(self.block())

    # PR URLs in comments
    def test_comment_with_pr_url_refused_with_replacement_text(self):
        for url in ("https://github.com/SomeOrg/some-repo/pull/15", "HTTP://GitHub.com/SomeOrg/some-repo/pull/15/files"):
            with self.subTest(url=url):
                refused = self.comment(f"Waiting on t_x. PR: {url}")
                self.assertIsNotNone(refused)
                self.assertEqual(refused["action"], "block")
                self.assertIn('"some-repo PR #15"', refused["message"])

    def test_comment_without_pr_url_passes(self):
        for body in ("Waiting on t_x (some-repo PR #15).", "See https://github.com/SomeOrg/some-repo/issues/3",
                     "https://gitlab.com/group/repo/-/merge_requests/4", ""):
            with self.subTest(body=body):
                self.assertIsNone(self.comment(body))

    def test_comment_checked_outside_a_worker(self):
        os.environ.pop("HERMES_KANBAN_TASK", None)
        self.assertIsNotNone(self.comment("https://github.com/o/r/pull/1"))


if __name__ == "__main__":
    unittest.main()
