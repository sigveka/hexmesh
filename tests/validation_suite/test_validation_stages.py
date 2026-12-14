#        _.-------._
#    .-''     |     ''-.
#  .'  \      |      /  '.     _                                         _
# /     +-----+-----+     \   | |__   ___  __  __  _ __ ___   ___  ___  | |__
# |     |     |     |     |   | '_ \ / _ \ \ \/ / | '_ ` _ \ / _ \/ __| | '_ \
# |-----+-----+-----+-----|   | | | |  __/  >  <  | | | | | |  __/\__ \ | | | |
# |     |     |     |     |   |_| |_|\___| /_/\_\ |_| |_| |_|\___||___/ |_| |_|
# \     +-----+-----+     /
#  '.  /      |      \  .'    structured all-hex meshes for pipe networks
#    '-..     |     ..-'
#        '---------'
#
"""The validation stage pipeline (decision 0060, task 0198): stamps,
samples, Poiseuille's formats, and evaluate from hand-written samples.
No OpenFOAM."""
import importlib.util
import json
import math
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


st = _load("stages", "validation/tools/stages.py")
qty = _load("poiseuille_quantities", "validation/poiseuille/quantities.py")
PROBLEM = qty.PROBLEM


# --- stamps ------------------------------------------------------------------------

def _pipeline(tmp_path, ran):
    """Six stages copying a value down a chain of files; *ran* lists the
    stages that ran.  ``src/<stage>.py`` is each one's code."""
    src = tmp_path / "src"
    src.mkdir(exist_ok=True)
    for name in st.STAGES:
        (src / f"{name}.py").write_text(f"# {name}\n", encoding="utf-8")

    def step(name, before, after):
        def run(lv):                  # the output: the input and this stage's code
            ran.append(name)
            text = ((lv.dir / before).read_text(encoding="utf-8") if before else
                    json.dumps(lv.args)) + (src / f"{name}.py").read_text(encoding="utf-8")
            if after.endswith("/"):
                (lv.dir / after).mkdir(exist_ok=True)
                (lv.dir / after / "data").write_text(text, encoding="utf-8")
            else:
                (lv.dir / after).write_text(text, encoding="utf-8")
        return run
    files = ["mesh.txt", "case/", "log.txt", "samples.csv", "level.json", "plot.png"]
    stages = {}
    for i, name in enumerate(st.STAGES):
        before = None if i == 0 else files[i - 1]
        read = () if before is None else (before,)
        stages[name] = st.Stage(name, step(name, before and (before + "data" if before.endswith("/")
                                                            else before), files[i]),
                                reads=read, writes=(files[i],), sources=(src / f"{name}.py",))
    return stages, src


def test_a_second_run_skips_every_stage(tmp_path):
    ran = []
    stages, _ = _pipeline(tmp_path, ran)
    lv = st.Level("demo", "l1", tmp_path / "level", {"k": 1})
    assert set(st.run(stages, lv, say=lambda s: None).values()) == {"ran"}
    ran.clear()
    assert set(st.run(stages, lv, say=lambda s: None).values()) == {"skipped"}
    assert ran == []


@pytest.mark.parametrize("change, want", [
    ("code", ["extract", "evaluate", "plot"]),   # a stage's code: it and everything after
    ("file", ["evaluate", "plot"]),              # an output edited by hand: the stages after
    ("args", list(st.STAGES)),                   # the level's arguments: all
    # a deleted output: its stage again; the same output, so nothing after it
    ("missing", ["run"]),
])
def test_a_changed_input_reruns_exactly_the_stages_after_it(tmp_path, change, want):
    ran = []
    stages, src = _pipeline(tmp_path, ran)
    lv = st.Level("demo", "l1", tmp_path / "level", {"k": 1})
    st.run(stages, lv, say=lambda s: None)
    ran.clear()
    if change == "code":
        (src / "extract.py").write_text("# extract, changed\n", encoding="utf-8")
    elif change == "file":
        (lv.dir / "samples.csv").write_text("by hand", encoding="utf-8")
    elif change == "args":
        lv.args["k"] = 2
    else:
        (lv.dir / "log.txt").unlink()
    st.run(stages, lv, say=lambda s: None)
    assert ran == want


def test_n_proc_does_not_enter_the_stamps(tmp_path):
    ran = []
    stages, _ = _pipeline(tmp_path, ran)
    st.run(stages, st.Level("demo", "l1", tmp_path / "level", {"k": 1}, n_proc=1),
           say=lambda s: None)
    ran.clear()
    st.run(stages, st.Level("demo", "l1", tmp_path / "level", {"k": 1}, n_proc=4),
           say=lambda s: None)
    assert ran == []


def test_a_stopped_stage_writes_no_stamp_and_runs_again(tmp_path):
    ran = []
    stages, _ = _pipeline(tmp_path, ran)
    lv = st.Level("demo", "l1", tmp_path / "level", {"k": 1})
    good = stages["run"].run

    def stopped(level):
        raise KeyboardInterrupt
    stages["run"].run = stopped
    with pytest.raises(KeyboardInterrupt):
        st.run(stages, lv, say=lambda s: None)
    assert st.read_stamp(lv, "setup") and not st.read_stamp(lv, "run")
    stages["run"].run = good
    ran.clear()
    st.run(stages, lv, say=lambda s: None)
    assert ran == ["run", "extract", "evaluate", "plot"]


def test_a_stage_whose_input_is_missing_names_the_stage_that_writes_it(tmp_path):
    stages, _ = _pipeline(tmp_path, [])
    lv = st.Level("demo", "l1", tmp_path / "level", {})
    with pytest.raises(st.StageError, match="needs samples.csv, which the extract stage writes"):
        st.run(stages, lv, only=("evaluate",), say=lambda s: None)


@pytest.mark.parametrize("kw, want", [
    ({}, st.STAGES),
    ({"stage": "run"}, ("run",)),
    ({"start": "extract"}, ("extract", "evaluate", "plot")),
    ({"start": "setup", "stop": "run"}, ("setup", "run")),
    ({"stop": "mesh"}, ("mesh",)),
])
def test_select(kw, want):
    assert st.select(st.STAGES, **kw) == want


@pytest.mark.parametrize("kw", [{"stage": "solve"}, {"start": "plot", "stop": "mesh"}])
def test_select_refuses(kw):
    with pytest.raises(st.StageError):
        st.select(st.STAGES, **kw)


# --- samples -------------------------------------------------------------------------

def test_samples_round_trip_every_digit(tmp_path):
    path = tmp_path / "s.csv"
    st.write_samples(path, ["x", "p"], [(0.1, 1 / 3), (2e-300, -7.25)])
    got = st.read_samples(path, ["p", "x"])
    assert got == {"p": [1 / 3, -7.25], "x": [0.1, 2e-300]}
    assert path.read_bytes().startswith(st.SAMPLES_HEADER.encode() + b"\n")


@pytest.mark.parametrize("text, says", [
    ("x,p\n1,2\n", "the first line must be"),
    (st.SAMPLES_HEADER + "\nx\n1\n", "no column p"),
    (st.SAMPLES_HEADER + "\nx,p\n1,two\n", "s.csv:3: column p"),
])
def test_a_bad_samples_file_says_what_and_where(tmp_path, text, says):
    path = tmp_path / "s.csv"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(st.StageError, match=says):
        st.read_samples(path, ["x", "p"])


# --- Poiseuille's formats -----------------------------------------------------------

def _schema(name):
    return json.loads((ROOT / "validation/schemas" / name).read_text(encoding="utf-8"))


def test_problem_json_matches_its_schema():
    jsonschema = pytest.importorskip("jsonschema")
    jsonschema.validate(PROBLEM, _schema("problem.schema.json"))


def test_the_schema_rejects_a_plane_without_a_point():
    jsonschema = pytest.importorskip("jsonschema")
    bad = json.loads(json.dumps(PROBLEM))
    del bad["samples"]["planeA"]["point"]
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(bad, _schema("problem.schema.json"))


def test_the_sampled_planes_are_mesh_interfaces():
    mesh = _load("poiseuille_mesh", "validation/poiseuille/mesh.py")
    planes = {n: s["point"][0] for n, s in PROBLEM["samples"].items() if s["kind"] == "plane"}
    assert planes == pytest.approx({"planeA": mesh.X_A, "planeB": mesh.X_B, "planeM": mesh.X_MID})
    assert PROBLEM["geometry"]["diameter"] == mesh.D
    assert PROBLEM["geometry"]["length"] == pytest.approx(mesh.LENGTH)


def test_the_mesh_stage_writes_a_mesh_json_its_schema_accepts(tmp_path):
    jsonschema = pytest.importorskip("jsonschema")
    mesh = _load("poiseuille_mesh", "validation/poiseuille/mesh.py")
    record = mesh.mesh(tmp_path, 1)
    jsonschema.validate(record, _schema("mesh.schema.json"))
    assert record["cells"] == 5184
    assert set(PROBLEM["boundaries"]) <= set(record["groups"])
    assert (tmp_path / mesh.MSH).is_file()


# --- evaluate from hand-written samples (the extract/evaluate line) -------------------

def _hand_written(d: Path, lv: dict) -> None:
    """Samples written by hand from stored level *lv*: the planes' mean
    pressures, a mid-plane profile u = u_max − c r², and inlet and outlet
    flows of its measured flow (decision 0063).  No solver."""
    R = PROBLEM["geometry"]["diameter"] / 2
    area = math.pi * R**2 * (1 + lv["area_err_signed"])
    q = lv["q_out"]
    st.write_samples(d / "samples/planeA.csv", PROBLEM["samples"]["planeA"]["columns"],
                     [(qty.X_A, 0, 0, 1.0, lv["dp"])])
    st.write_samples(d / "samples/planeB.csv", PROBLEM["samples"]["planeB"]["columns"],
                     [(qty.X_B, 0, 0, 1.0, 0.0)])
    rows = [(0.4, r, 0, 1e-6, 0, lv["u_max"] - 50 * r**2, 0, 0)
            for r in (0.0005, 0.001, 0.002, 0.003, 0.006, 0.009)]
    st.write_samples(d / "samples/planeM.csv", PROBLEM["samples"]["planeM"]["columns"], rows)
    for name in ("inlet", "outlet"):
        st.write_samples(d / f"samples/{name}.csv", PROBLEM["samples"][name]["columns"],
                         [(0, 0, 0, area, q)])
    (d / "mesh.json").write_text(json.dumps({
        "format": "hexmesh.validation.mesh", "version": 1, "cells": lv["cells"],
        "groups": sorted(PROBLEM["boundaries"]),
        "quality": {"min_scaled_jacobian": lv["min_scaled_jacobian"]},
        "counts": {k: lv[k] for k in ("n_arc", "n_radial", "n_width", "n_height")},
        "files": {}}), encoding="utf-8")


def test_evaluate_from_hand_written_samples_gives_the_stored_verdict(tmp_path):
    run = _load("poiseuille_run", "validation/poiseuille/run.py")
    data = json.loads((ROOT / "validation/poiseuille/results.json").read_text(encoding="utf-8"))
    levels = []
    for lv in data["levels"]:
        d = tmp_path / lv["name"]
        _hand_written(d, lv)
        iface = _load("driver", "validation/tools/driver.py")
        st.run(iface.stages(run), iface.level(run, lv["name"], d), only=("evaluate",),
               say=lambda s: None)
        got = json.loads((d / "level.json").read_text(encoding="utf-8"))
        for key in ("dp", "u_max", "dp_err", "u_max_err", "area_err_signed",
                    "dp_err_q_signed", "u_max_err_q_signed", "q_err_signed", "re"):
            assert got[key] == pytest.approx(lv[key], rel=1e-9, abs=1e-15), (lv["name"], key)
        # the mesh reference: its stored error has the area's 4 digits (rounded levels)
        assert got["dp_err_mesh"] == pytest.approx(lv["dp_err_mesh"], abs=2e-5)
        assert "converged" not in got                 # no solver.json: no solver facts
        levels.append({**lv, **got})
    want = [(r["quantity"], r["verdict"]) for r in run.recheck(data)]
    got = [(r["quantity"], r["verdict"]) for r in run.recheck({**data, "levels": levels})]
    assert got == want and all(v == "pass" for _, v in got)


# --- the driver interface (task 0213) -------------------------------------------------

iface = _load("driver", "validation/tools/driver.py")
#: the drivers on the interface; 0213 ports the rest one by one
PORTED = ("poiseuille", "heated_rod", "layered_conduction", "rect_duct", "square_bend", "heated_pipe", "turbulent_pipe", "womersley", "stenosis", "stenosis_pulsatile", "helical_pipe", "mms", "turbulent_bend",
          "junction_loss", "taylor_bubble", "vattenfall_tee")


def _drivers_on_the_interface():
    return sorted(p.parent.name for p in (ROOT / "validation").glob("*/run.py")
                  if "LEVEL_ARGS" in p.read_text(encoding="utf-8"))


def test_the_ported_drivers_are_the_ones_on_the_interface():
    assert tuple(_drivers_on_the_interface()) == tuple(sorted(PORTED))


@pytest.mark.parametrize("case", PORTED)
def test_a_ported_driver_has_everything_the_interface_asks(case):
    drv = _load(f"{case}_run_iface", f"validation/{case}/run.py")
    assert iface.problems(drv) == []
    for name in drv.FILES:
        for path in drv.SOURCES.get(name, ()):
            assert Path(path).is_file(), (name, path)
    for stage in iface.STAGES[1:]:                     # every read is some stage's write
        written = {w for s in iface.STAGES for w in drv.FILES[s][1]}
        assert set(drv.FILES[stage][0]) <= written, stage


def test_a_module_without_the_names_is_not_a_driver():
    import types
    bad = types.SimpleNamespace(CASE="x", LEVEL_ARGS={"a": {}}, FILES={}, OPTIONAL={},
                                SOURCES={}, MSH="m", recheck=None,
                                **{s: None for s in iface.STAGES})
    got = iface.problems(bad)
    assert "FILES has no mesh" in got and "LEVEL_ARGS['a'] has no 'level'" in got
    assert iface.problems(types.SimpleNamespace()) [:2] == ["no CASE", "no LEVEL_ARGS"]


def test_a_mapped_starts_mesh_json_fits_the_schema(tmp_path, monkeypatch):
    """The helical pipe's mapped start keeps its source mesh's record in a
    file of its own, at the path the solver stages read: ``mesh.json``'s
    schema has no room for it.  A small rod stands in for the helix."""
    jsonschema = pytest.importorskip("jsonschema")
    mesh = _load("helical_pipe_mesh", "validation/helical_pipe/mesh.py")
    foam = _load("helical_pipe_openfoam", "validation/helical_pipe/openfoam.py")
    rod = _load("heated_rod_mesh", "validation/heated_rod/mesh.py")
    monkeypatch.setattr(mesh, "assembly", lambda n_arc: rod.assembly("uniform", 1))
    monkeypatch.setattr(mesh, "MAP_FROM", {8: 4})
    record = mesh.mesh(tmp_path, 1800, 8)
    jsonschema.validate(record, _schema("mesh.schema.json"))
    assert mesh.SOURCE_JSON == foam.SOURCE_JSON
    source = json.loads((tmp_path / foam.SOURCE_JSON).read_text(encoding="utf-8"))
    assert source["n_arc"] == 4 and (tmp_path / source["files"]["gmsh2"]).is_file()
    mesh.mesh(tmp_path, 1800, 12)                  # not mapped: the record goes
    assert not (tmp_path / foam.SOURCE_JSON).exists()


# --- the tee's realised flow (task 0200 step 7, decision 0063) --------------------

def test_the_tee_s_realised_re_comes_from_the_ports_flux():
    tq = _load("junction_loss_quantities", "validation/junction_loss/quantities.py")
    q_set = tq.U_TOTAL * math.pi * tq.R ** 2
    imposed = tq.realised("a")
    assert imposed["re"] == pytest.approx(tq.RE) and imposed["q"] == pytest.approx(q_set)
    assert "imposed" in imposed["from"]
    # Div a: a carries the total, inflow (negative out); 2 % short
    got = tq.realised("a", flux={"a": -0.98 * q_set, "b": 0.39 * q_set, "c": 0.59 * q_set})
    assert got["re_err_signed"] == pytest.approx(-0.02) and "samples" in got["from"]
    assert abs(got["re_err_signed"]) > tq.RE_LIMIT
    run = _load("junction_loss_run", "validation/junction_loss/run.py")
    row = run.re_row({"name": "x", "config": "div_a", "re": tq.RE, "flow": got})
    assert row["verdict"] == "fail" and "-2.00%" in row["value"]
    assert run.re_row({"name": "y", "config": "div_a", "re": tq.RE})["verdict"] == "pass"
