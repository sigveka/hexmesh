"""
Every example runs, writes its mesh, and meshes exactly as predicted
(docs/tasks/0016).
"""

import importlib
from pathlib import Path

import pytest

from hexmesh.examples import ALL


@pytest.mark.parametrize("name", ALL)
def test_example(name, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    module = importlib.import_module(f"hexmesh.examples.{name}")
    result = module.main()
    assert (tmp_path / f"{name.split('.')[-1]}.msh").stat().st_size > 0
    assert result.meshed == result.predicted
    assert result.quality.ok, str(result.quality)
    # what hexmesh changed in gmsh's mesh, every fitting, "none" included
    # (decision 0046 rule 5, task 0123)
    assert result.quality.corrections
    assert all(c["wall_projection"] == "none" or c["wall_projection"]["nodes"] > 0
               for c in result.quality.corrections.values())
    assert not any(c["elements_written"] for c in result.quality.corrections.values())


def test_every_example_is_listed():
    import hexmesh.examples as pkg
    root = Path(pkg.__path__[0])
    found = {f"{p.parent.name}.{p.stem}" for p in root.glob("*/*.py")
             if not p.stem.startswith("_")}
    assert found == set(ALL)
    assert not [p for p in root.glob("*.py") if not p.stem.startswith("_")]


# --- families: the gallery's Features page (decision 0050, task 0142) ---------

ROOT = Path(__file__).resolve().parents[2]


def test_every_feature_example_is_in_one_family():
    from hexmesh.examples import FAMILIES
    listed = [q for f in FAMILIES.values() for q in f["examples"]]
    assert len(listed) == len(set(listed))
    assert set(listed) == {q for q in ALL if not q.startswith("applications.")}


def test_family_tags_and_fittings_exist():
    import json
    import re
    from hexmesh.examples import FAMILIES
    schema = json.loads((ROOT / "validation" / "case.schema.json").read_text(encoding="utf-8"))
    tags = set(schema["properties"]["tags"]["properties"]["features"]["items"]["enum"])
    api = "\n".join(p.read_text(encoding="utf-8")
                    for p in sorted((ROOT / "docs" / "api").glob("*.md")))
    for fam, f in FAMILIES.items():
        assert set(f["tags"]) <= tags, fam
        for name in f["fittings"]:
            assert re.search(rf"^### (Assembly\.)?{name}$", api, re.M), (fam, name)
    # every tag belongs to some family, so no case is left off the Features page
    assert tags <= {t for f in FAMILIES.values() for t in f["tags"]}


def test_guide_examples_table_matches_the_families():
    from hexmesh.examples import CATEGORIES, FAMILIES
    section = (ROOT / "docs" / "guide" / "examples.md").read_text(encoding="utf-8")
    for f in FAMILIES.values():
        row = next(line for line in section.splitlines() if line.startswith(f"| {f['title']} |"))
        assert row.count("`") // 2 == len(f["examples"]), f["title"]
        assert all(f"`{q}`" in row for q in f["examples"]), f["title"]
    row = next(line for line in section.splitlines() if line.startswith("| Applications |"))
    assert all(f"`applications.{n}`" in row for n in CATEGORIES["applications"])


# --- the race engine (task 0251) ------------------------------------------------

def test_the_exhaust_header_s_primaries_agree_within_one_percent():
    """Task 0251: a 4-2-1 header's primaries are equal in length; this one's
    are built to agree exactly, and the test allows the task's 1 %."""
    from hexmesh.examples.applications import exhaust_header
    lengths = exhaust_header.primary_lengths()
    assert sorted(lengths) == ["cyl1", "cyl2", "cyl3", "cyl4"]
    assert max(lengths.values()) / min(lengths.values()) - 1 < 0.01
    assert 0.6 < min(lengths.values()) < 1.0               # a race header's, in metres


def test_the_race_engine_s_two_ends_share_one_engine():
    """The header and the plenum read one engine (``_engine.py``): the
    header's ports and the plenum's runners land on its bore spacing."""
    import numpy as np
    from hexmesh.examples.applications import _engine, exhaust_header, intake_plenum
    for module, prefix in ((exhaust_header, "cyl"), (intake_plenum, "port")):
        ends = {i.name: i.frame.position for i in module.build().open_interfaces()}
        ys = [ends[f"{prefix}{k}"][1] for k in range(1, 5)]
        assert np.allclose(np.diff(ys), _engine.BORE_SPACING), module.__name__


# --- the bronchial tree (task 0252) ---------------------------------------------

def test_the_bronchial_tree_has_32_outlets_named_by_their_path():
    """Task 0252: five generations of equal splits from the trachea; each
    outlet's name spells its path, one L or R per split."""
    import itertools
    from hexmesh.examples.applications import bronchial_tree
    names = {i.name for i in bronchial_tree.build().open_interfaces()}
    paths = {"g5_" + "".join(p) for p in itertools.product("LR", repeat=5)}
    assert names == paths | {"trachea"}


def test_the_bronchial_tree_keeps_weibel_s_sizes():
    """Each generation narrows to Weibel's diameter, and is at least as
    long as his; it is longer only where ``LENGTHENED`` says so."""
    from hexmesh.examples.applications import bronchial_tree as m
    for g in range(m.GENERATIONS + 1):
        assert m.spec(g).core_shape.max_extent == m.DIAMETER[g] / 2
        built = m.generation_length(g)
        assert built >= m.LENGTH[g] * 0.9999
        assert (g in m.LENGTHENED) == (built > m.LENGTH[g] * 1.0001)


# --- the pot still (task 0253) --------------------------------------------------

def test_the_pot_still_s_worm_is_a_true_helix():
    """Task 0253: the worm's spline (clamped as ``SplinePipe`` clamps it)
    stays within 1e-3 bore of the exact helix, the helical-pipe
    validation case's gate (``DEV_LIMIT``)."""
    import math
    import numpy as np
    from hexmesh.assembly.fittings import _cubic_spline
    from hexmesh.examples.applications import pot_still as m
    _, (point, tangent) = m.worm_frames(m.build())
    T = 2 * math.pi * m.TURNS
    curve = _cubic_spline(point(np.linspace(0, T, m.TURNS * m.PER_TURN + 1)),
                          tangent(0.0), tangent(T))
    u = np.linspace(0, 1, 4001)
    on_curve = curve(u)[0]
    # the nearest helix point, searched near the spline's own parameter
    window = np.linspace(-0.05, 0.05, 2001)
    dist = [np.linalg.norm(point(np.clip(ui * T + window, 0, T)) - p, axis=1).min()
            for ui, p in zip(u, on_curve)]
    assert max(dist) < 1e-3 * m.WORM


def test_the_pot_still_has_vapour_and_copper_from_pot_to_spirit():
    """Task 0278: the pot closed by a head, so one open port, and its
    parts labelled for the gallery and the tests."""
    from hexmesh import Head, Reducer, Straight
    from hexmesh.examples.applications import pot_still as m
    asm = m.build()
    assert {i.name for i in asm.open_interfaces()} == {"spirit"}
    assert list(m.spec(m.WORM).layer_names) == ["vapour", "copper"]
    by_label = {e.label: e.fitting for e in asm.edges if e.label}
    assert isinstance(by_label["bottom"], Head)
    assert isinstance(by_label["pot"], Straight)
    assert isinstance(by_label["neck"], Reducer)
    shoulder = [by_label[f"shoulder_{i}"] for i in range(1, m.SHOULDER[2] + 1)]
    assert all(isinstance(f, Reducer) for f in shoulder)
    assert shoulder[-1].outlet.core_shape.max_extent == pytest.approx(m.NECK / 2)


# --- the duct switch (task 0254) -------------------------------------------------

def test_the_duct_switch_s_taps_need_the_o_h_stretch():
    """Task 0254's case for a hand-placed ``Switch``: the example's tap
    spacing fits an O-H duct, and is too close for taps on the H duct
    (each embeds a switch leg at its main ports)."""
    import pytest
    from hexmesh import Assembly, AssemblyError, Tee
    from hexmesh.examples.sections import duct_switch as m

    def tap(spec):
        asm = Assembly(spec, direction=[1, 0, 0], up=[0, 0, 1])
        asm.add(Tee(branch=m.TAP, branch_length=80e-3, face="wide",
                    run_length=m.TAP_SPACING / 2))
        asm.validate()

    tap(m.OH)
    with pytest.raises(AssemblyError, match="switch leg"):
        tap(m.H)


def test_the_duct_switch_changes_layout_and_back_to_a_graded_face():
    from hexmesh.examples.sections import duct_switch as m
    asm = m.build()
    faces = m.gallery_sections(asm)
    assert faces["oh"].spec.layout == "oh"
    assert faces["graded_h"].spec.layout == "h"
    assert faces["graded_h"].spec == m.GRADED_H != m.H
    assert {i.name for i in asm.open_interfaces()} == {"inlet", "outlet", "tap1", "tap2", "tap3"}


# --- the storage vessels (task 0273) --------------------------------------------

@pytest.mark.parametrize("name, heads", [("storage_sphere", ["Head", "Head"]),
                                         ("storage_tank", ["Straight", "Head", "Head"])])
def test_the_storage_vessels_are_closed_with_three_layers(name, heads):
    """Decision 0087 point 6: closed (no open interface), fluid, steel and
    insulation, and a head prepended at the start."""
    import importlib
    m = importlib.import_module(f"hexmesh.examples.applications.{name}")
    asm = m.build()
    assert asm.open_interfaces() == []
    assert list(m.SPEC.layer_names)[1:] == ["steel", "insulation"]
    assert [type(e.fitting).__name__ for e in asm.edges] == heads
    assert asm.edges[-1].kind == "prepend" and not asm.inlet.is_open
    asm.validate()
    assert asm.cell_count() < 150_000
