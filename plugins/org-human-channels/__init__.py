"""org-human-channels: put the people who run Hermes on the cards that need them.

When the dispatcher claims a Kanban card, this plugin looks for `human-channels.txt` in the
assignee profile's directory (scripts/install_profiles.sh writes one for the CEO). For each
chat listed there it adds a Kanban notify subscription to the card, before the worker starts.
The gateway notifier then sends that chat the card's block (for example a `needs_input`
question) and its completion.

Why a plugin: a Kanban worker cannot change the board through the `hermes kanban` CLI, and a
subscription added after an event never delivers that event. The claim hook runs in the
dispatcher right after the claim commits, before the worker exists, so neither problem applies.

human-channels.txt, one chat per line (blank lines and # comments ignored):

    <platform> <chat id> [<thread id>|-] [dm|group|channel|thread]
"""
from __future__ import annotations

import logging
from pathlib import Path

logger = logging.getLogger(__name__)

CHANNELS_FILE = "human-channels.txt"
CHAT_TYPES = {"dm", "group", "channel", "thread"}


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


def _channels_for(profile: str) -> list[dict]:
    from hermes_cli.profiles import get_profile_dir, profile_exists

    if not profile or not profile_exists(profile):
        return []
    path = Path(get_profile_dir(profile)) / CHANNELS_FILE
    if not path.is_file():
        return []
    return parse_channels(path.read_text(encoding="utf-8"))


def _has_own_platform(profile: str, platform: str) -> bool:
    """True when the profile's own config.yaml enables this platform (it runs its own bot)."""
    try:
        import yaml
        from hermes_cli.profiles import get_profile_dir

        cfg = yaml.safe_load((Path(get_profile_dir(profile)) / "config.yaml").read_text(encoding="utf-8")) or {}
        entry = (cfg.get("platforms") or {}).get(platform)
        return isinstance(entry, dict) and entry.get("enabled") is True
    except Exception:
        return False


def on_task_claimed(task_id: str = "", assignee: str = "", board: str = "", **kwargs) -> None:
    """Subscribe the assignee's human channels to the card it just claimed. Must stay fast."""
    try:
        channels = _channels_for(assignee)
        if not channels:
            return
        from hermes_cli.kanban_db_connect import connect_closing
        from hermes_cli.kanban_db_notify import add_notify_sub

        with connect_closing(board=board or None) as conn:
            for sub in channels:
                # An unowned subscription is delivered by the primary adapter of the gateway. A
                # profile with its own bot for the platform (platforms.<name>.enabled in its own
                # config.yaml, multiplexed gateway) has no primary adapter behind it: the
                # notifier drops such a subscription silently, so it must name its owner.
                owner = {"notifier_profile": assignee} if _has_own_platform(assignee, sub["platform"]) else {}
                add_notify_sub(conn, task_id=task_id, delivery_mode="notify", **owner, **sub)
        logger.info("org-human-channels: %d channel(s) subscribed to %s (%s)", len(channels), task_id, assignee)
    except Exception:  # never break dispatch over a notification
        logger.exception("org-human-channels: could not subscribe channels to %s", task_id)


def register(ctx) -> None:
    ctx.register_hook("kanban_task_claimed", on_task_claimed)
