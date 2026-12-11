import datetime as dt
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build  # noqa: E402
import refresh  # noqa: E402

DATA = json.loads((ROOT / "data" / "tools.json").read_text(encoding="utf-8"))
TEMPLATE = (ROOT / "scripts" / "README.template.md").read_text(encoding="utf-8")
TODAY = dt.date(2026, 12, 11)


class Data(unittest.TestCase):
    def test_entries_are_complete_and_unique(self):
        repos = []
        for g in DATA["groups"]:
            self.assertTrue(g["paid"] and g["section"] and g["id"])
            for a in g["alts"]:
                self.assertRegex(a["repo"], r"^[\w.-]+/[\w.-]+$")
                self.assertTrue(a["what"].strip())
                self.assertIsInstance(a["local"], bool)
                repos.append(a["repo"].lower())
        self.assertEqual(len(repos), len(set(repos)), "a repo is listed twice")

    def test_readme_is_up_to_date(self):
        # README.md must be what build.py makes from the data (run scripts/build.py after editing).
        made = build.render(DATA, TEMPLATE).split("Last checked")[0]  # the date line changes daily
        self.assertEqual((ROOT / "README.md").read_text(encoding="utf-8").split("Last checked")[0], made)


class Build(unittest.TestCase):
    def group(self, **alt):
        a = dict(repo="o/r", what="w", local=True, stars=1500, pushed_at="2026-12-01", license="MIT")
        a.update(alt)
        return {"groups": [{"id": "g", "paid": "Paid", "price": 20, "section": "S", "alts": [a]}]}

    def test_listed(self):
        out = build.render(self.group(), "{{TOTAL}}|{{SAVING}}|{{LIST}}", TODAY)
        self.assertTrue(out.startswith("1|20|"))
        self.assertIn("[r](https://github.com/o/r) | 1.5k | w | yes | MIT", out)

    def test_archived_missing_and_stale_are_left_out(self):
        for alt in ({"archived": True}, {"missing": True}, {"pushed_at": "2025-01-01"}):
            out = build.render(self.group(**alt), "{{TOTAL}}|{{DROPPED}}", TODAY)
            self.assertEqual(out, "0|1", alt)

    def test_sorted_by_stars(self):
        d = self.group()
        d["groups"][0]["alts"].append(dict(d["groups"][0]["alts"][0], repo="o/big", stars=90000))
        out = build.render(d, "{{LIST}}", TODAY)
        self.assertLess(out.index("o/big"), out.index("o/r)"))

    def test_anchor_matches_github(self):
        self.assertEqual(build.anchor("Instead of ChatGPT Plus / Claude Pro ($20/month)"),
                         "instead-of-chatgpt-plus--claude-pro-20month")

    def test_stars_format(self):
        self.assertEqual([build.fmt_stars(n) for n in (None, 999, 1000, 15744, 396013)],
                         ["new", "999", "1k", "15.7k", "396k"])


class Refresh(unittest.TestCase):
    def test_rename_and_fields(self):
        a = {"repo": "old/name"}
        notes = refresh.apply(a, {"full_name": "new/name", "stargazers_count": 7, "pushed_at": "2026-12-01T10:00:00Z",
                                  "archived": False, "license": {"spdx_id": "NOASSERTION"}})
        self.assertEqual(a, {"repo": "new/name", "stars": 7, "pushed_at": "2026-12-01", "archived": False, "license": ""})
        self.assertIn("renamed", notes[0])

    def test_last_commit_wins_over_pushed_at(self):
        a = {"repo": "o/r"}
        refresh.apply(a, {"full_name": "o/r", "stargazers_count": 1, "pushed_at": "2026-12-01T00:00:00Z",
                          "archived": False, "license": None}, "2024-07-27")
        self.assertEqual(a["pushed_at"], "2024-07-27")

    def test_gone(self):
        a = {"repo": "o/r"}
        refresh.apply(a, None)
        self.assertTrue(a["missing"])


if __name__ == "__main__":
    unittest.main()
