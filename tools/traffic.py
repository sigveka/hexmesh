#!/usr/bin/env python3
"""
Keep GitHub's traffic numbers past their 14 days (decision 0088, task 0274).

The ``traffic`` workflow fetches the four traffic responses into a folder
(``views.json``, ``clones.json``, ``paths.json``, ``referrers.json``), then
runs this on a checkout of the ``traffic`` branch::

    python3 tools/traffic.py --fetched FETCHED --data DATA [--date YYYY-MM-DD]

It writes ``DATA/raw/YYYY-MM-DD.json`` (the four responses as fetched, under
one key each), rewrites ``DATA/series.csv`` and ``DATA/README.md``:

- ``series.csv``: one row per day, ``date,views,unique_visitors,clones,
  unique_cloners``.  The newest fetch wins for a day seen before; days that
  dropped out of the 14-day window keep their row.  A day in one response
  and not the other has 0 for the other.
- Paths and referrers stay in the raw files: they are 14-day top 10s, not
  daily numbers.

Standard library only: the workflow runs it on a bare runner.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import json
import sys
from pathlib import Path

FIELDS = ("date", "views", "unique_visitors", "clones", "unique_cloners")
ENDPOINTS = ("views", "clones", "paths", "referrers")

README = """\
# hexmesh's traffic numbers

GitHub keeps a repository's traffic for 14 days.  This branch keeps it
longer (decision 0088): the `traffic` workflow
(`.github/workflows/traffic.yml` on `main`) fetches it daily and commits
it here.

- `raw/YYYY-MM-DD.json`: the four responses of the day's fetch, as
  GitHub gave them: `views` and `clones` (per day, 14 days), `paths` and
  `referrers` (the top 10 over 14 days).
- `series.csv`: one row per day: views, unique visitors, clones and
  unique cloners.  The newest fetch wins for a day fetched twice; days
  past the 14-day window keep their row.  `tools/traffic.py` on `main`
  writes it.

Unique visitors and cloners are GitHub's per-day counts: they don't add
up across days.  The numbers don't include the documentation site.

This branch holds data only.  It never merges into `main` or `next`, and
no test or docs workflow runs on it.  How to read it: `docs/RELEASING.md`,
"Traffic numbers".
"""


def read_series(text: str) -> dict[str, dict[str, int]]:
    """``series.csv``'s rows by date."""
    rows = {}
    for row in csv.DictReader(io.StringIO(text)):
        rows[row["date"]] = {k: int(row[k]) for k in FIELDS[1:]}
    return rows


def write_series(rows: dict[str, dict[str, int]]) -> str:
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(FIELDS)
    for day in sorted(rows):
        w.writerow([day] + [rows[day][k] for k in FIELDS[1:]])
    return out.getvalue()


def _per_day(response: dict, key: str) -> dict[str, tuple[int, int]]:
    """``{date: (count, uniques)}`` of a views or clones response."""
    return {item["timestamp"][:10]: (int(item["count"]), int(item["uniques"]))
            for item in response.get(key, [])}


def merge(rows: dict[str, dict[str, int]], views: dict, clones: dict) -> dict[str, dict[str, int]]:
    """*rows* with every day of this fetch's *views* and *clones*
    replacing what was there (the newest fetch wins); the other days
    kept."""
    v, c = _per_day(views, "views"), _per_day(clones, "clones")
    out = dict(rows)
    for day in set(v) | set(c):
        (n_v, u_v), (n_c, u_c) = v.get(day, (0, 0)), c.get(day, (0, 0))
        out[day] = {"views": n_v, "unique_visitors": u_v, "clones": n_c, "unique_cloners": u_c}
    return out


def update(fetched: Path, data: Path, date: str) -> dict[str, dict[str, int]]:
    """Write the raw file, the series and the README into *data*."""
    responses = {k: json.loads((fetched / f"{k}.json").read_text(encoding="utf-8"))
                 for k in ENDPOINTS}
    (data / "raw").mkdir(parents=True, exist_ok=True)
    (data / "raw" / f"{date}.json").write_text(
        json.dumps(responses, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    series = data / "series.csv"
    rows = read_series(series.read_text(encoding="utf-8")) if series.exists() else {}
    rows = merge(rows, responses["views"], responses["clones"])
    series.write_text(write_series(rows), encoding="utf-8", newline="\n")
    (data / "README.md").write_text(README, encoding="utf-8", newline="\n")
    return rows


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[1],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fetched", type=Path, required=True,
                    help="the folder with views.json, clones.json, paths.json, referrers.json")
    ap.add_argument("--data", type=Path, required=True, help="the traffic branch's checkout")
    ap.add_argument("--date", default=dt.datetime.now(dt.timezone.utc).date().isoformat(),
                    help="the fetch's date, for raw/DATE.json (default: today, UTC)")
    args = ap.parse_args(argv)
    rows = update(args.fetched, args.data, args.date)
    days = sorted(rows)
    print(f"series.csv: {len(days)} days" + (f", {days[0]} to {days[-1]}" if days else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
