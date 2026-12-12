#!/usr/bin/env python3
"""Card-tool guard: a Hermes `pre_tool_call` shell hook for the email-assistant profile.

The profile reads untrusted mail. On a Kanban card run the platform gives it the whole worker
kanban toolset, and no toolset setting narrows it, so this hook is the control that keeps a
mail card to what it needs. It is an allow-list and fails closed.

Scope: tools whose name starts with `kanban_`. Every other tool is not this hook's business
and passes untouched (configure the hook with `matcher: "kanban_.*"`).

Allowed, on the card this run owns and nothing else:
- `kanban_show`, with no task id or the own card id;
- `kanban_comment`, on the own card, with a short body that holds no URL, local path or MEDIA tag;
- `kanban_heartbeat`, liveness only: no note;
- `kanban_complete`, on the own card, with a summary of at most SUMMARY_MAX characters that holds
  no URL, local path or MEDIA tag; `metadata` with only `status` (`done` or `returned`), `needs`
  (for `returned` only, from RETURN_NEEDS), `draft_id` and `thread_id` (plain ids); no
  `artifacts` and no `created_cards`.

Refused: every other `kanban_*` tool (create, link, block, attach, attach_url, attachments,
schedule, request_review, request_changes, list, unblock and any tool added later), any call
that names another card or a board, any argument not listed above, and any input it cannot
read. The own card id comes from the hook payload (`extra.kanban_task_id`, which Hermes fills
from the dispatcher's card environment), never from the call's arguments; with no own card
(a chat session) every `kanban_*` call is refused.

Wire format (agent/shell_hooks.py): JSON on stdin with `tool_name`, `tool_input` and `extra`.
To allow, exit 0 and print nothing. To refuse, print {"action": "block", "message": ...} and
exit 2. The hook never rewrites arguments: a call that carries something it would strip is
refused with a message saying what to drop, so the model retries a clean call.

Standard library only; Python 3.9 or later. Tests: scripts/test_card_tool_guard.py.
"""
from __future__ import annotations

import json
import re
import sys
from typing import Any, Optional

SUMMARY_MAX = 600
COMMENT_MAX = 600
METADATA_KEYS = ("status", "needs", "draft_id", "thread_id")
STATUSES = ("done", "returned")
RETURN_NEEDS = (
    "client mail, not handled",
    "unclear request",
    "missing principal quote",
    "open legal question",
)
ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,128}$")
ALLOWED_ARGS = {
    "kanban_show": {"task_id"},
    "kanban_comment": {"task_id", "body"},
    "kanban_heartbeat": {"task_id"},
    "kanban_complete": {"task_id", "summary", "metadata", "artifacts", "created_cards"},
}
ALLOWED_HELP = (
    "On a mail card only these calls are allowed: kanban_show on your own card, kanban_comment on your "
    "own card, kanban_heartbeat with no note, and kanban_complete on your own card with a short summary and "
    "metadata holding only status, needs, draft_id and thread_id. To hand a card back, use kanban_complete "
    "with metadata status \"returned\" and needs set to one of: " + "; ".join(RETURN_NEEDS) + "."
)

URL_RE = re.compile(
    r"(?i)(?:\b[a-z][a-z0-9+.-]*://"          # scheme://
    r"|\bwww\."                                # www.
    r"|\bmailto:"                              # mailto:
    r"|\bfile:/"                               # file:/
    r"|\b[a-z0-9-]+(?:\.[a-z0-9-]+)*\.[a-z]{2,}/\S)"  # domain.tld/path
)
PATH_RE = re.compile(
    r"(?:^|[\s\"'`(<\[{=,;:])(?:~|\.{1,2})?/[^\s/]"  # /abs, ~/x, ./x, ../x
    r"|(?i:\b[a-z]:\\)"                              # C:\
    r"|\\\\[^\s\\]"                                  # \\server
    r"|\$\{?[A-Za-z_][A-Za-z0-9_]*\}?/"              # $HOME/, ${HERMES_HOME}/
)
MEDIA_RE = re.compile(r"(?i)\bMEDIA:")


class Refuse(Exception):
    pass


def text_problem(value: Any, field: str, cap: Optional[int] = None) -> Optional[str]:
    if not isinstance(value, str):
        return f"{field} must be text"
    if cap is not None and len(value) > cap:
        return f"{field} is {len(value)} characters; the limit is {cap}. Shorten it: references and decisions only"
    if URL_RE.search(value):
        return f"{field} contains a URL; leave links out"
    if PATH_RE.search(value):
        return f"{field} contains a local path; leave file paths out"
    if MEDIA_RE.search(value):
        return f"{field} contains a MEDIA: tag; attach nothing"
    return None


def check_text(value: Any, field: str, cap: Optional[int] = None) -> None:
    problem = text_problem(value, field, cap)
    if problem:
        raise Refuse(problem)


def own_card(payload: dict) -> str:
    extra = payload.get("extra")
    own = extra.get("kanban_task_id") if isinstance(extra, dict) else None
    if not isinstance(own, str) or not own.strip() or any(c.isspace() for c in own.strip()):
        raise Refuse("this is not a card run (no card id in the hook payload), so no kanban tool is allowed")
    return own.strip()


def check_task_id(args: dict, own: str, required: bool = False) -> None:
    if "task_id" not in args:
        if required:
            raise Refuse("name your own card in task_id")
        return
    tid = args["task_id"]
    if isinstance(tid, str) and not tid.strip() and not required:
        return  # blank: Hermes defaults to the run's own card
    if not isinstance(tid, str) or tid.strip() != own:
        raise Refuse("that call names another card; only your own card is allowed")


def check_complete(args: dict) -> None:
    for key in ("artifacts", "created_cards"):
        if key in args and args[key] not in ([], ""):
            raise Refuse(f"kanban_complete must not carry {key}; drop the {key} argument and complete again")
    summary = args.get("summary")
    if not isinstance(summary, str) or not summary.strip():
        raise Refuse("kanban_complete needs a summary")
    check_text(summary, "the summary", SUMMARY_MAX)
    metadata = args.get("metadata")
    if not isinstance(metadata, dict):
        raise Refuse("kanban_complete needs metadata with a status (\"done\" or \"returned\")")
    extra_keys = sorted(str(k) for k in metadata if k not in METADATA_KEYS)
    if extra_keys:
        raise Refuse("metadata may hold only " + ", ".join(METADATA_KEYS) + "; drop " + ", ".join(extra_keys))
    for key, value in metadata.items():
        if not isinstance(value, str):
            raise Refuse(f"metadata.{key} must be text")
        check_text(value, f"metadata.{key}")
    status = metadata.get("status")
    if status not in STATUSES:
        raise Refuse("metadata.status must be \"done\" or \"returned\"")
    if status == "returned":
        if metadata.get("needs") not in RETURN_NEEDS:
            raise Refuse("a returned card needs metadata.needs set to one of: " + "; ".join(RETURN_NEEDS))
    elif "needs" in metadata:
        raise Refuse("metadata.needs is only for a returned card")
    for key in ("draft_id", "thread_id"):
        if key in metadata and not ID_RE.match(metadata[key]):
            raise Refuse(f"metadata.{key} must be a plain id (letters, digits, - and _)")


def decide(payload: Any) -> Optional[str]:
    """None to allow the call, or the reason to refuse it."""
    if not isinstance(payload, dict):
        return "the hook input is not a JSON object"
    name = payload.get("tool_name")
    if not isinstance(name, str):
        return "the hook input has no tool name"
    if not name.lower().startswith("kanban_"):
        return None
    try:
        own = own_card(payload)
        raw = payload.get("tool_input")
        if not isinstance(raw, dict):
            raise Refuse("the call's arguments could not be read")
        args = {k: v for k, v in raw.items() if v is not None}
        if name not in ALLOWED_ARGS:
            raise Refuse(f"{name} is not allowed on a mail card")
        unknown = sorted(str(k) for k in args if k not in ALLOWED_ARGS[name])
        if unknown:
            raise Refuse(f"{name} may not take " + ", ".join(unknown) + ("; this includes naming a board"
                                                                          if "board" in unknown else ""))
        if name == "kanban_show":
            check_task_id(args, own)
        elif name == "kanban_heartbeat":
            check_task_id(args, own)
        elif name == "kanban_comment":
            check_task_id(args, own, required=True)
            body = args.get("body")
            if not isinstance(body, str) or not body.strip():
                raise Refuse("kanban_comment needs a body")
            check_text(body, "the comment", COMMENT_MAX)
        elif name == "kanban_complete":
            check_task_id(args, own)
            check_complete(args)
    except Refuse as exc:
        return str(exc)
    return None


def main() -> int:
    try:
        payload = json.loads(sys.stdin.read())
    except Exception:  # noqa: BLE001 - any unreadable input is refused
        payload = None
    try:
        reason = decide(payload)
    except Exception:  # noqa: BLE001 - fail closed on any bug
        reason = "the guard could not check this call"
    if reason is None:
        return 0
    print(json.dumps({"action": "block", "message": f"Refused by the card-tool guard: {reason}. {ALLOWED_HELP}"}))
    return 2


if __name__ == "__main__":
    sys.exit(main())
