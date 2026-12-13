#!/usr/bin/env python3
"""Card-tool guard: a Hermes `pre_tool_call` shell hook for the email-assistant profile.

The profile reads untrusted mail. On a Kanban card run the platform gives it the whole worker
kanban toolset, and no toolset setting narrows it, so this hook is the control that keeps a
mail card to what it needs. It is an allow-list and fails closed.

Scope: tools whose name starts with `kanban_`, and `manage_connections`. Every other tool is not
this hook's business and passes untouched (configure the hook with
`matcher: "kanban_.*|manage_connections"`; Hermes matches the whole tool name).

Allowed, on the card this run owns and nothing else:
- `kanban_show`, with no task id or the own card id;
- `kanban_heartbeat`, liveness only: no note;
- `kanban_complete`, on the own card, with:
  - a `summary` in one of the fixed forms below, at most SUMMARY_MAX characters, one line, with
    no URL, bare host name, local path, `MEDIA:` tag, email address, currency amount or run of
    six or more digits, and at most FREE_DIGITS_MAX digits in total outside the id slots and
    the date and time slots, wherever they sit;
  - `metadata` with only `status` (`done` or `returned`), `needs` (for `returned` only, one of
    RETURN_NEEDS), `draft_id` and `thread_id` (plain ids); every metadata value is text of at
    most METADATA_VALUE_MAX (= ID_MAX) characters;
  - no `artifacts` and no `created_cards`.
- `manage_connections` with action `status` or `display` only (read only), in any session.

The summary forms (`<id>` is a plain id; `<date>` is YYYY-MM-DD; `<time>` is HH:MM or
YYYY-MM-DD HH:MM, optionally followed by a zone such as UTC; `<flags>` is `none` or a
comma-separated list from FLAGS; `<needs>` is the card's `metadata.needs` value, exactly; the
other slots are a few plain words):

    Read: <sender role>, <date>, thread <id>, about <a few words>. Flags: <flags>. Source: <source>, <time>.
    Draft saved: reply to <sender role> about <topic>. Requested thread <id>; draft is in thread <id>: <same | DIFFERENT>. [Flags: <flags>. ]Source: <source>, <time>.
    Returned: <needs>.

A returned card's summary is exactly `Returned: <needs>.`, for example
`Returned: unclear request.`: no reason and no other text. Only a returned card uses that form.

Order of the checks on `kanban_complete`: the summary's length cap, then the metadata's shape
(keys, text values within METADATA_VALUE_MAX, status, needs from the closed list, ids by
fullmatch), and only then any text filter, so no pattern runs on a long string. Every text
value is checked as written and NFKC-folded, so a fullwidth or small at sign (U+FF20, U+FE6B)
counts as `@` and fullwidth digits count as digits.

Refused: every other `kanban_*` tool (comment, create, link, block, attach, attach_url,
attachments, schedule, request_review, request_changes, list, unblock and any tool added later),
any call that names another card or a board, any argument not listed above, any other
`manage_connections` action, and any input it cannot read. The own card id comes from the hook
payload (`extra.kanban_task_id`, which Hermes fills from the dispatcher's card environment),
never from the call's arguments; with no own card (a chat session) every `kanban_*` call is
refused.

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
import unicodedata
from typing import Any, Optional

SUMMARY_MAX = 300
ID_MAX = 40
METADATA_VALUE_MAX = ID_MAX  # every metadata value is a closed-list value or a plain id
FREE_DIGITS_MAX = 5  # digits in a summary outside the id, date and time slots, wherever they sit
METADATA_KEYS = ("status", "needs", "draft_id", "thread_id")
STATUSES = ("done", "returned")
RETURN_NEEDS = (
    "client mail, not handled",
    "unclear request",
    "missing principal quote",
    "open legal question",
    "mail tool failure",
)
FLAGS = ("payment-change request", "credential request", "legal", "urgent", "suspicious sender")
ID_RE = re.compile(r"[A-Za-z0-9_-]{1,%d}" % ID_MAX)  # always used with fullmatch
CONNECTIONS_ACTIONS = ("status", "display")
CONNECTIONS_ARGS = {"action", "connectors", "kind", "state", "query"}
CONNECTOR_SLUG_RE = re.compile(r"[a-z0-9][a-z0-9_-]{0,63}")  # fullmatch
ALLOWED_ARGS = {
    "kanban_show": {"task_id"},
    "kanban_heartbeat": {"task_id"},
    "kanban_complete": {"task_id", "summary", "metadata", "artifacts", "created_cards"},
}
FORMS_HELP = (
    "The summary is one line in one of these forms: "
    "\"Read: <sender role>, <YYYY-MM-DD>, thread <id>, about <a few words>. Flags: <none or a list>. "
    "Source: <source>, <HH:MM>.\" or "
    "\"Draft saved: reply to <sender role> about <topic>. Requested thread <id>; draft is in thread <id>: "
    "<same or DIFFERENT>. Source: <source>, <HH:MM>.\" or, for a returned card only, exactly "
    "\"Returned: <needs value>.\" with the card's metadata.needs value and no other text. "
    "Flags are none or a comma-separated list of: " + ", ".join(FLAGS) + ". "
    "Outside the thread ids, the date and the time, a summary holds at most %d digits" % FREE_DIGITS_MAX
)
ALLOWED_HELP = (
    "On a mail card only these calls are allowed: kanban_show on your own card, kanban_heartbeat with no "
    "note, and kanban_complete on your own card with a short summary and metadata holding only status, needs, "
    "draft_id and thread_id; manage_connections only with action status or display. To hand a card back, use "
    "kanban_complete with metadata status \"returned\", needs set to one of: " + "; ".join(RETURN_NEEDS)
    + "; and the summary \"Returned: <that needs value>.\" with nothing else."
)

# --- the fixed summary forms -------------------------------------------------------------------
_ID = r"[A-Za-z0-9_-]{1,%d}" % ID_MAX
_WORDS = r"[^\n.,:;@]{1,%d}"        # a few plain words: no sentence or list punctuation
_DATE = r"\d{4}-\d{2}-\d{2}"
_ZONE = r"(?: (?:[A-Z]{2,5}|UTC[+-]\d{1,2}(?::\d{2})?))?"
_TIME = r"(?:%s )?\d{2}:\d{2}%s" % (_DATE, _ZONE)
_FLAG = "|".join(re.escape(f) for f in FLAGS)
_FLAGS = r"(?P<flags>none|(?:%s)(?:, (?:%s))*)" % (_FLAG, _FLAG)
_SOURCE = r"Source: (?P<source>%s), (?P<time>%s)\." % (_WORDS % 60, _TIME)
FORMS = {
    "read": re.compile(
        r"Read: (?P<role>%s), (?P<date>%s), thread (?P<thread>%s), about (?P<about>%s)\. Flags: %s\. %s"
        % (_WORDS % 60, _DATE, _ID, _WORDS % 80, _FLAGS, _SOURCE)),
    "draft": re.compile(
        r"Draft saved: reply to (?P<role>%s) about (?P<topic>%s)\. Requested thread (?P<requested>%s); "
        r"draft is in thread (?P<thread>%s): (?P<same>same|DIFFERENT)\. (?:Flags: %s\. )?%s"
        % (_WORDS % 60, _WORDS % 80, _ID, _ID, _FLAGS, _SOURCE)),
    # Fixed: the closed needs list and nothing else. check_complete also requires metadata.needs.
    "returned": re.compile(r"Returned: (?P<needs>%s)\." % "|".join(re.escape(n) for n in RETURN_NEEDS)),
}
# An id after "thread " is an id, not an amount or a number: it is blanked before the content
# checks and checked by the form instead.
THREAD_ID_RE = re.compile(r"(?<=thread )[A-Za-z0-9_-]{1,%d}\b" % ID_MAX)
ID_SLOTS = ("thread", "requested")
DATE_TIME_SLOTS = ("date", "time")  # checked by the form; blanked with the ids before the digit cap

# --- content filters ----------------------------------------------------------------------------
URL_RE = re.compile(
    r"(?i)(?:\b[a-z][a-z0-9+.-]*://"          # scheme://
    r"|\bwww\."                                # www.
    r"|\bmailto:"                              # mailto:
    r"|\bfile:/"                               # file:/
    r"|\b[a-z0-9-]+(?:\.[a-z0-9-]+)*\.[a-z]{2,}/\S)"  # domain.tld/path
)
# The gateway's bare-path detector (gateway/platforms/base.py, extract_local_files) delivers an
# existing file named in a completed card's summary to the card's chat. Its anchor is exactly
# GATEWAY_PATH_ANCHOR; any match is refused, whatever the extension. The other alternatives are
# stricter extras (relative paths, UNC shares, $VAR/ paths).
GATEWAY_PATH_ANCHOR = r"(?<![/:\w.])(?:~/|/|[A-Za-z]:[/\\])\S"
PATH_RE = re.compile(
    GATEWAY_PATH_ANCHOR
    + r"|(?:^|[\s\"'`(<\[{=,;:])(?:~|\.{1,2})?/[^\s/]"  # /abs after a delimiter (path:/x), ./x, ../x
    + r"|\\\\[^\s\\]"                                # \\server
    + r"|\$\{?[A-Za-z_][A-Za-z0-9_]*\}?/"            # $HOME/, ${HERMES_HOME}/
)
MEDIA_RE = re.compile(r"(?i)\bMEDIA:")
EMAIL_RE = re.compile(r"@")
HOST_RE = re.compile(r"(?i)\b[\w-]+(?:[.\u3002\uff0e\uff61][\w-]+)*[.\u3002\uff0e\uff61][^\W\d_]{2,}\b")
IPV4_RE = re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}\b")
DIGITS_RE = re.compile(r"\d(?:[ ,.'\u00a0\u202f]?\d){5,}")  # six or more digits, one separator between
CURRENCY_CODE_RE = re.compile(
    r"\b(?:USD|EUR|GBP|CHF|JPY|CNY|RMB|CAD|AUD|NZD|INR|SEK|NOK|DKK|PLN|CZK|HUF|BRL|MXN|ZAR|SGD|HKD|KRW|"
    r"TRY|RUB|AED|SAR|ILS|BTC|ETH|USDT|USDC)\b")
CURRENCY_WORD_RE = re.compile(
    r"(?i)\d[\d,.\s]*(?:k|m|bn|mn|million|billion|thousand)?\s*"
    r"(?:dollars?|euros?|pounds?|sterling|francs?|yen|yuan|rupees?|cents?|pence|bucks|quid|grand)\b")
BAD_CATEGORIES = ("Cc", "Cf", "Co", "Cn", "Cs", "Zl", "Zp")


class Refuse(Exception):
    pass


def fold(value: str) -> str:
    """NFKC: fullwidth and other compatibility forms become the plain characters they stand for."""
    return unicodedata.normalize("NFKC", value)


def forms_of(value: str) -> tuple:
    """The value as written and, when it differs, NFKC-folded: every text check sees both."""
    folded = fold(value)
    return (value,) if folded == value else (value, folded)


def odd_character(value: str) -> Optional[str]:
    for ch in value:
        cat = unicodedata.category(ch)
        if cat in BAD_CATEGORIES or (cat == "Zs" and ch != " "):
            return "U+%04X" % ord(ch)
    return None


def length_problem(value: str, field: str, cap: int) -> Optional[str]:
    """The length cap, as written and folded. No pattern runs before it."""
    if len(value) > cap or len(fold(value)) > cap:
        return f"{field} is {len(value)} characters; at most {cap} are allowed. Shorten it"
    return None


def text_problem(value: Any, field: str, cap: Optional[int] = None) -> Optional[str]:
    """Problems any text field may not have: length, odd characters, links, paths, MEDIA tags."""
    if not isinstance(value, str):
        return f"{field} must be text"
    if cap is not None:
        problem = length_problem(value, field, cap)
        if problem:
            return problem
    for text in forms_of(value):
        odd = odd_character(text)
        if odd:
            return f"{field} contains a control, format or unusual space character ({odd}); use plain text"
    for text in forms_of(value):
        if URL_RE.search(text):
            return f"{field} contains a URL; leave links out"
        if PATH_RE.search(text):
            return f"{field} contains a local path; leave file paths out"
        if MEDIA_RE.search(text):
            return f"{field} contains a MEDIA: tag; attach nothing"
    return None


def content_problem(value: str, field: str, digit_cap: bool = False) -> Optional[str]:
    """Problems of mail substance in the free words of a summary (id slots already removed).

    With digit_cap, `value` holds only the free words (ids, date and time removed) and more than
    FREE_DIGITS_MAX digits in total are refused, however they are split up.
    """
    for text in forms_of(value):
        if EMAIL_RE.search(text):
            return f"{field} contains an email address (or an @); name the sender's role instead"
        if HOST_RE.search(text) or IPV4_RE.search(text):
            return f"{field} contains a host name; leave links and domains out"
        if CURRENCY_CODE_RE.search(text) or CURRENCY_WORD_RE.search(text) or any(
                unicodedata.category(ch) == "Sc" for ch in text):
            return f"{field} contains a currency amount; say that the mail contains an amount, not what it is"
        if DIGITS_RE.search(text):
            return f"{field} contains a run of six or more digits; say what kind of number the mail contains instead"
        if digit_cap:
            count = sum(ch.isdigit() for ch in text)
            if count > FREE_DIGITS_MAX:
                return (f"{field} has {count} digits outside the thread ids, the date and the time; at most "
                        f"{FREE_DIGITS_MAX} digits are allowed there. Say what kind of number the mail contains "
                        "instead")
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


def check_task_id(args: dict, own: str) -> None:
    if "task_id" not in args:
        return
    tid = args["task_id"]
    if isinstance(tid, str) and not tid.strip():
        return  # blank: Hermes defaults to the run's own card
    if not isinstance(tid, str) or tid.strip() != own:
        raise Refuse("that call names another card; only your own card is allowed")


def returned_form(needs: str) -> str:
    return f"Returned: {needs}."


def check_summary(summary: str, needs: Optional[str] = None) -> tuple:
    """Return (form name, match) for a summary in a fixed form, or refuse.

    `needs` is the metadata.needs value of a returned card (already checked against the closed
    list), so a refusal can name the one summary that card may carry.
    """
    check_text(summary, "the summary", SUMMARY_MAX)
    problem = content_problem(THREAD_ID_RE.sub("ID", summary), "the summary")
    if problem:
        raise Refuse(problem)
    for name, form in FORMS.items():
        match = form.fullmatch(summary)
        if match:
            break
    else:
        if needs is not None:
            raise Refuse(f"a returned card's summary is exactly \"{returned_form(needs)}\" (Returned: and the "
                         "metadata.needs value, then a full stop), with no reason or other text")
        raise Refuse("the summary is not in a fixed form. " + FORMS_HELP)
    # Again with the form's own id, date and time slots blanked, so "thread <digits>" inside a
    # free slot cannot pass a number off as an id, and the digit cap counts only free words.
    spans = sorted(match.span(slot) for slot in ID_SLOTS + DATE_TIME_SLOTS
                   if slot in form.groupindex and match.start(slot) >= 0)
    words, pos = [], 0
    for start, end in spans:
        words.append(summary[pos:start])
        pos = end
    words.append(summary[pos:])
    problem = content_problem("ID".join(words), "the summary", digit_cap=True)
    if problem:
        raise Refuse(problem)
    if "flags" in form.groupindex and match.group("flags") not in (None, "none"):
        listed = match.group("flags").split(", ")
        if len(set(listed)) != len(listed):
            raise Refuse("the Flags list names a flag twice")
    if name == "draft":
        same = match.group("requested") == match.group("thread")
        if same != (match.group("same") == "same"):
            raise Refuse("the summary says same or DIFFERENT, but the two thread ids say otherwise")
    return name, match


def check_metadata(metadata: Any) -> dict:
    """The metadata's shape: keys, short text values, status, needs, ids. No text pattern runs
    here before every value is known to be short (the id pattern is a bounded fullmatch)."""
    if not isinstance(metadata, dict):
        raise Refuse("kanban_complete needs metadata with a status (\"done\" or \"returned\")")
    extra_keys = sorted(str(k) for k in metadata if k not in METADATA_KEYS)
    if extra_keys:
        raise Refuse("metadata may hold only " + ", ".join(METADATA_KEYS) + "; drop " + ", ".join(extra_keys))
    for key, value in metadata.items():
        if not isinstance(value, str):
            raise Refuse(f"metadata.{key} must be text")
        problem = length_problem(value, f"metadata.{key}", METADATA_VALUE_MAX)
        if problem:
            raise Refuse(problem)
        for text in forms_of(value):
            odd = odd_character(text)
            if odd:
                raise Refuse(f"metadata.{key} contains a control, format or unusual space character ({odd}); "
                             "use plain text")
    status = metadata.get("status")
    if status not in STATUSES:
        raise Refuse("metadata.status must be \"done\" or \"returned\"")
    if status == "returned":
        if metadata.get("needs") not in RETURN_NEEDS:
            raise Refuse("a returned card needs metadata.needs set to one of: " + "; ".join(RETURN_NEEDS))
    elif "needs" in metadata:
        raise Refuse("metadata.needs is only for a returned card")
    for key in ("draft_id", "thread_id"):
        if key in metadata and not ID_RE.fullmatch(metadata[key]):
            raise Refuse(f"metadata.{key} must be a plain id (letters, digits, - and _, at most {ID_MAX})")
    # Only now the text filters, on values of at most METADATA_VALUE_MAX characters.
    for key, value in metadata.items():
        check_text(value, f"metadata.{key}", METADATA_VALUE_MAX)
    return metadata


def check_complete(args: dict) -> None:
    for key in ("artifacts", "created_cards"):
        if key in args and args[key] not in ([], ""):
            raise Refuse(f"kanban_complete must not carry {key}; drop the {key} argument and complete again")
    summary = args.get("summary")
    if not isinstance(summary, str) or not summary.strip():
        raise Refuse("kanban_complete needs a summary. " + FORMS_HELP)
    problem = length_problem(summary, "the summary", SUMMARY_MAX)  # before any pattern
    if problem:
        raise Refuse(problem + ": references and decisions only")
    metadata = check_metadata(args.get("metadata"))  # shape before any text filter
    status = metadata["status"]
    needs = metadata.get("needs") if status == "returned" else None
    form, match = check_summary(summary, needs)
    if (form == "returned") != (status == "returned"):
        raise Refuse("a returned card's summary is exactly \"Returned: <needs value>.\", and only a returned "
                     "card uses the Returned form")
    if form == "returned" and match.group("needs") != needs:
        raise Refuse(f"the summary names \"{match.group('needs')}\" but metadata.needs is \"{needs}\"; a "
                     f"returned card's summary is exactly \"{returned_form(str(needs))}\"")
    if form == "draft" and "thread_id" in metadata and metadata["thread_id"] != match.group("thread"):
        raise Refuse("metadata.thread_id must be the thread the draft is in, as the summary says")
    if form == "read" and "thread_id" in metadata and metadata["thread_id"] != match.group("thread"):
        raise Refuse("metadata.thread_id must be the thread the summary names")


def check_connections(raw: Any) -> None:
    if not isinstance(raw, dict):
        raise Refuse("the call's arguments could not be read")
    args = {k: v for k, v in raw.items() if v is not None}
    unknown = sorted(str(k) for k in args if k not in CONNECTIONS_ARGS)
    if unknown:
        raise Refuse("manage_connections may not take " + ", ".join(unknown) + " here")
    action = args.get("action", "status")
    if action not in CONNECTIONS_ACTIONS:
        raise Refuse("manage_connections is limited to the status and display actions; connections are "
                     "never changed from this profile")
    connectors = args.get("connectors", [])
    if not isinstance(connectors, list) or not all(
            isinstance(c, str) and len(c) <= 64 and CONNECTOR_SLUG_RE.fullmatch(c) for c in connectors):
        raise Refuse("manage_connections connectors must be a list of plain connector names")
    for key in ("kind", "state", "query"):
        if key in args and (not isinstance(args[key], str) or len(args[key]) > 64 or odd_character(args[key])):
            raise Refuse(f"manage_connections {key} must be short plain text")


def decide(payload: Any) -> Optional[str]:
    """None to allow the call, or the reason to refuse it."""
    if not isinstance(payload, dict):
        return "the hook input is not a JSON object"
    name = payload.get("tool_name")
    if not isinstance(name, str):
        return "the hook input has no tool name"
    lowered = name.lower()
    try:
        if lowered == "manage_connections":
            if name != "manage_connections":
                raise Refuse(f"{name} is not allowed")
            check_connections(payload.get("tool_input"))
            return None
        if not lowered.startswith("kanban_"):
            return None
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
        check_task_id(args, own)
        if name == "kanban_complete":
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
