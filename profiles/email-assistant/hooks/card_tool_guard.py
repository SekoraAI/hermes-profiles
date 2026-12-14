#!/usr/bin/env python3
"""Card-tool guard: a Hermes `pre_tool_call` shell hook for the email-assistant profile.

The profile reads untrusted mail. On a Kanban card run the platform gives it the whole worker
kanban toolset, and no toolset setting narrows it, so this hook is the control that keeps a
mail card to what it needs. It is an allow-list and fails closed.

Scope: tools whose name starts with `kanban_`, `manage_connections`, the hosted connector's tools
(`connectors__<app>__<tool>`), and the Tool Search bridge tools `tool_call` and `tool_describe`.
Every other tool is not this hook's business and passes untouched. Configure the hook with
`matcher: "(?s)kanban_.*|manage_connections|connectors__.*|tool_call|tool_describe"`; Hermes
compiles it as a Python regex and full-matches the whole tool name, and the leading `(?s)` lets
`.` match a newline too, so a name with a newline in it still reaches the hook. `tool_search` is
deliberately outside the matcher and stays unrestricted: it is a read-only search of the tool
catalog, and the model needs it to find the Gmail tools.

Connector tools. The hosted connector account is shared by every profile on the instance and
holds other apps too, so connector tools are an allow-list as well. Only the nine Gmail tools in
ALLOWED_CONNECTOR_TOOLS are allowed (fetch emails, fetch a message by id, fetch a thread's
messages, get a draft, list drafts, list history, list threads, get the profile, create an email
draft), by exact match, whether called directly or inside `tool_call`. Every other name that
looks like a connector tool is refused: any other app, any other Gmail tool (send, reply, forward,
delete, trash, label, settings and the rest), the internal batch name `connectors__execute`,
malformed names, and any case, compatibility-form, whitespace, control or format variant (a name
is tested as written and after `.strip()`, and it "looks like a connector tool" when, with
control, format and space characters removed, NFKC-folded and case-folded, it starts with
`connectors`). An allowed call's arguments must be an object (or absent) and may not carry a key
from RESERVED_CONNECTOR_ARGS, which pick another account of the same app, attach a local file or
move files to another device or a local folder; a key is compared after the same folding, so a
case, fullwidth or whitespace variant of a reserved key is refused too. The draft tool
(DRAFT_TOOL) takes an argument allow-list on top of that: only the keys in DRAFT_TOOL_ARGS, by
exact match, so `attachment`, `cc`, `bcc`, `extra_recipients`, `user_id`, any key the vendor adds
later and any variant spelling of an allowed key are refused. The reason: Hermes reads the value
of any argument the vendor marks as a file upload as a local path and uploads that file when the
call is made (tools/connectors/gateway/files.py, `prepare`: `walk_file_inputs`, then `_upload`),
before anyone sees the draft. The read tools' other arguments are not checked, because their
schemas are the vendor's. The values of the draft's allowed keys are not checked either, the
recipient included: this profile has no tool that sends; the guard refuses every send tool by
name and the connector blocks them.

`tool_call` is read the way Hermes reads it (tools/deferral.py, normalize_tool_call_entries):
`{"calls": [{"name", "arguments"}, ...]}`, `calls` as a JSON string or as one object, or the legacy
`{"name", "arguments"}`; names are stripped; `arguments` may be an object, a JSON string, null or
an empty string. It is refused when it cannot be read that way, is empty, has more than
MAX_TOOL_CALL_ENTRIES entries (the hook's own bound on the work it does per call; it equals
Hermes' MAX_CALLS_PER_DISPATCH today), carries both `calls` and `name`, or has an entry that is not
an object, has no text `name`, has unreadable `arguments` or names a bridge tool. Every entry is
checked: a connector name by the rules above (the argument rules included), any other name by the
same rules as a direct call (so `kanban_*` and `manage_connections` entries follow the rules
below, with the own card id from this payload). One bad entry refuses the whole batch.

`tool_describe` (`names`, a list of text or one text) is refused when a name looks like a
connector tool and is not allowed; other names pass. Input it cannot read is refused.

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

What this relies on, as read in the Hermes source (re-check after a Hermes update):
- Connector tools are named `connectors__<app>__<tool>`, case-sensitively, with the `<APP>_`
  prefix of the vendor slug removed (tools/connectors/gateway/names.py); `connectors__execute` is
  a planner sentinel, not a callable tool.
- The matcher is a Python regex, compiled with `re.compile` and tested with `fullmatch` on the
  tool name (agent/shell_hooks.py); a leading global flag such as `(?s)` is valid there. A matcher
  that does not compile silently falls back to literal equality, so the tests compile it.
- The hook fires on the name the agent loop dispatches (agent/tool_executor.py). A `tool_call`
  of one local deferred tool is unwrapped first, so the hook sees the real name. A `tool_call`
  made only of connector tools keeps the wrapper (and so does one Hermes cannot read or refuses):
  the hook fires on `tool_call` with the whole batch, then once per entry with the connector name
  (tools/connectors/dispatch.py). The per-entry call is the authority: every entry Hermes runs
  reaches this hook under its own name, whatever Hermes does with a batch that mixes local and
  connector names. The check on the wrapper only refuses a bad batch as a whole, before any entry
  runs.
- MAX_TOOL_CALL_ENTRIES is this hook's own bound on the work it does per call, not read from
  Hermes. It equals MAX_CALLS_PER_DISPATCH in tools/connectors/gateway/config.py today; after a
  Hermes update, compare the two (a lower Hermes limit refuses those batches anyway; a higher one
  leaves the hook's bound in force).
- A connector argument the vendor marks `file_uploadable` is read as a local path and uploaded
  when the call is made (tools/connectors/gateway/files.py, `prepare`); Hermes shows such a field
  to the model with a description ending "Pass a local file path." (file_schema.py). After a
  Hermes or vendor update, describe the nine tools again and refuse any new file field.
- `connector_alias` picks another account of the same app; the gateway strips it and resolves
  it (tools/connectors/gateway/wire.py, files.py). `device` and `pull_to` are keys Hermes adds to
  a connector tool's schema to read files from the user's computer or save results in a local
  folder, and Hermes sets `materialize` itself (files.py). `account` and `connection_id` are the
  gateway's own account fields; they are refused too, as a precaution. `attachment` and
  `attachments` are the vendor's file fields on Gmail tools; they are refused on every allowed
  tool, not only on the draft tool.
- `tool_describe` reads `names` as a list, or one text as a one-item list (tools/deferral.py).

Standard library only; Python 3.9 or later. Tests: scripts/test_card_tool_guard.py.
"""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from typing import Any, Optional

# The only connector tools this profile may call, by exact name. A wrong name here only blocks a
# tool; it never allows one.
ALLOWED_CONNECTOR_TOOLS = (
    "connectors__gmail__FETCH_EMAILS",                 # fetch emails
    "connectors__gmail__FETCH_MESSAGE_BY_MESSAGE_ID",  # fetch a message by its id
    "connectors__gmail__FETCH_MESSAGE_BY_THREAD_ID",   # fetch the messages of a thread
    "connectors__gmail__GET_DRAFT",                    # get a draft
    "connectors__gmail__LIST_DRAFTS",                  # list drafts
    "connectors__gmail__LIST_HISTORY",                 # list mailbox history
    "connectors__gmail__LIST_THREADS",                 # list threads
    "connectors__gmail__GET_PROFILE",                  # who am I
    "connectors__gmail__CREATE_EMAIL_DRAFT",           # create an email draft (this profile cannot send)
)
# Argument keys that pick another account, attach a local file, or move files to another device or
# a local folder. Refused on every allowed connector tool, in any case, width or spacing.
RESERVED_CONNECTOR_ARGS = ("connector_alias", "account", "connection_id", "device", "pull_to", "materialize",
                           "attachment", "attachments")
# The draft tool takes only these keys, by exact match: a reply needs no more (SOUL.md, "Drafting a
# reply"), and every other key (attachment, cc, bcc, extra_recipients, user_id, anything the vendor
# adds later) is refused.
DRAFT_TOOL = "connectors__gmail__CREATE_EMAIL_DRAFT"
DRAFT_TOOL_ARGS = ("body", "is_html", "recipient_email", "subject", "thread_id")
MAX_TOOL_CALL_ENTRIES = 10  # the hook's own bound; equals Hermes' MAX_CALLS_PER_DISPATCH today
BRIDGE_TOOLS = ("tool_call", "tool_search", "tool_describe")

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
    + "; and the summary \"Returned: <that needs value>.\" with nothing else. Connector tools: only the Gmail "
    "tools to fetch emails, fetch a message by its id, fetch the messages of a thread, get a draft, list drafts, "
    "list history, list threads, get the profile (who am I) and create an email draft, called by their exact "
    "names and without picking another account or attaching a file; create an email draft takes only "
    "body, is_html, recipient_email, subject and thread_id; every other connector tool and every other app "
    "is refused."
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


def squeeze(name: str) -> str:
    """The name NFKC-folded and case-folded, with control, format, separator and space characters
    removed: what a variant of a tool name reduces to."""
    folded = fold(fold(name).casefold())
    return "".join(ch for ch in folded if unicodedata.category(ch)[0] not in ("C", "Z"))


def shown(name: str) -> str:
    """A tool name as quoted in a refusal: at most 80 characters."""
    return name if len(name) <= 80 else name[:80] + "..."


def looks_like_connector(name: str) -> bool:
    return squeeze(name).startswith("connectors")


def is_bridge(name: str) -> bool:
    return squeeze(name) in BRIDGE_TOOLS


def check_connector_args(raw: Any, name: str = "") -> None:
    """An allowed connector call: arguments an object or absent, no reserved key, and, on the
    draft tool, only the keys in DRAFT_TOOL_ARGS."""
    if raw is None:
        return  # absent (Hermes sends no arguments)
    if not isinstance(raw, dict):
        raise Refuse("the connector call's arguments could not be read")
    reserved = sorted(str(k) for k in raw if squeeze(str(k)) in RESERVED_CONNECTOR_ARGS)
    if reserved:
        raise Refuse("a connector call may not carry " + ", ".join(shown(k) for k in reserved)
                     + "; it would pick another account, attach a file or move files. Drop it")
    if name == DRAFT_TOOL:
        extra = sorted(str(k) for k in raw if not (isinstance(k, str) and k in DRAFT_TOOL_ARGS))
        if extra:
            raise Refuse(f"{DRAFT_TOOL} takes only " + ", ".join(DRAFT_TOOL_ARGS) + "; drop "
                         + ", ".join(shown(repr(k) if k != k.strip() or not k.isprintable() else k)
                                     for k in extra))


def check_connector_name(name: str) -> None:
    """Refuse a name that looks like a connector tool, as written or stripped, unless that form is
    exactly an allowed one. Names that do not look like connector tools are left to the caller."""
    for form in dict.fromkeys((name, name.strip())):
        if form not in ALLOWED_CONNECTOR_TOOLS and looks_like_connector(form):
            raise Refuse(f"{shown(name)} is not an allowed connector tool")


def read_json_text(value: str, what: str) -> Any:
    """Parse JSON text the way Hermes does for tool_call (json.loads with strict=False)."""
    try:
        return json.loads(value, strict=False)
    except ValueError:
        raise Refuse(f"{what} is not valid JSON") from None


def tool_call_entries(raw: Any) -> list:
    """The entries of a tool_call, read as tools/deferral.py normalize_tool_call_entries reads them,
    as (name as written, arguments) pairs; refuse anything it would not read the same way."""
    if not isinstance(raw, dict):
        raise Refuse("the tool_call arguments could not be read")
    calls = raw.get("calls")
    if calls is None:  # the legacy single shape
        name = raw.get("name")
        if not isinstance(name, str) or not name.strip():
            raise Refuse("tool_call needs calls, a list of {name, arguments}")
        calls = [{"name": name, "arguments": raw.get("arguments")}]
    elif raw.get("name") is not None:
        raise Refuse("tool_call carries both calls and name; send calls only")
    if isinstance(calls, str):
        calls = read_json_text(calls, "tool_call calls")
    if isinstance(calls, dict):
        calls = [calls]
    if not isinstance(calls, list) or not calls:
        raise Refuse("tool_call calls must be a non-empty list of {name, arguments}")
    if len(calls) > MAX_TOOL_CALL_ENTRIES:
        raise Refuse(f"tool_call holds {len(calls)} calls; at most {MAX_TOOL_CALL_ENTRIES} are allowed")
    entries = []
    for position, entry in enumerate(calls):
        if not isinstance(entry, dict):
            raise Refuse(f"tool_call calls[{position}] must be an object with name and arguments")
        name = entry.get("name")
        if not isinstance(name, str) or not name.strip():
            raise Refuse(f"tool_call calls[{position}] needs a name")
        args = entry.get("arguments")
        if args is None or (isinstance(args, str) and not args.strip()):
            args = {}
        if isinstance(args, str):
            args = read_json_text(args, f"tool_call calls[{position}].arguments")
        if not isinstance(args, dict):
            raise Refuse(f"tool_call calls[{position}].arguments must be an object")
        entries.append((name, args))
    return entries


def check_tool_call(payload: dict) -> None:
    for position, (name, args) in enumerate(tool_call_entries(payload.get("tool_input"))):
        try:
            check_tool_call_entry(payload, name, args)
        except Refuse as exc:
            raise Refuse(f"tool_call calls[{position}]: {exc}") from None


def check_tool_call_entry(payload: dict, name: str, args: dict) -> None:
    for form in dict.fromkeys((name, name.strip())):
        if is_bridge(form):
            raise Refuse(f"tool_call may not call {shown(name)}")
        if form in ALLOWED_CONNECTOR_TOOLS:
            check_connector_args(args, form)
            continue
        check_connector_name(form)
        # Any other name: the rules of a direct call, with this payload's own card id.
        reason = decide(dict(payload, tool_name=form, tool_input=args))
        if reason is not None:
            raise Refuse(reason)


def check_tool_describe(raw: Any) -> None:
    if not isinstance(raw, dict):
        raise Refuse("the tool_describe arguments could not be read")
    names = raw.get("names")
    names = [names] if isinstance(names, str) else names
    if not isinstance(names, list) or not all(isinstance(n, str) for n in names):
        raise Refuse("tool_describe names must be a list of tool names")
    if not any(n.strip() for n in names):
        raise Refuse("tool_describe names is empty")
    for name in names:
        check_connector_name(name)


def decide(payload: Any) -> Optional[str]:
    """None to allow the call, or the reason to refuse it."""
    if not isinstance(payload, dict):
        return "the hook input is not a JSON object"
    name = payload.get("tool_name")
    if not isinstance(name, str):
        return "the hook input has no tool name"
    lowered = name.lower()
    try:
        if name == "tool_call":
            check_tool_call(payload)
            return None
        if name == "tool_describe":
            check_tool_describe(payload.get("tool_input"))
            return None
        if name in ALLOWED_CONNECTOR_TOOLS:
            check_connector_args(payload.get("tool_input"), name)
            return None
        check_connector_name(name)
        if squeeze(name) in ("tool_call", "tool_describe"):
            raise Refuse(f"{shown(name)} is not allowed")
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
