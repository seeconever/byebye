#!/usr/bin/env python3
"""Refresh stars, last push, license, archived flag and renames in data/tools.json from the GitHub API.

Uses GITHUB_TOKEN when set (GitHub Actions gives one for free), otherwise the public API (60 requests
an hour, enough only for a small list). Python 3.9+ standard library only.

A renamed repo is followed: its "repo" field becomes the new full name.
A repo that is gone (404) is marked "missing": true and left out of the README.
"""

import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "tools.json"
API = "https://api.github.com/repos/"


def fetch(repo, token=None, path=""):
    req = urllib.request.Request(API + repo + path, headers={"Accept": "application/vnd.github+json",
                                                      "User-Agent": "unsubscribe-list"})
    if token:
        req.add_header("Authorization", "Bearer " + token)
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if e.code in (403, 429, 500, 502, 503) and attempt < 2:
                time.sleep(10 * (attempt + 1))
                continue
            raise
    return None


def last_commit(repo, token=None):
    """Date of the newest commit on the default branch (pushed_at also counts pushes to side branches)."""
    commits = fetch(repo, token, "/commits?per_page=1")
    if commits:
        return commits[0]["commit"]["committer"]["date"][:10]
    return None


def apply(alt, info, last=None):
    """Copy the fields we show from an API answer into one entry. Returns a list of change notes."""
    notes = []
    if info is None:
        if not alt.get("missing"):
            notes.append("%s: gone (404)" % alt["repo"])
        alt["missing"] = True
        return notes
    alt.pop("missing", None)
    if info["full_name"].lower() != alt["repo"].lower():
        notes.append("%s renamed to %s" % (alt["repo"], info["full_name"]))
        alt["repo"] = info["full_name"]
    lic = (info.get("license") or {}).get("spdx_id") or ""
    alt.update(stars=info["stargazers_count"], pushed_at=last or (info.get("pushed_at") or "")[:10],
               archived=bool(info.get("archived")), license="" if lic == "NOASSERTION" else lic)
    return notes


def main():
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    data = json.loads(DATA.read_text(encoding="utf-8"))
    notes, errors = [], 0
    for group in data["groups"]:
        for alt in group["alts"]:
            try:
                info = fetch(alt["repo"], token)
                last = last_commit(info["full_name"], token) if info else None
                notes += apply(alt, info, last)
            except Exception as e:  # keep the old numbers for this one
                errors += 1
                print("error %s: %s" % (alt["repo"], e), file=sys.stderr)
    DATA.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for n in notes:
        print(n)
    print("refreshed, %d errors" % errors)
    return 1 if errors and not token else 0


if __name__ == "__main__":
    sys.exit(main())
