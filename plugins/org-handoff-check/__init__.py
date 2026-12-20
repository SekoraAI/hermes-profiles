"""org-handoff-check: refuse Kanban board calls that leave the org workflow in a state nobody can use.

Runs in each profile's Kanban workers (scripts/install_profiles.sh org-setup installs it in every
profile). It checks two board calls before they run.

`kanban_complete`, against the handoff the org-workflow skill asks for:

- `metadata` is an object with `status` ("done", "returned" or "reroute");
- `metadata.pyramid` (required for "done") is `<work dir>/<root card id>/<this card id>/00-index.md`,
  where the work dir is the path in `$HERMES_HOME/org-workdir`, and the file exists;
- every local Markdown link in that pyramid's .md files resolves;
- `summary` does not contain the text of other tool arguments (a malformed call);
- a "done" card has linked every card it created in this run (a manager waits for its children);
- what the gateway will upload to people is safe to read outside this host (see below).

The gateway notifier uploads every file in `artifacts` (and in `metadata.artifacts`), plus every
existing local file whose bare path appears in `summary`, to the chats that follow the card. A
Markdown file uploaded to Slack is rendered there, and its local links resolve against Slack's
host, so they open "Not Found". The canonical pyramid stays local and keeps its local links (agents
read it by path); people get a plain-text brief instead:

- no artifact is a `00-index.md`, and no attached Markdown file contains a local link;
- a "done" card with a pyramid attaches `<pyramid dir>/00-brief.txt`, a plain-text brief with no
  Markdown or `<...>` link syntax, every local path on a line labelled "local path", and only
  http(s) URLs on an approved host or equal to `metadata.pr_url`;
- `summary` has no bare local path to an existing Markdown file (the gateway would upload it).

`kanban_block`, for a manager that fanned out:

- every card created in this run is linked as a parent of this card first, because a block without
  open parents waits for a human instead of the children.

The work directory is read once, when the worker starts, so a worker that rewrites `org-workdir`
cannot make its own handoff pass. When the work directory is missing or not writable, "done" is
refused and the worker is told to complete with status "returned" and say so in `needs`.

On a problem it blocks the call; the block message becomes the tool result, so the model fixes the
problem and calls again. The card is not changed. After MAX_REFUSALS refusals of a `kanban_complete`
in one worker, only status "returned" (which needs no pyramid) is accepted, so a card can always
leave the worker, but never as a "done" with an unusable handoff. Outside a Kanban worker, or on an
instance without `org-workdir`, it does nothing.
"""
from __future__ import annotations

import json
import logging
import os
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

logger = logging.getLogger(__name__)

STATUSES = ("done", "returned", "reroute")
MAX_REFUSALS = 3
# A Markdown link target: `<...>` (may contain spaces) or a bare target without spaces, then an optional title.
LINK = re.compile(r"\]\(\s*(<[^<>\n]*>|[^)\s]+)(?:\s[^)]*)?\)")
SCHEME = re.compile(r"^[a-z][a-z0-9+.-]*:", re.I)

# The human-facing brief people get instead of the canonical index (org-workflow artifacts.md).
INDEX_NAME = "00-index.md"
BRIEF_NAME = "00-brief.txt"
MARKDOWN_SUFFIXES = (".md", ".markdown")
# Hosts a brief may link to: a reader can open them in a browser (signed in where the repo is private).
# Anything else (a synced-drive URL, localhost, an IP) is written as text, not as a link.
APPROVED_URL_HOSTS = ("github.com", "gitlab.com")
MD_LINK_SYNTAX = re.compile(r"!?\[[^\]\n]*\]\(")                       # [text]( or ![alt](
ANGLE_LINK_SYNTAX = re.compile(r"<\s*(?:[a-z][a-z0-9+.-]*:|/|~/|\.{1,2}/)", re.I)  # <url>, <url|text>, </path>
URI = re.compile(r"\b([a-z][a-z0-9+.-]*)://[^\s<>\"'`]+", re.I)
FILE_URI = re.compile(r"\bfile:/", re.I)
LOCAL_PATH = re.compile(r"(?<![\w:/.~])(?:~/|/)[^\s/]+/")                # an absolute or ~/ path
# The bare local paths the gateway turns into uploads (its extract_local_files), limited to Markdown.
BARE_MD_PATH = re.compile(r"(?<![/:\w.])(?:~/|/)(?:[\w.\-]+/)*[\w.\-]+\.md\b", re.I)
CODE_SPAN = re.compile(r"```.*?```|`[^`\n]+`", re.S)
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
    """Targets of Markdown links in ``text`` that are local paths (no URL scheme)."""
    out = []
    for raw in LINK.findall(text):
        link = (raw[1:-1] if raw.startswith("<") else raw).strip()
        if link and not link.startswith("#") and not SCHEME.match(link):
            out.append(raw)
    return out


def _artifact_paths(args: dict, meta: dict) -> list[str]:
    """Every path the gateway would upload as a file: `artifacts` plus `metadata.artifacts`."""
    out: list[str] = []
    for source in (args.get("artifacts"), meta.get("artifacts")):
        if isinstance(source, str):
            source = [source]
        if isinstance(source, (list, tuple)):
            out += [s.strip() for s in source if isinstance(s, str) and s.strip()]
    return list(dict.fromkeys(out))


def _same_file(a: str | Path, b: str | Path) -> bool:
    return os.path.realpath(os.path.expanduser(str(a))) == os.path.realpath(os.path.expanduser(str(b)))


def unsafe_artifacts(paths: list[str]) -> list[str]:
    """Attachments a person cannot read outside this host: the canonical index, or Markdown with local links."""
    out = []
    for p in paths:
        path = Path(os.path.expanduser(p))
        if path.name == INDEX_NAME:
            out.append(f"{p} is a pyramid index; its links are local paths, which open \"Not Found\" in a chat. "
                       f"Keep it in metadata.pyramid only and attach {BRIEF_NAME} instead")
        elif path.suffix.lower() in MARKDOWN_SUFFIXES and path.is_file():
            try:
                links = local_links(path.read_text(encoding="utf-8", errors="replace"))
            except OSError:
                continue
            if links:
                out.append(f"{p} is Markdown with local links ({', '.join(links[:3])}), which open \"Not Found\" in "
                           f"a chat. Do not attach it; put what a person needs in {BRIEF_NAME}, or attach a PDF")
    return out


def _url_approved(url: str, pr_url: str) -> bool:
    """An https URL a reader can open: the card's own PR/MR, or one on an approved host."""
    try:
        parts = urlsplit(url)
        host = (parts.hostname or "").lower()
    except ValueError:
        return False
    if parts.scheme.lower() != "https":
        return False
    return url.rstrip("/") == pr_url.strip().rstrip("/") or host in APPROVED_URL_HOSTS


def brief_problems(text: str, pr_url: str = "") -> list[str]:
    """Why a plain-text brief is not safe to upload to a chat; empty when it is."""
    found = []
    if not text.strip():
        return [f"{BRIEF_NAME} is empty: write the result and decisions from your L1 summary in plain text"]
    syntax = MD_LINK_SYNTAX.findall(text) + ANGLE_LINK_SYNTAX.findall(text)
    if syntax:
        found.append(f"{BRIEF_NAME} uses link syntax ({', '.join(syntax[:3])}): write plain text; a URL stands "
                     "on its own, and a local path is text on a line labelled \"Local path\"")
    if FILE_URI.search(text):
        found.append(f"{BRIEF_NAME} has a file: URI; write the path as text on a line labelled \"Local path\"")
    bad_urls = []
    for m in URI.finditer(text):
        url = m.group(0).rstrip(".,;:!?)]}'\"")
        if m.group(1).lower() == "file":
            continue  # reported above
        if not _url_approved(url, pr_url):
            bad_urls.append(url)
    if bad_urls:
        found.append(f"{BRIEF_NAME} links to {', '.join(bad_urls[:3])}: a brief may link only to the PR/MR "
                     f"(metadata.pr_url) or an https URL on {', '.join(APPROVED_URL_HOSTS)}. Write any other "
                     "location as text without a scheme, or leave it out")
    unlabelled = []
    for line in URI.sub(" ", text).splitlines():
        m = LOCAL_PATH.search(line)
        if m and "local path" not in line[:m.start()].lower():
            unlabelled.append(line.strip()[:80])
    if unlabelled:
        found.append(f"{BRIEF_NAME} has local paths a reader may take for links; start each such line with "
                     f"\"Local path (on the Hermes host, not a link): \": " + " | ".join(unlabelled[:3]))
    return found


def summary_uploads(summary: str) -> list[str]:
    """Bare local paths of existing Markdown files in ``summary``: the gateway uploads each one."""
    text = CODE_SPAN.sub(lambda m: " " * len(m.group(0)), summary)
    return list(dict.fromkeys(m.group(0) for m in BARE_MD_PATH.finditer(text)
                              if Path(os.path.expanduser(m.group(0))).is_file()))


def delivery_problems(args: dict, meta: dict, brief: Path | None) -> list[str]:
    """What the gateway would deliver to people that they cannot use; ``brief`` is required when given."""
    found = []
    paths = _artifact_paths(args, meta)
    unsafe = unsafe_artifacts(paths)
    if unsafe:
        found.append("artifacts a person cannot read in a chat:\n  " + "\n  ".join(unsafe))
    for field in ("summary", "result"):
        value = args.get(field)
        uploads = summary_uploads(value) if isinstance(value, str) else []
        if uploads:
            found.append(f"{field} names {', '.join(uploads)} as a bare path, so the gateway would upload that "
                         "Markdown file to the chat. Write the path in backticks: Pyramid: `<abs path>/00-index.md`")
    if brief is None:
        return found
    if not any(_same_file(p, brief) for p in paths):
        found.append(f"artifacts must include {brief}: the plain-text brief people get instead of "
                     f"{INDEX_NAME} (org-workflow artifacts.md, \"The brief for people\")")
    elif not brief.is_file():
        found.append(f"{brief} does not exist; write it (plain text) before you complete")
    else:
        try:
            text = brief.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            found.append(f"{brief} cannot be read as UTF-8 text ({exc.__class__.__name__})")
        else:
            found += brief_problems(text, str(meta.get("pr_url") or ""))
    return found


def _returned_hint(reason: str) -> str:
    return (f'Do not change org-workdir and do not write anywhere else. Complete with metadata '
            f'{{"status": "returned", "needs": "{reason}; an operator must fix the org work directory"}}, '
            f'so the profile waiting on you can act.')


def problems(args: dict, task_id: str, work: Path, unlinked: list[str] | None = None) -> list[str]:
    """Everything wrong with a kanban_complete call's handoff; empty when it is fine."""
    found = handoff_problems(args, task_id, work, unlinked)
    meta = args.get("metadata")
    if not isinstance(meta, dict):
        return found
    pyramid = meta.get("pyramid")
    brief = None
    if meta.get("status") == "done" and isinstance(pyramid, str) and pyramid.startswith("/"):
        index = Path(os.path.normpath(pyramid))
        if index.is_file():
            brief = index.parent / BRIEF_NAME
    return found + delivery_problems(args, meta, brief)


def handoff_problems(args: dict, task_id: str, work: Path, unlinked: list[str] | None = None) -> list[str]:
    """What is wrong with the handoff the next profile reads (metadata, pyramid, links)."""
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
    """Block kanban_complete / kanban_block calls that break the workflow. Never raises."""
    if tool_name not in ("kanban_complete", "kanban_block"):
        return None
    try:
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
