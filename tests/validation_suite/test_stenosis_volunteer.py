"""The two stenosis cases' volunteer levels (task 0197): the hooks, the
gates over the three finest levels, the resumable marches and k4's
mapped start.  No OpenFOAM: the solver and mapFields are stand-ins."""
from __future__ import annotations

import copy
import importlib.util
import json
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


steady = _load("sten_run", ROOT / "validation/stenosis/run.py")
pulse = _load("pulse_run", ROOT / "validation/stenosis_pulsatile/run.py")
march_ = _load("march", ROOT / "validation/tools/march.py")


def _data(case: str) -> dict:
    return json.loads((ROOT / "validation" / case / "results.json").read_text(encoding="utf-8"))


# --- the hooks -------------------------------------------------------------------------

@pytest.mark.parametrize("drv, ok, bad", [(steady, ["k5", "k6"], ["k4", "k7", "coarse"]),
                                          (pulse, ["k4"], ["k3", "k5", "k4-co0.25"])])
def test_check_level_offers_only_the_missing_levels(drv, ok, bad):
    for level in ok:
        drv.check_level(level)
        assert level in drv.LEVEL_ARGS
    for level in bad:
        with pytest.raises(ValueError, match="no volunteer level"):
            drv.check_level(level)


def test_the_steady_recompute_reproduces_every_stored_level():
    for lv in _data("stenosis")["levels"]:
        for key, want in steady.recompute(lv).items():
            assert lv[key] == pytest.approx(want, rel=1e-12, abs=1e-15), (lv["name"], key)


def test_a_changed_series_is_caught_by_recompute():
    lv = copy.deepcopy(_data("stenosis")["levels"][-1])
    lv["probe"] = [[x, u + 0.01] for x, u in lv["probe"]]       # the probe line moved
    got = steady.recompute(lv)
    assert got["x_reattachment_probe"] != pytest.approx(lv["x_reattachment_probe"], rel=1e-6)


def test_k5_and_k6_cells_are_exact_before_meshing():
    assert steady.assembly(5).cell_count() == 1_917_000
    assert steady.assembly(6).cell_count() == 3_312_576


# --- the gates over the three finest levels --------------------------------------------

def test_the_steady_gates_move_to_k3_k5_when_k5_arrives():
    data = _data("stenosis")
    assert steady.series_levels(data) == ["k2", "k3", "k4"]
    k5 = {**copy.deepcopy(next(lv for lv in data["levels"] if lv["name"] == "k4")),
          "name": "k5", "level": "k5", "factor": 5}
    data["levels"].append(k5)
    assert steady.series_levels(data) == ["k3", "k4", "k5"]
    rows = steady.recheck(data)
    assert any(r["quantity"] == "reattachment, τ_w = 0 (k5)" for r in rows)


def test_the_pulsatile_gates_move_to_k2_k4_when_k4_arrives():
    data = _data("stenosis_pulsatile")
    rows = pulse.recheck(data)
    assert rows[0]["note"].startswith("reported: the coarse level")
    k3 = next(lv for lv in data["levels"] if lv["name"] == "k3")
    data["levels"].append({**copy.deepcopy(k3), "name": "k4", "level": "k4", "factor": 4,
                           "throat_peak": k3["throat_peak"] * 1.001})
    rows = pulse.recheck(data)
    assert rows[0]["note"] == "reported"                       # k2-k4: no coarse level
    assert rows[1]["quantity"] == "throat peak, k4"
    assert any(r["quantity"] == "time step (k2-co0.25)" for r in rows)


def test_the_pulsatile_recompute():
    lv = {"factor": 4, "periodic_change": 0.001}
    assert pulse.recompute(lv) == {"cells": 981_504, "periodic": True}


# --- the pulsatile march resumes --------------------------------------------------------

@pytest.fixture
def pulsatile_case(tmp_path, monkeypatch):
    """A level directory, with the solver, the inlet and the sampling as
    stand-ins; ``calls`` lists each run_to's end time."""
    foam = pulse.foam_
    d = tmp_path / "k4"
    (d / foam.CASE / "0").mkdir(parents=True)
    (d / "setup.json").write_text(json.dumps({"start": 0.0}), encoding="utf-8")
    calls = []

    def run_to(case, problem, n_proc, end, dt, co, tag):
        calls.append(end)
        (case / f"{end:.9f}").mkdir()
        return 10.0, 5

    monkeypatch.setattr(foam, "run_to", run_to)
    monkeypatch.setattr(foam, "write_inlet", lambda *a, **k: None)
    monkeypatch.setattr(foam, "inlet_centres", lambda case: np.zeros((1, 3)))
    monkeypatch.setattr(foam, "samples", lambda *a, **k: None)
    return d, calls


def _march(d, changes):
    foam = pulse.foam_
    it = iter(changes)
    foam.run(d, pulse.PROBLEM, pulse.timing(pulse.LEVEL_ARGS["k2"]), 1, None, None,
             lambda probe: [], lambda a, b: next(it), lambda p: None, march_.march)


def test_a_stopped_period_resumes_after_the_phases_it_reached(pulsatile_case):
    d, calls = pulsatile_case
    targets = pulse.PROBLEM["time"]["stop"]["phases"]
    period = pulse.PERIOD
    # period 1 recorded; period 2 stopped after its first two phases
    (d / "periods.json").write_text(json.dumps([{
        "period": 1, "wall_time": 1.0, "times": [ph * period for ph in targets], "rows": [],
        "keep": targets[-1] * period, "exec_time": 60.0, "time_steps": 30}]), encoding="utf-8")
    for ph in targets[:2]:
        (d / pulse.foam_.CASE / f"{period + ph * period:.9f}").mkdir()
    _march(d, [0.1, 1e-4])                       # period 2 not periodic, period 3 is
    second = [period + ph * period for ph in targets[2:]]
    third = [2 * period + ph * period for ph in targets]
    assert calls == pytest.approx(second + third)
    rec = json.loads((d / "run.json").read_text(encoding="utf-8"))
    assert rec["periods"] == 3 and rec["periodic"]
    assert rec["exec_time"] == 60.0 + 10.0 * (len(second) + len(third))
    assert rec["time_steps"] == 30 + 5 * (len(second) + len(third))


def test_a_mapped_start_begins_on_the_next_period(pulsatile_case):
    d, calls = pulsatile_case
    period = pulse.PERIOD
    (d / "start.json").write_text(json.dumps({"warm_from": 2.9 * period,
                                              "start": 3 * period}), encoding="utf-8")
    _march(d, [1e-4])
    assert calls[0] == pytest.approx(3 * period + pulse.PROBLEM["time"]["stop"]["phases"][0]
                                     * period)


# --- the steady march resumes -------------------------------------------------------------

def test_a_stopped_steady_march_resumes_after_its_last_chunk(tmp_path, monkeypatch):
    foam = steady.foam_
    d = tmp_path / "k5"
    case = d / foam.CASE
    (case / "system").mkdir(parents=True)
    ends = []
    monkeypatch.setattr(foam, "set_end_time", lambda c, end: ends.append(end))
    monkeypatch.setattr(foam.of, "run_solver", lambda *a, **k: "")
    monkeypatch.setattr(foam, "samples", lambda d, problem, ws, probe: ends[-1])
    chunk = steady.PROBLEM["time"]["stop"]["chunk"]
    state = {"time": 0.0}
    (d / "chunks.json").write_text(json.dumps([
        {"end": chunk, "state": state, "change": None, "steady": False},
        {"end": 2 * chunk, "state": state, "change": {"time": 2 * chunk}, "steady": False}]),
        encoding="utf-8")
    foam.run(d, steady.PROBLEM, 1, None, lambda probe, t: {"time": t},
             lambda a, b: {"centreline": 0.0}, lambda p: None, march_.march)
    assert ends == [3 * chunk]                                  # one more chunk, then steady
    rec = json.loads((d / "run.json").read_text(encoding="utf-8"))
    assert rec["steady"] and rec["end_time"] == 3 * chunk


# --- k4's mapped start ---------------------------------------------------------------------

def test_map_start_keeps_this_level_s_inlet_and_starts_on_a_period(tmp_path, monkeypatch):
    foam = pulse.foam_
    period = pulse.PERIOD
    src = tmp_path / "source" / "case"
    t_src = f"{2.9 * period:.9f}"
    (src / t_src).mkdir(parents=True)
    (src / "0").mkdir()
    case = tmp_path / "k4" / "case"
    (case / "0").mkdir(parents=True)
    own = foam.U0.replace("internalField   uniform (0 0 0);", "internalField   uniform (0 0 0);")
    (case / "0" / "U").write_text(own, encoding="utf-8")
    seen = {}

    def fake_foam(cmd, c, log, mounts):
        seen["cmd"], seen["mounts"] = cmd, mounts
        mapped = own.replace("internalField   uniform (0 0 0);",
                             "internalField   nonuniform List<vector> 0();").replace(
            "timeVaryingMappedFixedValue", "fixedValue")      # what mapFields may leave
        (c / t_src / "U").write_text(mapped, encoding="utf-8")

    monkeypatch.setattr(foam.of, "foam", fake_foam)
    got = foam.map_start(tmp_path / "k4", src, period)
    assert got == {"warm_from": pytest.approx(2.9 * period), "start": pytest.approx(3 * period)}
    assert "-consistent -sourceTime latestTime" in seen["cmd"] and seen["mounts"] == [src.resolve()]
    u = (case / t_src / "U").read_text(encoding="utf-8")
    assert "nonuniform" in u                                     # the mapped field
    assert "timeVaryingMappedFixedValue" in u                    # this level's inlet back
