#!/usr/bin/env python3
"""Thread-scope audit: which cards subscribed to a chat thread do not serve that thread's goal?

Read-only. Board access is `hermes kanban notify-list --json` and `hermes kanban show <id> --json`, nothing else.
Rule and marks: skills/org-workflow/references/chat-entry.md, "Thread scope".

Marks, read from the FIRST non-empty line of a card body (optional markdown heading marks allowed):
  Thread goal: <line>          on the thread's root card
  Serves thread goal: <line>   on a card the thread's goal needs

Every card subscribed to an in-scope Slack thread is classified:
  SERVES  a root card; an ancestor of a root (parent links); or a card with the Serves mark
  OFF     anything else. An OPEN off-goal card (status not done or archived) is a finding.
          A DELIVERED off-goal card (done or archived) is reported as history only: its messages
          were already delivered and nothing further can be recalled.

Roots: every card carrying the Thread goal mark, plus the card given with --root or --root-for. A given
root that carries no mark is labelled "(given, not marked)". Two distinct roots in one thread is a finding.

Scope: a thread is in scope when at least one of its subscriptions was created on or after --since
(default: the rule date, 2026-12-20 00:00 at UTC-05:00). A card subscribed twice to the same thread counts
with its latest subscription. Older-only threads are not checked, because the rule is not retroactive.
--thread checks one thread regardless of its date.

Client cards: a card whose tenant starts with "client-", and every card linked to one through parent links
or through child links, is excluded before anything is reported. The output carries no id, status, thread,
title or error text for it, only the number of cards excluded. A card whose tenant or links cannot be read
is not reported either; the run then exits 2.

Findings (exit 1): an open OFF card; an in-scope thread with no root; an in-scope thread with two roots.
Exit 2: the board could not be read completely (hermes missing or not executable, timeout, non-zero exit,
unknown card, malformed or unexpected output (including a line that starts with '[' or '{' and does not
decode, and a NaN or infinite timestamp), a card whose tenant or links cannot be read, or --thread
matched nothing). An incomplete read is never reported clean. Error lines are fixed text: the operation and
its exit status. Nothing the CLI printed is relayed, on stdout or on stderr.
Exit 0: every in-scope thread has one root and no open OFF card.

FLOW METRICS (printed on every run; the weekly review cites them):
  Lead, marks at creation:  marked_share = cards with a Thread goal or Serves mark
                                           / cards subscribed in in-scope threads.
                            Target: 100 %. Caveat: a card that is claimed without a mark loses its
                            thread subscription at claim, so this share can rise without any better
                            writing.
  Lag, leakage after the fact: open_off_per_thread = open OFF cards / in-scope threads.
                            Target: 0. Counts only cards still subscribed and still open.
  Delivered OFF is shown beside it and is never counted against the target.
  Not measured here: cards created from a thread that were never subscribed (the board does not record
  creation origin) and marks written falsely. See the runbook's "what the board cannot tell".

Usage:
  thread_scope_audit.py --all-threads                      weekly check: every in-scope thread
  thread_scope_audit.py --thread <thread id> --root <root card id>   one thread, known root
  add --titles to print card titles, in text and JSON (not for the weekly result: it quotes no card text)
  add --json for machine-readable output
"""
import argparse
import concurrent.futures as cf
import functools
import json
import math
import os
import re
import subprocess
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone

RULE_DATE = "2026-12-20"
UTC_MINUS_5 = timezone(timedelta(hours=-5))  # owner's local time in December (EST)
SLACK = "slack"
DELIVERED = {"done", "archived"}
CLIENT_PREFIX = "client-"
MARK_ROOT = re.compile(r"^(?:#+\s*)?Thread goal:\s*\S", re.I)
MARK_SERVES = re.compile(r"^(?:#+\s*)?Serves thread goal:\s*\S", re.I)


class BoardError(Exception):
    """The board could not be read for this call. The run then cannot be clean.

    The message is always fixed text written here (operation, exit status), never CLI output or card data.
    """


def parse_json(text, what):
    """Return the JSON value that starts at the beginning of a line and is the rest of the output.

    `hermes` prints warnings (for example an update notice) before the JSON, so the first '[' or '{'
    anywhere in the text is not reliable. A JSON value always starts a line in this CLI's output and
    nothing follows it: output with anything after the first value (text, a second value) is rejected,
    not trimmed. A line that starts with '[' or '{' but does not decode is rejected too, never skipped,
    and so are the non-standard constants NaN, Infinity and -Infinity.
    """
    def no_constant(_name):  # NaN, Infinity, -Infinity are not JSON numbers: reject, never compare them
        raise BoardError(f"{what}: non-standard number in the output")

    dec = json.JSONDecoder(parse_constant=no_constant)
    pos = 0
    for line in text.splitlines(keepends=True):
        if line[:1] in ("[", "{"):
            try:
                obj, end = dec.raw_decode(text, pos)
            except json.JSONDecodeError:
                raise BoardError(f"{what}: malformed JSON in the output") from None
            if text[end:].strip():
                raise BoardError(f"{what}: unexpected output after the JSON value")
            return obj
        pos += len(line)
    raise BoardError(f"{what}: no JSON value in the output")


def hermes_cmd(binary, *args, timeout=120):
    what = "hermes kanban " + args[0]  # the operation only: no card id, no binary path
    try:
        p = subprocess.run([binary, "kanban", *args], capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise BoardError(f"{what}: timed out after {timeout}s") from None
    except OSError:  # missing, not executable, or any other failure to start it
        raise BoardError(f"{what}: the hermes command could not be run") from None
    if p.returncode != 0:
        raise BoardError(f"{what}: exit {p.returncode}")
    return parse_json(p.stdout, what)


def _str(v):
    return isinstance(v, str) and bool(v)


def _num(v):
    """A number the audit can compare: an int, or a finite float (not NaN, not infinite)."""
    return (isinstance(v, int) and not isinstance(v, bool)) or (isinstance(v, float) and math.isfinite(v))


def _opt_str(v):
    return v is None or isinstance(v, str)


def check_subs(rows):
    """notify-list must be a list of subscription objects with the fields the audit reads."""
    bad = BoardError("hermes kanban notify-list: unexpected output shape")
    if not isinstance(rows, list):
        raise bad
    for r in rows:
        if not isinstance(r, dict):
            raise bad
        if not _str(r.get("task_id")) or not isinstance(r.get("platform"), str) or not _num(r.get("created_at")):
            raise bad
        if "chat_id" not in r or "thread_id" not in r or not _opt_str(r["chat_id"]) or not _opt_str(r["thread_id"]):
            raise bad
        if r["platform"] == SLACK and r["thread_id"] and not _str(r["chat_id"]):
            raise bad
    return rows


def check_show(obj, tid):
    """show must be the card asked for, with status, tenant and both link lists readable."""
    bad = BoardError("hermes kanban show: unexpected output shape")
    if not isinstance(obj, dict) or not isinstance(obj.get("task"), dict):
        raise bad
    t = obj["task"]
    if t.get("id") != tid or not _str(t.get("status")):
        raise bad
    if "tenant" not in t or not _opt_str(t["tenant"]):  # tenant unreadable: fail closed
        raise bad
    if not _opt_str(t.get("title")) or not _opt_str(t.get("body")):
        raise bad
    for k in ("parents", "children"):
        v = obj.get(k)
        if not isinstance(v, list) or not all(_str(x) for x in v):
            raise bad
    return obj


def first_line(body):
    for line in (body or "").splitlines():
        if line.strip():
            return line.strip()
    return ""


class Board:
    """Caches validated `show` results. A failed show is cached too, so it is never guessed."""

    def __init__(self, fetch, workers):
        self.fetch = fetch
        self.workers = max(1, workers)
        self.cache = {}

    def _try(self, tid):
        try:
            return check_show(self.fetch("show", tid, "--json"), tid)
        except BoardError as e:
            return e

    def load(self, tids):
        todo = [t for t in dict.fromkeys(tids) if t not in self.cache]
        if not todo:
            return
        with cf.ThreadPoolExecutor(max_workers=self.workers) as pool:
            for t, res in zip(todo, pool.map(self._try, todo)):
                self.cache[t] = res

    def get(self, tid):
        if tid not in self.cache:
            self.cache[tid] = self._try(tid)
        v = self.cache[tid]
        if isinstance(v, BoardError):
            raise v
        return v


def is_client(show):
    tenant = show["task"]["tenant"]
    return isinstance(tenant, str) and tenant.strip().lower().startswith(CLIENT_PREFIX)


def client_linked(board, tid):
    """True when the card is a client card or reaches one through parent links or through child links.

    Each direction is followed on its own (parents of parents, children of children), so the walk stays
    inside the card's own tree. Raises BoardError when any card on the way cannot be read: the caller then
    treats the card as not checked and never reports it.
    """
    if is_client(board.get(tid)):
        return True
    for key in ("parents", "children"):
        seen, frontier = {tid}, [tid]
        while frontier:
            nxt = []
            for t in frontier:
                for n in board.get(t)[key]:
                    if n not in seen:
                        seen.add(n)
                        nxt.append(n)
            board.load(nxt)
            for n in nxt:
                if is_client(board.get(n)):
                    return True
            frontier = nxt
    return False


def ancestors(board, roots):
    seen, stack = set(), list(roots)
    while stack:
        t = stack.pop()
        for p in board.get(t)["parents"]:
            if p not in seen:
                seen.add(p)
                stack.append(p)
    return seen


def audit_thread(board, key, tids, forced_root=None, titles=False):
    """Classify the cards of one thread. Every card passed in has already been read and is not a client card."""
    chat, thread = key
    res = {"chat": chat, "thread": thread, "cards": [], "roots": [], "root_given": None, "findings": [],
           "errors": [], "marked": 0, "open_off": 0, "delivered_off": 0, "parent_only": 0}
    tasks = {t: board.get(t) for t in tids}

    marked_root = {t for t, s in tasks.items() if MARK_ROOT.match(first_line(s["task"].get("body")))}
    marked_serves = {t for t, s in tasks.items() if MARK_SERVES.match(first_line(s["task"].get("body")))}
    roots = sorted(marked_root | ({forced_root} if forced_root else set()))
    res["roots"] = roots
    if forced_root and forced_root not in marked_root:
        res["root_given"] = forced_root  # labelled "(given, not marked)"
    if not roots:
        res["findings"].append("no root card: no card in the thread carries the Thread goal mark")
    if len(roots) > 1:
        res["findings"].append(f"two root cards: {', '.join(roots)}")

    serves_via = {r: "root" for r in roots}
    if roots:
        try:
            for t in ancestors(board, roots):
                serves_via.setdefault(t, "parent of the root")
        except BoardError:
            res["errors"].append("hermes kanban show: the parent links of a root could not all be read")
    for t in marked_serves:
        serves_via.setdefault(t, "Serves mark")

    for t in sorted(tids):
        tk = tasks[t]["task"]
        marked = t in marked_root or t in marked_serves
        res["marked"] += marked
        if t in serves_via and not marked and serves_via[t] == "parent of the root":
            res["parent_only"] += 1  # Watch item: a served card with no mark of its own
        state = "delivered" if tk["status"] in DELIVERED else "open"
        verdict = "ok" if t in serves_via else "OFF"
        if verdict == "OFF":
            if state == "open":
                res["open_off"] += 1
                res["findings"].append(f"open off-goal card {t}")
            else:
                res["delivered_off"] += 1
        c = {"id": t, "status": tk["status"], "state": state, "verdict": verdict, "reason": serves_via.get(t, "")}
        if titles:
            c["title"] = tk.get("title") or ""
        res["cards"].append(c)
    return res


def parse_since(text):
    try:
        if len(text) == 10:
            d = datetime.strptime(text, "%Y-%m-%d").replace(tzinfo=UTC_MINUS_5)
        else:
            d = datetime.fromisoformat(text)
            if d.tzinfo is None:
                d = d.replace(tzinfo=UTC_MINUS_5)
    except ValueError:
        raise SystemExit(f"--since: not a date: {text}")
    return d.timestamp()


def classify(board, tids):
    """Split cards into (company, client-linked count, unreadable count). Only company cards are reported."""
    board.load(tids)
    company, excluded, unreadable = set(), 0, 0
    for t in tids:
        try:
            if client_linked(board, t):
                excluded += 1
            else:
                company.add(t)
        except BoardError:
            unreadable += 1
    return company, excluded, unreadable


def main(argv=None, fetch=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--thread", help="Slack thread id (message timestamp)")
    ap.add_argument("--chat", help="Slack channel id, to disambiguate --thread")
    ap.add_argument("--root", help="root card id (with --thread only)")
    ap.add_argument("--all-threads", action="store_true")
    ap.add_argument("--root-for", action="append", default=[], metavar="THREAD=CARD",
                    help="root card for a thread whose root predates the Thread goal mark (repeatable, "
                         "with --all-threads). Named in the result as 'given', so it is not hidden.")
    ap.add_argument("--since", default=RULE_DATE, help="scope cut-off, YYYY-MM-DD (default: rule date)")
    ap.add_argument("--titles", action="store_true", help="include card titles (text and JSON)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--hermes", default=os.environ.get("HERMES_BIN", "hermes"))
    a = ap.parse_args(argv)
    if bool(a.thread) == a.all_threads:
        ap.error("give exactly one of --thread or --all-threads")
    if a.root and not a.thread:
        ap.error("--root needs --thread (one root per thread)")
    if a.chat and not a.thread:
        ap.error("--chat needs --thread")
    if a.root_for and not a.all_threads:
        ap.error("--root-for needs --all-threads (with --thread, use --root)")
    root_for = {}
    for item in a.root_for:
        if "=" not in item or not all(item.partition("=")[::2]):
            ap.error(f"--root-for expects THREAD=CARD, got {item!r}")
        th, _, card_id = item.partition("=")
        root_for[th.strip()] = card_id.strip()
    since = parse_since(a.since)
    fetch = fetch or functools.partial(hermes_cmd, vars(a)["hermes"])

    report = {"since": a.since, "threads": [], "out_of_scope_threads": 0, "excluded_client_cards": 0,
              "unreadable_cards": 0, "errors": [], "board": None}
    try:
        subs = check_subs(fetch("notify-list", "--json"))
    except BoardError as e:
        report["errors"].append(str(e))
        return emit(report, a, 2)

    by = defaultdict(dict)  # (chat, thread) -> {card: latest subscription created_at}
    for s in subs:
        if s["platform"] != SLACK or not s["thread_id"]:
            continue
        if a.thread and s["thread_id"] != a.thread:
            continue
        if a.chat and s["chat_id"] != a.chat:
            continue
        cards = by[(s["chat_id"], s["thread_id"])]
        cards[s["task_id"]] = max(cards.get(s["task_id"], s["created_at"]), s["created_at"])

    def in_scope(cards):
        return bool(cards) and (bool(a.thread) or any(ts >= since for ts in cards.values()))

    candidates = {}
    for key, cards in by.items():
        if in_scope(cards):
            candidates[key] = cards
        else:
            report["out_of_scope_threads"] += 1

    # Client boundary, before anything is reported: read every candidate card and every given root.
    board = Board(fetch, a.workers)
    forced_for = {key: (a.root or root_for.get(key[1])) for key in candidates}
    every = sorted({t for cards in candidates.values() for t in cards} | {r for r in forced_for.values() if r})
    company, excluded, unreadable = classify(board, every)
    report["excluded_client_cards"] = excluded
    report["unreadable_cards"] = unreadable
    if unreadable:
        report["errors"].append(f"hermes kanban show: {unreadable} card(s) could not be read in full; "
                                f"not reported and not checked")

    scoped = {}
    for key, cards in candidates.items():
        kept = {t: ts for t, ts in cards.items() if t in company}
        if not kept:
            continue  # only client or unreadable cards: the thread is not reported
        if in_scope(kept):
            scoped[key] = kept
        else:
            report["out_of_scope_threads"] += 1
    if a.thread and not scoped:
        if not report["errors"]:
            report["errors"].append("--thread: no reportable subscription found (check the id and --chat)")
        return emit(report, a, 2)

    for key in sorted(scoped):
        forced = forced_for[key]
        if forced and forced not in company:
            report["errors"].append("a given root card is a client card or could not be read; it is not used")
            forced = None
        report["threads"].append(audit_thread(board, key, set(scoped[key]), forced_root=forced, titles=a.titles))

    report["errors"] += [e for th in report["threads"] for e in th["errors"]]
    n = len(report["threads"])
    subscribed = sum(len(th["cards"]) for th in report["threads"])
    marked = sum(th["marked"] for th in report["threads"])
    open_off = sum(th["open_off"] for th in report["threads"])
    report["metrics"] = {
        "in_scope_threads": n,
        "subscribed_cards": subscribed,
        "marked_share": round(marked / subscribed, 3) if subscribed else None,
        "open_off_total": open_off,
        "open_off_per_thread": round(open_off / n, 2) if n else None,
        "delivered_off_total": sum(th["delivered_off"] for th in report["threads"]),
        "served_by_parent_link_only": sum(th["parent_only"] for th in report["threads"]),
        "threads_clean": sum(1 for th in report["threads"] if not th["findings"]),
    }
    report["board"] = {"notify_rows": len(subs), "pre_rule_threads_not_checked": report["out_of_scope_threads"]}
    findings = sum(len(th["findings"]) for th in report["threads"])
    code = 2 if report["errors"] else (1 if findings else 0)
    return emit(report, a, code)


def emit(report, a, code):
    if a.json:
        print(json.dumps(report, indent=2))
        return code
    print(f"Thread-scope audit, rule date {report['since']}. Exit {code}.")
    for e in report["errors"]:
        print(f"  BOARD/READ ERROR: {e}")
    for th in report.get("threads", []):
        roots = [r + (" (given, not marked)" if r == th["root_given"] else "") for r in th["roots"]]
        print(f"thread {th['chat']}/{th['thread']}: roots {', '.join(roots) or 'none'}; "
              f"{len(th['cards'])} subscribed, "
              f"{sum(1 for c in th['cards'] if c['verdict'] == 'ok')} serve, "
              f"{th['open_off']} open off-goal, {th['delivered_off']} delivered off-goal, "
              f"{th['parent_only']} served by parent link only")
        for c in th["cards"]:
            if c["verdict"] == "ok":
                line = f"   ok   {c['id']}  [{c['status']}] via {c['reason']}"
            else:
                line = f"   OFF  {c['id']}  [{c['status']}] {c['state']}"
            if a.titles:
                line += f"  {c.get('title', '')[:90]}"
            print(line)
        for f in th["findings"]:
            print(f"   finding: {f}")
    print(f"client cards excluded (not listed): {report['excluded_client_cards']}")
    if report.get("board"):
        print(f"pre-rule threads not checked: {report['board']['pre_rule_threads_not_checked']}")
    m = report.get("metrics")
    if m:
        print("metrics: in-scope threads {in_scope_threads}; subscribed cards {subscribed_cards}; "
              "marked share {marked_share}; open off-goal {open_off_total} "
              "(per thread {open_off_per_thread}); delivered off-goal {delivered_off_total}; "
              "clean threads {threads_clean}/{in_scope_threads}".format(**m))
    return code


def run_safe(argv=None):
    """Any unexpected failure is exit 2 with a fixed line, never a traceback that could carry card data."""
    try:
        return main(argv)
    except SystemExit:
        raise
    except Exception:
        args = sys.argv[1:] if argv is None else argv
        if "--json" in args:
            print(json.dumps({"errors": ["internal error: the audit did not finish"], "threads": []}))
        else:
            print("Thread-scope audit: internal error, the audit did not finish. Exit 2.")
            print("  BOARD/READ ERROR: internal error")
        return 2


if __name__ == "__main__":
    sys.exit(run_safe())
