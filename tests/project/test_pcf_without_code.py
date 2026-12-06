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
*From an isometric, without code* (``docs/guide/pcf-without-code.md``;
task 0218, decision 0067): the page's ``sizes.json`` and commands run on
the shipped sample line as written, and what the page quotes from their
output is what they print.  The commands run as a reader runs them, in a
subprocess.
"""

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PAGE = ROOT / "docs" / "guide" / "pcf-without-code.md"
SAMPLE = ROOT / "hexmesh" / "examples" / "applications" / "pcf_line.pcf"


def page() -> str:
    return PAGE.read_text(encoding="utf-8")


def blocks(lang: str) -> list[str]:
    """The page's fenced blocks whose info string is *lang* ("" for plain
    output), in order."""
    found, info, body = [], None, []
    for row in page().splitlines():
        if row.startswith("```"):
            if info is None:
                info, body = row[3:].strip(), []
            else:
                if info == lang:
                    found.append("\n".join(body) + "\n")
                info = None
        elif info is not None:
            body.append(row)
    return found


def quoted() -> list[str]:
    """The page's output blocks (fences with no language), in order."""
    return blocks("")


def words(text: str) -> str:
    """*text* with its whitespace collapsed, none before a ``]`` (numpy pads
    its arrays)."""
    return re.sub(r" \]", "]", " ".join(text.split()))


def hexmesh(where: Path, *args: str) -> subprocess.CompletedProcess:
    env = {**os.environ, "NO_COLOR": "1", "PYTHONPATH": str(ROOT)}
    env.pop("HEXMESH_OUTPUT", None)
    return subprocess.run([sys.executable, "-m", "hexmesh.agent.cli", *args], cwd=where,
                          capture_output=True, text=True, encoding="utf-8", env=env)


def shows(output: str, block: str) -> None:
    """Every line of the page's *block* (``…`` marks a cut) is in *output*,
    whitespace aside."""
    have = words(output)
    items = re.split(r"\n(?=\S)", block.strip())            # an indented line continues one
    for part in (p.strip(" |") for item in items for p in words(item).split("…")):
        assert part in have, f"the page shows {part!r}; the command printed:\n{output}"


@pytest.fixture(scope="module")
def line(tmp_path_factory):
    where = tmp_path_factory.mktemp("pcf")
    shutil.copy(SAMPLE, where / "line.pcf")
    (where / "sizes.json").write_text(blocks("json")[0], encoding="utf-8")
    return where


def test_the_download_is_the_shipped_sample():
    url = re.search(r"curl -O (\S+)", page()).group(1)
    assert url.endswith("/main/" + SAMPLE.relative_to(ROOT).as_posix())


def test_sizes_json_covers_the_sample_s_sizes_with_one_density():
    sizes = json.loads(blocks("json")[0])
    bores = {float(p.split()[4]) / 1000 for p in SAMPLE.read_text(encoding="utf-8").splitlines()
             if p.strip().startswith(("END-POINT", "BRANCH1-POINT"))}
    assert {e["nominal"] for e in sizes} == bores == {0.1, 0.08, 0.05}
    for e in sizes:
        assert e["spec"]["n_arc"] == e["spec"]["core"]["shape"]["n_arc"] == 8
        assert e["spec"]["core"]["shape"]["radius"] == pytest.approx(e["nominal"] / 2)


def test_the_commands_are_the_page_s(line):
    commands = [c for c in blocks("bash")[1].splitlines() if c.startswith("hexmesh ")]
    assert [c.split()[1] for c in commands] == ["check", "estimate", "preview", "build"]
    assert all("--spec sizes.json --insulation" in c for c in commands)


def test_check_prints_what_the_page_shows(line):
    r = hexmesh(line, "check", "line.pcf", "--spec", "sizes.json", "--insulation")
    assert r.returncode == 0, r.stderr
    shows(r.stdout, quoted()[0])


def test_estimate_prints_what_the_page_shows(line):
    r = hexmesh(line, "estimate", "line.pcf", "--spec", "sizes.json", "--insulation")
    assert r.returncode == 0, r.stderr
    for row in quoted()[1].splitlines():
        if row.strip() != "…":
            assert words(row) in words(r.stdout), row


def test_build_writes_the_mesh_the_page_shows(line):
    build = next(c for c in blocks("bash")[1].splitlines() if c.startswith("hexmesh build "))
    r = hexmesh(line, *build.split()[1:])
    assert r.returncode == 0, r.stderr
    roles = json.loads((line / "line.roles.json").read_text(encoding="utf-8"))["groups"]
    assert roles["steel_wall"] == roles["insulation_wall"] == "wall"
    shows(r.stdout, quoted()[2])
    msh = (line / "line.msh").read_text(encoding="utf-8", errors="replace")
    names = set(re.findall(r'^\d+ \d+ "(\w+)"$', msh.split("$EndPhysicalNames")[0], re.M))
    named = set(re.findall(r"`((?:fluid|steel|insulation)_\w+)`", page().split("## 4.")[0]))
    named |= {f"{m}_{end}" for m in ("steel", "insulation")
              for end in ("V_101_N1", "A_100_end2", "A_100_end3")}
    assert named - {"steel_…", "insulation_…"} <= names, sorted(names)


def test_the_errors_are_what_the_page_quotes(line):
    sizes = [e for e in json.loads(blocks("json")[0]) if e["nominal"] != 0.05]
    (line / "sizes2.json").write_text(json.dumps(sizes), encoding="utf-8")
    r = hexmesh(line, "check", "line.pcf", "--spec", "sizes2.json")
    shows(r.stdout.replace("sizes2.json", "sizes.json"), quoted()[3])
    text = SAMPLE.read_text(encoding="utf-8").split("\n")
    i = next(i for i, t in enumerate(text) if i > 24 and t.strip().startswith("END-POINT"))
    x, *rest = text[i].split()[1:]
    text[i] = "    END-POINT " + " ".join([str(float(x) + 5), *rest])
    (line / "gap.pcf").write_text("\n".join(text), encoding="utf-8")
    r = hexmesh(line, "check", "gap.pcf", "--spec", "sizes.json")
    shows(r.stdout, quoted()[4])


def test_the_wall_step_is_the_function_it_names():
    """The page's one Python line calls the roles function as it is."""
    import inspect

    from hexmesh.io.writers import openfoam_boundary
    line = next(t for t in page().splitlines() if t.strip().startswith('python3 -c "'))
    code = line.strip()[len('python3 -c "'):-1]
    compile(code, "page", "exec")
    params = list(inspect.signature(openfoam_boundary.apply_boundary_roles_to_regions).parameters)
    assert params == ["case_dir", "roles"] and "apply_boundary_roles_to_regions('.', " in code
