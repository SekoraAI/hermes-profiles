"""org-handoff-check: refuse Kanban board calls that leave the org workflow in a state nobody can use.

Runs in each profile's Kanban workers (scripts/install_profiles.sh org-setup installs it in every
profile). It checks three board calls before they run.

`kanban_complete`, against the handoff the org-workflow skill asks for:

- `metadata` is an object with `status` ("done", "returned" or "reroute");
- `metadata.pyramid` (required for "done") is `<work dir>/<root card id>/<this card id>/00-index.md`,
  where the work dir is the path in `$HERMES_HOME/org-workdir`, and the file exists;
- every local Markdown link in that pyramid's .md files resolves;
- `summary` does not contain the text of other tool arguments (a malformed call);
- a "done" card has linked every card it created in this run (a manager waits for its children);
- what the gateway will deliver to people is safe to read outside this host (below).

What the gateway notifier delivers to people must work outside this host (`delivery_problems`). The
notifier uploads every file in `artifacts` and `metadata.artifacts`, plus every existing local file
named by a bare path in the summary (first line) or `result`; `kanban_complete` itself adds any file
under the card's scratch workspace named in `summary` or `result`; and the chat message shows the
summary's first line cut at 200 characters (`result`: 160; a review request: the first 200
characters of the summary). Slack turns Markdown links (`[t](target)` becomes `<target|t>`), angle
links, bare URLs and domain-like words into links, and resolves local targets against its own host,
so they open "Not Found". The canonical pyramid stays local and keeps its local links (agents read it
by path); people get one plain-text brief, and the policy fails closed:

- the only file a completion may attach is this card's own `<work dir>/<root>/<card>/00-brief.txt`
  (a regular file, UTF-8, at most 16 KiB); a "done" with a pyramid must attach it. Nothing else is
  admitted (no index, Markdown, HTML, PDF or image): the gate cannot prove those carry no clickable
  local link, so other deliverables are named in the brief instead;
- the brief and every delivered view of `summary` and `result` carry no link syntax (Markdown inline
  or reference links, `<...>`, HTML), no URL except `https://github.com/...` or
  `https://gitlab.com/...` with that exact authority (no userinfo, port, backslash or other host), no
  other scheme (`file:`, `mailto:`, `slack:` ...), no domain-like word or IP address a chat could
  auto-link, and no control or bidi characters. A local path may appear in the brief only on a line
  labelled "Local path (on the Hermes host, not a link)", and in `summary`/`result` only inside a
  backtick code span (Slack and the upload extractor both leave code alone); backticks must pair on
  each line, and the notifier's cut must not split a URL;
- `summary` and `result` do not name the card's scratch workspace.

There is no PR-URL exception: `metadata.pr_url` is written by the same call it would vouch for.

`kanban_request_review`, which the notifier delivers the same way: the delivery policy only.

`kanban_block`, for a manager that fanned out:

- every card created in this run is linked as a parent of this card first, because a block without
  open parents waits for a human instead of the children.

The work directory is read once, when the worker starts, so a worker that rewrites `org-workdir`
cannot make its own handoff pass. When the work directory is missing or not writable, "done" is
refused and the worker is told to complete with status "returned" and say so in `needs`.

On a problem it blocks the call; the block message becomes the tool result, so the model fixes the
problem and calls again. The card is not changed. After MAX_REFUSALS refusals of a `kanban_complete`
in one worker, only status "returned" (which needs no pyramid) is accepted, so a card can always
leave the worker, but never as a "done" with an unusable handoff. The delivery policy still applies
to that "returned"; a call with no attachment and a plain-words summary always passes it. Outside a
Kanban worker, or on an instance without `org-workdir`, it does nothing.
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
SCHEME = re.compile(r"^[a-z][a-z0-9+.-]*:", re.I)

# --- What people get: the plain-text brief, and the delivered text of summary/result ---------------
INDEX_NAME = "00-index.md"
BRIEF_NAME = "00-brief.txt"
BRIEF_MAX_BYTES = 16 * 1024
LOCAL_PATH_LABEL = "Local path (on the Hermes host, not a link): "
# Hosts a reader can open in a browser (signed in where the repo is private). Exact authority only.
APPROVED_URL_HOSTS = ("github.com", "gitlab.com")
APPROVED_URL = re.compile(r"https://(?:github\.com|gitlab\.com)(?:[/?#][A-Za-z0-9\-._~/?#=&%+,;!*()$:]*)?",
                          re.I)
# Notifier views (hermes gateway): a completed event carries the first line of summary (or result)
# cut at 400; the chat ping shows that line cut at 200 (a result fallback: 160); a review ping shows
# the first 200 characters of the summary.
PAYLOAD_CUT, PING_CUT, RESULT_PING_CUT = 400, 200, 160
# A URL-like token: any scheme followed by / or \ (browsers read https:\\ and https:/ as https://).
SCHEME_TOKEN = re.compile(r"(?<![A-Za-z0-9+.-])[A-Za-z][A-Za-z0-9+.-]*:[/\\][^\s<>\"'`]*")
# Schemes that need no slashes (https:evil.example is https://evil.example in a browser).
BARE_SCHEME = re.compile(
    r"(?<![A-Za-z0-9+.-])(?:https?|ftps?|wss?|file|mailto|javascript|vbscript|data|tel|sms|callto|facetime"
    r"|news|nntp|urn|about|blob|slack|irc|ssh|sftp|smb|git|svn|x-[a-z0-9-]+):(?=\S)", re.I)
TRAILING_PUNCT = ".,;:!?)]}'\""
# Link syntax a renderer may turn into a link: [t](x), ![a](x), [t][r], [r]: x; any <x (angle links,
# Slack <url|t>, <!here>, HTML tags).
LINK_SYNTAX = re.compile(r"\[[^\]\n]*\]\s*[(\[:]")
ANGLE = re.compile(r"<(?=[^\s<])")
# A word a chat may auto-link as a domain (00-index.md, notes.example, a@b.example) and IPv4 addresses.
DOMAIN_LIKE = re.compile(r"(?<![\w.-])(?:[^\W_](?:[\w-]*[^\W_])?\.)+[^\W\d_]{2,63}(?![\w-])")
IPV4 = re.compile(r"(?<![\w.])\d{1,3}(?:\.\d{1,3}){3}(?!\.?\w)")
# The start of a local path: /x, ~/x, ./x, ../x (a superset of the gateway's bare-path extractor).
LOCAL_PATH = re.compile(r"(?<![\w:/.])(?:~|\.{1,2})?/(?=[^\s/])")
BAD_CHARS = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\u200b-\u200f\u202a-\u202e\u2060-\u2064\u2066-\u2069\ufeff]")
INLINE_CODE = re.compile(r"`[^`\n]+`")   # the gateway's and (with paired backticks) Slack's code span

_refusals: dict[str, int] = {}
_created: dict[str, list[str]] = {}   # card id -> ids of cards it created in this worker
_UNSET = object()
_work_cache: object = _UNSET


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


def local_links(text: str) -> list[str]:
    """Targets of inline Markdown links in ``text`` that are local paths (no URL scheme)."""
    out = []
    for raw in LINK.findall(text):
        link = (raw[1:-1] if raw.startswith("<") else raw).strip()
        if link and not link.startswith("#") and not SCHEME.match(link):
            out.append(raw)
    return out


# --- URL and text policy ------------------------------------------------------------------------------

def url_approved(url: str) -> bool:
    """An https URL on an approved host with exactly that authority (browser and parser agree)."""
    if "\\" in url or "://" in url[len("https://"):]:
        return False
    return APPROVED_URL.fullmatch(url) is not None


def _url_spans(text: str) -> tuple[list[tuple[int, int]], list[str]]:
    """(spans of approved URLs, unapproved URL-like tokens) in ``text``."""
    ok, bad = [], []
    for m in SCHEME_TOKEN.finditer(text):
        url = m.group(0).rstrip(TRAILING_PUNCT)
        if url_approved(url):
            ok.append((m.start(), m.start() + len(url)))
        else:
            bad.append(url)
    return ok, bad


def _blank(text: str, spans: list[tuple[int, int]]) -> str:
    chars = list(text)
    for start, end in spans:
        chars[start:end] = [c if c == "\n" else " " for c in chars[start:end]]
    return "".join(chars)


def _shown(items: list[str]) -> str:
    return ", ".join(repr(i[:60]) for i in list(dict.fromkeys(items))[:3])


def text_problems(text: str, where: str, *, code_spans: bool, labelled_paths: bool = False) -> list[str]:
    """Why ``text`` is not safe to show to people in a chat; empty when it is.

    ``code_spans``: the text is rendered as Markdown (summary/result), so a backtick code span may hold
    a local path or a domain-like word. ``labelled_paths``: the text is the plain-text brief, where a
    local path may stand only on a line labelled ``LOCAL_PATH_LABEL``.
    """
    found = []
    if BAD_CHARS.search(text):
        found.append(f"{where} contains control or invisible direction characters; write plain text")
    if code_spans:
        bad_lines = [ln.strip()[:60] for ln in text.splitlines() if "``" in ln or ln.count("`") % 2]
        if bad_lines:
            found.append(f"{where} has backticks that do not pair on a line ({_shown(bad_lines)}): use one "
                         "backtick on each side of a code span, opened and closed on the same line")
    syntax = LINK_SYNTAX.findall(text) + ANGLE.findall(text)
    if syntax:
        found.append(f"{where} uses link syntax ({_shown(LINK_SYNTAX.findall(text) or ['<'])}): no [text](target), "
                     "[text][ref], [ref]: target or <...>; a URL stands on its own")
    ok_urls, bad_urls = _url_spans(text)
    bad_urls += [m.group(0) for m in BARE_SCHEME.finditer(_blank(text, ok_urls))
                 if not SCHEME_TOKEN.match(text, m.start())]
    if bad_urls:
        found.append(f"{where} has {_shown(bad_urls)}: the only links people may get are https:// URLs on "
                     f"{' or '.join(APPROVED_URL_HOSTS)} with that exact host (no user@, port, backslash or "
                     "other scheme). Leave anything else out")
    rest = _blank(text, ok_urls)
    if code_spans:
        rest = _blank(rest, [m.span() for m in INLINE_CODE.finditer(rest)])
    words = [m.group(0) for m in DOMAIN_LIKE.finditer(rest)] + [m.group(0) for m in IPV4.finditer(rest)]
    if words:
        hint = ("put file and host names in backticks" if code_spans
                else "drop the dot (\"the index\", \"the artifacts guide\") or leave the name out")
        found.append(f"{where} has words a chat may turn into a link ({_shown(words)}): {hint}")
    unlabelled = []
    for line in rest.splitlines():
        m = LOCAL_PATH.search(line)
        if m and not (labelled_paths and line.startswith(LOCAL_PATH_LABEL)):
            unlabelled.append(line.strip()[:60])
    if unlabelled:
        hint = ("write each local path in backticks: Pyramid: `<abs path>/00-index.md`" if code_spans
                else f"start each such line with \"{LOCAL_PATH_LABEL}\"")
        found.append(f"{where} has local paths a reader may take for links ({_shown(unlabelled)}): {hint}")
    return found


def brief_problems(text: str) -> list[str]:
    """Why a plain-text brief is not safe to upload to a chat; empty when it is."""
    if not text.strip():
        return [f"{BRIEF_NAME} is empty: write the result and decisions from your L1 summary in plain text"]
    return text_problems(text, BRIEF_NAME, code_spans=False, labelled_paths=True)


def _first_line(text: str, limit: int) -> str:
    """The gateway's cut: first line of the stripped text, at most ``limit`` characters."""
    lines = (text or "").strip().splitlines()
    return lines[0][:limit] if lines else ""


def _cut_problem(full: str, view: str, where: str) -> list[str]:
    """A URL the notifier's cut splits (it would still pass the host check but lead nowhere)."""
    if len(view) >= len(full) or not view:
        return []
    for m in SCHEME_TOKEN.finditer(full):
        if m.start() < len(view) < m.start() + len(m.group(0).rstrip(TRAILING_PUNCT)):
            return [f"{where}: the chat shows only the first {len(view)} characters, which cuts the URL "
                    f"{m.group(0)[:60]!r}; move it earlier or onto its own line"]
    return []


def delivered_views(field: str, text: str) -> list[tuple[str, str, str]]:
    """What the notifier takes from ``text``: (label, view, the line it was cut from).

    The whole field (`result` is scanned for uploads whole), then the first line at each cut the
    gateway makes (payload 400, chat 200, result fallback 160); a superset of what is delivered.
    """
    stripped = (text or "").strip()
    first = stripped.splitlines()[0] if stripped else ""
    out = [(field, text, text)]
    cuts = (PAYLOAD_CUT, PING_CUT) + ((RESULT_PING_CUT,) if field == "result" else ())
    for cut in cuts:
        view = first[:cut]
        if view and view != text and all(view != v for _, v, _ in out):
            out.append((f"{field} (first line cut at {cut} characters, as the notifier sends it)", view, first))
    return out


def message_problems(args: dict, *, review: bool = False) -> list[str]:
    """Problems with what the notifier shows or extracts from ``summary`` and ``result``."""
    found: list[str] = []
    workspace = os.environ.get("HERMES_KANBAN_WORKSPACE", "").strip().rstrip("/")
    for field in (("summary",) if review else ("summary", "result")):
        value = args.get(field)
        if value is None or value == "":
            continue
        if not isinstance(value, str):
            found.append(f"{field} must be text")
            continue
        if workspace and any(w and w in value for w in {workspace, os.path.realpath(workspace)}):
            found.append(f"{field} names your scratch workspace ({workspace}); kanban_complete would attach "
                         "every file it names there. Leave it out: the workspace is deleted when the card ends")
        for label, view, source in delivered_views(field, value):
            # The cut views only add what a cut creates (a split code span or URL); fix the field first.
            own = text_problems(view, label, code_spans=True)
            if label == field or not any(p.startswith(field + " ") or p.startswith(field + ":")
                                         for p in found):
                found += own
            found += _cut_problem(source, view, label)
    return list(dict.fromkeys(found))


# --- Attachments ----------------------------------------------------------------------------------------

def _artifact_items(args: dict, meta: dict) -> tuple[list[str], list[str]]:
    """(paths the gateway would upload: `artifacts` plus `metadata.artifacts`, problems with their shape)."""
    out: list[str] = []
    bad: list[str] = []
    for name, source in (("artifacts", args.get("artifacts")), ("metadata.artifacts", meta.get("artifacts"))):
        if source is None:
            continue
        if isinstance(source, str):
            source = [source]
        if not isinstance(source, (list, tuple)):
            bad.append(f"{name} must be a list of absolute file paths")
            continue
        for item in source:
            if not isinstance(item, str):
                bad.append(f"{name} has {item!r}, which is not a path string")
            elif item.strip():
                out.append(item.strip())
    return list(dict.fromkeys(out)), bad


def _artifact_paths(args: dict, meta: dict) -> list[str]:
    """Every path the gateway would upload as a file: `artifacts` plus `metadata.artifacts`."""
    return _artifact_items(args, meta)[0]


def own_brief(path: str, task_id: str, work: Path) -> bool:
    """``path`` is this card's brief: absolute `<work dir>/<root card id>/<task_id>/00-brief.txt`."""
    if not path.startswith("/"):
        return False
    # Resolve the directory (the work dir may be a symlink), not the file: a symlinked brief is
    # still recognised as the brief, and then refused for being a symlink.
    path = os.path.normpath(path)
    real = Path(os.path.realpath(os.path.dirname(path))) / os.path.basename(path)
    return (real.name == BRIEF_NAME and real.parent.name == task_id
            and real.parent.parent.parent == Path(os.path.realpath(work)))


def _brief_file_problems(path: str) -> list[str]:
    p = Path(path)
    if p.is_symlink():
        return [f"{path} is a symlink; write the brief as a regular file"]
    if not p.is_file():
        return [f"{path} does not exist; write it (plain text) before you complete"]
    try:
        data = p.read_bytes()
    except OSError as exc:
        return [f"{path} cannot be read ({exc.__class__.__name__})"]
    if len(data) > BRIEF_MAX_BYTES:
        return [f"{path} is {len(data)} bytes; keep the brief to a screen (at most {BRIEF_MAX_BYTES} bytes)"]
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        return [f"{path} cannot be read as UTF-8 text ({exc.__class__.__name__})"]
    return brief_problems(text)


def attachment_problems(args: dict, meta: dict, task_id: str, work: Path, brief: Path | None) -> list[str]:
    """Only this card's own, safe brief may be attached; ``brief`` (when given) must be."""
    paths, found = _artifact_items(args, meta)
    others = []
    for p in paths:
        if own_brief(p, task_id, work):
            found += _brief_file_problems(p)
        elif Path(p).name == INDEX_NAME:
            others.append(f"{p} is a pyramid index; its links are local paths, which open \"Not Found\" in a "
                          f"chat. Keep it in metadata.pyramid only and attach {BRIEF_NAME} instead")
        else:
            others.append(f"{p} is not this card's {BRIEF_NAME}")
    if others:
        found.append("artifacts may hold only your own plain-text brief, <your pyramid dir>/"
                     f"{BRIEF_NAME}; the gateway uploads every attachment to the chat, and other files "
                     "(Markdown, HTML, PDF, images) cannot be checked for local links. Name other deliverables "
                     "in the brief on a \"Local path\" line instead:\n    " + "\n    ".join(others))
    if brief is not None and not any(own_brief(p, task_id, work) and _same_file(p, brief) for p in paths):
        found.append(f"artifacts must include {brief}: the plain-text brief people get instead of "
                     f"{INDEX_NAME} (org-workflow artifacts.md, \"The brief for people\")")
    return list(dict.fromkeys(found))


def _same_file(a: str | Path, b: str | Path) -> bool:
    return os.path.realpath(os.path.expanduser(str(a))) == os.path.realpath(os.path.expanduser(str(b)))


def delivery_problems(args: dict, meta: dict, task_id: str, work: Path, brief: Path | None,
                      *, review: bool = False) -> list[str]:
    """What the gateway would deliver to people that they cannot use; ``brief`` is required when given."""
    found = attachment_problems(args, meta, task_id, work, brief)
    return found + message_problems(args, review=review)


# --- Handoff ----------------------------------------------------------------------------------------------

def _returned_hint(reason: str) -> str:
    return (f'Do not change org-workdir and do not write anywhere else. Complete with metadata '
            f'{{"status": "returned", "needs": "{reason}; an operator must fix the org work directory"}}, '
            f'so the profile waiting on you can act.')


def problems(args: dict, task_id: str, work: Path, unlinked: list[str] | None = None) -> list[str]:
    """Everything wrong with a kanban_complete call's handoff; empty when it is fine."""
    found = handoff_problems(args, task_id, work, unlinked)
    raw_meta = args.get("metadata")
    meta: dict = raw_meta if isinstance(raw_meta, dict) else {}
    pyramid = meta.get("pyramid")
    brief = None
    if meta.get("status") == "done" and isinstance(pyramid, str) and pyramid.startswith("/"):
        index = Path(os.path.normpath(pyramid))
        if index.is_file():
            brief = index.parent / BRIEF_NAME
    return found + delivery_problems(args, meta, task_id, work, brief)


def handoff_problems(args: dict, task_id: str, work: Path, unlinked: list[str] | None = None) -> list[str]:
    """What is wrong with the handoff the next profile reads (metadata, pyramid, links)."""
    found = []
    summary = args.get("summary") or args.get("result") or ""
    if isinstance(summary, str) and ("<parameter" in summary or '"metadata"' in summary):
        found.append("summary contains the text of other arguments. Put only one or two plain sentences and "
                     "'Pyramid: `<path>`' in summary, and pass metadata and artifacts as separate arguments.")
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


def unlinked_children(task_id: str, board: str = "") -> list[str]:
    """Cards created by this worker that are not yet parents of its card ([] when unknown)."""
    created = _created.get(task_id, [])
    if not created:
        return []
    parents = _parent_ids(task_id, board)
    if parents is None:
        return []
    return [c for c in created if c not in parents]


def _block(message: str) -> dict:
    return {"action": "block", "message": message}


def check_block(args: dict, task_id: str) -> dict | None:
    """Refuse a kanban_block that would wait on children that are not linked."""
    unlinked = unlinked_children(task_id, str(args.get("board") or ""))
    if not unlinked:
        return None
    calls = "\n".join(f"  kanban_link(parent_id=\"{c}\", child_id=\"{task_id}\")" for c in unlinked)
    return _block(
        "kanban_block was refused by the org-workflow check; your card is unchanged and still yours. You "
        f"created {', '.join(unlinked)} in this run, but your card does not wait for them yet, so a block "
        "would wait for a human instead. Do not create new cards for the same work. First link each one:\n"
        f"{calls}\nthen call kanban_block(kind=\"dependency\", reason=\"waiting on {', '.join(unlinked)}\").")


SAFE_RETURN = ('Call kanban_complete with no artifacts, a summary of plain words only (no links, paths, '
               'file names or URLs), and metadata {"status": "returned", "needs": "<what is still wrong>"}.')


def check_complete(args: dict, task_id: str, work: Path) -> dict | None:
    """Refuse a kanban_complete whose handoff the next profile could not use."""
    raw_meta = args.get("metadata")
    meta: dict = raw_meta if isinstance(raw_meta, dict) else {}
    count = _refusals.get(task_id, 0)
    if count >= MAX_REFUSALS:
        if meta.get("status") == "returned":
            # The escape hatch skips the pyramid checks, never what people would receive.
            unsafe = delivery_problems(args, meta, task_id, work, None)
            if not unsafe:
                return None
            return _block(
                "kanban_complete was refused by the org-workflow handoff check; your card is unchanged. Even a "
                "\"returned\" may not deliver this to people:\n- " + "\n- ".join(unsafe) + "\n" + SAFE_RETURN)
        return _block(
            f"kanban_complete was refused {count} times and status \"done\" is no longer accepted for this card. "
            + SAFE_RETURN + " The profile waiting on you can then act.")
    found = problems(args, task_id, work, unlinked_children(task_id, str(args.get("board") or "")))
    if not found:
        return None
    _refusals[task_id] = count + 1
    logger.info("org-handoff-check: refused kanban_complete for %s (%d/%d)", task_id, count + 1, MAX_REFUSALS)
    return _block("kanban_complete was refused by the org-workflow handoff check; your card is unchanged "
                  "and still yours. Fix the following, then call kanban_complete again:\n- " + "\n- ".join(found))


def check_review(args: dict, task_id: str, work: Path) -> dict | None:
    """Refuse a kanban_request_review whose notification people could not use (delivery policy only)."""
    raw_meta = args.get("metadata")
    meta: dict = raw_meta if isinstance(raw_meta, dict) else {}
    found = delivery_problems(args, meta, task_id, work, None, review=True)
    if not found:
        return None
    return _block("kanban_request_review was refused by the org-workflow delivery check; your card is "
                  "unchanged. Fix the following, then call it again:\n- " + "\n- ".join(found))


def on_pre_tool_call(tool_name: str = "", args: dict | None = None, **kwargs):
    """Block kanban_complete / kanban_request_review / kanban_block calls that break the workflow. Never raises."""
    if tool_name not in ("kanban_complete", "kanban_request_review", "kanban_block"):
        return None
    try:
        task_id = os.environ.get("HERMES_KANBAN_TASK", "")
        work = _work_dir()
        if not task_id or work is None:
            return None
        if tool_name == "kanban_block":
            return check_block(args or {}, task_id)
        if tool_name == "kanban_request_review":
            return check_review(args or {}, task_id, work)
        return check_complete(args or {}, task_id, work)
    except Exception:  # a broken check must never stop a card from moving
        logger.exception("org-handoff-check: check failed; letting %s through", tool_name)
        return None


def on_post_tool_call(tool_name: str = "", args: dict | None = None, result=None, **kwargs) -> None:
    """Remember the cards this worker creates, so kanban_block can check they are linked. Never raises."""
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
    except Exception:
        logger.debug("org-handoff-check: could not read a kanban_create result", exc_info=True)


def register(ctx) -> None:
    _work_dir()  # record the work directory before the worker can change org-workdir
    ctx.register_hook("pre_tool_call", on_pre_tool_call)
    ctx.register_hook("post_tool_call", on_post_tool_call)
