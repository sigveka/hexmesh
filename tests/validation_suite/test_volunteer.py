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
"""
Volunteer runs (decision 0044; task 0119): the runners, the cards and
VOLUNTEERS.md, the mesh hash, the job script, and ``check`` accepting a
good contribution and rejecting tampered ones.  No OpenFOAM: the check's
mesh hash is given, not meshed.
"""

import copy
import importlib.util
import json
import os
import pathlib
import re
import shutil
import shlex
import subprocess
import sys

import pytest

from hexmesh.study import openfoam as of

ROOT = pathlib.Path(__file__).resolve().parents[2]


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


vol = _load("volunteer", "validation/volunteer.py")


@pytest.fixture
def restore_runner():
    before = of.runner()
    yield
    of.set_runner(before)


# --- runners ----------------------------------------------------------------------

def test_path_runner_runs_the_command_as_it_is(restore_runner):
    of.set_runner("path")
    assert of._argv("checkMesh", pathlib.Path("/tmp")) == ["bash", "-c", "checkMesh"]


def test_apptainer_runner_mounts_as_docker_does(restore_runner, tmp_path):
    of.set_runner("apptainer:docker://opencfd/openfoam-default:2406")
    case, mesh = tmp_path / "case", tmp_path / "mesh"
    argv = of._argv(f"gmshToFoam {mesh / 'x.msh'}", case, mounts=[mesh])
    assert argv[:3] == ["apptainer", "exec", "--cleanenv"]
    binds = [argv[i + 1] for i, a in enumerate(argv) if a == "--bind"]
    assert binds == [f"{case}:/work/0", f"{mesh}:/work/1"]
    assert argv[argv.index("--pwd") + 1] == "/work/0"
    assert "docker://opencfd/openfoam-default:2406" in argv
    assert argv[-1].endswith("gmshToFoam /work/1/x.msh") and "bashrc" in argv[-1]


@pytest.mark.posix_only                        # runs `true` (task 0173)
def test_only_docker_names_containers(restore_runner, tmp_path, monkeypatch):
    """``foam`` stops a named Docker container on interrupt; other
    runners' commands are its children."""
    seen = []
    monkeypatch.setattr(of, "_argv", lambda cmd, cwd, mounts=(), name=None:
                        seen.append(name) or ["true"])
    for spec in ("path", "apptainer:x.sif", of.V2406):
        of.set_runner(spec)
        of.foam("true", tmp_path, log="log.x")
    assert seen[0] is None and seen[1] is None and seen[2].startswith("hexmesh-")


@pytest.mark.parametrize("bad", ["apptainer:", "path:x", "singularity:x", "Docker:x"])
def test_bad_new_runners_rejected(restore_runner, bad):
    with pytest.raises(ValueError, match="apptainer:<image>"):
        of.set_runner(bad)


def test_native_bashrc_is_configurable(tmp_path):
    rc = tmp_path / "bashrc"
    out = subprocess.run(
        [sys.executable, "-c", "from hexmesh.study import openfoam as of; print(of.OPENFOAM_RC)"],
        capture_output=True, text=True, cwd=ROOT,
        env={**os.environ, "HEXMESH_OPENFOAM_RC": str(rc), "PYTHONPATH": str(ROOT)})
    assert out.stdout.strip() == str(rc)


@pytest.mark.parametrize("got, ok", [("v2406", True), ("2406", True), ("v2312", False),
                                     ("", False)])
def test_require_version(monkeypatch, got, ok):
    monkeypatch.setattr(of, "_probe_version", lambda: (got, ""))
    if ok:
        assert of.require_version("v2406") == got
    else:
        with pytest.raises(ValueError, match="needs OpenFOAM v2406") as e:
            of.require_version("v2406")
        assert e.value.code == "openfoam_version_mismatch"
    assert of.require_version("v2406", allow_other=True) == got


# --- cards and VOLUNTEERS.md ------------------------------------------------------------

def test_every_requirement_says_where_it_comes_from():
    cards = vol.cards()
    assert "helical_pipe" in cards
    for case, card in cards.items():
        drv = vol.driver(case)
        for name, level in card["levels"].items():
            drv.check_level(name)                              # a level the driver knows
            assert {"cores", "wall_time", "peak_memory", "peak_disk"} <= set(level["requirements"])
            for key, req in level["requirements"].items():
                assert req["basis"] in vol.BASES, (case, name, key)
                assert isinstance(req["value"], (int, float)) and req["value"] > 0, (case, key)
                assert req["how"] and "MEASURE" not in req["how"], (case, key)


def test_volunteers_md_is_current():
    assert vol.DOC.read_text(encoding="utf-8") == vol.render(), (
        "validation/VOLUNTEERS.md is stale: run python3 -m validation.volunteer docs")


def test_volunteer_text_has_no_task_numbers():
    assert not re.search(r"\b(task|decision) \d{4}\b", vol.render(), re.I)


@pytest.mark.posix_only
def test_job_script_is_bash_with_slurm_directives(tmp_path):
    req = vol.card("helical_pipe")["levels"]["re3000_n24"]["requirements"]
    text = vol.job_script("helical_pipe", "re3000_n24", tmp_path, req, 4)
    assert "#SBATCH --ntasks=4" in text and "#SBATCH --time=" in text and "#SBATCH --mem=" in text
    assert text.rstrip().endswith(f"validation.volunteer run {shlex.quote(str(tmp_path))}")
    path = tmp_path / "job.sh"
    path.write_text(text, encoding="utf-8", newline="\n")
    assert subprocess.run(["bash", "-n", str(path)]).returncode == 0



# --- the command line, for people (task 0160) ------------------------------------------

@pytest.fixture
def no_runner(monkeypatch):
    """A runner is never looked for: a name mistake is caught before it."""
    def touched(*a, **k):
        raise AssertionError("the runner was touched")
    monkeypatch.setattr(vol, "pick_runner", touched)
    monkeypatch.setattr(vol, "use_runner", touched)


def _cli(capsys, *argv) -> tuple[int, str]:
    """The exit code and stderr, without the notice the old names print
    (decision 0061; tested in test_validation_cli)."""
    code = vol.main([str(a) for a in argv])
    out = capsys.readouterr()
    return code, "\n".join(l for l in out.err.strip().splitlines()
                            if not l.startswith("note: the validation command is now"))


@pytest.mark.parametrize("argv, says", [
    (("prepare", "helical_pipe", "re3000", "--dir", "{tmp}/run"),
     "unknown level 're3000' for helical_pipe; did you mean 're3000_n24'? Levels: re3000_n24."),
    (("prepare", "helical", "re3000_n24", "--dir", "{tmp}/run"),
     "unknown case 'helical'; did you mean 'helical_pipe'?"),
    (("info", "helical_pipe", "re3000"), "did you mean 're3000_n24'?"),
    (("run", "helical_pipe", "re3000_n24"), "run takes the directory `prepare --dir` made"),
    (("collect", "helical_pipe"), "collect takes the directory `prepare --dir` made"),
    (("run", "{tmp}/nothere"), "isn't a prepared run directory"),
    (("check", "{tmp}/nothere.contrib.json"), "no file"),
])
def test_a_mistake_is_one_line_naming_the_fix(capsys, tmp_path, no_runner, argv, says):
    code, err = _cli(capsys, *(a.format(tmp=tmp_path) for a in argv))
    assert code == 2 and says in err, err
    assert len(err.splitlines()) == 1 and "Traceback" not in err
    assert not (tmp_path / "run").exists()


def test_a_runner_error_is_one_line(capsys, tmp_path, monkeypatch):
    """The names are right, OpenFOAM isn't: the StudyError is one line."""
    from hexmesh.study.definition import StudyError
    def wrong_version(*a, **k):
        raise StudyError("runner 'path' has no OpenFOAM; this needs OpenFOAM v2406",
                         code="openfoam_version_mismatch", hint="pick a runner with OpenFOAM v2406")
    monkeypatch.setattr(vol, "pick_runner", lambda c, given: "path")
    monkeypatch.setattr(vol, "use_runner", wrong_version)
    code, err = _cli(capsys, "prepare", "helical_pipe", "re3000_n24", "--dir", tmp_path / "run")
    assert code == 2 and len(err.splitlines()) == 1 and "Traceback" not in err
    assert "needs OpenFOAM v2406; pick a runner" in err


def test_a_level_the_driver_builds_but_the_card_does_not_offer_is_allowed(monkeypatch):
    """A stored level (re1800_n12) still prepares, with no requirements."""
    assert vol.offered_level("helical_pipe", "re1800_n12") is None
    assert vol.offered_level("helical_pipe", "re3000_n24")["requirements"]["cores"]["value"] == 4


def test_list_and_info_fit_a_terminal(capsys):
    for argv in (("list",), ("info", "helical_pipe")):
        assert vol.main(list(argv)) == 0
        out = capsys.readouterr().out
        assert out and max(map(len, out.splitlines())) <= vol.WIDTH, argv
        assert "|---" not in out and "$" not in out
    assert vol.main(["list"]) == 0
    out = capsys.readouterr().out
    assert (f"{vol.PROG} prepare helical_pipe re3000_n24 --dir run/" in out   # python on Windows
            and "git clone --branch volunteer-5" in out)


def test_help_shows_the_commands(capsys):
    with pytest.raises(SystemExit) as e:
        vol.main(["-h"])
    out = capsys.readouterr().out
    assert e.value.code == 0 and "prepare <case> <level> --dir run/" in out
    assert "sbatch run/job.sh" in out and "decision" not in out
    with pytest.raises(SystemExit):
        vol.main(["run", "-h"])
    assert "the directory `prepare --dir` made; job.sh calls this" in capsys.readouterr().out


def test_card_note_and_the_page_say_the_same():
    """One instruction for the version: git clone --branch <tag> (task 0160),
    with the one tag every open level runs from (task 0206)."""
    c = vol.card("helical_pipe")
    assert "git clone --branch" in c["hexmesh"]["note"] and "checkout" not in c["hexmesh"]["note"]
    assert "git clone --branch volunteer-5 " in vol.render()

# --- the mesh hash -------------------------------------------------------------------

MSH = ("$MeshFormat\n2.2 0 8\n$EndMeshFormat\n{comments}$PhysicalNames\n1\n3 1 \"fluid\"\n"
       "$EndPhysicalNames\n$Nodes\n2\n1 0 0 {z}\n2 0.1 -0 0\n$EndNodes\n$Elements\n1\n"
       "1 15 2 1 1 1\n$EndElements\n")
COMMENTS = "$Comments\ngenerated by hexmesh {v} (gmsh {g})\n$EndComments\n"


def test_mesh_hash_ignores_comments_line_endings_and_last_digits(tmp_path):
    """gmsh 4.15.2 writes a few coordinates one unit in the last place
    away from 4.12.1's: the same mesh."""
    a, b, c, d, e = (tmp_path / f"{x}.msh" for x in "abcde")
    a.write_text(MSH.format(comments=COMMENTS.format(v="0.5.0", g="4.12.1"), z="0.0612397775904346"),
                 encoding="utf-8", newline="\n")
    b.write_text(MSH.format(comments=COMMENTS.format(v="0.6.0", g="4.15.2"),
                            z="0.06123977759043459"), encoding="utf-8",
                 newline="\r\n")
    c.write_text(MSH.format(comments="", z="0.0612397775904346"), encoding="utf-8", newline="\n")
    d.write_text(MSH.format(comments="", z="0.0612397776"), encoding="utf-8", newline="\n")
    assert vol.mesh_hash(a) == vol.mesh_hash(b) == vol.mesh_hash(c) != vol.mesh_hash(d)
    e.write_text(a.read_text(encoding="utf-8").replace("1 15 2 1 1 1", "1 15 2 1 1 2"),
                 encoding="utf-8", newline="\n")
    assert vol.mesh_hash(e) != vol.mesh_hash(a)                   # elements count


# --- check ----------------------------------------------------------------------------

jsonschema = pytest.importorskip("jsonschema")
HASH = "ab" * 32
#: a format-2 fingerprint (task 0207) for the tests that don't mesh
FP = {"format": 2, "topology": "ef" * 32, "size": 1.0, "sha256": HASH,
      "moments": {"all": {"n": 2, "sum": [0.1, 0.0, 0.0], "sum2": [0.01, 0, 0, 0, 0, 0]}}}
LEVEL = "re1800_n12"


@pytest.fixture
def stored_copy(tmp_path):
    path = tmp_path / "results.json"
    shutil.copy(ROOT / "validation/helical_pipe/results.json", path)
    return path


def _contribution(results_path) -> dict:
    """A contribution carrying the stored level, as a volunteer's would."""
    level = next(lv for lv in json.loads(results_path.read_text(encoding="utf-8"))["levels"]
                 if lv["name"] == LEVEL)
    values = {k: v for k, v in level.items() if k not in ("name", "precision", "environment")}
    return {"format": vol.CONTRIB_FORMAT, "version": 1, "case": "helical_pipe", "level": LEVEL,
            "results": values, "extra": {},
            "environment": {**level["environment"], "date": "2026-11-10"},
            "mesh": {"sha256": HASH, "method": vol.HASH_METHOD,
                     "check": {"mesh_ok": True, "cells_foam": values["cells"]}},
            "run": {"cores": 4, "runs": 1, "wall_s": 600.0, "peak_memory_gb": 1.2,
                    "peak_memory_how": "test", "allow_version": False},
            "log_tail": ["End"], "contributor": {"name": "A. Volunteer"}}


def _check(tmp_path, contrib, results, **kw):
    path = tmp_path / "x.contrib.json"
    path.write_text(json.dumps(contrib), encoding="utf-8")
    return vol.check(path, results=results, hasher=lambda case, level: HASH, **kw)


def test_a_good_contribution_is_accepted_and_merged(tmp_path, stored_copy):
    contrib = _contribution(stored_copy)
    ok, lines = _check(tmp_path, contrib, stored_copy, merge=True)
    assert ok, lines
    assert "mesh hash matches" in "\n".join(lines) and lines[-1].startswith("merged into")
    merged = next(lv for lv in json.loads(stored_copy.read_text(encoding="utf-8"))["levels"]
                  if lv["name"] == LEVEL)
    assert merged["f"] == contrib["results"]["f"]
    assert merged["environment"]["contributed"]["name"] == "A. Volunteer"


def test_a_contribution_with_the_old_names_is_merged_with_the_new(tmp_path, stored_copy):
    """Task 0173: the volunteer tags predate task 0166's renames, so a
    contribution says ``nang``/``nrad``; it is checked and stored under
    today's names (``n_arc``/``n_radial``), strings included."""
    contrib = _contribution(stored_copy)
    new_to_old = {v: k for k, v in vol.OLD_NAMES.items()}
    contrib["results"] = {new_to_old.get(k, k): v for k, v in contrib["results"].items()}
    contrib["results"]["init_from"] = "nang 8, mapped"
    contrib["extra"] = {"map_sources": {LEVEL: {"nang": 8, "f": 0.07}}}
    assert "nang" in contrib["results"] and "n_arc" not in contrib["results"]
    ok, lines = _check(tmp_path, contrib, stored_copy, merge=True)
    assert ok, lines
    assert any(x.startswith("note: renamed") and "nang" in x for x in lines)
    data = json.loads(stored_copy.read_text(encoding="utf-8"))
    merged = next(lv for lv in data["levels"] if lv["name"] == LEVEL)
    assert not set(vol.OLD_NAMES) & set(merged)
    assert merged["n_arc"] == 12 and merged["init_from"] == "n_arc 8, mapped"
    assert data["extra"]["map_sources"][LEVEL] == {"n_arc": 8, "f": 0.07}


def test_a_changed_number_is_rejected(tmp_path, stored_copy):
    contrib = _contribution(stored_copy)
    contrib["results"]["f"] *= 0.97                    # three per cent closer to Ito
    ok, lines = _check(tmp_path, contrib, stored_copy)
    assert not ok and any("results: f is" in x and "own numbers give" in x for x in lines)


def test_a_wrong_mesh_hash_is_rejected(tmp_path, stored_copy):
    contrib = _contribution(stored_copy)
    contrib["mesh"]["sha256"] = "cd" * 32
    ok, lines = _check(tmp_path, contrib, stored_copy)
    assert not ok and any("differs from the mesh made here" in x for x in lines)


@pytest.mark.parametrize("path", [("environment",), ("mesh", "sha256"), ("results", "steps")])
def test_a_missing_field_is_rejected(tmp_path, stored_copy, path):
    contrib = _contribution(stored_copy)
    parent = contrib
    for key in path[:-1]:
        parent = parent[key]
    del parent[path[-1]]
    ok, lines = _check(tmp_path, contrib, stored_copy)
    assert not ok and "contrib.schema.json" in lines[0]
    assert any(f"'{path[-1]}' is a required property" in x for x in lines)


def test_a_level_that_does_not_reproduce_the_stored_one_is_rejected(tmp_path, stored_copy):
    """Consistent in itself, but its f is not the stored level's."""
    contrib = _contribution(stored_copy)
    contrib["results"]["turn_mean_p"] = [p * 1.01 for p in contrib["results"]["turn_mean_p"]]
    drv = vol.driver("helical_pipe")
    contrib["results"].update(copy.deepcopy(drv.recompute(contrib["results"])))
    ok, lines = _check(tmp_path, contrib, stored_copy)
    assert not ok and any("doesn't reproduce the stored level" in x for x in lines)


def test_an_oversized_file_is_rejected(tmp_path, stored_copy):
    contrib = _contribution(stored_copy)
    contrib["log_tail"] = ["x" * 1999] * 200 + ["x" * 1999] * 400
    ok, lines = _check(tmp_path, contrib, stored_copy)
    assert not ok and "limit" in lines[0]


def test_raw_placeholders_are_caught():
    """GitHub hides ``<level>`` as an HTML tag; the generator refuses it
    outside code (task 0137)."""
    from validation.volunteer import _raw_placeholders
    assert _raw_placeholders("one file, helical_pipe-<level>.contrib.json") == ["<level>"]
    assert _raw_placeholders("one file, `x-<level>.json`; <!-- see <case> -->\n"
                             "```bash\nprepare <case>\n```") == []


# --- the environment stamped is the code that ran (task 0184) -------------------------

@pytest.fixture
def head(monkeypatch):
    """``versions()`` reads this dict, and the runner reports v2406: a test
    moves HEAD by changing it, as a commit between prepare and collect would."""
    from hexmesh.study import manifest
    now = {"hexmesh": "aaaaaaa", "gmsh": "4.13.1", "python": "3.12.0"}
    monkeypatch.setattr(manifest, "versions", lambda: dict(now))
    monkeypatch.setattr(of, "openfoam_version", lambda: "v2406")
    monkeypatch.setattr(vol, "pick_runner", lambda c, given: "path")
    monkeypatch.setattr(vol, "use_runner", lambda spec, required, allow: "v2406")
    monkeypatch.setattr(vol, "fingerprint", lambda msh: FP)
    monkeypatch.setattr(vol, "_drop_mesh", lambda msh: None)
    return now


class _Driver:
    """prepare meshes while HEAD moves; collect gives one level's values."""
    def __init__(self, head):
        self.head = head

    def prepare(self, level, d, mesh_only=False):
        self.head["hexmesh"] = "bbbbbbb+local"
        d.mkdir(parents=True, exist_ok=True)
        return {"msh": d / "mesh.msh", "check": {"mesh_ok": True, "cells_foam": 1000}}

    def check_level(self, level):
        pass

    def collect(self, level, d):
        return {"values": {"converged": True, "steps": 100, "cells": 1000}, "extra": {}}


def _collected(capsys, tmp_path, d):
    code = vol.main(["collect", str(d), "--out", str(tmp_path), "--delete"])
    assert code == 0
    err = capsys.readouterr().err
    contrib = json.loads((tmp_path / f"helical_pipe-{LEVEL}.contrib.json").read_text(
        encoding="utf-8"))
    import jsonschema
    jsonschema.validate(contrib, json.loads(vol.SCHEMA.read_text(encoding="utf-8")))
    return contrib, err


def test_a_contribution_is_stamped_with_the_code_prepare_ran(capsys, tmp_path, head,
                                                             monkeypatch):
    monkeypatch.setattr(vol, "driver", lambda case: _Driver(head))
    d = tmp_path / "run"
    assert vol.main(["prepare", "helical_pipe", LEVEL, "--dir", str(d)]) == 0
    state = json.loads((d / vol.STATE).read_text(encoding="utf-8"))
    assert state["prepared"]["hexmesh"] == "aaaaaaa"          # before meshing
    state["runs"], state["wall_s"] = 1, 60.0                  # as `run` leaves it
    (d / vol.STATE).write_text(json.dumps(state), encoding="utf-8")
    head["hexmesh"] = "ccccccc"                               # days later, another commit
    contrib, err = _collected(capsys, tmp_path, d)
    assert contrib["environment"]["hexmesh"] == "aaaaaaa"
    assert contrib["environment"]["date"] == state["prepared"]["date"]
    assert contrib["environment"]["openfoam"] == "v2406"      # the runner's, at collect
    assert contrib["run"]["environment_from"] == "prepare" and "environment prepare had" not in err


def test_an_older_run_directory_is_stamped_at_collect_with_a_note(capsys, tmp_path, head,
                                                                  monkeypatch):
    monkeypatch.setattr(vol, "driver", lambda case: _Driver(head))
    d = tmp_path / "run"
    d.mkdir()
    (d / vol.STATE).write_text(json.dumps({
        "case": "helical_pipe", "level": LEVEL, "runner": "path", "openfoam": "v2406",
        "allow_version": False, "n_proc": 4, "mesh": {"sha256": HASH, "method": vol.HASH_METHOD,
                                                      "check": {"mesh_ok": True, "cells_foam": 1000}},
        "wall_s": 60.0, "peak_memory_bytes": None, "runs": 1}), encoding="utf-8")
    head["hexmesh"] = "ccccccc"
    contrib, err = _collected(capsys, tmp_path, d)
    assert contrib["environment"]["hexmesh"] == "ccccccc"
    assert contrib["run"]["environment_from"] == "collect" and "environment prepare had" in err


# --- the try-out (task 0176) -----------------------------------------------------------

TRY = "try_np2"


def _try_contribution() -> dict:
    """A try-out contribution as collect writes it: the card's reference
    Δp, and the values the driver derives from it."""
    drv = vol.driver("poiseuille")
    ref = vol.card("poiseuille")["levels"][TRY]["reproduce"]["value"]
    q = 1.55291427066748e-06
    values = {"level": TRY, "converged": True, "steps": 129, "iterations": 129,
              "dp": ref, "u_max": 0.009906547641186144, "dp_ref_mesh": 8.0e-05,
              "q_in": q * (1 - 3e-11), "q_out": q}
    values.update(drv.recompute(values))
    return {"format": vol.CONTRIB_FORMAT, "version": 1, "case": "poiseuille", "level": TRY,
            "results": values, "extra": {},
            "environment": {"hexmesh": "aaaaaaa", "gmsh": "4.12.1", "python": "3.12.0",
                            "openfoam": "v2406", "runner": "path", "date": "2026-11-22"},
            "mesh": {"sha256": HASH, "method": vol.HASH_METHOD,
                     "check": {"mesh_ok": True, "cells_foam": values["cells"]}},
            "run": {"cores": 2, "runs": 1, "wall_s": 8.0, "peak_memory_gb": None,
                    "peak_memory_how": "test", "allow_version": False},
            "log_tail": ["End"]}


@pytest.fixture
def poiseuille_copy(tmp_path):
    path = tmp_path / "poiseuille-results.json"
    shutil.copy(ROOT / "validation/poiseuille/results.json", path)
    return path


def test_the_try_out_is_listed_first_and_not_as_a_case():
    lines = vol.list_lines()
    assert lines[0].startswith("Try the workflow") and f"poiseuille {TRY}" in lines[1]
    assert not any(x.startswith("poiseuille:") for x in lines)
    md = vol.render()
    assert md.index("## Step by step") < md.index("## Before you start")
    assert "(`poiseuille`)" not in md                      # no case section for it


def test_a_try_out_is_accepted_and_nothing_is_stored(tmp_path, poiseuille_copy):
    before = poiseuille_copy.read_bytes()
    ok, lines = _check(tmp_path, _try_contribution(), poiseuille_copy)
    assert ok, lines
    assert lines[-1] == "accepted" and any("card's reference" in x for x in lines)
    assert not any(x.startswith("gates") for x in lines)
    assert poiseuille_copy.read_bytes() == before


def test_merge_refuses_a_try_out(tmp_path, poiseuille_copy):
    before = poiseuille_copy.read_bytes()
    ok, lines = _check(tmp_path, _try_contribution(), poiseuille_copy, merge=True)
    assert not ok and lines[0].startswith("refused:") and "try-out" in lines[0]
    assert poiseuille_copy.read_bytes() == before


@pytest.mark.parametrize("tamper, says", [
    (lambda c: c["results"].update(dp_err=0.001), "results: dp_err is"),
    (lambda c: c["results"].update(dp=c["results"]["dp"] * 1.01,
                                   **vol.driver("poiseuille").recompute(
                                       {**c["results"], "dp": c["results"]["dp"] * 1.01})),
     "doesn't reproduce the reference"),
    (lambda c: c["mesh"].update(sha256="cd" * 32), "mesh hash"),
])
def test_a_tampered_try_out_is_rejected(tmp_path, poiseuille_copy, tamper, says):
    contrib = _try_contribution()
    tamper(contrib)
    ok, lines = _check(tmp_path, contrib, poiseuille_copy)
    assert not ok and any(says in x for x in lines), lines


def test_collect_says_a_try_out_needn_t_be_sent(capsys, tmp_path, head, monkeypatch):
    monkeypatch.setattr(vol, "driver", lambda case: _Driver(head))
    d = tmp_path / "run"
    assert vol.main(["prepare", "poiseuille", TRY, "--dir", str(d)]) == 0
    capsys.readouterr()
    assert vol.main(["collect", str(d), "--out", str(tmp_path), "--delete"]) == 0
    assert "a try-out, so you needn't send it" in capsys.readouterr().out


# --- moving a run folder (task 0208) ---------------------------------------------------

def test_a_moved_run_folder_resumes_and_its_job_names_it(capsys, tmp_path, head, monkeypatch):
    """Prepared in one folder, moved (out of OneDrive, say), and run there:
    nothing but job.sh named the old folder, and run rewrites it."""
    ran = []
    drv = _Driver(head)
    drv.run = lambda level, d, n_proc: ran.append(d)
    monkeypatch.setattr(vol, "driver", lambda case: drv)
    a, b = tmp_path / "synced" / "run", tmp_path / "local" / "run"
    assert vol.main(["prepare", "helical_pipe", LEVEL, "--dir", str(a)]) == 0
    assert str(a) in (a / "job.sh").read_text(encoding="utf-8")
    state = (a / vol.STATE).read_text(encoding="utf-8")
    assert str(a) not in state and str(tmp_path) not in state
    b.parent.mkdir()
    a.rename(b)
    capsys.readouterr()
    assert vol.main(["run", str(b)]) == 0
    assert ran == [b.resolve()] and "was moved" in capsys.readouterr().out
    job = (b / "job.sh").read_text(encoding="utf-8")
    assert str(b.resolve()) in job and str(a) not in job


def test_doctor_warns_about_a_synced_run_folder():
    from validation import cli
    rows = {c["name"]: c for c in cli.doctor(runner=[], free_gb=100, cores=4,
                                             synced="OneDrive")}
    row = rows["run folder"]
    assert row["status"] == "warn" and row["ok"] and "OneDrive" in row["detail"]
    assert "hexmesh-runs" in row["fix"]
    assert cli.doctor(runner=[], free_gb=100, cores=4, synced=None)[-2]["status"] == "ok"


# --- the format-2 fingerprint (task 0207) ----------------------------------------------

@pytest.fixture(scope="module")
def try_msh(tmp_path_factory):
    """The try-out level's real mesh (5 184 cells), made once."""
    d = tmp_path_factory.mktemp("try_msh")
    return pathlib.Path(vol.driver("poiseuille").prepare(TRY, d, mesh_only=True)["msh"])


def _nodes(msh):
    import numpy as np
    sec = vol._msh_sections(msh)
    return np.array(sec["Nodes"].split()[1:], dtype=float).reshape(-1, 4)


def _with(msh, out, nodes=None, edit=lambda text: text):
    """A copy of *msh* at *out* with *nodes* (tags and coordinates, written
    exactly) and *edit* applied to the text."""
    text = msh.read_text(encoding="utf-8")
    if nodes is not None:
        body = "\n".join(f"{int(t)} {x!r} {y!r} {z!r}" for t, x, y, z in nodes.tolist())
        start, end = text.index("$Nodes\n"), text.index("$EndNodes")
        text = text[:start] + f"$Nodes\n{len(nodes)}\n{body}\n" + text[end:]
    out.write_text(edit(text), encoding="utf-8")
    return out


def _ulps(xyz, k, seed):
    """Every coordinate moved by a random whole number of ulps in [-k, k]:
    what another platform's libm does to the last bits."""
    import numpy as np
    steps = np.random.default_rng(seed).integers(-k, k + 1, xyz.shape)
    out = xyz.copy()
    for sign in (1, -1):
        for _ in range(k):
            m = steps * sign > 0
            out[m] = np.nextafter(out[m], sign * np.inf)
            steps[m] -= sign
    return out


def test_format_2_matches_under_a_few_ulps(try_msh, tmp_path):
    """Task 0207: a mesh whose coordinates differ in their last bits (up to
    8 ulps, every coordinate, 5 seeds) matches; its topology is exact."""
    ref = vol.fingerprint(try_msh)
    assert set(ref["moments"]) > {"all"} and ref["moments"]["all"]["n"] == len(_nodes(try_msh))
    for seed in range(5):
        nodes = _nodes(try_msh)
        nodes[:, 1:] = _ulps(nodes[:, 1:], 8, seed)
        here = vol.fingerprint(_with(try_msh, tmp_path / f"p{seed}.msh", nodes))
        assert here["topology"] == ref["topology"]
        assert vol.fingerprint_problems(ref, here) == [], seed


def test_format_1_flips_where_format_2_holds(try_msh, tmp_path):
    """Format 1 rounds to a 1e-12 grid: a coordinate within an ulp of a grid
    boundary, moved by 2 ulps, changes its hash; format 2 still matches.
    (On the try-out few coordinates lie that near: the measured flip rates
    are in task 0207.)"""
    import numpy as np
    nodes = _nodes(try_msh)
    i = int(np.argmax(np.abs(nodes[:, 1])))                  # a node off the axis
    nodes[i, 1] = np.nextafter(np.round(nodes[i, 1], 12) + 0.5e-12, -np.inf)
    a = _with(try_msh, tmp_path / "a.msh", nodes)
    nodes[i, 1] = np.nextafter(np.nextafter(nodes[i, 1], np.inf), np.inf)
    b = _with(try_msh, tmp_path / "b.msh", nodes)
    assert vol.mesh_hash(a) != vol.mesh_hash(b)
    assert vol.fingerprint_problems(vol.fingerprint(a), vol.fingerprint(b)) == []


def test_format_2_catches_a_moved_node_a_swapped_element_and_a_renamed_group(try_msh,
                                                                           tmp_path):
    ref = vol.fingerprint(try_msh)
    nodes = _nodes(try_msh)
    nodes[len(nodes) // 2, 1] += 1e-6 * ref["size"]                  # one node, 1e-6 of the size
    moved = vol.fingerprint_problems(ref, vol.fingerprint(_with(try_msh, tmp_path / "m.msh",
                                                                nodes)))
    assert moved and all("nodes moved" in x for x in moved)

    def swap(text):                                    # two nodes of the first hexahedron
        lines = text.split("\n")
        i = next(n for n, x in enumerate(lines) if x.split()[1:2] == ["5"])
        tok = lines[i].split()
        tok[-1], tok[-2] = tok[-2], tok[-1]
        lines[i] = " ".join(tok)
        return "\n".join(lines)
    swapped = vol.fingerprint_problems(ref, vol.fingerprint(_with(try_msh, tmp_path / "s.msh",
                                                                  edit=swap)))
    assert swapped and "topology" in swapped[0]
    assert '"fluid_inlet"' in try_msh.read_text(encoding="utf-8")
    rename = lambda t: t.replace('"fluid_inlet"', '"fluid_inflow"', 1)      # noqa: E731
    renamed = vol.fingerprint_problems(ref, vol.fingerprint(_with(try_msh, tmp_path / "r.msh",
                                                                  edit=rename)))
    assert renamed and "topology" in renamed[0]


def test_check_compares_format_2_and_records_a_platform_acceptance(try_msh, tmp_path,
                                                                   stored_copy):
    """``check`` compares a format-2 file with a tolerance; a format-1 file
    whose hash differs is rejected naming the platform route, and
    accepted by it, recorded in the merged level."""
    fp = vol.fingerprint(try_msh)
    contrib = _try_contribution()
    contrib["mesh"] = vol.mesh_record(fp, contrib["mesh"]["check"])
    path = tmp_path / "t.contrib.json"
    path.write_text(json.dumps(contrib), encoding="utf-8")
    nodes = _nodes(try_msh)
    nodes[:, 1:] = _ulps(nodes[:, 1:], 4, 0)
    other = vol.fingerprint(_with(try_msh, tmp_path / "o.msh", nodes))
    ok, lines = vol.check(path, hasher=lambda case, level: other)
    assert ok and any("fingerprint format 2" in x for x in lines), lines
    refused, lines = vol.check(path, hasher=lambda case, level: other,
                               accept_mesh_from={"platform": "x", "by": "y", "why": "z"})
    assert not refused and "format-1 files" in lines[-1]

    old = _contribution(stored_copy)                     # format 1, another platform's hash
    ok, lines = _check(tmp_path, {**old, "mesh": {**old["mesh"], "sha256": "cd" * 32}},
                       stored_copy)
    assert not ok and any("another platform" in x and "--accept-mesh-from" in x
                          for x in lines)
    accept = {"platform": "Windows 11", "by": "A. Maintainer",
              "why": "meshed there: the file's hash"}
    ok, lines = _check(tmp_path, {**old, "mesh": {**old["mesh"], "sha256": "cd" * 32}},
                       stored_copy, merge=True, accept_mesh_from=accept)
    assert ok and any("accepted as meshed on Windows 11" in x for x in lines), lines
    merged = next(lv for lv in json.loads(stored_copy.read_text(encoding="utf-8"))["levels"]
                  if lv["name"] == LEVEL)
    got = merged["environment"]["contributed"]["mesh_accepted_from"]
    assert got == {**accept, "hash_here": HASH}


# --- older tags (task 0206) -------------------------------------------------------------

def _helical_2(results_path) -> dict:
    """A contribution as ``volunteer-helical-2``'s collect wrote it: the
    names from before task 0166 (``nang``/``nrad``) and no
    ``environment_from``, which came after (task 0182)."""
    contrib = _contribution(results_path)
    new_to_old = {v: k for k, v in vol.OLD_NAMES.items()}
    contrib["results"] = {new_to_old.get(k, k): v for k, v in contrib["results"].items()}
    contrib["environment"] = {**contrib["environment"], "hexmesh": "07b12bd"}
    contrib["run"].pop("environment_from", None)
    return contrib


def _bend_2() -> dict:
    """A contribution as ``volunteer-bend-2``'s collect wrote it: the
    try-out, today's names, ``environment_from`` from prepare."""
    contrib = _try_contribution()
    contrib["environment"] = {**contrib["environment"], "hexmesh": "7488897"}
    contrib["run"]["environment_from"] = "prepare"
    return contrib


@pytest.mark.parametrize("tag", ["volunteer-helical-2", "volunteer-bend-2"])
def test_a_contribution_from_an_older_tag_is_accepted(tag, tmp_path, stored_copy,
                                                      poiseuille_copy):
    """The page teaches only ``volunteer-5`` and says the older tags'
    contributions are still accepted: each tag's format passes the schema
    and ``check``.  The mesh fingerprint is compared as for any file (here
    stubbed; the measured comparison with today's code is in task 0206)."""
    import jsonschema
    contrib, results = ((_helical_2(stored_copy), stored_copy) if tag == "volunteer-helical-2"
                        else (_bend_2(), poiseuille_copy))
    jsonschema.validate(contrib, json.loads(vol.SCHEMA.read_text(encoding="utf-8")))
    assert any(tag.startswith(t.rstrip("*")) for t in vol.OLD_TAGS)   # the page names it…
    assert all(t.rstrip("*") in vol.render() for t in vol.OLD_TAGS)
    ok, lines = _check(tmp_path, contrib, results)
    assert ok, lines                                 # …and check accepts it
    assert "mesh hash matches" in "\n".join(lines)


def test_the_page_teaches_only_the_validation_command():
    """Task 0206: VOLUNTEERS.md and every card name one tag and the front
    door, and the README links the page (task 0250); the old commands stay in the code for the old tags."""
    page = vol.render()
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for text in (page, readme):
        assert "validation.volunteer" not in text
        assert "python3 -m validation run" in text or text is readme
    assert {c["hexmesh"]["tag"] for c in vol.cards().values()} == {"volunteer-5"}
    assert "git clone --branch volunteer-5" in page
    # the README names no tag of its own: it sends volunteers to the page (task 0250)
    assert "--branch volunteer-" not in readme
    assert "validation/VOLUNTEERS.md#step-by-step" in readme
    # one command per step, Windows only where activating differs (task 0247)
    assert page.count("```powershell") == 1 and r".venv\Scripts\Activate.ps1" in page
    assert "write `python` where a command says `python3`" in page
    assert "pip install -e . jsonschema" in page                # check needs it
    # until the tag exists, the page says to clone main (task 0206)
    assert ("is being prepared" in page) == (not vol.TAG_READY)


def test_the_page_offers_the_levels_list_open_does():
    """A level already contributed (the helical pipe's, 2026-11-18) isn't
    offered again, on the page as in ``list --open`` (task 0206)."""
    from validation import cli
    command = {(case, r["name"]) for case in vol.cards()
               for r in cli.levels(case, vol.VALIDATION / case) if r["state"] == "open"}
    page = {(case, n) for case, c in vol.cards().items() for n in vol._open_levels(case, c)}
    assert page == command and ("helical_pipe", "re3000_n24") not in page


# --- the bend's level 3 (task 0190) ------------------------------------------------------

def test_a_bend_level_3_contribution_matches_the_schema_and_is_checked(tmp_path):
    """A contribution from the time-accurate driver, built from the stored
    level-2 run under level 3's name: the schema needs ``steps`` and
    ``converged``, which the run's record calls otherwise."""
    results = tmp_path / "bend-results.json"
    shutil.copy(ROOT / "validation/turbulent_bend/results.json", results)
    bend = vol.driver("turbulent_bend")
    data = json.loads(results.read_text(encoding="utf-8"))
    values = bend.accurate_values(data["extra"]["transient_fixed_k2"])
    contrib = {**_try_contribution(), "case": "turbulent_bend", "level": "transient_fixed_k3",
               "results": values,
               "mesh": {"sha256": HASH, "method": vol.HASH_METHOD,
                        "check": {"mesh_ok": True, "cells_foam": values["cells"]}}}
    jsonschema.validate(contrib, json.loads(vol.SCHEMA.read_text(encoding="utf-8")))
    assert len(json.dumps(contrib)) < vol.MAX_CONTRIB_BYTES
    ok, lines = _check(tmp_path, contrib, results)
    assert ok, lines


# --- peak memory off Linux (task 0174) ---------------------------------------------

def _meter_without_proc(monkeypatch, docker_lines):
    """A meter on a host with no /proc and a docker whose ``stats`` prints
    *docker_lines* (None: no docker at all)."""
    real_exists = pathlib.Path.exists
    monkeypatch.setattr(pathlib.Path, "exists",
                        lambda self: False if str(self).startswith("/proc") else real_exists(self))
    docker = docker_lines is not None
    monkeypatch.setattr(vol.shutil, "which",
                        lambda name, *a, **k: "/fake/bin/docker" if docker and name == "docker"
                        else None)
    calls = []

    def run(argv, **kw):
        calls.append(argv)
        return subprocess.CompletedProcess(argv, 0, stdout="\n".join(docker_lines or []),
                                           stderr="")
    monkeypatch.setattr(vol.subprocess, "run", run)
    return vol.PeakMemory(every=1), calls


def test_peak_memory_without_proc_measures_the_docker_containers(monkeypatch):
    me = f"hexmesh-{os.getpid()}"
    meter, calls = _meter_without_proc(monkeypatch, [
        f"{me}-1 1.5GiB / 15.5GiB", f"{me}-2 512MiB / 15.5GiB",
        "someone-else 9GiB / 15.5GiB"])        # not this run's: left out
    assert meter.available and not meter.proc and meter.docker
    assert meter.sample() == int(1.5 * 2 ** 30) + 512 * 2 ** 20
    assert calls[0][0] == "/fake/bin/docker"           # resolved on PATH (task 0173)
    assert "Docker containers only" in meter.how and "not the host's processes" in meter.how
    assert "(/proc)" not in meter.how.split(";")[0]


def test_peak_memory_with_neither_part_is_not_measured(monkeypatch):
    meter, _ = _meter_without_proc(monkeypatch, None)
    assert not meter.available
    assert meter.how == "not measured"


def test_peak_memory_how_names_the_parts_measured():
    both = vol.PeakMemory.describe(True, True, 2)
    assert both == ("sum of the resident memory of the run's processes (/proc) and of "
                    "its Docker containers (docker stats), sampled every 2 s")   # as before 0174
    assert "no docker" in vol.PeakMemory.describe(True, False, 2)
    assert "Docker containers only" in vol.PeakMemory.describe(False, True, 2)


# --- the machine record and solve_s (task 0175) ---------------------------------------

mach = _load("machine", "validation/tools/machine.py")
RECORD = {"os": "Windows 11 10.0.26100", "arch": "AMD64",
          "cpu": "Intel(R) Core(TM) Ultra 7 265HX", "logical_cpus": 20, "memory_gb": 68.4,
          "engine": {"cpus": 20, "memory_gb": 33.3, "name": "Docker Desktop",
                     "version": "28.1.1"},
          "scheduler": None}


def _no_probes(monkeypatch):
    """Every probe fails: no /proc, no programs, no platform answers."""
    def fail(*a, **k):
        raise OSError("no")
    monkeypatch.setattr(mach.Path, "read_text", fail)
    monkeypatch.setattr(mach.subprocess, "run", fail)
    monkeypatch.setattr(mach.os, "cpu_count", lambda: None)
    for name in ("system", "release", "version", "machine"):
        monkeypatch.setattr(mach.platform, name, lambda: "")
    for name in ("SLURM_JOB_NUM_NODES", "SLURM_NTASKS"):
        monkeypatch.delenv(name, raising=False)


@pytest.mark.parametrize("platform_name", ["linux", "darwin", "win32", "sunos5"])
def test_machine_with_every_probe_absent_is_nulls(monkeypatch, platform_name):
    _no_probes(monkeypatch)
    monkeypatch.setattr(mach.sys, "platform", platform_name)
    if platform_name == "win32":                          # no winreg/windll off Windows
        monkeypatch.setitem(sys.modules, "winreg", None)
        import ctypes                                     # and none on it either (CI's
        monkeypatch.delattr(ctypes, "windll", raising=False)  # runner answered memory)
    rec = mach.machine("docker:opencfd/openfoam-default:2406")
    assert tuple(rec) == mach.FIELDS
    assert all(v is None for v in rec.values()), rec


def test_machine_keys_are_the_allow_list_and_the_schema_s():
    rec = mach.machine("path")
    assert tuple(rec) == mach.FIELDS
    item = json.loads(vol.SCHEMA.read_text(encoding="utf-8"))[
        "properties"]["run"]["properties"]["machine"]["items"]
    assert set(item["properties"]) == set(item["required"]) == set(mach.FIELDS)
    assert set(item["properties"]["engine"]["properties"]) == set(mach.ENGINE_FIELDS)
    assert rec["engine"] is None                          # not a docker: runner


def test_a_fake_docker_info_gives_the_engine(monkeypatch):
    seen = []

    def run(argv, **kw):
        seen.append(argv)
        out = json.dumps({"NCPU": 20, "MemTotal": 33_300_000_000, "Name": "my-laptop",
                          "OperatingSystem": "Docker Desktop", "ServerVersion": "28.1.1"})
        return subprocess.CompletedProcess(argv, 0, out, "")
    monkeypatch.setattr(mach.subprocess, "run", run)
    monkeypatch.setattr(of.shutil, "which", lambda name, path=None: f"/fake/bin/{name}")
    eng = mach.engine("docker:opencfd/openfoam-default:2406")
    assert eng == {"cpus": 20, "memory_gb": 33.3, "name": "Docker Desktop", "version": "28.1.1"}
    assert seen[0][0] == "/fake/bin/docker"               # started the PATH-safe way
    assert "my-laptop" not in json.dumps(eng)             # the host name stays out
    assert mach.engine("path") is None


def test_the_slurm_allocation_is_read(monkeypatch):
    monkeypatch.setenv("SLURM_JOB_NUM_NODES", "2")
    monkeypatch.setenv("SLURM_NTASKS", "64")
    assert mach.scheduler() == {"nodes": 2, "tasks": 64}
    monkeypatch.delenv("SLURM_JOB_NUM_NODES")
    monkeypatch.delenv("SLURM_NTASKS")
    assert mach.scheduler() is None


def test_the_short_form_for_the_credit():
    assert mach.short(RECORD) == ("Intel(R) Core(TM) Ultra 7 265HX, 20 CPUs, 68.4 GB; "
                                  "Docker Desktop VM 20 CPUs, 33.3 GB; Windows 11")
    linux = {**RECORD, "os": "Linux 6.8.0", "memory_gb": 16.5, "logical_cpus": 8,
             "engine": {"cpus": 8, "memory_gb": 16.5, "name": "Ubuntu", "version": "29"}}
    assert mach.short(linux).endswith("8 CPUs, 16.5 GB; Linux 6.8.0")   # no VM: the host's
    assert mach.short(dict.fromkeys(mach.FIELDS)) == "an unrecorded machine"


class _Machine:
    """``machine_module()`` with a fixed record per start."""
    def __init__(self, *records):
        self.records = list(records)
        self.short = mach.short

    def machine(self, runner):
        return self.records.pop(0)


def test_run_keeps_each_distinct_machine_and_collect_writes_them(capsys, tmp_path, head,
                                                               monkeypatch):
    drv = _Driver(head)
    drv.run = lambda level, d, n: None
    drv.solve_s = lambda level, d: 4190.5
    monkeypatch.setattr(vol, "driver", lambda case: drv)
    other = {**RECORD, "cpu": "AMD EPYC 7763", "engine": None,
             "scheduler": {"nodes": 1, "tasks": 64}}
    starts = _Machine(RECORD, RECORD, other)              # resumed twice; once elsewhere
    monkeypatch.setattr(vol, "machine_module", lambda: starts)
    d = tmp_path / "run"
    assert vol.main(["prepare", "helical_pipe", LEVEL, "--dir", str(d)]) == 0
    for _ in range(3):
        assert vol.main(["run", str(d)]) == 0
    state = json.loads((d / vol.STATE).read_text(encoding="utf-8"))
    assert state["machine"] == [RECORD, other]
    monkeypatch.setattr(vol, "machine_module", lambda: _Machine())
    contrib, _ = _collected(capsys, tmp_path, d)
    assert contrib["run"]["machine"] == [RECORD, other]
    assert contrib["run"]["solve_s"] == 4190.5 and contrib["run"]["wall_s"] != 4190.5


def test_collect_no_machine_writes_no_record(capsys, tmp_path, head, monkeypatch):
    monkeypatch.setattr(vol, "driver", lambda case: _Driver(head))
    d = tmp_path / "run"
    assert vol.main(["prepare", "helical_pipe", LEVEL, "--dir", str(d)]) == 0
    state = json.loads((d / vol.STATE).read_text(encoding="utf-8"))
    state.update(runs=1, wall_s=60.0, machine=[RECORD])
    (d / vol.STATE).write_text(json.dumps(state), encoding="utf-8")
    monkeypatch.setattr(vol, "machine_module", lambda: _Machine())
    code = vol.main(["collect", str(d), "--out", str(tmp_path), "--delete", "--no-machine"])
    assert code == 0
    assert "not recorded (--no-machine)" in capsys.readouterr().out
    contrib = json.loads((tmp_path / f"helical_pipe-{LEVEL}.contrib.json").read_text(
        encoding="utf-8"))
    assert "machine" not in contrib["run"] and contrib["run"]["solve_s"] is None


def test_an_old_format_contribution_passes_check_with_a_note(tmp_path, stored_copy):
    ok, lines = _check(tmp_path, _contribution(stored_copy), stored_copy)
    assert ok, lines
    assert any(line.startswith("note: no machine record") for line in lines)


def test_check_merges_the_record_and_solve_s(tmp_path, stored_copy):
    contrib = _contribution(stored_copy)
    contrib["run"].update(machine=[RECORD], solve_s=4190.5)
    ok, lines = _check(tmp_path, contrib, stored_copy, merge=True)
    assert ok, lines
    assert not any("no machine record" in line for line in lines)
    given = next(lv for lv in json.loads(stored_copy.read_text(encoding="utf-8"))["levels"]
                 if lv["name"] == LEVEL)["environment"]["contributed"]
    assert given["machine_record"] == [RECORD] and given["solve_s"] == 4190.5


@pytest.mark.parametrize("where, extra", [
    ((), {"hostname": "my-laptop"}),
    (("engine",), {"id": "ABCD:1234"}),
    ((), {"cpu": "x" * 201}),
])
def test_the_schema_rejects_a_field_off_the_allow_list(tmp_path, stored_copy, where, extra):
    contrib = _contribution(stored_copy)
    rec = copy.deepcopy(RECORD)
    target = rec
    for key in where:
        target = target[key]
    target.update(extra)
    contrib["run"]["machine"] = [rec]
    ok, lines = _check(tmp_path, contrib, stored_copy)
    assert not ok and lines[0].startswith("rejected: the file doesn't match"), lines


def test_helical_solve_s_sums_each_chunk_s_last_clock(tmp_path):
    helical = _load("helical_run", "validation/helical_pipe/run.py")
    case = tmp_path / "case"
    case.mkdir()

    def chunk(*clocks):
        return "Exec   : simpleFoam -parallel\n" + "".join(
            f"Time = {i}\nExecutionTime = 1 s  ClockTime = {c} s\n" for i, c in enumerate(clocks))
    (case / "log.simpleFoam.all").write_text(chunk(10, 100) + chunk(5, 200),
                                             encoding="utf-8")
    (case / "log.simpleFoam.stopped").write_text(chunk(7, 30), encoding="utf-8")
    (tmp_path / "source.json").write_text(json.dumps({"solve_s": 1000.0}), encoding="utf-8")
    assert helical.solve_s("re3000_n24", tmp_path) == 100 + 200 + 30 + 1000
    (case / "log.simpleFoam.all").unlink()
    (case / "log.simpleFoam.stopped").unlink()
    (tmp_path / "source.json").unlink()
    assert helical.solve_s("re3000_n24", tmp_path) is None


def test_every_send_back_points_at_the_form():
    """Nobody but a maintainer can label an issue: the page, the ``run``
    message and ``collect`` point at the form, which labels it (task
    0247)."""
    page = vol.render()
    assert vol.SEND_FORM in page and vol.ASK in page and vol.BUG_FORM in page
    assert "template=volunteer-run.yml" in vol.SEND_FORM
    for path in (ROOT / "validation/volunteer.py", ROOT / "validation/cli.py",
                 ROOT / "validation/VOLUNTEERS.md"):
        text = path.read_text(encoding="utf-8")
        label = "volunteer" + "-run"            # so a grep for the old text finds nothing
        assert f"labelled {label}" not in text and f"labelled `{label}`" not in text, path
    assert "template=volunteer-run.yml" in (ROOT / "validation/cli.py").read_text(encoding="utf-8")
    assert "**What happens next:**" in page


def test_an_open_level_says_what_it_settles_and_its_costs_in_one_line():
    """The open-levels table has a *settles* column, from the card; each
    cost cell is the card's one-line ``short``, with the full derivation
    listed under the table (task 0247)."""
    page = vol.render()
    assert "| case | level | settles |" in page
    for case, c in vol.cards().items():
        for name, lv in vol._open_levels(case, c).items():
            assert lv.get("settles"), (case, name)
            assert lv["settles"] in page
            for key, req in lv["requirements"].items():
                assert req.get("short") and len(req["short"]) <= 80, (case, name, key)
                assert f"| {req['short']} |" in page and req["how"] in page


def test_an_open_level_without_settles_is_refused(monkeypatch):
    cards = vol.cards()
    case, c = next((case, c) for case, c in cards.items() if vol._open_levels(case, c))
    name = next(iter(vol._open_levels(case, c)))
    del c["levels"][name]["settles"]
    monkeypatch.setattr(vol, "cards", lambda: cards)
    with pytest.raises(ValueError, match="settles"):
        vol.render()

