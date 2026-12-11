#!/usr/bin/env python3
"""Write README.md from scripts/README.template.md and data/tools.json.

Left out of the list (kept in the data): archived repos, missing repos, and repos with no push
for more than STALE_DAYS. Inside a section, projects are sorted by stars.
"""

import datetime as dt
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "tools.json"
TEMPLATE = ROOT / "scripts" / "README.template.md"
README = ROOT / "README.md"
STALE_DAYS = 365


def fmt_stars(n):
    if n is None:
        return "new"
    if n >= 1000:
        return ("%.1fk" % (n / 1000)).replace(".0k", "k")
    return str(n)


def is_listed(alt, today):
    if alt.get("archived") or alt.get("missing"):
        return False
    pushed = alt.get("pushed_at")
    if pushed:
        age = (today - dt.date.fromisoformat(pushed)).days
        if age > STALE_DAYS:
            return False
    return True


def anchor(text):
    keep = "".join(c for c in text.lower() if c.isalnum() or c in " -")
    return keep.strip().replace(" ", "-")


def heading(g):
    price = " ($%d/month)" % g["price"] if g.get("price") else ""
    return "Instead of %s%s" % (g["paid"], price)


def render(data, template, today=None):
    today = today or dt.date.today()
    groups, total, dropped, saving = [], 0, 0, 0
    for g in data["groups"]:
        alts = [a for a in g["alts"] if is_listed(a, today)]
        dropped += len(g["alts"]) - len(alts)
        if not alts:
            continue
        alts.sort(key=lambda a: -(a.get("stars") or 0))
        total += len(alts)
        saving += g.get("price") or 0
        groups.append((g, alts))

    toc = ["| You pay for | Free instead | Section |", "|---|---|---|"]
    for g, alts in groups:
        price = "$%d/mo" % g["price"] if g.get("price") else "–"
        top = ", ".join("[%s](https://github.com/%s)" % (a["repo"].split("/")[1], a["repo"]) for a in alts[:3])
        toc.append("| **%s** %s | %s | [%s](#%s) |" % (g["paid"], price, top, g["section"], anchor(heading(g))))

    body = []
    for g, alts in groups:
        body += ["### %s" % heading(g), "", "_%s_" % g["section"], "",
                 "| Project | Stars | What it does | Offline | License |", "|---|---|---|---|---|"]
        for a in alts:
            name = a["repo"].split("/")[1]
            body.append("| [%s](https://github.com/%s) | %s | %s | %s | %s |" % (
                name, a["repo"], fmt_stars(a.get("stars")), a["what"],
                "yes" if a.get("local") else "no", a.get("license") or "see repo"))
        body.append("")

    out = template
    for k, v in {"{{TOTAL}}": str(total), "{{SAVING}}": str(saving), "{{GROUPS}}": str(len(groups)),
                 "{{TOC}}": "\n".join(toc), "{{LIST}}": "\n".join(body).rstrip() + "\n",
                 "{{DATE}}": today.isoformat(), "{{DROPPED}}": str(dropped)}.items():
        out = out.replace(k, v)
    return out


def main():
    data = json.loads(DATA.read_text(encoding="utf-8"))
    text = render(data, TEMPLATE.read_text(encoding="utf-8"))
    if README.exists() and README.read_text(encoding="utf-8") == text:
        print("README.md unchanged")
        return 0
    README.write_text(text, encoding="utf-8")
    print("wrote README.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
