"""org-handoff-check: refuse Kanban board calls that leave the org workflow in a state nobody can use.

Runs in each profile's Kanban workers (scripts/install_profiles.sh org-setup installs it in every
profile). It checks three board calls before they run.

`kanban_complete`, against the handoff the org-workflow skill asks for:

- `metadata` is an object with `status` ("done", "returned" or "reroute");
- `metadata.pyramid` (required for "done") is `<work dir>/<root card id>/<this card id>/00-index.md`,
  where the work dir is the path in `$HERMES_HOME/org-workdir`, and the file exists;
- every local Markdown link in that pyramid's .md files resolves;
- `summary` does not contain the text of other tool arguments (a malformed call);
- a "done" card has linked every card it created in this run (a manager waits for its children).

`kanban_block`, for a manager that fanned out:

- every card created in this run is linked as a parent of this card first, because a block without
  open parents waits for a human instead of the children;
- a block after creating only follow-up cards is refused: follow-ups start after this card is done,
  so the block would wait on nothing.

A follow-up card is exempt from the link check only when it was marked as one when it was created:
`parents` exactly `[this card]` and a body line `Follow-up of: <this card id>` (FOLLOW_UP_MARKER).
The kind is stored with the id when `kanban_create` returns, so the board is not read for it. A card
that only has this card as its parent, without the marker, is the old deadlock mistake (a child the
manager must wait for, made to wait for the manager) and is refused. When the board cannot be read,
this card's parents count as none (fail closed): an unmarked card is then reported as unlinked.

`kanban_comment`, on any card: a body with a GitHub pull request URL is refused, because the
dispatcher does not start a card again for 24 hours after such a comment; the message gives the
`<repo> PR #<n>` text to write instead. This check also runs outside a Kanban worker (a chat that
records an answer on a card).

The work directory is read once, when the worker starts, so a worker that rewrites `org-workdir`
cannot make its own handoff pass. When the work directory is missing or not writable, "done" is
refused and the worker is told to complete with status "returned" and say so in `needs`.

On a problem it blocks the call; the block message becomes the tool result, so the model fixes the
problem and calls again. The card is not changed. After MAX_REFUSALS refusals of a `kanban_complete`
in one worker, only status "returned" (which needs no pyramid) is accepted, so a card can always
leave the worker, but never as a "done" with an unusable handoff. Outside a Kanban worker, or on an
instance without `org-workdir`, it checks only `kanban_comment`.

Tests: `python3 -m unittest discover -s plugins/org-handoff-check` (stdlib only; the board is stubbed).
"""
from __future__ import annotations

import json
import logging
import os
import re
from pathlib import Path
from urllib.parse import unquote

logger = logging.getLogger(__name__)

STATUSES = ("done", "returned", "reroute")
MAX_REFUSALS = 3
# A Markdown link target: `<...>` (may contain spaces) or a bare target without spaces, then an optional title.
LINK = re.compile(r"\]\(\s*(<[^<>\n]*>|[^)\s]+)(?:\s[^)]*)?\)")
_refusals: dict[str, int] = {}
_created: dict[str, list[str]] = {}   # card id -> ids of cards it created in this worker
_follow_ups: dict[str, set[str]] = {}  # card id -> the created ids that were marked as follow-ups
_UNSET = object()
_work_cache: object = _UNSET
# The line a follow-up card's body carries (org-workflow manager-loop.md, follow-up template).
FOLLOW_UP_MARKER = "Follow-up of: {card}"
# The dispatcher's own pattern for its 24-hour "active PR" respawn guard.
PR_URL = re.compile(r"https?://github\.com/([^/\s]+)/([^/\s]+)/pull/(\d+)", re.IGNORECASE)


def _read_work_dir() -> Path | None:
    home = os.environ.get("HERMES_HOME")
    if not home:
        return None
    try:
        text = (Path(home) / "org-workdir").read_text(encoding="utf-8").strip()
    except OSError:
        return None
    return Path(text) if text.startswith("/") else None


def _work_dir() -> Path | None:
    """The work directory as it was when this worker first checked it (later edits do not count)."""
    global _work_cache
    if _work_cache is _UNSET:
        _work_cache = _read_work_dir()
    return _work_cache  # type: ignore[return-value]


def work_dir_problem(work: Path) -> str:
    """Why the work directory cannot hold pyramids, or "" when it can."""
    if not work.is_dir():
        return f"the work directory {work} does not exist"
    if not os.access(work, os.W_OK | os.X_OK):
        return f"the work directory {work} is not writable"
    return ""


def broken_links(pyramid_dir: Path) -> list[str]:
    """Local Markdown links in the pyramid's .md files that do not resolve."""
    out = []
    for md in sorted(pyramid_dir.rglob("*.md")):
        try:
            text = md.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for raw in LINK.findall(text):
            link = unquote((raw[1:-1] if raw.startswith("<") else raw).split("#", 1)[0])
            if not link or re.match(r"^[a-z][a-z0-9+.-]*:", link, re.I):
                continue
            target = Path(link) if link.startswith("/") else md.parent / link
            if not target.exists():
                out.append(f"{md.relative_to(pyramid_dir)}: ({raw}) points to {os.path.normpath(target)}, which does not exist")
    return out


def _returned_hint(reason: str) -> str:
    return (f'Do not change org-workdir and do not write anywhere else. Complete with metadata '
            f'{{"status": "returned", "needs": "{reason}; an operator must fix the org work directory"}}, '
            f'so the profile waiting on you can act.')


def problems(args: dict, task_id: str, work: Path, unlinked: list[str] | None = None) -> list[str]:
    """Everything wrong with a kanban_complete call's handoff; empty when it is fine."""
    found = []
    summary = args.get("summary") or args.get("result") or ""
    if isinstance(summary, str) and ("<parameter" in summary or '"metadata"' in summary):
        found.append("summary contains the text of other arguments. Put only one or two plain sentences and "
                     "'Pyramid: <path>' in summary, and pass metadata and artifacts as separate arguments.")
    meta = args.get("metadata")
    if not isinstance(meta, dict):
        found.append('metadata is missing. Pass it as its own object argument: '
                     '{"status": "done", "pyramid": "<abs path>/00-index.md"}.')
        return found
    status = meta.get("status")
    if status not in STATUSES:
        found.append(f'metadata.status must be one of {", ".join(STATUSES)} (got {status!r}).')
    if status == "done":
        broken = work_dir_problem(work)
        if broken:
            found.append(f"{broken}, so no handoff can be checked or read. " + _returned_hint(broken))
            return found
        if unlinked:
            found.append(f"you created {', '.join(unlinked)} in this run but did not wait for them. Link each "
                         f"(kanban_link(parent_id=<that id>, child_id={task_id})), then "
                         f"kanban_block(kind=\"dependency\"); you integrate their results when you are started again.")
    pyramid = meta.get("pyramid")
    if not pyramid:
        if status == "done":
            found.append("metadata.pyramid is missing: the absolute path to your pyramid's 00-index.md.")
        return found
    if not isinstance(pyramid, str) or not pyramid.startswith("/"):
        found.append(f"metadata.pyramid must be an absolute path string (got {pyramid!r}).")
        return found
    path = Path(os.path.normpath(pyramid))
    expected = (f"{work}/<root card id>/{task_id}/00-index.md (a card that no other card created is its own "
                f"root: {work}/{task_id}/{task_id}/00-index.md)")
    # Compare resolved paths: the work directory may be a symlink (for example into a synced
    # drive), and a profile may report either the link or the resolved path.
    real = Path(os.path.realpath(path))
    if (real.name != "00-index.md" or real.parent.name != task_id
            or real.parent.parent.parent != Path(os.path.realpath(work))):
        found.append(f"metadata.pyramid is {pyramid}; it must be {expected}, with your own card id "
                     f"({task_id}) as the directory name. Move the pyramid there (mv) and fix its links. "
                     f"Never edit org-workdir to make this check pass.")
        return found
    if not path.is_file():
        found.append(f"{pyramid} does not exist. Your pyramid is probably in the card workspace "
                     f"({os.getcwd()}); move it there.")
        return found
    links = broken_links(path.parent)
    if links:
        shown = links[:15] + ([f"... and {len(links) - 15} more"] if len(links) > 15 else [])
        found.append("broken links in your pyramid (link to another profile's pyramid by its absolute path):\n  "
                     + "\n  ".join(shown))
    return found


def _parent_ids(task_id: str, board: str = "") -> set[str] | None:
    """The cards this card waits for, read from the board; None when the board cannot be read."""
    try:
        from hermes_cli import kanban_db as kb
        from hermes_cli.kanban_db_connect import connect_closing

        with connect_closing(board=board or None) as conn:
            return set(kb.parent_ids(conn, task_id))
    except Exception:
        logger.debug("org-handoff-check: cannot read parents of %s", task_id, exc_info=True)
        return None


def _waits_for(card_id: str, task_id: str, board: str = "") -> bool:
    """True when ``card_id`` lists ``task_id`` among its parents.

    Used only to word a refusal: such a card waits for this card, so linking it would be a cycle.
    An unreadable board counts as "no parents" here too (fail closed, as in unlinked_children).
    """
    ids = _parent_ids(card_id, board) or set()
    return task_id in ids


def _real_parents(task_id: str, board: str = "") -> set[str]:
    """This card's parents, minus follow-ups; an unreadable board counts as no parents (fail closed)."""
    parents = _parent_ids(task_id, board)
    return (parents or set()) - _follow_ups.get(task_id, set())


def unlinked_children(task_id: str, board: str = "") -> list[str]:
    """Cards created by this worker that are neither parents of its card nor marked follow-ups.

    A follow-up is a card created with ``parents=[this card]`` and the FOLLOW_UP_MARKER line in its
    body (classified in on_post_tool_call). Having this card as a parent alone never exempts a card:
    that is also what a mis-parented child looks like. When the board cannot be read, this card's
    parents count as none, so every unmarked card is listed (fail closed).
    """
    created = _created.get(task_id, [])
    if not created:
        return []
    marked = _follow_ups.get(task_id, set())
    parents = _parent_ids(task_id, board) or set()
    return [c for c in created if c not in parents and c not in marked]


def _block(message: str) -> dict:
    return {"action": "block", "message": message}


def check_block(args: dict, task_id: str) -> dict | None:
    """Refuse a kanban_block that would wait on children that are not linked, or on nothing."""
    board = str(args.get("board") or "")
    unlinked = unlinked_children(task_id, board)
    if unlinked:
        wrong = [c for c in unlinked if _waits_for(c, task_id, board)]
        fixable = [c for c in unlinked if c not in wrong]
        parts = ["kanban_block was refused by the org-workflow check; your card is unchanged and still yours. You "
                 f"created {', '.join(unlinked)} in this run, but your card does not wait for them yet, so a block "
                 "would wait for a human instead. Do not create new cards for the same work."]
        if fixable:
            calls = "\n".join(f"  kanban_link(parent_id=\"{c}\", child_id=\"{task_id}\")" for c in fixable)
            parts.append(f"First link each one:\n{calls}")
        if wrong:
            parts.append(
                f"{', '.join(wrong)} lists your card as its parent but is not marked as a follow-up, so it "
                "waits for you while you wait for it. That link cannot be removed: create one replacement card "
                "for each without `parents`, link the replacement as above, and kanban_comment the wrong card's "
                "id so a person can archive it. (A follow-up you do not wait for needs the line "
                f"\"{FOLLOW_UP_MARKER.format(card=task_id)}\" in its body when it is created.)")
        parts.append(f"Then call kanban_block(kind=\"dependency\", reason=\"waiting on <the ids you linked>\").")
        return _block("\n".join(parts))
    follow_ups = _follow_ups.get(task_id, set())
    if follow_ups and not _real_parents(task_id, board):
        return _block(
            "kanban_block was refused by the org-workflow check; your card is unchanged and still yours. The only "
            f"cards you created in this run ({', '.join(sorted(follow_ups))}) are follow-ups: they start after your "
            "card is done, so a block would wait on nothing and ask a human instead. If you are done, call "
            "kanban_complete; if you need a child's result first, create that child without `parents`, link it "
            f"(kanban_link(parent_id=<its id>, child_id=\"{task_id}\")) and block on it.")
    return None


def check_comment(args: dict) -> dict | None:
    """Refuse a kanban_comment whose body names a GitHub pull request by its URL."""
    body = args.get("body")
    if not isinstance(body, str):
        return None
    found = PR_URL.search(body)
    if not found:
        return None
    _owner, repo, number = found.groups()
    return _block(
        "kanban_comment was refused by the org-workflow check; nothing was written. The comment contains a "
        f"GitHub pull request URL ({found.group(0)}). Hermes does not start a card again for 24 hours after a "
        f"comment with one. Write \"{repo} PR #{number}\" instead of each PR URL and call kanban_comment again; "
        "the full URL belongs in card bodies, metadata.pr_url, handoff summaries and kanban_block reasons.")


def check_complete(args: dict, task_id: str, work: Path) -> dict | None:
    """Refuse a kanban_complete whose handoff the next profile could not use."""
    raw_meta = args.get("metadata")
    meta: dict = raw_meta if isinstance(raw_meta, dict) else {}
    count = _refusals.get(task_id, 0)
    if count >= MAX_REFUSALS:
        if meta.get("status") == "returned":
            return None
        return _block(
            f"kanban_complete was refused {count} times and status \"done\" is no longer accepted for this card. "
            'Complete it with metadata {"status": "returned", "needs": "<what is still wrong with the handoff>"} '
            "so the profile waiting on you can act.")
    found = problems(args, task_id, work, unlinked_children(task_id, str(args.get("board") or "")))
    if not found:
        return None
    _refusals[task_id] = count + 1
    logger.info("org-handoff-check: refused kanban_complete for %s (%d/%d)", task_id, count + 1, MAX_REFUSALS)
    return _block("kanban_complete was refused by the org-workflow handoff check; your card is unchanged "
                  "and still yours. Fix the following, then call kanban_complete again:\n- " + "\n- ".join(found))


def on_pre_tool_call(tool_name: str = "", args: dict | None = None, **kwargs):
    """Block kanban_complete / kanban_block / kanban_comment calls that break the workflow. Never raises."""
    if tool_name not in ("kanban_complete", "kanban_block", "kanban_comment"):
        return None
    try:
        if tool_name == "kanban_comment":
            return check_comment(args or {})
        task_id = os.environ.get("HERMES_KANBAN_TASK", "")
        work = _work_dir()
        if not task_id or work is None:
            return None
        if tool_name == "kanban_block":
            return check_block(args or {}, task_id)
        return check_complete(args or {}, task_id, work)
    except Exception:  # a broken check must never stop a card from moving
        logger.exception("org-handoff-check: check failed; letting %s through", tool_name)
        return None


def _as_ids(value) -> list[str]:
    """`parents` as the tool received it: a list of ids, or a JSON list / single id in a string."""
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except ValueError:
            value = [value]
    if isinstance(value, (list, tuple)):
        return [str(v) for v in value]
    return []


def is_follow_up(args: dict, task_id: str) -> bool:
    """A kanban_create call that makes a follow-up of ``task_id``: parents exactly [task_id] and the marker line."""
    if _as_ids(args.get("parents")) != [task_id]:
        return False
    body = args.get("body")
    if not isinstance(body, str):
        return False
    marker = FOLLOW_UP_MARKER.format(card=task_id)
    return any(line.strip() == marker for line in body.splitlines())


def on_post_tool_call(tool_name: str = "", args: dict | None = None, result=None, **kwargs) -> None:
    """Remember the cards this worker creates, and which are follow-ups, for the block/done checks. Never raises."""
    if tool_name != "kanban_create":
        return
    try:
        task_id = os.environ.get("HERMES_KANBAN_TASK", "")
        if not task_id:
            return
        data = json.loads(result) if isinstance(result, str) else result
        new_id = data.get("task_id") if isinstance(data, dict) and data.get("ok") else None
        if isinstance(new_id, str) and new_id and new_id != task_id:
            _created.setdefault(task_id, []).append(new_id)
            if is_follow_up(args or {}, task_id):
                _follow_ups.setdefault(task_id, set()).add(new_id)
    except Exception:
        logger.debug("org-handoff-check: could not read a kanban_create result", exc_info=True)


def register(ctx) -> None:
    _work_dir()  # record the work directory before the worker can change org-workdir
    ctx.register_hook("pre_tool_call", on_pre_tool_call)
    ctx.register_hook("post_tool_call", on_post_tool_call)
