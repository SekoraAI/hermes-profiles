"""org-human-channels: put the people who run Hermes on the cards that need them, and only there.

When the dispatcher claims a Kanban card, this plugin does two independent things, each in its
own error guard, before the worker starts:

1. **Assignee channels.** It looks for `human-channels.txt` in the assignee profile's directory
   (scripts/install_profiles.sh writes one for the CEO). For each chat listed there it adds a
   Kanban notify subscription to the card. The gateway notifier then sends that chat the card's
   block (for example a `needs_input` question) and its completion.

2. **Thread scope.** A Slack thread is for the cards its goal needs. Cards reach a thread they do
   not serve because subscriptions are copied, never removed: a card created from a chat session
   is subscribed to it, and a card created by a worker, or linked under a parent, inherits the
   creator's or parent's subscriptions. A worker cannot remove one (the board CLI fences it).
   So at claim time, a card whose body has no line starting `Thread goal:` or
   `Serves thread goal:` (any case, optionally after Markdown heading marks) has its Slack
   thread subscriptions moved to the decisions channel: every Slack channel-level chat in the
   CEO profile's `human-channels.txt`. The channel subscriptions are added and read back first;
   only when every one is confirmed are the thread subscriptions removed. If no valid channel
   is found, or an add fails, the thread subscriptions stay as they were (a log line says why),
   so a card is never left with nowhere to report. DMs, channel-level subscriptions, other
   platforms and the threads listed in the assignee's own `human-channels.txt` are not touched.

   Limits: this runs once per claim. A card that was already running when the plugin was
   installed keeps its subscriptions until it is claimed again, and a subscription added to a
   card after its claim is not seen by this hook. Both need separate handling.

Why a plugin: a Kanban worker cannot change the board through the `hermes kanban` CLI, and a
subscription added after an event never delivers that event. The claim hook runs in the
dispatcher right after the claim commits, before the worker exists, so neither problem applies.
It runs inside the dispatch tick, so it must stay fast and must never raise.

human-channels.txt, one chat per line (blank lines and # comments ignored):

    <platform> <chat id> [<thread id>|-] [dm|group|channel|thread]
"""
from __future__ import annotations

import logging
import re
from pathlib import Path

logger = logging.getLogger(__name__)

CHANNELS_FILE = "human-channels.txt"
CHAT_TYPES = {"dm", "group", "channel", "thread"}

# Thread scope. The profile whose human-channels.txt names the decisions channel (the org's entry
# profile, ORG_ENTRY in scripts/install_profiles.sh), the platforms whose thread subscriptions are
# scoped, and the chat types that count as a channel-level destination.
DECISIONS_PROFILE = "ceo"
SCOPED_PLATFORMS = frozenset({"slack"})
CHANNEL_CHAT_TYPES = frozenset({"channel", "group"})
# A Slack conversation id: upper-case letters and digits. DM ids start with "D" and never qualify.
_SLACK_CHANNEL_ID = re.compile(r"^[A-CE-Z0-9][A-Z0-9]+$")
# A line that starts the card's thread-goal mark, optionally after Markdown heading marks.
THREAD_GOAL_MARK = re.compile(
    r"^[ \t]*(?:#{1,6}[ \t]*)?(?:serves[ \t]+)?thread[ \t]+goal[ \t]*:",
    re.IGNORECASE | re.MULTILINE,
)


def parse_channels(text: str) -> list[dict]:
    """Parse human-channels.txt into notify-subscription arguments; skip malformed lines."""
    out = []
    for raw in text.splitlines():
        parts = raw.split()
        if not parts or parts[0].startswith("#"):
            continue
        if len(parts) < 2:
            logger.warning("org-human-channels: skipping line without a chat id: %r", raw)
            continue
        sub = {"platform": parts[0], "chat_id": parts[1]}
        if len(parts) > 2 and parts[2] != "-":
            sub["thread_id"] = parts[2]
        if len(parts) > 3:
            if parts[3] in CHAT_TYPES:
                sub["chat_type"] = parts[3]
            else:
                logger.warning("org-human-channels: unknown chat type %r ignored", parts[3])
        out.append(sub)
    return out


def _profile_dir(profile: str):
    """The profile's directory, or None when there is no such profile."""
    from hermes_cli.profiles import get_profile_dir, profile_exists

    if not profile or not profile_exists(profile):
        return None
    return Path(get_profile_dir(profile))


def _channels_for(profile: str) -> list[dict]:
    directory = _profile_dir(profile)
    if directory is None:
        return []
    path = directory / CHANNELS_FILE
    if not path.is_file():
        return []
    return parse_channels(path.read_text(encoding="utf-8"))


def _has_own_platform(profile: str, platform: str) -> bool:
    """True when the profile's own config.yaml enables this platform (it runs its own bot)."""
    try:
        import yaml

        directory = _profile_dir(profile)
        if directory is None:
            return False
        cfg = yaml.safe_load((directory / "config.yaml").read_text(encoding="utf-8")) or {}
        entry = (cfg.get("platforms") or {}).get(platform)
        return isinstance(entry, dict) and entry.get("enabled") is True
    except Exception:
        return False


def _owner(profile: str, platform: str) -> dict:
    # An unowned subscription is delivered by the primary adapter of the gateway. A profile with
    # its own bot for the platform (platforms.<name>.enabled in its own config.yaml, multiplexed
    # gateway) has no primary adapter behind it: the notifier drops such a subscription
    # silently, so it must name its owner.
    return {"notifier_profile": profile} if _has_own_platform(profile, platform) else {}


def _open_board(board: str):
    from hermes_cli.kanban_db_connect import connect_closing

    return connect_closing(board=board or None)


def _key(platform, chat_id, thread_id) -> tuple:
    return (str(platform or "").lower(), str(chat_id or ""), str(thread_id or ""))


def _label(sub: dict) -> str:
    return "/".join(str(sub[k]) for k in ("platform", "chat_id", "thread_id") if sub.get(k))


def has_thread_goal_mark(body) -> bool:
    """True when a line of the card body starts with `Thread goal:` or `Serves thread goal:`."""
    return bool(body) and THREAD_GOAL_MARK.search(str(body)) is not None


def decision_destinations() -> list[dict]:
    """Every valid Slack channel-level chat in the decisions profile's human-channels.txt."""
    out = []
    for sub in _channels_for(DECISIONS_PROFILE):
        platform = sub["platform"].lower()
        reason = None
        if platform not in SCOPED_PLATFORMS:
            reason = "not a scoped platform"
        elif sub.get("thread_id"):
            reason = "a thread, not a channel"
        elif sub.get("chat_type") not in CHANNEL_CHAT_TYPES:
            reason = "chat type is not channel or group"
        elif not _SLACK_CHANNEL_ID.match(sub["chat_id"]):
            reason = "not a Slack channel id"
        if reason:
            logger.info("org-human-channels: decisions destination %s skipped: %s", _label(sub), reason)
            continue
        dest = {"platform": platform, "chat_id": sub["chat_id"], "chat_type": sub["chat_type"]}
        dest.update(_owner(DECISIONS_PROFILE, platform))
        out.append(dest)
    return out


def _subscribe_assignee_channels(task_id: str, assignee: str, board: str) -> None:
    """Subscribe the assignee's human channels to the card it just claimed."""
    try:
        channels = _channels_for(assignee)
        if not channels:
            return
        from hermes_cli.kanban_db_notify import add_notify_sub

        with _open_board(board) as conn:
            for sub in channels:
                add_notify_sub(conn, task_id=task_id, delivery_mode="notify",
                               **_owner(assignee, sub["platform"]), **sub)
        logger.info("org-human-channels: %d channel(s) subscribed to %s (%s)", len(channels), task_id, assignee)
    except Exception:  # never break dispatch over a notification
        logger.exception("org-human-channels: could not subscribe channels to %s", task_id)


def scope_thread_subscriptions(conn, task_id: str, assignee: str = "") -> str:
    """Move an unmarked card's Slack thread subscriptions to the decisions channel.

    Returns what it did, for the log and the tests: "none" (no thread subscription to scope),
    "marked" (the card serves its thread), "no-destination" or "add-failed" (left as it was),
    "moved".
    """
    from hermes_cli.kanban_db_notify import add_notify_sub, list_notify_subs, remove_notify_sub

    rows = list_notify_subs(conn, task_id)
    threads = [r for r in rows if str(r.get("platform") or "").lower() in SCOPED_PLATFORMS and r.get("thread_id")]
    if threads and assignee:
        # A thread the operator listed for the assignee is wanted on every card it claims.
        own = {_key(c["platform"], c["chat_id"], c.get("thread_id")) for c in _channels_for(assignee)}
        threads = [r for r in threads if _key(r["platform"], r["chat_id"], r["thread_id"]) not in own]
    if not threads:
        return "none"
    row = conn.execute("SELECT body FROM tasks WHERE id = ?", (task_id,)).fetchone()
    if row is not None and has_thread_goal_mark(row[0]):
        return "marked"
    label = ", ".join(_label(r) for r in threads)

    destinations = decision_destinations()
    if not destinations:
        logger.warning("org-human-channels: %s has no thread-goal mark, but no decisions channel was found; "
                       "thread subscription(s) left in place: %s", task_id, label)
        return "no-destination"

    existing = {_key(r["platform"], r["chat_id"], r.get("thread_id")) for r in rows}
    for dest in destinations:
        if _key(dest["platform"], dest["chat_id"], "") in existing:
            continue  # already subscribed: leave that row exactly as it is
        try:
            add_notify_sub(conn, task_id=task_id, delivery_mode="notify", **dest)
        except Exception:
            logger.exception("org-human-channels: could not subscribe %s to %s", _label(dest), task_id)
    # Read back: remove nothing unless every destination is really there.
    now = {_key(r["platform"], r["chat_id"], r.get("thread_id")) for r in list_notify_subs(conn, task_id)}
    missing = [d for d in destinations if _key(d["platform"], d["chat_id"], "") not in now]
    if missing:
        logger.warning("org-human-channels: %s: decisions channel subscription missing after add (%s); "
                       "thread subscription(s) left in place: %s",
                       task_id, ", ".join(_label(d) for d in missing), label)
        return "add-failed"

    removed = []
    for r in threads:
        try:
            if remove_notify_sub(conn, task_id=task_id, platform=r["platform"],
                                 chat_id=r["chat_id"], thread_id=r["thread_id"]):
                removed.append(_label(r))
        except Exception:
            logger.exception("org-human-channels: could not remove %s from %s", _label(r), task_id)
    logger.info("org-human-channels: %s has no thread-goal mark: removed thread subscription(s) %s; "
                "subscribed to decisions channel(s) %s", task_id, ", ".join(removed) or "(none)",
                ", ".join(_label(d) for d in destinations))
    return "moved"


def _scope_threads(task_id: str, assignee: str, board: str) -> None:
    try:
        with _open_board(board) as conn:
            scope_thread_subscriptions(conn, task_id, assignee)
    except Exception:  # never break dispatch over a notification
        logger.exception("org-human-channels: could not check the thread scope of %s", task_id)


def on_task_claimed(task_id: str = "", assignee: str = "", board: str = "", **kwargs) -> None:
    """Subscribe the assignee's human channels, then scope Slack thread subscriptions. Fast; never raises."""
    if not task_id:
        return
    _subscribe_assignee_channels(task_id, assignee or "", board or "")
    _scope_threads(task_id, assignee or "", board or "")


def register(ctx) -> None:
    ctx.register_hook("kanban_task_claimed", on_task_claimed)
