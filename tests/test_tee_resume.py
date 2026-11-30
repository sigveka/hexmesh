"""The tee's time-accurate chunks (task 0186): saves inside a chunk, and a
chunk that was stopped resumes from its last save.  Level 2's first
attempt was stopped 6 h into its first chunk with nothing saved.  No
OpenFOAM: the solver and reconstructPar are stand-ins."""
from __future__ import annotations

import importlib.util
import re
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("tee_run", ROOT / "validation/junction_loss/run.py")
run = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(run)


def _log(steps: int, clock: float) -> str:
    return "".join(f"Time = {i}\n\nExecutionTime = 1 s  ClockTime = {clock * (i + 1) / steps:g} s\n"
                   for i in range(steps))


def test_the_save_interval_splits_the_chunk_evenly():
    assert run.save_interval(2.0) == pytest.approx(0.5)
    assert run.save_interval(4.375) == pytest.approx(4.375 / 9)          # level 2's chunk
    assert run.save_interval(0.3) == pytest.approx(0.3)


@pytest.fixture
def stopped(tmp_path, monkeypatch):
    """A case whose first chunk was stopped at t = 1.2: saves at 0.5 and 1.0
    in processor*/ only, and the first attempt's log."""
    case = tmp_path / "transient"
    (case / "0").mkdir(parents=True)
    (case / "system").mkdir()
    for p in ("processor0", "processor1"):
        for t in ("0", "0.5", "1"):
            (case / p / t).mkdir(parents=True)
    (case / "log.pimpleFoam.0").write_text(_log(30, 600.0), encoding="utf-8")
    calls = []

    def foam(cmd, c, log):
        calls.append(cmd)
        if cmd.startswith("reconstructPar"):
            for d in run._times(c / "processor0"):
                (c / d.name).mkdir(exist_ok=True)
        elif cmd.startswith("rm -rf processor"):
            for p in c.glob("processor*"):
                shutil.rmtree(p)

    def run_solver(c, solver, *, n_proc, log):
        start = run._times(c)[-1].name
        calls.append(f"{solver} from {start} -> {log}")
        end = re.search(r"endTime\s+(\S+);", (c / "system/controlDict").read_text(encoding="utf-8")).group(1)
        (c / end).mkdir()
        (c / log).write_text(_log(20, 400.0), encoding="utf-8")
        return (c / log).read_text(encoding="utf-8")

    monkeypatch.setattr(run.of, "foam", foam)
    monkeypatch.setattr(run.of, "run_solver", run_solver)
    return case, calls


def test_a_stopped_chunk_resumes_from_its_last_save(stopped):
    case, calls = stopped
    last, _ = run._ta_chunk(case, {}, end=2.0, ft=4.0, co=1.0, n_proc=2, n=0)
    assert calls[0] == "reconstructPar -newTimes"
    assert "pimpleFoam from 1 -> log.pimpleFoam.0r1" in calls       # not from 0
    assert not list(case.glob("processor*"))
    assert float(last.name) == 2.0
    control = (case / "system/controlDict").read_text(encoding="utf-8")
    assert re.search(r"writeInterval\s+0\.5;", control) and re.search(r"purgeWrite\s+2;", control)
    rec = run.chunk_record(case, 0, last)
    assert rec == {"end": 2.0, "steps": 50, "clock_s": pytest.approx(1000.0), "attempts": 2}


def test_a_chunk_with_nothing_to_recover_starts_as_before(stopped):
    case, calls = stopped
    for p in case.glob("processor*"):
        shutil.rmtree(p)
    (case / "log.pimpleFoam.0").unlink()
    run._ta_chunk(case, {}, end=2.0, ft=4.0, co=1.0, n_proc=2, n=0)
    assert calls == ["pimpleFoam from 0 -> log.pimpleFoam.0"]
    assert run.chunk_record(case, 0, run._times(case)[-1])["attempts"] == 1


def test_the_cap_shortens_the_last_chunk_onto_a_save_time():
    # 0.5 s saves from 4.0; 1000 clock s left at 1e-3 sim s each reach 4.95 s
    assert run.capped_end(4.0, 6.0, 4.0, 0.5, 1000.0, 1e-3) == pytest.approx(4.5)
    assert run.capped_end(4.0, 6.0, 4.0, 0.5, 1e5, 1e-3) == 6.0          # fits
    assert run.capped_end(4.0, 6.0, 4.0, 0.5, 1000.0, None) == 6.0       # no rate yet
    assert run.capped_end(4.2, 6.0, 4.0, 0.5, 10.0, 1e-3) == 4.2         # nothing left: stop


def test_clock_used_counts_stopped_attempts(stopped):
    case, _ = stopped
    h = {"chunks": [{"end": 2.0, "steps": 10, "clock_s": 300.0}]}
    (case / "log.pimpleFoam.1").write_text(_log(5, 120.0), encoding="utf-8")
    (case / "log.pimpleFoam.1r1").write_text(_log(5, 80.0), encoding="utf-8")
    assert run.clock_used(case, h) == pytest.approx(500.0)
    assert run.chunk_rate(h) == pytest.approx(2.0 / 300.0)
    assert run.chunk_rate({"chunks": []}) is None
