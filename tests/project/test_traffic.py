"""``tools/traffic.py``: the traffic series the ``traffic`` workflow keeps
(decision 0088, task 0274).  The newest fetch wins, old days stay, two
runs on one day leave one row per day; and the workflow ends with a
notice without its secret."""

from __future__ import annotations

import importlib.util
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("traffic", ROOT / "tools" / "traffic.py")
traffic = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(traffic)

WORKFLOW = ROOT / ".github" / "workflows" / "traffic.yml"


def _day(d, count, uniques):
    return {"timestamp": f"{d}T00:00:00Z", "count": count, "uniques": uniques}


def _fetch(folder, views, clones):
    folder.mkdir(parents=True, exist_ok=True)
    responses = {
        "views": {"count": sum(v[1] for v in views), "uniques": 1,
                  "views": [_day(*v) for v in views]},
        "clones": {"count": sum(c[1] for c in clones), "uniques": 1,
                   "clones": [_day(*c) for c in clones]},
        "paths": [{"path": "/sigveka/hexmesh", "title": "hexmesh", "count": 5, "uniques": 2}],
        "referrers": [{"referrer": "github.com", "count": 3, "uniques": 1}],
    }
    for k, v in responses.items():
        (folder / f"{k}.json").write_text(json.dumps(v), encoding="utf-8")
    return responses


def _rows(data):
    return traffic.read_series((data / "series.csv").read_text(encoding="utf-8"))


def test_a_first_run_writes_raw_series_and_readme(tmp_path):
    fetched, data = tmp_path / "f", tmp_path / "data"
    sent = _fetch(fetched, [("2026-12-09", 4, 2), ("2026-12-10", 7, 3)],
                  [("2026-12-10", 2, 1)])
    traffic.update(fetched, data, "2026-12-23")
    assert json.loads((data / "raw" / "2026-12-23.json").read_text(encoding="utf-8")) == sent
    assert (data / "series.csv").read_text(encoding="utf-8") == (
        "date,views,unique_visitors,clones,unique_cloners\n"
        "2026-12-09,4,2,0,0\n"
        "2026-12-10,7,3,2,1\n")
    assert "never merges" in (data / "README.md").read_text(encoding="utf-8")


def test_the_newest_fetch_wins_and_old_days_stay(tmp_path):
    data = tmp_path / "data"
    _fetch(tmp_path / "a", [("2026-12-09", 4, 2), ("2026-12-10", 1, 1)], [])
    traffic.update(tmp_path / "a", data, "2026-12-23")
    # the next day: 2026-12-09 has left the window, 2026-12-10 grew
    _fetch(tmp_path / "b", [("2026-12-10", 6, 2), ("2026-12-24", 3, 1)], [("2026-12-24", 1, 1)])
    traffic.update(tmp_path / "b", data, "2026-12-24")
    rows = _rows(data)
    assert sorted(rows) == ["2026-12-09", "2026-12-10", "2026-12-24"]
    assert rows["2026-12-09"]["views"] == 4                # kept
    assert rows["2026-12-10"] == {"views": 6, "unique_visitors": 2, "clones": 0,
                                  "unique_cloners": 0}     # the newest fetch's
    assert sorted(p.name for p in (data / "raw").iterdir()) == ["2026-12-23.json",
                                                                "2026-12-24.json"]


def test_two_runs_on_one_day_leave_one_row_per_day(tmp_path):
    data = tmp_path / "data"
    _fetch(tmp_path / "a", [("2026-12-24", 2, 1)], [])
    traffic.update(tmp_path / "a", data, "2026-12-24")
    _fetch(tmp_path / "b", [("2026-12-24", 5, 2)], [("2026-12-24", 1, 1)])
    traffic.update(tmp_path / "b", data, "2026-12-24")
    lines = (data / "series.csv").read_text(encoding="utf-8").splitlines()
    assert lines == ["date,views,unique_visitors,clones,unique_cloners", "2026-12-24,5,2,1,1"]
    assert [p.name for p in (data / "raw").iterdir()] == ["2026-12-24.json"]


def test_the_cli_prints_the_span(tmp_path, capsys):
    _fetch(tmp_path / "f", [("2026-12-09", 1, 1), ("2026-12-22", 1, 1)], [])
    assert traffic.main(["--fetched", str(tmp_path / "f"), "--data", str(tmp_path / "d"),
                         "--date", "2026-12-22"]) == 0
    assert "2 days, 2026-12-09 to 2026-12-22" in capsys.readouterr().out


def test_the_workflow_ends_with_a_notice_without_its_secret():
    """Every step after the token check runs only with the secret; the
    check itself writes a notice and succeeds.  Write access only."""
    text = WORKFLOW.read_text(encoding="utf-8")
    assert "permissions:\n  contents: write\n" in text
    assert "::notice title=traffic not kept::" in text
    steps = text.split("\n      - ")[1:]
    assert steps[0].startswith("name: Is the token there?")
    assert all("if: steps.token.outputs.present == 'true'" in s for s in steps[1:])
    assert "TRAFFIC_TOKEN }}" in text and "echo \"$TRAFFIC_TOKEN" not in text
