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
Strict ``PipeSpec`` descriptions (task 0221, decision 0069 point 2): a
description takes every keyword ``core()`` and ``shell()`` take, and a key
that isn't known, or a required one missing, fails with
``spec_key_invalid``, naming the key, where it is, and the keys allowed.
"""

import copy
import json
from pathlib import Path

import pytest

from hexmesh import PipeSpec
from hexmesh.errors import SpecError

BUILT = Path(__file__).parents[1] / "data" / "examples_built.json"

BASE = {"n_arc": 8,
        "core": {"name": "fluid", "shape": {"type": "circle", "radius": 0.05, "n_arc": 8},
                 "n_radial": 4},
        "shells": [{"type": "shell", "name": "steel", "dR": 0.004, "n_radial": 2}]}


def _sections(x):
    """Every PipeSpec description inside an assembly description."""
    if isinstance(x, dict):
        if "core" in x and "shells" in x:
            yield x
        for v in x.values():
            yield from _sections(v)
    elif isinstance(x, list):
        for v in x:
            yield from _sections(v)


def _examples():
    built = json.loads(BUILT.read_text(encoding="utf-8"))
    return {name: list(_sections(d)) for name, d in sorted(built.items())}


@pytest.mark.parametrize("name", sorted(_examples()))
def test_every_example_section_round_trips(name):
    sections = _examples()[name]
    assert sections, name
    for d in sections:
        spec = PipeSpec.from_dict(d)
        assert PipeSpec.from_dict(spec.to_dict()).to_dict() == spec.to_dict()


def test_first_cell_in_a_core_grades_it():
    """``first_cell`` was dropped before: the core stayed uniform."""
    d = copy.deepcopy(BASE)
    d["core"]["first_cell"] = 0.001
    graded = PipeSpec.from_dict(d)
    by_api = PipeSpec(n_arc=8).core("fluid", radius=0.05, n_radial=4, first_cell=0.001)
    assert graded.to_dict()["core"]["radial_grading"] == pytest.approx(
        by_api.to_dict()["core"]["radial_grading"])
    assert graded.to_dict()["core"]["radial_grading"] != 1.0


def test_core_and_shell_keywords_are_read():
    d = copy.deepcopy(BASE)
    d["core"] = {"name": "fluid", "radius": 0.05, "n_radial": 4}           # no shape: radius
    d["shells"][0]["first_cell"] = 0.0005
    spec = PipeSpec.from_dict(d)
    shell = spec.to_dict()["shells"][0]
    assert shell["radial_grading"] == pytest.approx(
        PipeSpec(n_arc=8).core("fluid", radius=0.05, n_radial=4)
        .shell("steel", dR=0.004, n_radial=2, first_cell=0.0005).to_dict()["shells"][0]
        ["radial_grading"])


@pytest.mark.parametrize("change, where, key", [
    (lambda d: d.update(n_ark=8), "spec.n_ark", "n_ark"),
    (lambda d: d["core"].update(first_cel=0.001), "core.first_cel", "first_cel"),
    (lambda d: d["core"]["shape"].update(radus=1.0), "shape (circle).radus", "radus"),
    (lambda d: d["shells"][0].update(thickness=0.004), "shells[0].thickness", "thickness"),
    (lambda d: d["shells"][0].pop("type"), "shells[0].type", "type"),
    (lambda d: d["shells"][0].pop("name"), "shells[0].name", "name"),
    (lambda d: d["core"].pop("name"), "core.name", "name"),
    (lambda d: d.pop("core"), "spec.core", "core"),
    (lambda d: d["core"]["shape"].pop("type"), "shape.type", "type"),
])
def test_an_unknown_or_missing_key_names_itself(change, where, key):
    d = copy.deepcopy(BASE)
    change(d)
    with pytest.raises(SpecError) as e:
        PipeSpec.from_dict(d)
    assert e.value.code == "spec_key_invalid"
    assert e.value.where["field"] == where and e.value.value == key
    assert repr(key) in str(e.value) and e.value.limit                  # the keys allowed


def test_the_cli_names_the_entry(tmp_path):
    """``--spec`` with a list: the error names the file and the entry."""
    from hexmesh.agent.cli import _spec
    good = {"nominal": 0.1, "spec": BASE}
    bad = {"nominal": 0.05, "spec": copy.deepcopy(BASE)}
    bad["spec"]["core"]["first_cel"] = 0.001
    with pytest.raises(SpecError) as e:
        _spec([good, bad], "sizes.json")
    assert str(e.value).startswith("spec sizes.json, entry 1 (nominal 0.05 m): core: "
                                   "unknown key 'first_cel'")
    assert e.value.where["entry"] == "entry 1 (nominal 0.05 m)"
    assert e.value.where["source"] == {"file": "sizes.json"}
