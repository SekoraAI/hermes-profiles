#!/usr/bin/env python3
"""Generate the org chart from the `org:` block in every profiles/*/profile.yaml.

Each profile's `org:` block is the source of truth:

    org:
      division: "Technology"            # division name
      team: "Quality & Security"        # optional team inside the division
      lead: true                        # optional: leads its team
      reports_to: cto                   # a profile name, or `principal` (only the ceo)
      staff: true                       # optional: staff role, not a line manager
      tagline: "flow, WIP, board design" # optional: short text shown in charts
      routes_to_any: true               # optional: routes to every profile (orchestrator)
      assign_only: reports              # optional: may assign cards to its direct reports and
                                        # staff only; dotted-line peers are consulted, never
                                        # assigned (needs at least one report)
      handoff: summary                  # optional: writes no files, so no pyramid; it completes
                                        # cards with a summary and metadata (a contributor only)
      exclude_from_routing: true        # optional: only its manager may assign it cards; it is
                                        # left out of routes_to_any and dotted-line lists (a
                                        # contributor with no staff role and no dotted lines)
      works_with:                       # dotted lines; each one shows on both profiles
        - reviewer                      # plain link
        - to: backend-engineer          # link drawn in the declaring profile's chart
          label: "test strategy"
        - to: clo
          note: "licensing"             # shown in brackets next to the name
        - to: cmo
          label: "positioning"
          direction: in                 # arrow points at the declaring profile
        - to: platform-engineer
          draw: true                    # drawn without a label

This script writes:
- the `## Org Position` section at the end of every profiles/*/AGENTS.md (for coding agents),
- the generated `org-position` region at the end of every profiles/*/SOUL.md (what an installed
  Hermes profile reads: its manager, reports, who it may assign Kanban cards to, and its loop in
  the org-workflow skill),
- scripts/org-managers.txt, the profiles that assign work (read by scripts/install_profiles.sh),
- the regions of README.md (the org chart) between `<!-- BEGIN GENERATED: name -->` and
  `<!-- END GENERATED: name -->` markers (overview, full, divisions, roster), and
- ORG-CHART.yaml, the whole org for AI agents.

Handoffs: every profile hands work back as the absolute path to an artifact pyramid's
00-index.md, with one documented exception: a profile with `handoff: summary` writes no
pyramid and completes its cards with a `summary` and flat `metadata` that the sending profile
reads from the board. Its Org Position is rendered by the same code as every other profile's,
with only the intro, "Where output goes" and "Mode" lines changed; the chart note, the
ORG-CHART.yaml `how_to_use` text and the org-workflow skill state the same exception.

Usage (from the repo root; needs PyYAML):

    uv run --with pyyaml python scripts/sync_org.py          # write
    uv run --with pyyaml python scripts/sync_org.py --check  # exit 1 if anything is stale
"""
from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from validate_profiles import load_yaml  # noqa: E402  (rejects duplicate YAML keys)

PRINCIPAL = "principal"
# The chart's file names, written once: every generated text that names them uses these.
CHART_FILE = "README.md"
CHART_YAML = "ORG-CHART.yaml"
ORG_KEYS = {"division", "team", "lead", "reports_to", "staff", "tagline", "routes_to_any", "assign_only",
            "works_with", "handoff", "exclude_from_routing"}
ASSIGN_ONLY_VALUES = {"reports"}
ENTRY_KEYS = {"to", "label", "note", "direction", "draw"}
POSITION_INTRO = (
    f"Your place in the organization defined by the org chart (`{CHART_FILE}`) at the root of the profiles repo. "
    "Take mandates from the profile you report to and escalate to it; hand work to and consult the profiles under \"Works with\"."
)
# `assign_only: reports`: the peers under "Works with" are consulted, never assigned cards.
POSITION_INTRO_ASSIGN_ONLY = (
    f"Your place in the organization defined by the org chart (`{CHART_FILE}`) at the root of the profiles repo. "
    "Take mandates from the profile you report to and escalate to it; consult the profiles under \"Works with\"; "
    "assign cards only to your direct reports."
)
SOUL_GENERATED = f"Generated from the org chart (`{CHART_FILE}` and `{CHART_YAML}` in the profiles repo); do not edit."
# The documented exception to "every handoff is a pyramid path", in the words every output uses.
HANDOFF_EXCEPTION = ("Every handoff is the absolute path to an artifact pyramid's 00-index.md, except from a profile "
                     "with `handoff: summary`: it writes no pyramid and completes its cards with a summary and "
                     "metadata, which the sending profile reads from the board.")
EXCLUDE_NOTE = ("A profile with `exclude_from_routing: true` takes cards only from its manager: it is in no other "
                "profile's \"May assign cards to\" list, including the router's.")
SUMMARY_REPORT_MARK = " (hands back a summary, no pyramid)"


# ---------------------------------------------------------------- loading and validation

class Org:
    def __init__(self, root: Path):
        self.root = root
        self.errors: list[str] = []
        self.profiles = sorted(p.name for p in (root / "profiles").iterdir() if p.is_dir())
        self.data: dict[str, dict] = {}
        for p in self.profiles:
            path = root / "profiles" / p / "profile.yaml"
            if not path.exists():
                continue  # validate_profiles.py reports the missing file
            try:
                org = (load_yaml(path) or {}).get("org")
            except ValueError as exc:
                self.errors.append(str(exc).replace(str(root) + "/", ""))
                continue
            if not isinstance(org, dict):
                self.errors.append(f"profiles/{p}/profile.yaml: missing `org:` block")
                continue
            self.data[p] = org
        if self.errors:
            return
        self._validate()
        if not self.errors:
            self._derive()
            for p, o in self.data.items():
                if o.get("handoff") == "summary" and self.is_manager(p):
                    self.err(p, "handoff: `summary` is for contributors; this profile has reports")
                if o.get("exclude_from_routing") is True and self.reports[p]:
                    self.err(p, "exclude_from_routing: is for contributors; this profile has reports")

    def err(self, p: str, msg: str) -> None:
        self.errors.append(f"profiles/{p}/profile.yaml: org.{msg}")

    def _validate(self) -> None:
        names = set(self.profiles)
        roots = []
        for p, o in self.data.items():
            for k in set(o) - ORG_KEYS:
                self.err(p, f"{k}: unknown key")
            if not isinstance(o.get("division"), str) or not o["division"].strip():
                self.err(p, "division: required string")
            for k in ("team", "tagline"):
                if k in o and not (isinstance(o[k], str) and o[k].strip()):
                    self.err(p, f"{k}: must be a non-empty string")
            for k in ("lead", "staff", "routes_to_any", "exclude_from_routing"):
                if k in o and not isinstance(o[k], bool):
                    self.err(p, f"{k}: must be true or false")
            if o.get("lead") and "team" not in o:
                self.err(p, "lead: needs a `team`")
            if "handoff" in o and o["handoff"] != "summary":
                self.err(p, "handoff: the only value is `summary`")
            if o.get("exclude_from_routing") is True:
                # Only the manager routes work to it, so nothing may make it reachable another way.
                for k in ("staff", "routes_to_any", "works_with"):
                    if o.get(k):
                        self.err(p, f"exclude_from_routing: cannot be combined with `{k}`")
            if "assign_only" in o:
                if not isinstance(o["assign_only"], str) or o["assign_only"] not in ASSIGN_ONLY_VALUES:
                    self.err(p, "assign_only: must be `reports`")
                elif o.get("routes_to_any"):
                    self.err(p, "assign_only: cannot be combined with `routes_to_any`")
                elif not any(q.get("reports_to") == p for q in self.data.values()):
                    self.err(p, "assign_only: needs at least one profile that reports to it")
            boss = o.get("reports_to")
            if boss == PRINCIPAL:
                roots.append(p)
            elif boss not in names:
                self.err(p, f"reports_to: `{boss}` is not a profile or `{PRINCIPAL}`")
            elif boss == p:
                self.err(p, "reports_to: a profile cannot report to itself")
            ww = o.get("works_with", [])
            if not isinstance(ww, list):
                self.err(p, "works_with: must be a list")
                continue
            for i, e in enumerate(ww):
                if isinstance(e, str):
                    e = {"to": e}
                if not isinstance(e, dict) or not isinstance(e.get("to"), str):
                    self.err(p, f"works_with[{i}]: must be a profile name or a mapping with `to`")
                    continue
                for k in set(e) - ENTRY_KEYS:
                    self.err(p, f"works_with[{i}].{k}: unknown key")
                if e["to"] not in names and e["to"] != PRINCIPAL:
                    self.err(p, f"works_with[{i}].to: `{e['to']}` is not a profile")
                if e["to"] == p:
                    self.err(p, f"works_with[{i}].to: a profile cannot work with itself")
                target = self.data.get(e["to"])
                if isinstance(target, dict) and target.get("exclude_from_routing") is True:
                    self.err(p, f"works_with[{i}].to: `{e['to']}` has exclude_from_routing; only its manager "
                                "routes work to it, so it takes no dotted lines")
                if e.get("direction", "out") not in ("in", "out"):
                    self.err(p, f"works_with[{i}].direction: must be `in` or `out`")
                for k in ("label", "note"):
                    if k in e and not (isinstance(e[k], str) and e[k].strip()):
                        self.err(p, f"works_with[{i}].{k}: must be a non-empty string")
        if len(roots) != 1:
            self.errors.append(f"org: exactly one profile must report to `{PRINCIPAL}` (found: {', '.join(roots) or 'none'})")
        for p in self.data:  # cycles
            seen, cur = set(), p
            while cur in self.data and cur not in seen:
                seen.add(cur)
                cur = self.data[cur].get("reports_to")
            if cur in seen:
                self.err(p, "reports_to: forms a reporting cycle")
                break
        leads = Counter((o["division"], o["team"]) for o in self.data.values() if o.get("lead"))
        for (div, team), n in leads.items():
            if n > 1:
                self.errors.append(f"org: team `{div} · {team}` has {n} leads")

    def _derive(self) -> None:
        d = self.data
        self.ceo = next(p for p, o in d.items() if o["reports_to"] == PRINCIPAL)
        self.reports = {p: [] for p in self.profiles}
        for p in self.profiles:
            if d[p]["reports_to"] != PRINCIPAL:
                self.reports[d[p]["reports_to"]].append(p)
        self.staff = sorted(p for p in self.profiles if d[p].get("staff"))
        self.execs = sorted(p for p in self.reports[self.ceo] if not d[p].get("staff"))
        # entries normalised; links are two-way
        self.entries = {p: [e if isinstance(e, dict) else {"to": e} for e in d[p].get("works_with", [])] for p in self.profiles}
        self.links: dict[str, dict[str, str]] = {p: {} for p in self.profiles}
        for p in self.profiles:
            for e in self.entries[p]:
                self.links[p].setdefault(e["to"], e.get("note", ""))
        for p in self.profiles:
            for e in self.entries[p]:
                if e["to"] in self.links:
                    self.links[e["to"]].setdefault(p, e.get("note", ""))

    # ------------------------------------------------------------ helpers

    def descendants(self, p: str) -> list[str]:
        out = []
        for c in self.reports[p]:
            out.append(c)
            out.extend(self.descendants(c))
        return out

    def label(self, p: str) -> str:
        return p.upper() if p in self.execs or p == self.ceo else p

    def boss_text(self, p: str) -> str:
        b = self.data[p]["reports_to"]
        return "the human principal" if b == PRINCIPAL else f"`{b}`"

    def division_text(self, p: str) -> str:
        o = self.data[p]
        t = o["division"]
        if "team" in o:
            t += f" · {o['team']}" + (" (lead)" if o.get("lead") else "")
        return t

    def works_with(self, p: str) -> list[str]:
        o = self.data[p]
        boss = o["reports_to"]
        out = []
        for name, note in self.links[p].items():
            if name == boss or name in self.reports[p] or (p in self.staff and name == self.ceo):
                continue
            text = "the human principal" if name == PRINCIPAL else f"`{name}`"
            out.append(text + (f" ({note})" if note else ""))
        return out

    def description(self, p: str) -> str:
        if not hasattr(self, "_desc"):
            self._desc = {}
        if p not in self._desc:
            desc = (load_yaml(self.root / "profiles" / p / "profile.yaml") or {}).get("description", "")
            self._desc[p] = " ".join(str(desc).split())
        return self._desc[p]

    def short_description(self, p: str) -> str:
        d = self.description(p)
        m = re.match(r"(.+?[.!?])(\s|$)", d)
        return m.group(1) if m else d

    def role(self, p: str) -> str:
        if p == self.ceo:
            return "ceo"
        if self.data[p].get("staff"):
            return "staff"
        if p in self.execs:
            return "executive"
        return "team-lead" if self.data[p].get("lead") else "specialist"

    def chain(self, p: str) -> list[str]:
        path, cur = [], self.data[p]["reports_to"]
        while cur != PRINCIPAL:
            path.append(cur)
            cur = self.data[cur]["reports_to"]
        return path + [PRINCIPAL]

    def handoffs(self, p: str) -> dict[str, list[dict]]:
        """Labelled handoffs involving p, keyed by the other profile, from p's point of view."""
        out: dict[str, list[dict]] = {}
        for a in self.profiles:
            for e in self.entries[a]:
                if not e.get("label") or PRINCIPAL in (a, e["to"]) or p not in (a, e["to"]):
                    continue
                frm, to = (e["to"], a) if e.get("direction") == "in" else (a, e["to"])
                other = to if frm == p else frm
                out.setdefault(other, []).append({"sends" if frm == p else "receives": e["label"]})
        return out

    def is_manager(self, p: str) -> bool:
        return bool(self.reports[p]) or bool(self.data[p].get("routes_to_any"))

    def peers(self, p: str) -> list[str]:
        """Dotted-line peers: linked profiles other than the manager and p's own reports."""
        boss = self.data[p]["reports_to"]
        return [n for n in self.links[p] if n in self.data and n != boss and n not in self.reports[p]]

    def excluded(self, p: str) -> bool:
        """`exclude_from_routing: true`: only p's manager may assign it cards."""
        return self.data[p].get("exclude_from_routing") is True

    def may_assign(self, p: str) -> list[str]:
        """Profiles p may assign Kanban cards to; empty for individual contributors.

        `assign_only: reports` limits the list to p's direct reports and staff; its
        dotted-line peers stay under "Works with" as profiles to consult. A profile with
        `exclude_from_routing: true` is only ever in its own manager's list.
        """
        if not self.is_manager(p):
            return []
        if self.data[p].get("routes_to_any"):
            return [x for x in self.order() if x not in (p, self.ceo) and (not self.excluded(x) or x in self.reports[p])]
        out = list(self.reports[p])
        if self.data[p].get("assign_only") == "reports":
            return out
        out += [n for n in self.peers(p) if n not in out and n != self.ceo and not self.excluded(n)]
        return out

    def managers(self) -> str:
        names = [p for p in self.order() if self.is_manager(p)]
        return ("# GENERATED by scripts/sync_org.py: profiles that assign Kanban cards to other profiles.\n"
                "# scripts/install_profiles.sh enables the kanban toolset for these. Do not edit by hand.\n"
                + "\n".join(names) + "\n")

    # ------------------------------------------------------------ Org Position sections

    def soul_position(self, p: str) -> str:
        """The org-position region at the end of SOUL.md, which an installed Hermes profile always reads."""
        o = self.data[p]

        def ref(n: str) -> str:
            return "the human principal" if n == PRINCIPAL else f"`{n}`"

        def peer_text(n: str) -> str:
            bits = [f"{'sends' if 'sends' in h else 'receives'} {h.get('sends') or h.get('receives')}"
                    for h in self.handoffs(p).get(n, [])]
            if self.links[p].get(n):
                bits.insert(0, self.links[p][n])
            return f"`{n}`" + (f" ({'; '.join(bits)})" if bits else "")

        summary = o.get("handoff") == "summary"
        if summary:
            # The documented exception (module docstring): no org-workflow skill, no work directory, no pyramid.
            intro = SOUL_GENERATED + " You do not load the `org-workflow` skill: the card loop is in this file, above."
        else:
            intro = (SOUL_GENERATED + " Load the `org-workflow` skill at the start of every prompt or Kanban card "
                     "and follow the loop named under **Mode**.")
        lines = [
            "## Org Position",
            "",
            intro,
            "",
            f"- **Division:** {self.division_text(p)}",
            f"- **Reports to:** {self.boss_text(p)}" + (" (staff role, not a line manager)" if o.get("staff") else ""),
            "- **Escalation path:** " + " → ".join(ref(n) for n in self.chain(p)),
        ]
        if summary:
            lines.append(
                "- **Where output goes:** nowhere on disk. You write no files and no pyramid: you are the documented "
                "exception to the org rule that every handoff is a pyramid path (`handoff: summary`). Complete a card "
                "with its result in `summary` and `metadata={\"status\": \"done\"}` (or `\"returned\"` with "
                "`\"needs\"`); the profile that sent the card reads it from there.")
        else:
            lines.append(
                "- **Where output goes:** the instance work directory, `$(cat \"$HERMES_HOME/org-workdir\")`, as "
                "`<work dir>/<root card id>/<card id>/` (`org-workflow` artifacts). Create it with `mkdir -p` as your "
                "first command on every card, including when you resume one, and write every file with an absolute path "
                "inside it. Your current directory is the card workspace (`$HERMES_KANBAN_WORKSPACE`): Kanban deletes it "
                "when the card completes, and every path you hand on breaks. Complete with "
                "`metadata={\"status\": \"done\", \"pyramid\": \"<output directory>/00-index.md\"}` as its own argument; "
                "`kanban_complete` refuses a handoff with a missing pyramid or broken links, so fix what it lists and "
                "call it again.")
        if p == self.ceo:
            lines.append("- **Mode:** manager, the top of the org, delegate only. Follow `org-workflow` manager-loop and "
                         "its section \"The CEO: delegate only\": you never do the work. Your own parts are the routing "
                         "decision, putting to the human principal a decision only they can make, combining your reports' "
                         "results, and "
                         "the relay to the human principal. Assign every other part to the profile best suited to it; "
                         "unassigned work comes to you to route. Escalate to the human principal with `org-workflow` "
                         "human-escalation only when the decision is theirs or no profile can do the work; never to ask "
                         "which profile should take it.")
        elif self.is_manager(p):
            lines.append(f"- **Mode:** manager. Follow `org-workflow` manager-loop: break the request into parts; "
                         f"assign each part that a profile below would solve better to that profile, as a card; do "
                         f"yourself only the parts you are best placed to do; work no report's role covers stays with you; wait "
                         f"for their results, combine them and report back. Work none of them can do goes back to `{o['reports_to']}`.")
        elif summary:
            lines.append(f"- **Mode:** individual contributor. Do the card, report back to whoever sent it, and return "
                         f"work that is not yours to `{o['reports_to']}`.")
        else:
            lines.append(f"- **Mode:** individual contributor. Follow `org-workflow` contributor-loop: do your own "
                         f"work and report back to whoever sent it. You do not assign cards; return work that is not "
                         f"yours, and work you cannot place goes to `{o['reports_to']}`.")

        def report_line(c: str) -> str:
            mark = SUMMARY_REPORT_MARK if self.data[c].get("handoff") == "summary" else ""
            return f"  - `{c}`{mark}: {self.short_description(c)}"

        line_reports = [c for c in self.reports[p] if not self.data[c].get("staff")]
        staff = [c for c in self.reports[p] if self.data[c].get("staff")]
        if line_reports:
            lines.append("- **Direct reports:**")
            lines += [report_line(c) for c in line_reports]
        if staff:
            lines.append("- **Staff:**")
            lines += [report_line(c) for c in staff]
        if o.get("routes_to_any"):
            skipped = [x for x in self.order() if self.excluded(x) and x not in self.reports[p] and x != p]
            except_text = f"`{self.ceo}`"
            if skipped:
                except_text += (" and the profiles only their manager routes work to ("
                                + ", ".join(f"`{n}`" for n in skipped) + ")")
            lines.append(f"- **May assign cards to:** any profile except {except_text}: "
                         + ", ".join(f"`{n}`" for n in self.may_assign(p)))
        elif self.is_manager(p):
            peers = [n for n in self.may_assign(p) if n not in self.reports[p]]
            text = "your " + " and ".join(x for x, ok in (("direct reports", line_reports), ("staff", staff)) if ok) + " above"
            if peers:
                text += ", and dotted-line peers " + ", ".join(peer_text(n) for n in peers)
            lines.append("- **May assign cards to:** " + text)
        else:
            lines.append("- **May assign cards to:** no one")
        if not o.get("routes_to_any"):
            peers = [n for n in self.peers(p) if n != self.ceo] if not self.is_manager(p) else []
            if peers:
                lines.append("- **Dotted lines (name them when you return work):** " + ", ".join(peer_text(n) for n in peers))
            consult = [n for n in self.peers(p) if n != self.ceo] if o.get("assign_only") == "reports" else []
            if consult:
                lines.append("- **Works with (consult them; never assign them cards):** "
                             + ", ".join(peer_text(n) for n in consult))
        if PRINCIPAL in self.links[p] and p != self.ceo:
            lines.append("- **Serves the human principal directly** as well as through `" + o["reports_to"] + "`.")
        return "\n".join(lines) + "\n"


    def position(self, p: str) -> str:
        o = self.data[p]
        intro = POSITION_INTRO_ASSIGN_ONLY if o.get("assign_only") == "reports" else POSITION_INTRO
        lines = ["## Org Position", "", intro, "",
                 f"- **Division:** {self.division_text(p)}",
                 f"- **Reports to:** {self.boss_text(p)}" + (" (staff role, not a line manager)" if o.get("staff") else "")]
        line_reports = [c for c in self.reports[p] if not self.data[c].get("staff")]
        staff = [c for c in self.reports[p] if self.data[c].get("staff")]
        if line_reports:
            lines.append("- **Direct reports:** " + ", ".join(f"`{c}`" for c in line_reports))
        if staff:
            lines.append("- **Staff:** " + ", ".join(f"`{c}`" for c in staff))
        if o.get("routes_to_any"):
            lines.append("- **Works with:** any profile; routes work across every division without managing it")
        else:
            ww = self.works_with(p)
            if ww:
                lines.append("- **Works with:** " + ", ".join(ww))
        return "\n".join(lines) + "\n"

    # ------------------------------------------------------------ Mermaid

    CLASSDEFS = {
        "human": "fill:#fde68a,stroke:#b45309,color:#111",
        "exec": "fill:#dbeafe,stroke:#1d4ed8,color:#111",
        "staff": "fill:#ede9fe,stroke:#6d28d9,color:#111",
        "group": "fill:#f3f4f6,stroke:#6b7280,color:#111",
        "ext": "fill:#fff,stroke:#9ca3af,stroke-dasharray:4 3,color:#555",
    }

    @staticmethod
    def nid(p: str) -> str:
        return "P" if p == PRINCIPAL else re.sub(r"[^A-Za-z0-9]", "_", p)

    def node(self, p: str, tagline: bool = True, star: bool = True) -> str:
        if p == PRINCIPAL:
            return 'P(["👤 Human principal"])'
        text = self.label(p) + (" ★" if star and self.data[p].get("lead") else "")
        tag = self.data[p].get("tagline")
        if tagline and tag:
            text += f"<br/><small>{tag}</small>"
        return f'{self.nid(p)}["{text}"]'

    def classes(self, groups: dict[str, list[str]]) -> list[str]:
        out = []
        for cls, members in groups.items():
            if members:
                out.append(f"    classDef {cls} {self.CLASSDEFS[cls]}")
        for cls, members in groups.items():
            if members:
                out.append(f"    class {','.join(members)} {cls}")
        return out

    def edge(self, p: str, e: dict) -> str:
        a, b = (e["to"], p) if e.get("direction") == "in" else (p, e["to"])
        lab = f"|{e['label']}| " if e.get("label") else " "
        return f"    {self.nid(a)} -.->{lab}{self.nid(b)}"

    def overview(self) -> str:
        d, ceo = self.data, self.ceo
        out = ["```mermaid", "flowchart TD", f"    {self.node(PRINCIPAL)}", f"    {self.node(ceo)}"]
        out += [f"    {self.node(s)}" for s in self.staff]
        out += ["", f"    P --> {self.nid(ceo)}"]
        for s in self.staff:
            for e in self.entries[s]:
                if e["to"] == PRINCIPAL and e.get("label"):
                    out.append(self.edge(s, e))
        out += [f"    {self.nid(ceo)} --- {self.nid(s)}" for s in self.staff]
        out.append("")
        out += [f"    {self.nid(ceo)} --> {self.node(x)}" for x in self.execs]
        out.append("")
        groups = []
        for m in self.staff + self.execs:
            team = self.descendants(m)
            if not team:
                continue
            div = Counter(d[t]["division"] for t in team).most_common(1)[0][0]
            teams = {d[t]["team"] for t in team if "team" in d[t]}
            sub = f"{len(team)} profile{'s' if len(team) != 1 else ''}" + (f" in {len(teams)} team{'s' if len(teams) != 1 else ''}" if teams else "")
            gid = "G_" + self.nid(m)
            groups.append(gid)
            out.append(f'    {self.nid(m)} --> {gid}["{div}<br/><small>{sub}</small>"]')
        router = next((s for s in self.staff if d[s].get("routes_to_any")), None)
        if router:
            out.append("")
            for i, g in enumerate(groups):
                lab = "|routes to any specialist| " if i == 0 else " "
                out.append(f"    {self.nid(router)} -.->{lab}{g}")
        out.append("")
        out += self.classes({"human": ["P"], "exec": [self.nid(x) for x in [ceo] + self.execs],
                             "staff": [self.nid(s) for s in self.staff], "group": groups})
        out.append("```")
        solo = [x.upper() for x in self.execs if not self.reports[x]]
        text = f"**{len(self.profiles)} profiles** across {len({o['division'] for o in d.values()})} divisions."
        if solo:
            names = ", ".join(solo[:-1]) + f" and {solo[-1]}" if len(solo) > 1 else solo[0]
            text += (f" {names} {'are' if len(solo) > 1 else 'is a'} single-person function{'s' if len(solo) > 1 else ''} "
                     "with no specialist teams; they mostly consult other executives "
                     "(see [Executive cross-links](#executive-cross-links)).")
        return "\n".join(out) + "\n\n" + text + "\n"

    def division_chart(self, m: str) -> str:
        d = self.data
        office = m == self.ceo
        members = []
        if office:
            for s in self.staff:
                members += self.descendants(s)
            top = [m] + self.staff
        else:
            members = self.descendants(m)
            top = [m]
        inside = set(top) | set(members)
        out = ["```mermaid", "flowchart TD"]
        out += [f"    {self.node(x, tagline=False)}" for x in top]
        teams: dict[str, list[str]] = {}
        for x in members:
            teams.setdefault(d[x].get("team", ""), []).append(x)
        for team in sorted(t for t in teams if t):
            out.append(f'    subgraph {self.nid("T_" + team)}["{team}"]')
            ordered = sorted(teams[team], key=lambda x: (not d[x].get("lead"), x))
            out += [f"        {self.node(x)}" for x in ordered]
            out.append("    end")
        out += [f"    {self.node(x)}" for x in sorted(teams.get("", []))]
        out.append("")
        if office:
            out += [f"    {self.nid(m)} --- {self.nid(s)}" for s in self.staff]
        for x in members:
            out.append(f"    {self.nid(d[x]['reports_to'])} --> {self.nid(x)}")
        ext = []
        dotted = []
        for x in sorted(inside):
            for e in self.entries[x]:
                if not (e.get("label") or e.get("draw")) or e["to"] == PRINCIPAL:
                    continue
                if x in self.execs and e["to"] in self.execs:
                    continue  # executive-to-executive links live in the cross-links chart
                if e["to"] not in inside and e["to"] not in ext:
                    ext.append(e["to"])
                dotted.append(self.edge(x, e))
        if ext:
            out.append("")
            out += [f"    {self.node(x, tagline=False, star=False)}" for x in ext]
        if dotted:
            out.append("")
            out += dotted
        out.append("")
        out += self.classes({"exec": [self.nid(x) for x in top if x == m],
                             "staff": [self.nid(s) for s in top if s in self.staff],
                             "ext": [self.nid(x) for x in ext]})
        out.append("```")
        text = "\n".join(out) + "\n"
        if any(d[x].get("lead") for x in members):
            text += "\n★ = team lead.\n"
        return text

    def divisions(self) -> str:
        parts = []
        for m in [self.ceo] + self.execs:
            if m != self.ceo and not self.reports[m]:
                continue
            title = "Office of the CEO" if m == self.ceo else f"{self.data[m]['division']} ({m.upper()})"
            parts.append(f"### {title}\n\n" + self.division_chart(m))
        lines = ["```mermaid", "flowchart LR", f"    {self.nid(self.ceo)}[\"{self.label(self.ceo)}\"] --> "
                 + " & ".join(f'{self.nid(x)}["{self.label(x)}"]' for x in self.execs)]
        for x in self.execs:
            for e in self.entries[x]:
                if e["to"] in self.execs and (e.get("label") or e.get("draw")):
                    lines.append(self.edge(x, e))
        lines.append("```")
        parts.append("### Executive cross-links\n\nSolid lines are the CEO's mandates; dotted lines are the labelled "
                     "handoffs the executives declare between each other.\n\n" + "\n".join(lines) + "\n")
        return "\n".join(parts)

    def order(self) -> list[str]:
        """Every profile, CEO office first, then each executive followed by its org (team, lead first, name)."""
        d = self.data
        order = [self.ceo] + self.staff
        for s in self.staff:
            order += sorted(self.descendants(s), key=lambda x: (not d[x].get("lead"), d[x].get("team", ""), x))
        for x in self.execs:
            order.append(x)
            order += sorted(self.descendants(x), key=lambda y: (d[y].get("team", ""), not d[y].get("lead"), y))
        return order

    def full_chart(self) -> str:
        """All profiles and their reporting lines in one chart, grouped by division and team."""
        d = self.data
        out = ["```mermaid", "flowchart LR", f"    {self.node(PRINCIPAL)}", f"    {self.node(self.ceo, tagline=False)}"]
        out += [f"    {self.node(s, tagline=False)}" for s in self.staff]
        for m in self.staff + self.execs:
            team = self.descendants(m)
            if not team:
                out.append(f"    {self.node(m, tagline=False)}")
                continue
            div = Counter(d[t]["division"] for t in team).most_common(1)[0][0]
            out.append(f'    subgraph {self.nid("D_" + m)}["{div}"]')
            if m not in self.staff:
                out.append(f"        {self.node(m, tagline=False)}")
            teams: dict[str, list[str]] = {}
            for x in team:
                teams.setdefault(d[x].get("team", ""), []).append(x)
            for t in sorted(k for k in teams if k):
                out.append(f'        subgraph {self.nid("T_" + m + "_" + t)}["{t}"]')
                out += [f"            {self.node(x, tagline=False)}"
                        for x in sorted(teams[t], key=lambda x: (not d[x].get("lead"), x))]
                out.append("        end")
            out += [f"        {self.node(x, tagline=False)}" for x in sorted(teams.get("", []))]
            out.append("    end")
        out += ["", f"    P --> {self.nid(self.ceo)}"]
        out += [f"    {self.nid(self.ceo)} --- {self.nid(s)}" for s in self.staff]
        for p in self.order():
            b = d[p]["reports_to"]
            if b != PRINCIPAL and not d[p].get("staff"):
                out.append(f"    {self.nid(b)} --> {self.nid(p)}")
        out.append("")
        out += self.classes({"human": ["P"], "exec": [self.nid(x) for x in [self.ceo] + self.execs],
                             "staff": [self.nid(s) for s in self.staff]})
        out.append("```")
        return ("Every profile and its reporting line; ★ marks a team lead. Dotted lines are left out here: "
                f"see the division charts below, the [Roster](#roster), or `{CHART_YAML}`.\n\n" + "\n".join(out) + "\n")

    def agents_yaml(self, chart_text: str) -> str:
        """The whole org as YAML, written for AI agents that route, hand off and escalate work."""
        import yaml

        d = self.data
        names = set(self.profiles)

        profiles = {}
        for p in self.order():
            o = d[p]
            rec = {"description": self.description(p), "role": self.role(p), "division": o["division"]}
            if "team" in o:
                rec["team"] = o["team"]
            rec["reports_to"] = o["reports_to"]
            rec["escalation_path"] = self.chain(p)
            line = [c for c in self.reports[p] if not d[c].get("staff")]
            if line:
                rec["direct_reports"] = line
            staff = [c for c in self.reports[p] if d[c].get("staff")]
            if staff:
                rec["staff"] = staff
            if o.get("routes_to_any"):
                rec["routes_to_any"] = True
            hand = self.handoffs(p)
            related = [n for n in self.links[p] if n in names]
            related += [n for n in hand if n not in related]
            ww = []
            for n in related:
                close = n == o["reports_to"] or n in self.reports[p]
                if close and n not in hand:
                    continue  # plain manager/report links are already in reports_to / direct_reports
                item = {"profile": n}
                if self.links[p].get(n):
                    item["note"] = self.links[p][n]
                if n in hand:
                    item["handoffs"] = hand[n]
                ww.append(item)
            if ww:
                rec["works_with"] = ww
            assign = self.may_assign(p)
            if assign:
                rec["may_assign_to"] = assign
            if o.get("assign_only"):
                rec["assign_only"] = o["assign_only"]
            if o.get("handoff"):
                rec["handoff"] = o["handoff"]
            if self.excluded(p):
                rec["exclude_from_routing"] = True
            if PRINCIPAL in self.links[p] or any(e["to"] == PRINCIPAL for e in self.entries[p]):
                rec["serves_principal_directly"] = True
            profiles[p] = rec

        divisions = [{"name": d[self.ceo]["division"], "head": self.ceo, "members": list(self.staff)}]
        for m in self.staff + self.execs:
            below = self.descendants(m)
            if m in self.staff and not below:
                continue
            div = {"name": Counter(d[x]["division"] for x in below).most_common(1)[0][0] if below else d[m]["division"],
                   "head": m}
            teams: dict[str, list[str]] = {}
            for x in below:
                if "team" in d[x]:
                    teams.setdefault(d[x]["team"], []).append(x)
            members = sorted(x for x in below if "team" not in d[x])
            if members:
                div["members"] = members
            if teams:
                div["teams"] = [{"name": t, "lead": next((x for x in ms if d[x].get("lead")), None),
                                 "members": sorted(ms, key=lambda x: (not d[x].get("lead"), x))}
                                for t, ms in sorted(teams.items())]
            divisions.append(div)

        entry = []
        where = chart_text.split("## Where to start", 1)
        if len(where) == 2:
            for line in where[1].split("\n## ", 1)[0].splitlines():
                cells = [c.strip() for c in line.strip().strip("|").split("|")]
                if len(cells) == 2 and not cells[0].startswith("---") and cells[0] != "You want to…":
                    found = [n for n in re.findall(r"[a-z][a-z-]+", cells[1]) if n in names]
                    entry.append({"when": cells[0], "start_with": found})

        doc = {
            "schema_version": 1,
            "about": "The organization of the Hermes profiles in this repo, for AI agents. Generated by "
                     "scripts/sync_org.py from the org: block in each profiles/<name>/profile.yaml; do not edit by hand. "
                     f"Humans: read {CHART_FILE}.",
            "how_to_use": [
                "Profiles are role identities; each runs on its own. The hierarchy is logical: it tells you who to "
                "hand work to, who to consult and where to escalate, not who can run.",
                "To pick a profile for a request, check entry_points first, then match the request against each "
                "profile's description.",
                "Take mandates from reports_to. Escalate along escalation_path, nearest first; `principal` is the "
                "human who runs Hermes and the final authority.",
                "works_with lists dotted lines: peers to consult or hand work to. They are two-way. When a handoff "
                "has a name, `sends` is what this profile hands to that peer and `receives` is what it gets back.",
                "role is one of ceo, staff, executive, team-lead or specialist. Staff roles coordinate but manage "
                "no one's work; a profile with routes_to_any may route work to any profile.",
                "may_assign_to lists the only profiles a profile may assign Kanban cards to: its direct reports, "
                "its staff and its dotted-line peers, or only its direct reports and staff when it has "
                "assign_only: reports (its peers are then consulted, never assigned). A profile without it does "
                "its own work and returns work "
                "that is not its own to whoever sent it. The org-workflow skill describes the loop.",
                "A profile with exclude_from_routing: true takes cards only from its manager: it is in no other "
                "profile's may_assign_to, including a routes_to_any profile's.",
                "Every profile replies with the absolute path to an artifact pyramid's 00-index.md, so a handoff "
                "passes that path, not a summary. The one exception is a profile with handoff: summary: it writes "
                "no pyramid and completes its cards with a summary and metadata; read those from the board, not a "
                "path.",
            ],
            "principal": {"id": PRINCIPAL, "description": "The human who runs Hermes; the CEO profile reports to them."},
            "counts": {"profiles": len(self.profiles), "divisions": len({o["division"] for o in d.values()}),
                       "executives": len(self.execs)},
            "entry_points": entry,
            "divisions": divisions,
            "profiles": profiles,
        }
        header = (f"# {CHART_YAML}: the Hermes profile organization, for AI agents.\n"
                  "# GENERATED by scripts/sync_org.py from profiles/*/profile.yaml (org: blocks) and the\n"
                  f"# 'Where to start' table in {CHART_FILE}. Do not edit by hand.\n")
        return header + yaml.safe_dump(doc, sort_keys=False, allow_unicode=True, width=100)

    def roster(self) -> str:
        d = self.data
        rows = ["| Profile | Division | Reports to | Dotted lines (handoffs, consults) |", "|---|---|---|---|"]
        for p in self.order():
            boss = d[p]["reports_to"]
            boss_t = "Human principal" if boss == PRINCIPAL else self.label(boss) + (" (staff)" if d[p].get("staff") else "")
            if p == self.ceo:
                dotted = "mandates to every executive"
            elif d[p].get("routes_to_any"):
                dotted = "routes to any profile"
            else:
                dotted = ", ".join(w.replace("`", "") for w in self.works_with(p))
            rows.append(f"| {p} | {self.division_text(p)} | {boss_t} | {dotted} |")
        note = ("Generated from the `org:` block in each `profiles/<name>/profile.yaml`. Dotted lines are two-way: "
                "a link declared on one profile shows on both. To change the org, edit those blocks and run "
                "`uv run --with pyyaml python scripts/sync_org.py`, which also rewrites the **Org Position** "
                "section at the end of every profile's `AGENTS.md`. Don't edit generated regions by hand.")
        text = note + "\n\n" + "\n".join(rows) + "\n"
        summary = [p for p in self.order() if d[p].get("handoff") == "summary"]
        excluded = [p for p in self.order() if self.excluded(p)]
        exceptions = []
        if summary:
            exceptions.append(f"- **Summary handoff.** {HANDOFF_EXCEPTION} Profiles: "
                              + ", ".join(f"`{p}`" for p in summary) + ".")
        if excluded:
            exceptions.append(f"- **Excluded from routing.** {EXCLUDE_NOTE} Profiles: "
                              + ", ".join(f"`{p}` (manager: `{d[p]['reports_to']}`)" for p in excluded) + ".")
        if exceptions:
            text += "\nExceptions to the org rules:\n\n" + "\n".join(exceptions) + "\n"
        return text


# ---------------------------------------------------------------- writing

def replace_region(text: str, name: str, body: str) -> str:
    pat = re.compile(rf"(<!-- BEGIN GENERATED: {name} -->\n).*?(<!-- END GENERATED: {name} -->)", re.S)
    if not pat.search(text):
        raise SystemExit(f"missing generated region `{name}`")
    return pat.sub(lambda m: m.group(1) + "\n" + body + "\n" + m.group(2), text)


SOUL_REGION = "org-position"


def set_soul_region(text: str, body: str) -> str:
    """Replace the generated org-position region in a SOUL.md, appending it when missing."""
    begin, end = f"<!-- BEGIN GENERATED: {SOUL_REGION} -->", f"<!-- END GENERATED: {SOUL_REGION} -->"
    if begin in text:
        return replace_region(text, SOUL_REGION, body)
    return text.rstrip("\n") + f"\n\n{begin}\n\n{body}\n{end}\n"


class MissingFiles(Exception):
    """Generated regions live in files that do not exist yet (a profile with only drafts)."""


def outputs(org: Org) -> dict[Path, str]:
    root = org.root
    missing = [f"profiles/{p}/{name}" for p in org.profiles for name in ("AGENTS.md", "SOUL.md")
               if not (root / "profiles" / p / name).is_file()]
    missing += [CHART_FILE] if not (root / CHART_FILE).is_file() else []
    if missing:
        raise MissingFiles(missing)
    files: dict[Path, str] = {}
    for p in org.profiles:
        path = root / "profiles" / p / "AGENTS.md"
        text = path.read_text()
        text = re.sub(r"\n## Org Position\n.*?(?=\n## |\Z)", "\n", text, flags=re.S).rstrip("\n")
        files[path] = text + "\n\n" + org.position(p)
        soul = root / "profiles" / p / "SOUL.md"
        files[soul] = set_soul_region(soul.read_text(), org.soul_position(p))
    chart = root / CHART_FILE
    text = chart.read_text()
    text = replace_region(text, "overview", org.overview())
    text = replace_region(text, "full", org.full_chart())
    text = replace_region(text, "divisions", org.divisions())
    text = replace_region(text, "roster", org.roster())
    files[chart] = text
    files[root / CHART_YAML] = org.agents_yaml(text)
    files[root / "scripts" / "org-managers.txt"] = org.managers()
    return files


def missing_messages(exc: MissingFiles) -> list[str]:
    return [f"{rel}: missing, so its generated region cannot be written or checked "
            "(a profile with only *.draft.md files: install the drafts first)" for rel in exc.args[0]]


def check(root: Path) -> list[str]:
    """Return a list of problems; empty when the org data is valid and every generated file is current."""
    org = Org(root)
    if org.errors:
        return org.errors
    try:
        files = outputs(org)
    except MissingFiles as exc:
        return missing_messages(exc)
    return [f"{path.relative_to(root)}: out of date; run `uv run --with pyyaml python scripts/sync_org.py`"
            for path, text in files.items() if not path.exists() or path.read_text() != text]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--check", action="store_true", help="report stale files and exit 1 instead of writing")
    ap.add_argument("root", nargs="?", default=Path(__file__).resolve().parent.parent, type=Path)
    args = ap.parse_args()
    root = args.root.resolve()
    if args.check:
        problems = check(root)
        for p in problems:
            print(f"- {p}", file=sys.stderr)
        return 1 if problems else 0
    org = Org(root)
    if org.errors:
        for e in org.errors:
            print(f"- {e}", file=sys.stderr)
        return 1
    changed = 0
    try:
        files = outputs(org)
    except MissingFiles as exc:
        for e in missing_messages(exc):
            print(f"- {e}", file=sys.stderr)
        return 1
    for path, text in files.items():
        if not path.exists() or path.read_text() != text:
            path.write_text(text)
            changed += 1
            print(f"updated {path.relative_to(root)}")
    print(f"org chart in sync ({len(org.profiles)} profiles, {changed} file(s) updated)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
