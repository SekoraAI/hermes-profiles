#!/usr/bin/env python3
"""Sync the '## Org Position' section of every profiles/*/AGENTS.md from the ORG-CHART.md roster.

The roster table in ORG-CHART.md is the source of truth. Each run replaces any existing
Org Position section, so it is safe to run repeatedly. Usage (from the repo root):

    python3 scripts/sync_org_positions.py
"""
import re, sys, pathlib

root = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path(__file__).resolve().parent.parent
chart = (root / "ORG-CHART.md").read_text()
roster = chart.split("## Roster", 1)[1].split("\n## ", 1)[0]

ALIAS = {"chief of staff": "chief-of-staff", "sre": "site-reliability-engineer",
         "human principal": "the human principal"}
EXECS = ["cto", "cpo", "cmo", "coo", "cfo", "clo", "chro"]

def norm(tok):
    tok = tok.strip()
    note = ""
    m = re.match(r"(.*?)\s*\((.*)\)$", tok)
    if m:
        tok, note = m.group(1), m.group(2)
    key = tok.lower()
    name = ALIAS.get(key, key)
    return name, note

rows = {}
for line in roster.splitlines():
    cells = [c.strip() for c in line.strip().strip("|").split("|")]
    if len(cells) != 4 or cells[0] in ("Profile",) or cells[0].startswith("---"):
        continue
    profile, division, reports, dotted = cells
    rows[profile] = dict(division=division, reports=norm(reports), dotted=dotted)

profiles = sorted(p.name for p in (root / "profiles").iterdir() if p.is_dir())
assert sorted(rows) == profiles, set(rows) ^ set(profiles)

reports_of = {p: [] for p in profiles}
staff_of = {p: [] for p in profiles}
for p, r in rows.items():
    boss, note = r["reports"]
    if boss in reports_of:
        (staff_of if note == "staff" else reports_of)[boss].append(p)

def fmt(name):
    return name if name.startswith("the ") else f"`{name}`"

# Rows whose dotted-line cell is prose rather than a list of profiles.
SPECIAL = {"ceo": None, "orchestrator": "any profile; routes work across every division without managing it"}

# Dotted lines are two-way: a link listed on one profile's row shows on both profiles.
# Each profile lists its own row's entries first, then reverse links in roster order.
links = {p: {} for p in profiles}  # profile -> {name: note}, insertion-ordered
for p in rows:
    if p in SPECIAL:
        continue
    for part in re.split(r"[,;]", rows[p]["dotted"]):
        name, note = norm(part)
        if name:
            links[p].setdefault(name, note)
for p in rows:
    for name, note in list(links[p].items()):
        if name in links and name not in SPECIAL:
            links[name].setdefault(p, note)

def dotted_list(p):
    if p in SPECIAL:
        return SPECIAL[p]
    out = [fmt(name) + (f" ({note})" if note else "")
           for name, note in links[p].items()
           if name not in reports_of[p] and name != rows[p]["reports"][0]]
    return ", ".join(out)

for p in profiles:
    r = rows[p]
    boss, note = r["reports"]
    lines = ["## Org Position", "",
             "Your place in the organization defined by `ORG-CHART.md` at the root of the profiles repo. "
             "Take mandates from the profile you report to and escalate to it; hand work to and consult the profiles under \"Works with\".",
             "",
             f"- **Division:** {r['division']}",
             f"- **Reports to:** {fmt(boss)}" + (" (staff role, not a line manager)" if note == "staff" else "")]
    if reports_of[p]:
        lines.append("- **Direct reports:** " + ", ".join(fmt(x) for x in reports_of[p]))
    if staff_of[p]:
        lines.append("- **Staff:** " + ", ".join(fmt(x) for x in staff_of[p]))
    dl = dotted_list(p)
    if dl:
        lines.append(f"- **Works with:** {dl}")
    section = "\n".join(lines) + "\n"

    path = root / "profiles" / p / "AGENTS.md"
    text = path.read_text()
    text = re.sub(r"\n## Org Position\n.*?(?=\n## |\Z)", "\n", text, flags=re.S).rstrip("\n")
    path.write_text(text + "\n\n" + section)
    print(f"{p}: {boss}; reports={len(reports_of[p])}; staff={len(staff_of[p])}")
