"""The validation command, ``python3 -m validation`` (decision 0061, task
0203): the start screen, ``list``, ``show``, ``doctor``'s diagnoses, ``run``
as stages (mocked: the real try-out is the local check's), ``check``, the
envelope under ``--json``, and the old ``validation.volunteer`` names.
"""

from __future__ import annotations

import io
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from validation import cli as vcli          # noqa: E402
from validation import volunteer as vol     # noqa: E402

P = vcli.PROG


class _Out:
    def __init__(self):
        self.buffer = io.BytesIO()

    def write(self, s):
        self.buffer.write(s.encode("utf-8"))
        return len(s)

    def flush(self):
        pass

    def isatty(self):
        return False

    def text(self):
        return self.buffer.getvalue().decode("utf-8")


@pytest.fixture
def run(monkeypatch):
    monkeypatch.delenv("HEXMESH_OUTPUT", raising=False)

    def go(*argv):
        o, e = _Out(), _Out()
        monkeypatch.setattr(sys, "stdout", o)
        monkeypatch.setattr(sys, "stderr", e)
        code = vcli.main([str(a) for a in argv])
        return code, o.text(), e.text()
    return go


# --- the start screen and help ----------------------------------------------

def test_no_arguments_gives_the_start_screen(run):
    code, out, err = run()
    assert code == 0 and err == ""
    for step in ("doctor", "list", "run poiseuille"):
        assert f"`{P} {step}`" in out
    assert "**Next:**" in out and "py -m validation" in out


def _helps():
    ap = vcli.parser()
    sub = next(a for a in ap._actions if a.dest == "command")
    return [ap.format_help()] + [p.format_help() for p in sub.choices.values()]


def test_help_has_examples_in_both_forms_and_no_task_numbers(run):
    for text in _helps() + [run()[1]]:
        assert not re.search(r"\b(task|decision)s? \d{4}", text, re.I), text
    for text in _helps()[1:-1]:                        # every command but dev
        assert "examples:" in text and "PowerShell" in text


# --- list and show ----------------------------------------------------------

def test_list_has_every_case_and_where_its_levels_run(run):
    code, out, _ = run("list")
    assert code == 0
    for name in vcli.cases_module().found(ROOT):
        assert f"| {name} " in out, name
    assert "1 try-out" in out and "### Export checks" in out
    assert f"`{P} show poiseuille`" in out             # the cheapest case first


def test_list_open_is_cheapest_first_with_the_command(run):
    code, out, _ = run("list", "--open")
    rows = [l for l in out.splitlines() if l.startswith("| ") and "run it" not in l]
    assert code == 0 and rows[0].startswith("| poiseuille ")
    assert f"`{P} run poiseuille --level try_np2`" in rows[0]
    nxt = out.split("**Next:**")[1]
    # the cheapest open level: the steady stenosis's k5, ~20 h (task 0197)
    assert f"`{P} run stenosis --level k5 --contribute" in nxt
    assert f"`{P} run poiseuille`: first, the try-out" in nxt


def test_show_is_the_case_sheet(run):
    code, out, _ = run("show", "poiseuille")
    assert code == 0 and out.startswith("## poiseuille: ")
    assert "verdict: **accepted**" in out and "### Gates" in out
    assert "| try_np2 " in out and "try-out" in out and "stored" in out and "Run it yourself" in out
    assert "`validation/poiseuille/README.md`" in out
    assert f"`{P} run poiseuille`: run it: try_np2" in out


def test_a_contributed_level_names_where_it_ran(run):
    out = run("show", "helical_pipe")[1]
    assert "contributed by" in out


def test_an_unknown_case_suggests_the_near_one(run):
    code, out, err = run("show", "helical")
    assert code == 1 and out == ""
    assert "no case 'helical'; did you mean 'helical_pipe'?" in err
    assert f"`{P} list`" in err and "Traceback" not in err


def test_json_gives_the_envelope(run, monkeypatch):
    code, out, _ = run("show", "poiseuille", "--json")
    d = json.loads(out)
    assert code == 0 and set(d) == {"version", "command", "ok", "result"}
    assert d["result"]["cheapest"] == "try_np2"
    monkeypatch.setenv("HEXMESH_OUTPUT", "json")
    assert json.loads(run("list")[1])["result"]["cases"]["poiseuille"]["verdict"] == "accepted"


# --- doctor -----------------------------------------------------------------

def _fake_run(answers):
    def run(argv, timeout=30):
        return answers.get(argv[1], (0, ""))
    return run


def _no_found_runner(monkeypatch, docker: bool):
    monkeypatch.delenv("HEXMESH_OPENFOAM", raising=False)
    from hexmesh.study import openfoam as of
    monkeypatch.setattr(of, "OPENFOAM_RC", Path("/nonexistent/bashrc"))
    which = {"docker": "/usr/bin/docker"} if docker else {}
    monkeypatch.setattr(vol.shutil, "which", lambda name: which.get(name))
    return lambda name: which.get(name)


def test_doctor_without_docker_says_install_it(monkeypatch):
    which = _no_found_runner(monkeypatch, docker=False)
    [c] = vcli.runner_checks(which=which, run=_fake_run({}))
    assert c["status"] == "fail" and "install Docker" in c["fix"]


def test_doctor_with_docker_stopped_says_start_it(monkeypatch):
    which = _no_found_runner(monkeypatch, docker=True)
    checks = vcli.runner_checks(which=which, run=_fake_run(
        {"info": (1, "Cannot connect to the Docker daemon. Is the docker daemon running?")}))
    assert checks[0]["name"] == "Docker" and checks[0]["status"] == "fail"
    assert "start Docker Desktop" in checks[0]["fix"]


def test_doctor_with_docker_running_and_no_image_warns(monkeypatch):
    which = _no_found_runner(monkeypatch, docker=True)
    checks = vcli.runner_checks(which=which, run=_fake_run(
        {"info": (0, "29.1.3"), "image": (1, "No such image")}))
    assert [c["status"] for c in checks] == ["ok", "warn"]
    assert "docker pull" in checks[1]["fix"]


def test_doctor_with_the_wrong_openfoam_on_path_uses_docker(monkeypatch):
    monkeypatch.delenv("HEXMESH_OPENFOAM", raising=False)
    which = {"gmshToFoam": "/usr/bin/gmshToFoam", "docker": "/usr/bin/docker"}
    monkeypatch.setattr(vol.shutil, "which", lambda name: which.get(name))
    checks = vcli.runner_checks(which=which.get, run=_fake_run({"info": (0, "29")}),
                                version_of=lambda spec: "v1912")
    assert checks[0]["ok"]
    assert "OpenFOAM on PATH (`/usr/bin/gmshToFoam`) is OpenFOAM v1912" in checks[0]["detail"]
    assert "`run` uses Docker" in checks[0]["detail"]


def test_doctor_warns_on_numpy_1(monkeypatch):
    checks = vcli.doctor(numpy_version="1.26.4", gmsh=vcli._check("gmsh", "ok", "4.12.1"),
                         runner=[], free_gb=10, cores=4)
    numpy = next(c for c in checks if c["name"] == "NumPy")
    assert numpy["status"] == "warn" and not numpy["required"]
    assert "pip gives volunteers NumPy 2" in numpy["detail"]
    assert 'pip install "numpy>=2"' in numpy["fix"]


def test_doctor_not_ready_exits_2_with_the_fixes(run, monkeypatch):
    real = vcli.doctor
    monkeypatch.setattr(vcli, "doctor", lambda: real(
        numpy_version="2.1.0", gmsh=vcli._check("gmsh", "ok", "4.12.1"),
        runner=[vcli._check("Docker", "fail", "installed, but not running", "start Docker")],
        free_gb=10, cores=4))
    code, out, _ = run("doctor")
    assert code == 2 and "| Docker " in out and "FAIL" in out
    assert "**Docker**: start Docker" in out and f"`{P} doctor`: after the fixes" in out


# --- run --------------------------------------------------------------------

@pytest.fixture
def stages(monkeypatch, tmp_path):
    """``run``'s stages, recorded instead of run."""
    monkeypatch.chdir(tmp_path)
    done = []
    monkeypatch.setattr(vcli, "resolve_runner", lambda c, given: "docker:img")
    monkeypatch.setattr(vol, "cmd_prepare", lambda a: done.append(("prepare", a.level, a.np))
                        or (Path(a.dir).mkdir(parents=True) or
                            (Path(a.dir) / vol.STATE).write_text("{}", encoding="utf-8")))
    monkeypatch.setattr(vol, "cmd_run", lambda a: done.append(("run",)) or
                        print("finished; next: python3 -m validation.volunteer collect x"))
    def collect(a):                       # writes where run tells it, as the real one does
        done.append(("collect", a.delete))
        (Path(a.out) / "rec.contrib.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(vol, "cmd_collect", collect)
    monkeypatch.setattr(vol, "check", lambda p: (True, ["poiseuille try_np2: OpenFOAM v2406",
                                                        "a try-out: nothing is stored",
                                                        "accepted"]))
    return done


def test_run_takes_the_cheapest_level_and_ends_with_the_verdict(run, stages):
    code, out, err = run("run", "poiseuille", "--np", "2")
    assert code == 0
    assert stages == [("prepare", "try_np2", 2), ("run",), ("collect", False)]
    assert out.startswith("## poiseuille try_np2: accepted")
    assert "A try-out: nothing to send." in out and f"`{P} list --open`" in out
    assert "[1/4] prepare" in err and "[4/4] check" in err
    assert "next: python3 -m validation.volunteer" not in err + out     # the old hints


def test_without_contribute_no_file_is_left(run, stages, tmp_path):
    """Decision 0061, task 0213: the contribution file only with --contribute.
    Without it, the record is checked inside the run folder and goes with it."""
    code, out, _ = run("run", "turbulent_bend", "--level", "transient_fixed_k3")
    assert code == 0 and stages[-1] == ("collect", False)
    assert not list(tmp_path.glob("*.contrib.json"))
    assert not (tmp_path / "runs" / "turbulent_bend-transient_fixed_k3").exists()
    assert "No contribution file: that takes `--contribute`." in out
    code, out, _ = run("run", "turbulent_bend", "--level", "transient_fixed_k3", "--keep")
    assert not list(tmp_path.glob("*.contrib.json"))
    assert list((tmp_path / "runs" / "turbulent_bend-transient_fixed_k3").glob("*.contrib.json"))


def test_contribute_writes_the_file_here(run, stages, tmp_path):
    code, out, _ = run("run", "turbulent_bend", "--level", "transient_fixed_k3", "--contribute")
    assert code == 0 and stages[-1] == ("collect", True)        # the run folder goes after
    assert [p.name for p in tmp_path.glob("*.contrib.json")] == ["rec.contrib.json"]
    assert "Send it with the volunteer run form: " in out and "template=volunteer-run.yml" in out


@pytest.mark.parametrize("argv", [("poiseuille", "--level", "coarse"),      # stages
                                  ("junction_loss",)])                        # no open level
def test_contribute_is_refused_on_a_level_not_open(run, stages, argv):
    code, out, err = run("run", *argv, "--contribute")
    assert code != 0 and not stages
    assert "--contribute is for a level open to volunteers" in err + out
    assert f"{P} list --open" in err + out


def test_run_says_the_processes_it_uses_beside_the_cards_estimate(run, stages, monkeypatch):
    """--np is what the run uses; the card's time is for the card's cores, and
    more processes than physical cores is warned about."""
    import hexmesh.study.openfoam as hof
    monkeypatch.setattr(hof, "physical_cores", lambda: 8)
    code, _, err = run("run", "poiseuille", "--np", "20")
    assert code == 0 and stages[0] == ("prepare", "try_np2", 20)
    assert "poiseuille try_np2: 20 MPI processes; the card estimates" in err
    assert "on 2 cores;" in err and "about ~" not in err
    assert "warning: 20 MPI processes on 8 physical cores" in err
    code, _, err = run("run", "poiseuille", "--np", "2")
    assert "2 MPI processes, the card estimates" in err and "physical cores" not in err


def test_run_resumes_a_prepared_level(run, stages, tmp_path):
    d = tmp_path / "runs" / "poiseuille-try_np2"
    d.mkdir(parents=True)
    (d / vol.STATE).write_text("{}", encoding="utf-8")
    code, _, err = run("run", "poiseuille")
    assert code == 0 and stages[0] == ("run",) and "prepare: done before" in err


def test_ctrl_c_says_rerun_the_same_command(run, stages, monkeypatch):
    def stop(a):
        raise KeyboardInterrupt
    monkeypatch.setattr(vol, "cmd_run", stop)
    code, _, err = run("run", "poiseuille")
    assert code == 130 and f"Rerun the same command to continue: {P} run poiseuille" in err


def test_the_tee_runs_as_stages_its_quickest_level_first(run, monkeypatch):
    """The tee is on the stage interface (task 0213): ``run`` takes its
    quickest stored level, the fixed wall's steady k = 1."""
    got = []
    monkeypatch.setattr(vcli, "_run_stages", lambda args, c, drv, level: got.append(level)
                        or (True, {}, vcli.out.Doc()))
    code, _, err = run("run", "junction_loss")
    assert code == 0 and got == ["fixed_div_a_q0.6_k1"]
    assert "its quickest level, fixed_div_a_q0.6_k1" in err


def test_the_tee_declares_every_stored_level_it_can_run():
    """Each stored level but the 0050 Q5 stop study (a method the driver no
    longer has) is a level of the driver, under the name it was stored as."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("jl_run", ROOT / "validation/junction_loss/run.py")
    jl = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(jl)
    data = json.loads((ROOT / "validation/junction_loss/results.json").read_text(encoding="utf-8"))
    missing = [lv["name"] for lv in data["levels"] if lv["name"] not in jl.LEVEL_ARGS]
    assert missing == ["q5stop_fixed_div_a_q0.6_k1"]
    for name, a in jl.LEVEL_ARGS.items():
        assert jl.level_args(a["config"], a["q"], a["k"], a["re"], a["model"], a["transient"],
                             a["wall"], a["family"], a["accurate"]) == a, name


def test_run_a_staged_case_without_a_level_takes_its_quickest(run, monkeypatch):
    """``run <case>`` runs something for every case: the quickest level."""
    got = []
    monkeypatch.setattr(vcli, "_run_stages", lambda args, c, drv, level: got.append(level)
                        or (True, {}, vcli.out.Doc()))
    code, _, err = run("run", "heated_pipe")
    assert code == 0 and got == ["k1"] and "its quickest level, k1" in err


def test_run_an_unknown_level(run):
    code, _, err = run("run", "poiseuille", "--level", "nope")
    assert code == 1 and f"`{P} show poiseuille`" in err


# --- check, dev and the old names -------------------------------------------

def test_check_a_missing_file(run):
    code, _, err = run("check", "missing.contrib.json")
    assert code == 1 and "no file 'missing.contrib.json'" in err


def test_dev_holds_the_maintainers_tools():
    sub = next(a for a in vcli.parser()._actions if a.dest == "command")
    tool = next(a for a in sub.choices["dev"]._actions if a.dest == "tool")
    assert list(tool.choices) == ["docs", "recheck", "plots", "summary", "local-check"]


def test_the_old_volunteer_names_say_the_new_command(capsys):
    assert vol.main(["list"]) == 0
    assert f"`{vcli.PROG} list --open`" in capsys.readouterr().err   # py on Windows
    assert set(vol.NEW_NAMES) == {"list", "info", "check", "docs"}   # not prepare, run, collect


def test_every_command_has_its_envelope(run, monkeypatch, stages):
    real = vcli.doctor
    monkeypatch.setattr(vcli, "doctor", lambda: real(
        numpy_version="2.1.0", gmsh=vcli._check("gmsh", "ok", "4.12.1"), runner=[],
        free_gb=10, cores=4))
    for argv, ok in ((["doctor"], True), (["list", "--open"], True), (["show", "poiseuille"], True),
                     (["run", "poiseuille"], True), (["check", "nope.json"], False), ([], True)):
        d = json.loads(run(*argv, "--json")[1])
        assert d["ok"] is ok and set(d) == {"version", "command", "ok",
                                            "result" if ok else "error"}, argv


# --- run, as stages (task 0198) ---------------------------------------------------

@pytest.mark.parametrize("argv, says", [
    (["--stage", "mesh"], "the stage options need --level"),
    (["--level", "coarse", "--stage", "solve"], "no stage 'solve'"),
    (["--level", "corse", "--stage", "mesh"], "did you mean 'coarse'?"),
    (["--level", "coarse", "--from", "plot", "--to", "mesh"], "--from plot comes after --to mesh"),
])
def test_run_stage_mistakes_are_one_line(run, tmp_path, argv, says):
    code, out, err = run("run", "poiseuille", "--dir", tmp_path / "x", *argv)
    assert code == 1 and says in err and "Traceback" not in err


@pytest.fixture
def no_stages(monkeypatch):
    """Every case runs as stages since task 0213; a driver without the
    interface (a new case's, say) stands in."""
    import types
    monkeypatch.setattr(vol, "driver", lambda case: types.SimpleNamespace())


def test_stage_options_on_a_case_without_stages_say_so(run, tmp_path, no_stages):
    code, _, err = run("run", "junction_loss", "--level", "k1", "--stage", "mesh",
                       "--dir", tmp_path / "x")
    assert code == 1 and "doesn't run as stages yet" in err


def test_run_a_mesh_stage_alone_keeps_the_level(run, tmp_path):
    d = tmp_path / "coarse"
    code, out, _ = run("run", "poiseuille", "--level", "coarse", "--stage", "mesh", "--dir", d)
    assert code == 0, out
    assert "| mesh  | ran |" in out
    assert (d / "mesh.json").is_file() and (d / "stamps/mesh.json").is_file()
    code, out, _ = run("run", "poiseuille", "--level", "coarse", "--stage", "mesh", "--dir", d)
    assert code == 0 and "skipped" in out
    code, _, err = run("run", "poiseuille", "--level", "coarse", "--stage", "evaluate",
                       "--dir", d)
    assert code == 1 and "the extract stage writes: run it first" in err


def test_a_reproduce_quantity_may_be_nested():
    assert vcli._quantity({"all": {"l2": 0.5}, "f": 2.0}, "all.l2") == 0.5
    assert vcli._quantity({"f": 2.0}, "f") == 2.0
    assert vcli._quantity({"f": 2.0}, "all.l2") is None


def test_a_quantity_the_stored_level_lacks_is_not_compared():
    """Womersley's k2-dt2 is stored as a summary, without the amplitude:
    the amplitude isn't compared, the profile error is."""
    drv = vol.driver("womersley")
    new = {"dpdx_amplitude": 1.0, "profile_max_all": 0.00649}
    ok, rows, _ = vcli._reproduce(drv, "womersley", "k2-dt2", new)
    assert ok and [r[-1] for r in rows] == ["not compared", "yes"]


@pytest.mark.parametrize("case", ["poiseuille", "heated_rod", "layered_conduction", "rect_duct",
                                  "square_bend", "heated_pipe", "turbulent_pipe", "womersley",
                                  "stenosis", "stenosis_pulsatile", "helical_pipe", "mms",
                                  "turbulent_bend"])
def test_every_reproduce_quantity_is_a_stored_number(case):
    """What ``run --level`` compares (a driver's REPRODUCE) is a number in
    the stored levels that have it, and most have it (a dotted name goes
    into nested values)."""
    drv = vol.driver(case)
    data = json.loads((ROOT / "validation" / case / "results.json").read_text(encoding="utf-8"))
    for q in getattr(drv, "REPRODUCE", {}):
        got = [vcli._quantity(lv, q) for lv in data["levels"]]
        have = [v for v in got if v is not None]
        assert len(have) > len(got) / 2, q
        assert all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in have), q


# --- compare: another solver's samples (task 0200) ----------------------------------

def test_compare_our_own_samples_gives_the_stored_level(run, tmp_path):
    """One level of three: its values beside ours, and the series gates not
    judged (decision 0063)."""
    code, out, err = run("compare", "poiseuille", ROOT / "validation/poiseuille/example_samples/coarse",
                         "--level", "coarse", "--dir", tmp_path / "c")
    assert code == 0, err
    assert "**The same values as ours.**" in out
    assert "| dp_err_q_signed    | 0.01607" in out
    assert "not judged (needs medium, fine)" in out and "**Verdict: incomplete.**" in out
    assert "miss" not in out
    assert (tmp_path / "c/plots/profile.png").is_file()


def test_compare_a_whole_series_judges_the_gates_on_it_alone(run, tmp_path):
    """Three levels of hand-written samples, from the stored levels: the
    stored verdict, from the user's levels only."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("tvs", ROOT / "tests/validation_suite/test_validation_stages.py")
    tvs = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tvs)
    data = json.loads((ROOT / "validation/poiseuille/results.json").read_text(encoding="utf-8"))
    argv = ["compare", "poiseuille", "--dir", tmp_path / "c", "--json"]
    for lv in data["levels"]:
        tvs._hand_written(tmp_path / "in" / lv["name"], lv)
        argv += ["--level", lv["name"], tmp_path / "in" / lv["name"]]
    code, out, err = run(*argv)
    assert code == 0, err
    got = json.loads(out)["result"]
    assert got["verdict"] == "pass" and got["missing"] == []
    want = [(r["quantity"], r["verdict"] or "reported")
            for r in vcli._stage_driver("poiseuille").recheck(data)]
    assert [(g[0], g[2]) for g in got["gates"]] == want
    assert {v for _, v in want} == {"pass"}


def test_compare_takes_the_samples_once(run, tmp_path):
    code, _, err = run("compare", "poiseuille", tmp_path, "--level", "coarse", tmp_path)
    assert code == 1 and "not both" in err


def test_compare_names_a_missing_samples_file(run, tmp_path):
    src = tmp_path / "mine"
    src.mkdir()
    (src / "planeM.csv").write_text("x\n", encoding="utf-8")
    code, _, err = run("compare", "poiseuille", src, "--level", "coarse", "--dir", tmp_path / "c")
    assert code == 1 and "no planeA.csv, planeB.csv, inlet.csv, outlet.csv in" in err


def test_compare_one_file_for_a_case_with_several_asks_for_the_directory(run, tmp_path):
    code, _, err = run("compare", "poiseuille",
                       ROOT / "validation/poiseuille/example_samples/coarse/planeM.csv")
    assert code == 1 and "poiseuille reads 5 samples files, not one" in err


def test_compare_a_case_without_stages_says_so(run, tmp_path, no_stages):
    code, _, err = run("compare", "junction_loss", tmp_path)
    assert code == 1 and "doesn't run as stages yet" in err


def test_bundle_holds_our_mesh_the_problem_the_reference_and_the_samples(run, tmp_path):
    code, out, err = run("bundle", "poiseuille", "--level", "coarse", "--out", tmp_path)
    assert code == 0, err
    b = tmp_path / "poiseuille-coarse"
    assert (tmp_path / "poiseuille-coarse.zip").is_file()
    for f in ("mesh/mesh.msh", "mesh/mesh41.msh", "mesh/mesh.unv", "mesh/mesh.su2",
              "mesh/mesh.json", "problem.json", "reference.csv", "README.md",
              "samples/planeM.csv"):
        assert (b / f).is_file(), f
    assert "MARKER_TAG= fluid_inlet" in (b / "mesh/mesh.su2").read_text(encoding="utf-8")
    readme = (b / "README.md").read_text(encoding="utf-8")
    assert "| `fluid_wall` | no-slip | `U` noSlip" in readme and "`CS_SMOOTHWALL`" in readme
    assert "compare poiseuille <your samples directory> --level coarse" in readme
    assert not list(tmp_path.glob(".poiseuille-*"))            # the mesh stage's directory


def test_bundle_samples_compare_as_ours(run, tmp_path):
    run("bundle", "poiseuille", "--level", "coarse", "--out", tmp_path)
    code, out, _ = run("compare", "poiseuille", tmp_path / "poiseuille-coarse",
                       "--level", "coarse", "--dir", tmp_path / "c")
    assert code == 0 and "**The same values as ours.**" in out


# --- sheet: a case's sheet (task 0199) -----------------------------------------------

def test_sheet_gives_the_question_conditions_and_gates(run):
    code, out, err = run("sheet", "stenosis")
    assert code == 0, err
    assert "**The question.** Does steady laminar flow" in out
    assert "| inlet " in out and "reattachment, u(0.48 D) = 0 (k4)" in out


def test_sheet_of_an_export_check_says_it_has_none(run):
    code, _, err = run("sheet", "su2_poiseuille")
    assert code == 1 and "has no sheet (an export check)" in err


def test_show_reads_the_sheet(run):
    code, out, _ = run("show", "stenosis")
    assert code == 0 and "**The question.**" in out and "| 10.970 D, -0.49%" in out


def test_compare_a_series_that_misses_a_gate_fails(run, tmp_path):
    """The fine level's Δp 2 % high: its |error| misses < 1 %, and the
    verdict is fail, with exit code 1."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("tvs", ROOT / "tests/validation_suite/test_validation_stages.py")
    tvs = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tvs)
    data = json.loads((ROOT / "validation/poiseuille/results.json").read_text(encoding="utf-8"))
    argv = ["compare", "poiseuille", "--dir", tmp_path / "c", "--json"]
    for lv in data["levels"]:
        lv = {**lv, "dp": lv["dp"] * (1.02 if lv["name"] == "fine" else 1)}
        tvs._hand_written(tmp_path / "in" / lv["name"], lv)
        argv += ["--level", lv["name"], tmp_path / "in" / lv["name"]]
    code, out, _ = run(*argv)
    got = json.loads(out)["result"]
    assert code == 1 and got["verdict"] == "fail"
    failed = {g[0] for g in got["gates"] if g[2] == "fail"}
    assert {"dp, fine |error|", "dp, extrapolated"} <= failed
    assert not any(n.startswith("u_max") for n in failed)


def test_a_stored_level_s_wall_time_is_its_stages(tmp_path):
    """``run --store`` makes its store after the stages, so the store's
    clock would give about 0 s (task 0120: k1's 13.8 h stored as 0.0002 s).
    The wall time is the stamped stages' seconds; none stamped, none."""
    from types import SimpleNamespace
    st = vol.driver_interface().st
    lv = SimpleNamespace(dir=tmp_path)
    assert vcli._stages_s(st, lv, ("mesh", "run")) is None
    (tmp_path / "stamps").mkdir()
    for name, s in (("mesh", 84.25), ("run", 48000.0)):
        (tmp_path / "stamps" / f"{name}.json").write_text(json.dumps({"seconds": s}),
                                                          encoding="utf-8")
    (tmp_path / "stamps" / "plot.json").write_text("{}", encoding="utf-8")
    assert vcli._stages_s(st, lv, ("mesh", "setup", "run", "plot")) == 48084.2
