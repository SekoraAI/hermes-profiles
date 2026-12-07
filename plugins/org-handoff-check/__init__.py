"""org-handoff-check: refuse a Kanban handoff that the next profile cannot use.

Runs in each profile's Kanban workers (scripts/install_profiles.sh org-setup installs it in every
profile). Before `kanban_complete` runs, it checks the handoff the org-workflow skill asks for:

- `metadata` is an object with `status` ("done", "returned" or "reroute");
- `metadata.pyramid` (required for "done") is `<work dir>/<root card id>/<this card id>/00-index.md`,
  where the work dir is the path in `$HERMES_HOME/org-workdir`, and the file exists;
- every local Markdown link in that pyramid's .md files resolves;
- `summary` does not contain the text of other tool arguments (a malformed call).

On a problem it blocks the call; the block message becomes the tool result, so the model fixes
the problem and calls `kanban_complete` again. The card is not changed. After MAX_REFUSALS
refusals in one worker it lets the call through, so a card can never get stuck on this check.
Outside a Kanban worker, or on an instance without `org-workdir`, it does nothing.
"""
from __future__ import annotations

import logging
import os
import re
from pathlib import Path

logger = logging.getLogger(__name__)

STATUSES = ("done", "returned", "reroute")
MAX_REFUSALS = 3
LINK = re.compile(r"\]\(([^)\s]+)(?:\s[^)]*)?\)")
_refusals: dict[str, int] = {}


def _work_dir() -> Path | None:
    home = os.environ.get("HERMES_HOME")
    if not home:
        return None
    try:
        text = (Path(home) / "org-workdir").read_text(encoding="utf-8").strip()
    except OSError:
        return None
    return Path(text) if text.startswith("/") else None


def broken_links(pyramid_dir: Path) -> list[str]:
    """Local Markdown links in the pyramid's .md files that do not resolve."""
    out = []
    for md in sorted(pyramid_dir.rglob("*.md")):
        try:
            text = md.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for raw in LINK.findall(text):
            link = raw.strip("<>").split("#", 1)[0]
            if not link or re.match(r"^[a-z][a-z0-9+.-]*:", link, re.I):
                continue
            target = Path(link) if link.startswith("/") else md.parent / link
            if not target.exists():
                out.append(f"{md.relative_to(pyramid_dir)}: ({raw}) points to {os.path.normpath(target)}, which does not exist")
    return out


def problems(args: dict, task_id: str, work: Path) -> list[str]:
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
    if path.name != "00-index.md" or path.parent.name != task_id or path.parent.parent.parent != work:
        found.append(f"metadata.pyramid is {pyramid}; it must be {expected}, with your own card id "
                     f"({task_id}) as the directory name. Move the pyramid there (mv) and fix its links.")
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


def on_pre_tool_call(tool_name: str = "", args: dict | None = None, **kwargs):
    """Block kanban_complete until the handoff is usable. Never raises."""
    if tool_name != "kanban_complete":
        return None
    try:
        task_id = os.environ.get("HERMES_KANBAN_TASK", "")
        work = _work_dir()
        if not task_id or work is None:
            return None
        found = problems(args or {}, task_id, work)
        if not found:
            return None
        count = _refusals.get(task_id, 0) + 1
        _refusals[task_id] = count
        if count > MAX_REFUSALS:
            logger.warning("org-handoff-check: letting %s complete after %d refusals: %s", task_id, count - 1, found)
            return None
        logger.info("org-handoff-check: refused kanban_complete for %s (%d/%d)", task_id, count, MAX_REFUSALS)
        return {
            "action": "block",
            "message": ("kanban_complete was refused by the org-workflow handoff check; your card is unchanged "
                        "and still yours. Fix the following, then call kanban_complete again:\n- "
                        + "\n- ".join(found)),
        }
    except Exception:  # a broken check must never stop a card from completing
        logger.exception("org-handoff-check: check failed; letting kanban_complete through")
        return None


def register(ctx) -> None:
    ctx.register_hook("pre_tool_call", on_pre_tool_call)
