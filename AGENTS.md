# AGENTS.md: working on this list

README.md is generated. Never edit it by hand: edit `data/tools.json` (or `scripts/README.template.md` for the
text around the list), then run `python scripts/build.py`. Python 3.9+ standard library only.

## Adding a project

1. Find the section in `data/tools.json` whose `paid` tool it replaces. Add a new group only for a tool people
   really pay for monthly; set `price` to its cheapest monthly individual plan in USD, or `null` if it is part of
   a plan already counted.
2. Add `{"repo": "owner/name", "what": "<one plain sentence, no hype>", "local": true|false}`.
   `local` is true only if it can run fully on the user's computer with a local model and no account.
3. Check the repo on GitHub yourself: it must exist, be open source, free to run, not archived, and pushed in the
   last 12 months. Never add a repo you have not opened.
4. `python scripts/refresh.py` (fills stars, license, activity; needs `GITHUB_TOKEN` for a long list), then
   `python scripts/build.py`, then `python -m unittest discover -s tests`.

## Rules

- Only real, working, open source projects. No affiliate links, no closed-source "free trials".
- Descriptions say what it does in plain words, in our own words.
- Do not remove a project because of its stars; the weekly refresh removes archived and abandoned ones.
