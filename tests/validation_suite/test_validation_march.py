"""validation/tools/march.py: the chunked run, once (task 0213, step 2)."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("march", ROOT / "validation/tools/march.py")
march = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(march)


def _chunks(values):
    """A stand-in solver: chunk i's row has the i-th value."""
    def chunk(rows):
        return {"i": len(rows), "v": values[len(rows)]}
    return chunk


def test_it_stops_on_the_rule():
    rows = march.march(_chunks([5, 3, 1, 0.5]), stop=lambda r: bool(r) and r[-1]["v"] < 2)
    assert [r["v"] for r in rows] == [5, 3, 1]


def test_it_stops_at_the_limit():
    rows = march.march(_chunks([5, 4, 3, 2, 1]), stop=lambda r: False,
                       limit=lambda r: len(r) >= 2)
    assert len(rows) == 2


def test_the_rule_is_asked_before_the_limit():
    asked = []

    def stop(rows):
        asked.append("stop")
        return len(rows) == 1

    def limit(rows):
        asked.append("limit")
        return False
    march.march(_chunks([1, 2]), stop=stop, limit=limit)
    assert asked == ["stop", "limit", "stop"]


def test_the_record_is_written_before_the_tidying(tmp_path):
    record = tmp_path / "chunks.json"
    seen = []

    def after(rows, done):
        seen.append((json.loads(record.read_text(encoding="utf-8")), done))
    march.march(_chunks([3, 2, 1]), stop=lambda r: len(r) == 3, record=record, after=after)
    assert [len(r) for r, _ in seen] == [1, 2, 3]
    assert [d for _, d in seen] == [False, False, True]


def test_a_stopped_march_resumes_after_its_last_chunk(tmp_path):
    record = tmp_path / "chunks.json"

    class Stopped(Exception):
        pass

    def chunk(rows):
        if len(rows) == 2:
            raise Stopped
        return {"i": len(rows)}
    with pytest.raises(Stopped):
        march.march(chunk, stop=lambda r: len(r) == 4, record=record)
    assert len(json.loads(record.read_text(encoding="utf-8"))) == 2
    rows = march.march(lambda r: {"i": len(r)}, stop=lambda r: len(r) == 4, record=record)
    assert [r["i"] for r in rows] == [0, 1, 2, 3]


def test_a_finished_march_runs_no_chunk_again(tmp_path):
    record = tmp_path / "chunks.json"
    record.write_text(json.dumps([{"v": 0}]), encoding="utf-8")
    rows = march.march(lambda r: pytest.fail("ran a chunk"), stop=lambda r: bool(r),
                       record=record)
    assert rows == [{"v": 0}]


def test_without_a_record_it_starts_from_no_rows(tmp_path):
    rows = march.march(_chunks([1, 2]), stop=lambda r: len(r) == 2)
    assert rows == [{"i": 0, "v": 1}, {"i": 1, "v": 2}]
