#!/usr/bin/env python3
"""Thread-scope audit: which cards subscribed to a chat thread do not serve that thread's goal?

Read-only. Board access is `hermes kanban notify-list --json` and `hermes kanban show <id> --json`, nothing else.
Rule and marks: skills/org-workflow/references/chat-entry.md, "Thread scope".

Marks, read from the FIRST non-empty line of a card body (optional markdown heading marks allowed):
  Thread goal: <line>          on the thread's root card
  Serves thread goal: <line>   on a card the thread's goal needs

Every card subscribed to an in-scope Slack thread is classified:
  SERVES  the root card; an ancestor of the root (parent links); or a card with the Serves mark
  OFF     anything else. An OPEN off-goal card (status not done or archived) is a finding.
          A DELIVERED off-goal card (done or archived) is reported as history only: its messages
          were already delivered and nothing further can be recalled.

Scope: a thread is in scope when at least one of its subscriptions was created on or after --since
(default: the rule date, 2026-12-20 00:00 at UTC-05:00). Older-only threads are not checked, because the
rule is not retroactive. --thread checks one thread regardless of its date.

Findings (exit 1): an open OFF card; an in-scope thread with no root; an in-scope thread with two roots.
Exit 2: the board could not be read completely (hermes missing or not executable, timeout, non-zero exit,
unknown card, unparseable output, or --thread matched nothing). An incomplete read is never reported clean.
Exit 0: every in-scope thread has one root and no open OFF card.

FLOW METRICS (printed on every run; the weekly review cites them):
  Lead, marks at creation:  marked_share = cards with a Thread goal or Serves mark
                                           / cards subscribed in in-scope threads.
                            Target: 100 %. Caveat: the claim-time safeguard removes unmarked thread
                            subscriptions when a card is claimed, so this share can rise without any
                            better writing. Read it together with the safeguard's removal log.
  Lag, leakage after the fact: open_off_per_thread = open OFF cards / in-scope threads.
                            Target: 0. Counts only cards still subscribed and still open.
  Delivered OFF is shown beside it and is never counted against the target.
  Not measured here: cards created from a thread that were never subscribed (the board does not record
  creation origin) and marks written falsely. See the runbook's "what the board cannot tell".

Usage:
  thread_scope_audit.py --all-threads                      weekly check: every in-scope thread
  thread_scope_audit.py --thread <thread id> --root <root card id>   one thread, known root
  add --titles to print card titles (not for the weekly result: it quotes no card text)
  add --json for machine-readable output
"""
import argparse
import concurrent.futures as cf
import functools
import json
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
MARK_ROOT = re.compile(r"^(?:#+\s*)?Thread goal:\s*\S", re.I)
MARK_SERVES = re.compile(r"^(?:#+\s*)?Serves thread goal:\s*\S", re.I)


class BoardError(Exception):
    """The board could not be read for this call. The run then cannot be clean."""


def parse_json(text, what):
    """Return the first JSON value that starts at the beginning of a line.

    `hermes` prints warnings (for example an update notice) before the JSON, so the first '[' or '{'
    anywhere in the text is not reliable. A JSON value always starts a line in this CLI's output.
    """
    dec = json.JSONDecoder()
    pos = 0
    for line in text.splitlines(keepends=True):
        if line[:1] in ("[", "{"):
            try:
                obj, _ = dec.raw_decode(text, pos)
                return obj
            except json.JSONDecodeError:
                pass
        pos += len(line)
    raise BoardError(f"{what}: no JSON in the output")


def hermes_cmd(binary, *args, timeout=120):
    what = "hermes kanban " + " ".join(args[:2])
    try:
        p = subprocess.run([binary, "kanban", *args], capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError:
        raise BoardError(f"'{binary}' not found")
    except subprocess.TimeoutExpired:
        raise BoardError(f"{what}: timed out after {timeout}s")
    if p.returncode != 0:
        last = ((p.stdout + p.stderr).strip().splitlines() or [""])[-1]
        raise BoardError(f"{what}: exit {p.returncode}: {last[:200]}")
    return parse_json(p.stdout, what)


def first_line(body):
    for line in (body or "").splitlines():
        if line.strip():
            return line.strip()
    return ""


class Board:
    """Caches `show` results. A failed show is cached too, so it is reported once and never guessed."""

    def __init__(self, fetch, workers):
        self.fetch = fetch
        self.workers = max(1, workers)
        self.cache = {}

    def _try(self, tid):
        try:
            return self.fetch("show", tid, "--json")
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


def ancestors(board, roots):
    seen, stack = set(), list(roots)
    while stack:
        t = stack.pop()
        for p in board.get(t).get("parents") or []:
            if p not in seen:
                seen.add(p)
                stack.append(p)
    return seen


def audit_thread(board, key, tids, forced_root=None):
    chat, thread = key
    res = {"chat": chat, "thread": thread, "cards": [], "roots": [], "findings": [], "errors": [],
           "marked": 0, "open_off": 0, "delivered_off": 0, "parent_only": 0}
    board.load(list(tids) + ([forced_root] if forced_root else []))
    tasks = {}
    for t in list(tids) + ([forced_root] if forced_root else []):
        try:
            tasks[t] = board.get(t)
        except BoardError as e:
            res["errors"].append(f"{t}: {e}")

    marked_root = {t for t, s in tasks.items() if t in tids and MARK_ROOT.match(first_line(s["task"].get("body")))}
    marked_serves = {t for t, s in tasks.items() if t in tids and MARK_SERVES.match(first_line(s["task"].get("body")))}
    roots = [forced_root] if forced_root else sorted(marked_root)
    res["roots"] = roots
    res["root_given"] = bool(forced_root)
    if not roots:
        res["findings"].append("no root card: no card in the thread carries the Thread goal mark")
    if len(roots) > 1:
        res["findings"].append(f"two root cards: {', '.join(roots)}")

    serves_via = {r: "root" for r in roots}
    if roots:
        try:
            for t in ancestors(board, roots):
                serves_via.setdefault(t, "parent of the root")
        except BoardError as e:
            res["errors"].append(f"ancestors of root: {e}")
    for t in marked_serves:
        serves_via.setdefault(t, "Serves mark")

    for t in sorted(tids):
        if t not in tasks:
            continue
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
        res["cards"].append({"id": t, "status": tk["status"], "state": state, "verdict": verdict,
                             "reason": serves_via.get(t, ""), "title": tk.get("title", "")})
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
    ap.add_argument("--titles", action="store_true")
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

    report = {"since": a.since, "threads": [], "out_of_scope_threads": 0, "errors": [], "board": None}
    try:
        subs = fetch("notify-list", "--json")
    except BoardError as e:
        report["errors"].append(f"notify-list: {e}")
        return emit(report, a, 2)

    by = defaultdict(dict)  # (chat, thread) -> {card: subscription created_at}
    for s in subs:
        if s.get("platform") != SLACK or not s.get("thread_id"):
            continue
        if a.thread and s["thread_id"] != a.thread:
            continue
        if a.chat and s["chat_id"] != a.chat:
            continue
        by[(s["chat_id"], s["thread_id"])][s["task_id"]] = s.get("created_at") or 0

    board = Board(fetch, a.workers)
    scoped = {}
    for key, cards in sorted(by.items()):
        if a.thread or any(ts >= since for ts in cards.values()):
            scoped[key] = set(cards)
        else:
            report["out_of_scope_threads"] += 1
    if a.thread and not scoped:
        report["errors"].append(f"--thread {a.thread}: no subscription found (check the id and --chat)")
        return emit(report, a, 2)

    for key in sorted(scoped):
        forced = a.root or root_for.get(key[1])
        report["threads"].append(audit_thread(board, key, scoped[key], forced_root=forced))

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
        root_note = " (given, not marked)" if th.get("root_given") and th["roots"] else ""
        print(f"thread {th['chat']}/{th['thread']}: roots {','.join(th['roots']) or 'none'}{root_note}; "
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
                line += f"  {c['title'][:90]}"
            print(line)
        for f in th["findings"]:
            print(f"   finding: {f}")
    if report.get("board"):
        print(f"pre-rule threads not checked: {report['board']['pre_rule_threads_not_checked']}")
    m = report.get("metrics")
    if m:
        print("metrics: in-scope threads {in_scope_threads}; subscribed cards {subscribed_cards}; "
              "marked share {marked_share}; open off-goal {open_off_total} "
              "(per thread {open_off_per_thread}); delivered off-goal {delivered_off_total}; "
              "clean threads {threads_clean}/{in_scope_threads}".format(**m))
    return code


if __name__ == "__main__":
    sys.exit(main())
