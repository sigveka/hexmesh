"""The ``hexmesh`` command for people (decision 0061, task 0204): the
start-here screen, help, Markdown per command against snapshots, the
envelope under ``--json``, the aliases, ``doctor`` and errors.

The snapshots are in ``tests/data/cli/``.  After an intended change to
the Markdown, rewrite them with ``HEXMESH_UPDATE_SNAPSHOTS=1`` and read
the diff.  The layout isn't promised (decision 0061); the envelope is.
"""

from __future__ import annotations

import io
import json
import os
import re
import sys
from pathlib import Path

import pytest

from hexmesh.agent import _commands, cli, output

SNAPSHOTS = Path(__file__).parents[1] / "data" / "cli"


class _Out:
    """stdout or stderr: text and bytes, as the command writes both."""

    def __init__(self, tty=False):
        self.buffer, self._tty = io.BytesIO(), tty

    def write(self, s):
        self.buffer.write(s.encode("utf-8"))

    def flush(self):
        pass

    def isatty(self):
        return self._tty

    def text(self):
        return self.buffer.getvalue().decode("utf-8")


@pytest.fixture
def run(monkeypatch):
    """``run(*argv) → (exit code, stdout, stderr)``, with no colour and no
    ``HEXMESH_OUTPUT`` from the caller's shell."""
    monkeypatch.delenv("HEXMESH_OUTPUT", raising=False)
    monkeypatch.delenv("NO_COLOR", raising=False)

    def go(*argv, tty=False):
        o, e = _Out(tty), _Out()
        monkeypatch.setattr(sys, "stdout", o)
        monkeypatch.setattr(sys, "stderr", e)
        code = cli.main([str(a) for a in argv])
        return code, o.text(), e.text()
    return go


def _snapshot(name: str, text: str) -> None:
    path = SNAPSHOTS / f"{name}.md"
    if os.environ.get("HEXMESH_UPDATE_SNAPSHOTS"):
        SNAPSHOTS.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    assert path.exists(), f"no snapshot {path}; write it with HEXMESH_UPDATE_SNAPSHOTS=1"
    assert text == path.read_text(encoding="utf-8"), f"{name}: Markdown changed (see {path})"


# --- the output module ------------------------------------------------------

def test_tables_align_and_escape():
    doc = output.Doc().table(["name", "cells"], [["a|b", 1200], ["c", 3]])
    assert doc.render() == ("| name | cells |\n"
                            "|------|------:|\n"
                            "| a\\|b | 1 200 |\n"
                            "| c    |     3 |\n")


def test_next_block_and_code_spans():
    text = output.Doc().next([("hexmesh build x --out m.msh", "mesh it"), None]).render()
    assert text == "**Next:**\n- `hexmesh build x --out m.msh`: mesh it\n"
    assert output.code("a`b") == "`` a`b ``"


def test_colour_only_on_a_terminal_and_never_with_no_color(monkeypatch):
    monkeypatch.delenv("NO_COLOR", raising=False)
    monkeypatch.delenv("TERM", raising=False)
    assert not output.use_color(_Out(tty=False))
    assert output.use_color(_Out(tty=True))
    monkeypatch.setenv("NO_COLOR", "1")
    assert not output.use_color(_Out(tty=True))
    plain = output.Doc().h("x").p("`y`").render()
    assert "\033" not in plain and "\033" in output.Doc().h("x").render(color=True)


def test_json_mode_from_the_flag_or_the_environment(monkeypatch):
    monkeypatch.delenv("HEXMESH_OUTPUT", raising=False)
    assert output.json_mode(True) and not output.json_mode(False)
    monkeypatch.setenv("HEXMESH_OUTPUT", "JSON")
    assert output.json_mode(False)


# --- the start screen and help ----------------------------------------------

def test_no_arguments_gives_the_start_screen(run):
    code, out, err = run()
    assert code == 0 and err == ""
    for step in ("hexmesh estimate example", "hexmesh preview example --out view.png",
                 "hexmesh build example --out mesh.msh"):
        assert f"`{step}`" in out
    assert cli.DOCS in out and out.rstrip().splitlines()[-3] == "**Next:**"
    for c in _commands.COMMANDS:
        if c not in _commands.ALIASES:
            assert f"`{c}`" in out, c


def _helps():
    ap = cli._parser()
    sub = next(a for a in ap._actions if a.dest == "command")
    return {"": ap.format_help(), **{n: p.format_help() for n, p in sub.choices.items()}}


def test_help_reads_as_a_manual():
    helps = _helps()
    assert "estimate" in helps[""] and "Count the cells exactly" in helps[""]
    for name in _commands.COMMANDS:
        assert "examples:" in helps[name] and f"hexmesh {name}" in helps[name], name
        assert _commands.HELP[name][0] in helps[name]
    for name in ("check", "validate"):
        assert "python3 -m validation" in helps[name]


def test_no_task_or_decision_numbers_in_help_or_screens(run):
    texts = list(_helps().values()) + [run()[1]]
    for text in texts:
        assert not re.search(r"\b(task|decision)s? \d{4}", text, re.I), text


def test_the_example_ships_in_the_package():
    assert cli.example_path().is_file()
    assert '"hexmesh.examples.networks" = ["*.json"]' in Path(cli.__file__).parents[2].joinpath(
        "pyproject.toml").read_text(encoding="utf-8")


def test_the_example_is_in_today_s_format():
    """It is saved once: loading and saving it again gives the same
    description, so a change to the format shows here."""
    from hexmesh import Assembly
    saved = json.loads(cli.example_path().read_text(encoding="utf-8"))
    assert Assembly.from_dict(saved).to_dict() == saved


# --- Markdown per command, against snapshots --------------------------------

@pytest.mark.parametrize("command", ["estimate", "check", "validate", "describe"])
def test_markdown_snapshots(run, command):
    code, out, err = run(command, "example")
    assert code == 0 and err == ""
    _snapshot(command, out)


def test_advise_and_apply_markdown(run, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    Path("in.json").write_text(json.dumps({"fluid": "water", "flow": {"velocity": 0.5},
                                           "accuracy": "coarse"}), encoding="utf-8")
    code, out, _ = run("advise", "example", "--inputs", "in.json", "--out", "table.json")
    assert code == 0
    _snapshot("advise", out)
    code, out, _ = run("apply", "example", "--table", "table.json", "--out", "net.json")
    assert code == 0
    _snapshot("apply", out)
    code, out, _ = run("estimate", "net.json", "--json")
    assert json.loads(out)["result"]["cells"] == 161136


def test_the_minimal_inputs_advise_and_the_chapter_shows_it(run, tmp_path, monkeypatch):
    """The chapter's smallest inputs file, run as shown, gives a table; its
    output is the snapshot the chapter quotes (task 0248)."""
    monkeypatch.chdir(tmp_path)
    Path("inputs.json").write_text(_commands.ADVISE_MINIMAL, encoding="utf-8")
    code, out, err = run("advise", "example", "--inputs", "inputs.json")
    assert code == 0 and err == "" and "### Resolution" in out
    _snapshot("advise-minimal", out)


def test_advise_without_inputs_prints_a_file_to_copy(run):
    code, out, err = run("advise", "example")
    assert code == 1 and _commands.ADVISE_MINIMAL in err
    assert "cli.md#the-advisors-inputs" in err


def test_a_mistyped_command_gets_the_nearest(run):
    """``difflib`` on every Python; the old name runs but isn't offered
    (task 0248)."""
    code, out, err = run("estimat", "example")
    assert code == 1 and out == ""
    assert "unknown command 'estimat'; did you mean `estimate`?" in err
    assert "`hexmesh estimate example`" in err and "**Next:**" in err
    env = json.loads(run("estimat", "example", "--json")[1])
    assert env["error"]["code"] == "cli_command_unknown"
    assert "validate" not in env["error"]["limit"]
    assert run("validate", "example")[0] == 0


def test_validate_is_not_listed_in_the_help(capsys):
    with pytest.raises(SystemExit):
        cli.main(["--help"])
    assert "validate" not in capsys.readouterr().out


def test_a_missing_network_file_says_where_it_looked(run, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    code, _, err = run("describe", "nope.json")
    assert code == 1 and "no file `nope.json` (looked in `" in err and "Errno" not in err


def test_build_markdown(run, tmp_path, monkeypatch):
    pytest.importorskip("gmsh")
    monkeypatch.chdir(tmp_path)
    code, out, err = run("build", "example", "--out", "mesh.msh")
    assert code == 0 and Path("mesh.msh").is_file()
    assert "meshing 2 448 cells" in err                 # progress on stderr
    assert "- cells: 2 448 hexahedra" in out and "- quality: worst minSICN" in out
    assert "; checkMesh skewness " in out and " face)" in out     # task 0275
    assert "`hexmesh build example --out mesh.msh --openfoam`" in out    # for OpenFOAM


def test_quality_line_says_when_checkmesh_fails():
    """checkMesh's skewness beside the quality line, and past 4 that it fails."""
    from hexmesh.agent.cli import _quality_line
    q = {"name": "minSICN", "worst": 0.4, "bad": 0, "region": None}
    assert _quality_line(q).endswith("no bad elements")
    line = _quality_line({**q, "skewness": {"max": 4.37494, "boundary": True, "faces_past": 12}})
    assert line.endswith("; checkMesh skewness 4.37 (boundary face, 12 faces past 4: "
                         "checkMesh fails it)")
    line = _quality_line({**q, "skewness": {"max": 2.4, "boundary": False, "faces_past": 0}})
    assert line.endswith("; checkMesh skewness 2.40 (interior face)")


def _pcf_sample(where):
    """The shipped PCF sample and a ``sizes.json`` for its three sizes."""
    from hexmesh.examples.applications import pcf_line
    sizes = [{"nominal": b, "spec": pcf_line.pipe(b).to_dict()} for b in (0.1, 0.08, 0.05)]
    (where / "sizes.json").write_text(json.dumps(sizes), encoding="utf-8")
    return pcf_line


def test_build_openfoam_writes_msh22_and_the_roles(run, tmp_path, monkeypatch):
    """Task 0221: ``--openfoam`` gives ``Assembly.write_openfoam``'s files:
    MSH 2.2 and the same roles, named in the result."""
    pytest.importorskip("gmsh")
    from hexmesh import Session
    monkeypatch.chdir(tmp_path)
    pcf_line = _pcf_sample(tmp_path)
    code, out, _ = run("build", str(pcf_line.SAMPLE), "--spec", "sizes.json", "--insulation",
                       "--out", "line.msh", "--openfoam", "--json")
    assert code == 0, out
    result = json.loads(out)["result"]
    assert result["path"] == "line.msh" and result["roles"] == "line.roles.json"
    assert Path("line.msh").read_text(encoding="utf-8").split("\n")[1].startswith("2.2 0 ")
    with Session("reference"):
        pcf_line.build().write_openfoam(str(tmp_path / "ref.msh"))
    assert (json.loads(Path("line.roles.json").read_text(encoding="utf-8"))
            == json.loads((tmp_path / "ref.roles.json").read_text(encoding="utf-8")))
    code, out, _ = run("build", "example", "--out", "m.msh", "--openfoam")
    assert "- boundary roles: `m.roles.json`" in out and "gmshToFoam" in out


def test_next_keeps_the_pcf_options(run, tmp_path, monkeypatch):
    """Task 0221: a PCF file's *Next:* commands and hints keep ``--spec`` and
    ``--insulation``; without them they would fail."""
    monkeypatch.chdir(tmp_path)
    pcf = str(_pcf_sample(tmp_path).SAMPLE)
    opts = f"{pcf} --spec sizes.json --insulation"
    _, out, _ = run("check", pcf, "--spec", "sizes.json", "--insulation")
    assert f"`hexmesh estimate {opts}`" in out and f"`hexmesh build {opts} --out mesh.msh`" in out
    _, out, _ = run("estimate", pcf, "--spec", "sizes.json", "--insulation")
    assert f"`hexmesh preview {opts} --out view.png`" in out
    code, out, _ = run("preview", pcf, "--spec", "sizes.json", "--json")
    assert json.loads(out)["error"]["hint"] == f"hexmesh preview {pcf} --spec sizes.json --out view.png"


def test_preview_markdown(run, tmp_path, monkeypatch):
    pytest.importorskip("matplotlib")
    monkeypatch.chdir(tmp_path)
    code, out, _ = run("preview", "example", "--out", "view.png")
    assert code == 0 and Path("view.png").is_file()
    _snapshot("preview", out)


def test_markdown_has_colour_only_on_a_terminal(run, monkeypatch):
    monkeypatch.delenv("TERM", raising=False)
    assert "\033" in run("estimate", "example", tty=True)[1]
    monkeypatch.setenv("NO_COLOR", "1")
    assert "\033" not in run("estimate", "example", tty=True)[1]


# --- the envelope -----------------------------------------------------------

def test_json_gives_the_envelope_from_the_flag_and_the_environment(run, monkeypatch):
    code, flag, _ = run("estimate", "example", "--json")
    _, before, _ = run("--json", "estimate", "example")
    monkeypatch.setenv("HEXMESH_OUTPUT", "json")
    _, env, _ = run("estimate", "example")
    assert code == 0 and flag == before == env
    d = json.loads(flag)
    assert set(d) == {"version", "command", "ok", "result"} and d["result"]["cells"] == 2448


@pytest.mark.parametrize("command", ["manifest", "schema"])
def test_manifest_and_schema_stay_json(run, command):
    code, out, _ = run(command)
    assert code == 0 and json.loads(out)["command"] == command


def test_check_and_validate_give_the_same_result(run):
    a = json.loads(run("check", "example", "--json")[1])
    b = json.loads(run("validate", "example", "--json")[1])
    assert (a["command"], b["command"]) == ("check", "validate")
    assert a["result"] == b["result"] and a["result"]["ok"]


def test_the_manifest_tells_agents_to_pass_json():
    from hexmesh.agent import manifest
    m = manifest()
    assert all("--json" in i or "HEXMESH_OUTPUT=json" in i for i in m["invocation"])
    assert any("--json" in c for c in m["conventions"])
    assert {"check", "validate", "doctor"} <= set(m["commands"])


# --- errors -----------------------------------------------------------------

def test_an_error_says_what_and_how_on_stderr(run):
    code, out, err = run("build", "example")
    assert code == 1 and out == ""
    assert err.startswith("## Error: build needs --out PATH.msh")
    assert "- code: `cli_input_unreadable`" in err
    assert "fix: run `hexmesh build example --out mesh.msh`" in err
    assert "Traceback" not in err and "`--debug`" in err


def test_debug_shows_the_traceback(run):
    code, _, err = run("describe", "missing.json", "--debug")
    assert code == 1 and "Traceback" in err


def test_a_failed_check_lists_its_errors_and_exits_1(run, tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text("{}", encoding="utf-8")
    code, out, _ = run("check", bad)
    assert code == 1 and "fails" in out.splitlines()[0]
    assert "### Errors" in out and f"`hexmesh check {bad}`" in out


# --- doctor -----------------------------------------------------------------

def test_doctor_is_ready_here(run, monkeypatch):
    monkeypatch.setattr(cli, "_gmsh_probe", lambda: ("4.12.1", None))
    code, out, _ = run("doctor")
    assert code == 0 and "| gmsh " in out and "Ready." in out


def test_doctor_without_gmsh_gives_the_fix(run, monkeypatch):
    monkeypatch.setattr(cli, "_gmsh_probe", lambda: (None, "ModuleNotFoundError: no gmsh"))
    code, out, _ = run("doctor")
    assert code == 2
    assert "| gmsh       | FAIL" in out and "`pip install gmsh`" in out
    assert "`hexmesh doctor`: after the fixes, check again" in out
    d = json.loads(run("doctor", "--json")[1])["result"]
    gmsh = next(c for c in d["checks"] if c["name"] == "gmsh")
    assert d["ok"] is False and gmsh["required"] and "pip install gmsh" in gmsh["fix"]


def test_doctor_flags_an_old_gmsh(monkeypatch):
    checks = cli.doctor(gmsh_probe=lambda: ("4.11.1", None))
    gmsh = next(c for c in checks if c["name"] == "gmsh")
    assert not gmsh["ok"] and '"gmsh>=4.12,<6"' in gmsh["fix"]


@pytest.mark.parametrize("version, ok", [("4.12.1", True), ("4.15.2", True), ("5.0.0", True),
                                         ("6.0.0", False)])
def test_doctor_knows_the_supported_majors(version, ok):
    """gmsh 4.12 to 5.x (decision 0082, task 0258)."""
    gmsh = next(c for c in cli.doctor(gmsh_probe=lambda: (version, None)) if c["name"] == "gmsh")
    assert gmsh["ok"] is ok and "(supported: 4.12 to 5.x)" in gmsh["detail"]


def test_doctor_s_floors_are_pyproject_s():
    text = Path(cli.__file__).parents[2].joinpath("pyproject.toml").read_text(encoding="utf-8")
    low = ".".join(map(str, cli.GMSH_MIN))
    assert f'"gmsh>={low},<{cli.GMSH_BELOW}"' in text
    assert f'requires-python = ">={".".join(map(str, cli.PYTHON_MIN))}"' in text


def test_doctor_does_not_import_gmsh(monkeypatch):
    """The probe runs in a child process: doctor stays a light command."""
    monkeypatch.setitem(sys.modules, "gmsh", None)
    checks = cli.doctor(gmsh_probe=lambda: ("4.12.1", None))
    assert all(c["ok"] for c in checks if c["required"])


# --- study ------------------------------------------------------------------

def test_study_runs_under_hexmesh(run, tmp_path):
    code, _, err = run("study", "status", tmp_path / "none.json")
    assert code == 1 and "No such file" in err and "Traceback" not in err


def test_hexmesh_study_is_an_alias_that_says_so(capsys, tmp_path):
    from hexmesh.study.cli import main
    assert main(["status", str(tmp_path / "none.json")], prog="hexmesh-study") == 1
    assert "`hexmesh-study` is now `hexmesh study`" in capsys.readouterr().err
    main(["status", str(tmp_path / "none.json")], prog="hexmesh study")
    assert "is now" not in capsys.readouterr().err


def test_a_missing_dependency_points_to_doctor(run, monkeypatch, tmp_path):
    from hexmesh import _gmsh
    from hexmesh.errors import GmshUnavailable

    def no_gmsh():
        raise GmshUnavailable("gmsh could not be imported", code="gmsh_unavailable",
                              hint="pip install gmsh")
    monkeypatch.setattr(_gmsh, "load", no_gmsh)
    code, out, err = run("build", "example", "--out", tmp_path / "m.msh")
    assert code == 1 and out == ""
    assert "fix: pip install gmsh" in err and "- `hexmesh doctor`" in err


def test_a_fitting_is_named_short_in_messages():
    """Task 0221: a message names a fitting by its label, else ``#n Type``
    (as ``check_quality(by="fitting")``), not by its whole repr."""
    from hexmesh.assembly._graph import Edge
    from hexmesh.assembly import Tee
    tee = Tee(run_length=0.1, branch_length=0.1, branch_radius=0.05)
    assert str(Edge(1, tee, [])) == "fitting #1 Tee"
    labelled = Edge(1, tee, [], label="TEE_1", origin={"file": "line.pcf", "line": 19})
    assert str(labelled) == "fitting TEE_1 (#1 Tee), line.pcf:19"
    assert "run_length=" in repr(labelled)                       # the parameters stay in repr


# --- the chapter, docs/guide/cli.md (task 0248) ----------------------------------

CHAPTER = Path(__file__).parents[2] / "docs" / "guide" / "cli.md"


def _marked_blocks(text: str, mark: str) -> dict[str, str]:
    """Each fenced block after an ``<!-- {mark}: name -->`` line, by name."""
    return {m.group(1): m.group(2) for m in re.finditer(
        rf"^<!-- {mark}: (.+?) -->\n```\w*\n(.*?)```$", text, re.M | re.S)}


def test_the_chapter_s_outputs_are_the_snapshots():
    """What the chapter shows a command print is its snapshot, byte for
    byte; the start screen's *Try it* is the screen's own."""
    blocks = _marked_blocks(CHAPTER.read_text(encoding="utf-8"), "output")
    assert set(blocks) == {"the start screen", "tests/data/cli/estimate.md",
                           "tests/data/cli/describe.md", "tests/data/cli/advise-minimal.md"}
    for name, shown in blocks.items():
        if name == "the start screen":
            assert shown in cli._start_screen().render(color=False), name
        else:
            assert shown == (Path(__file__).parents[2] / name).read_text(encoding="utf-8"), name


def test_the_chapter_shows_output_before_the_agents_material():
    text = CHAPTER.read_text(encoding="utf-8")
    heads = re.findall(r"^## (.+)$", text, re.M)
    assert heads[0] == "Try it" and heads[-1] == "Old names"
    assert heads.index("The advisor's inputs") < heads.index("For agents and scripts")


def test_the_chapter_s_inputs_table_is_the_advisor_s(run, tmp_path, monkeypatch):
    """The table names every input ``advise`` reads, and both files run."""
    from hexmesh.agent import _advise
    text = CHAPTER.read_text(encoding="utf-8")
    section = text.split("\n## The advisor's inputs\n")[1].split("\n## A PCF file\n")[0]
    names = re.findall(r"^\| `(\w+)` \|", section, re.M)
    files = _marked_blocks(text, "inputs")
    assert json.loads(files["minimal"]) == json.loads(_commands.ADVISE_MINIMAL)
    assert set(names) == set(_advise._inputs(json.loads(files["minimal"])))
    assert set(json.loads(files["full"])) == set(names)
    monkeypatch.chdir(tmp_path)
    for which, body in files.items():
        Path("in.json").write_text(body, encoding="utf-8")
        assert run("advise", "example", "--inputs", "in.json")[0] == 0, which
