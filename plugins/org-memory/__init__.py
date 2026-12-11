"""org-memory: store one memory in the company's Hindsight bank for every Kanban card a profile finishes.

The Hindsight memory provider never stores Kanban worker turns, so card work would otherwise never reach
memory. This plugin runs in each profile's Kanban workers (scripts/install_profiles.sh org-setup
--memory-bank installs it). When a card completes with `metadata.status: "done"`, it sends one item to
the bank: the card title, the profile, the summary, the pyramid path, and the opening of the pyramid's
`00-index.md` and L1 summary files. Hindsight then extracts the facts and consolidates them into
observations shared by every profile that recalls from the bank.

Connection settings come from the Hindsight provider's own config, `$HERMES_HOME/hindsight/config.json`
(`api_url`, `bank_id`, optional `api_key`), with the key falling back to the `HINDSIGHT_API_KEY`
environment variable. The memory's `document_id` is `kanban-card-<card id>`, so a re-run card replaces
its memory instead of adding a second one. Failures are logged and never affect the card.

Client banks. Client data never goes into the company bank. A card whose Kanban tenant starts with
`client-` (for example `client-acme`; child cards inherit the tenant) is client work: its result is
stored in the bank named by the tenant instead of the company bank, tagged `client:<slug>`, so the
whole client's memory can be deleted with that one bank. While such a card runs, this plugin also
refuses `hindsight_retain` and built-in `memory` writes, because the provider and the built-in memory
mirror would put them in the company bank or the profile's own files.
"""
from __future__ import annotations

import json
import logging
import os
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

logger = logging.getLogger(__name__)

CLIENT_PREFIX = "client-"
BANK_CHARS = set("abcdefghijklmnopqrstuvwxyz0123456789-_.")

TIMEOUT = 15            # seconds; the request is asynchronous on the server, so it returns quickly
MAX_CONTENT = 8000      # characters of pyramid text sent with the summary
L1_DIRS = ("01-summary", "01-summaries", "summary")


def _config() -> dict:
    home = os.environ.get("HERMES_HOME", "")
    try:
        return json.loads((Path(home) / "hindsight" / "config.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _secret(name: str) -> str:
    """A credential from the profile's secrets (its .env), falling back to the environment."""
    try:
        from agent.secret_scope import get_secret

        value = get_secret(name, None)
        if value:
            return value
    except Exception:
        pass
    return os.environ.get(name, "")


def pyramid_excerpt(index: Path, limit: int = MAX_CONTENT) -> str:
    """The pyramid's 00-index.md followed by its L1 summary files, cut to *limit* characters."""
    parts = []
    files = [index]
    for name in L1_DIRS:
        folder = index.parent / name
        if folder.is_dir():
            files += sorted(p for p in folder.glob("*.md") if p.is_file())
    for f in files:
        try:
            parts.append(f"--- {f.relative_to(index.parent)} ---\n{f.read_text(encoding='utf-8', errors='replace').strip()}")
        except OSError:
            continue
    text = "\n\n".join(parts)
    return text if len(text) <= limit else text[:limit] + "\n[...]"


def client_bank(tenant: str | None) -> str:
    """The client bank for a Kanban tenant such as `client-acme`, or "" for company work.

    Raises ValueError for a `client-` tenant that is not a usable bank name, so a malformed client
    tenant is never silently treated as company work."""
    tenant = (tenant or "").strip()
    if not tenant.lower().startswith(CLIENT_PREFIX):
        return ""
    slug = tenant[len(CLIENT_PREFIX):]
    if not slug or tenant != tenant.lower() or not set(tenant) <= BANK_CHARS:
        raise ValueError(f"client tenant {tenant!r} is not a valid bank name (use client-<lowercase-slug>)")
    return tenant


def build_item(task_id: str, title: str, assignee: str, summary: str, meta: dict,
               client: str = "") -> dict | None:
    """The retain item for a finished card, or None when the card did not finish its own work."""
    if meta.get("status") != "done" or not summary:
        return None
    pyramid = meta.get("pyramid") if isinstance(meta.get("pyramid"), str) else ""
    tags = [f"profile:{assignee}", f"card:{task_id}", "kind:card-result"]
    if client:
        tags.append(f"client:{client[len(CLIENT_PREFIX):]}")
    root = ""
    if pyramid:
        parts = Path(pyramid).parts
        if len(parts) >= 3 and parts[-2] == task_id:
            root = parts[-3]
            tags.append(f"root:{root}")
    lines = [f"Kanban card {task_id} \"{title}\" was completed by the {assignee} profile"
             + (f" as part of root card {root}" if root and root != task_id else "") + ".",
             f"Result: {summary}"]
    if pyramid:
        lines.append(f"Full write-up: {pyramid}")
        index = Path(pyramid)
        if index.is_file():
            lines += ["", pyramid_excerpt(index)]
    return {
        "content": "\n".join(lines),
        "context": f"result of a Kanban card completed by the {assignee} profile",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "document_id": f"kanban-card-{task_id}",
        "tags": tags,
        "metadata": {"source": "org-memory", "card": task_id, "profile": assignee,
                     **({"pyramid": pyramid} if pyramid else {}), **({"client": client} if client else {})},
    }


def _card(task_id: str, board: str) -> tuple[str, str, dict, str]:
    """(title, latest run summary, latest run metadata, tenant) of a card, read from the board."""
    from hermes_cli import kanban_db as kb
    from hermes_cli.kanban_db_connect import connect_closing

    with connect_closing(board=board or None) as conn:
        task = kb.get_task(conn, task_id)
        run = kb.latest_run(conn, task_id)
    meta = getattr(run, "metadata", None) if run else None
    if isinstance(meta, str):
        try:
            meta = json.loads(meta)
        except ValueError:
            meta = {}
    summary = (getattr(run, "summary", "") if run else "") or ""
    return (getattr(task, "title", "") or "", summary, meta if isinstance(meta, dict) else {},
            getattr(task, "tenant", "") or "")


def send(item: dict, cfg: dict, bank: str = "") -> None:
    """Store *item* in *bank*, or in the company bank from the provider config when *bank* is empty."""
    url = (cfg.get("api_url") or os.environ.get("HINDSIGHT_API_URL") or "").rstrip("/")
    bank = bank or os.environ.get("HINDSIGHT_BANK_ID") or cfg.get("bank_id") or ""
    if not url or not bank:
        logger.warning("org-memory: no api_url or bank_id in hindsight/config.json; nothing stored")
        return
    key = cfg.get("api_key") or _secret("HINDSIGHT_API_KEY")
    req = urllib.request.Request(
        f"{url}/v1/default/banks/{urllib.parse.quote(bank, safe='')}/memories",
        data=json.dumps({"items": [item], "async": True}).encode(),
        headers={"Content-Type": "application/json", **({"Authorization": f"Bearer {key}"} if key else {})},
        method="POST")
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        resp.read()
    logger.info("org-memory: stored %s in bank %s", item["document_id"], bank)


def on_task_completed(task_id: str = "", board: str = "", assignee: str = "", summary: str = "", **kwargs) -> None:
    """Store the finished card in the company bank, or a client card in its client bank. Never raises."""
    try:
        cfg = _config()
        if not cfg:
            return
        title, run_summary, meta, tenant = _card(task_id, board)
        client = client_bank(tenant)  # raises on a malformed client tenant: store nothing
        summary = summary or run_summary
        item = build_item(task_id, title, assignee or kwargs.get("profile_name", ""), summary, meta, client)
        if item:
            send(item, cfg, client)
    except urllib.error.HTTPError as e:
        logger.warning("org-memory: Hindsight refused %s: HTTP %s", task_id, e.code)
    except Exception:
        logger.exception("org-memory: could not store %s", task_id)


def on_pre_tool_call(tool_name: str = "", args: dict | None = None, **kwargs):
    """On a client card, refuse memory writes that would land outside the client bank."""
    tenant = os.environ.get("HERMES_TENANT", "")
    if not tenant.strip().lower().startswith(CLIENT_PREFIX):
        return None
    if tool_name == "hindsight_retain" or (
            tool_name == "memory" and str((args or {}).get("action", "")).lower() in ("add", "replace")):
        return {"action": "block", "message": (
            f"{tool_name} was refused: this card is client work (tenant {tenant}), and client data never "
            "goes into the company memory bank or your profile's memory files. Put what must be kept in "
            "your card's write-up; when the card finishes, its result is stored in the client's own bank.")}
    return None


def register(ctx) -> None:
    ctx.register_hook("kanban_task_completed", on_task_completed)
    ctx.register_hook("pre_tool_call", on_pre_tool_call)
