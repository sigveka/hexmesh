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
Validation metadata (task 0073, decision 0012's categories): every case's
``case.json`` is valid against ``validation/case.schema.json``, and the
gallery's loader fails loudly on a missing or invalid one.

Stored results (task 0093): ``results.json`` next to every accepted
``RESULTS.md``, valid against ``validation/results.schema.json``, small,
written deterministically; the recheck reproduces every gate from it
with no OpenFOAM; and a driver's level store reuses, reruns and cleans
up as specified.

Graphs (task 0099): every case's ``figure.png`` and the four extra graphs
exist, are drawn from the current ``results.json`` (their
``source-sha256`` chunk), small, deterministic and embedded in
``RESULTS.md``.
"""

import ast
import importlib.util
import json
from pathlib import Path

import pytest

jsonschema = pytest.importorskip("jsonschema")

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def build():
    spec = importlib.util.spec_from_file_location("gallery_build", ROOT / "docs/gallery/build.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_every_case_has_a_valid_case_json(build):
    cases = build.case_dirs()
    assert {"poiseuille", "heated_rod", "layered_conduction", "heated_pipe", "stenosis"} <= set(cases)
    for case in cases:
        meta = build.case_meta(case)
        assert meta["task"] and meta["category"] in build.CATEGORIES_V
        assert meta.get("kind", "validation") == "validation"


def test_every_export_check_has_a_valid_case_json(build):
    """Export checks live apart, pass or fail, and have no V-category
    (decision 0057, task 0182)."""
    checks = build.export_dirs()
    assert "fenicsx_second_order" in checks and "fenicsx_second_order" not in build.case_dirs()
    assert build.where.rel("fenicsx_second_order", ROOT) == "validation/exports/fenicsx"
    for name in checks:
        meta = build.case_meta(name)
        assert meta["kind"] == "export" and meta["name"] == name and "category" not in meta
        assert meta["status"] in ("passes", "fails")


def test_schema_rejects_bad_fields(build):
    good = json.loads((ROOT / "validation/poiseuille/case.json").read_text(encoding="utf-8"))
    schema = build.case_schema()
    jsonschema.validate(good, schema)
    for bad in ({"category": "V5"},
                {"tags": {**good["tags"], "features": ["corkscrew"]}},
                {"status": "done"},
                {"references": []}):
        with pytest.raises(jsonschema.ValidationError):
            jsonschema.validate({**good, **bad}, schema)
    export = json.loads((ROOT / "validation/exports/fenicsx/case.json").read_text(encoding="utf-8"))
    jsonschema.validate(export, schema)
    jsonschema.validate({**export, "status": "fails", "reason": "the groups are lost"}, schema)
    gates = {"gates": good["gates"]}
    for bad in ({"category": "V1"}, gates, {"status": "accepted"}, {"status": "fails"},
                {"consumer": {"name": "x"}}, {"format": {"extension": "msh", "elements": ["Hex8"]}}):
        with pytest.raises(jsonschema.ValidationError):
            jsonschema.validate({**export, **bad}, schema)
    no_name = {k: v for k, v in export.items() if k != "name"}
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(no_name, schema)
    with pytest.raises(jsonschema.ValidationError):                # a validation case's fields
        jsonschema.validate({**good, "consumer": export["consumer"]}, schema)


def test_missing_or_invalid_case_json_stops_the_gallery(build, monkeypatch, tmp_path):
    root = tmp_path
    (root / "validation" / "x").mkdir(parents=True)
    (root / "validation" / "case.schema.json").write_text(
        (ROOT / "validation/case.schema.json").read_text(encoding="utf-8"), encoding="utf-8")
    monkeypatch.setattr(build, "ROOT", root)
    with pytest.raises(SystemExit, match="case.json: missing"):
        build.case_meta("x")
    (root / "validation" / "x" / "case.json").write_text('{"schemaVersion": 1}', encoding="utf-8")
    with pytest.raises(SystemExit, match="invalid"):
        build.case_meta("x")


def test_the_animated_hero_without_a_run_says_what_to_run(build, tmp_path):
    with pytest.raises(SystemExit, match=r"run python3 docs/gallery/hero_run.py --work .* first"):
        build.run_hero_anim(tmp_path / "case", tmp_path)


def _hero_frames(build, d: Path) -> Path:
    """A stand-in for hero_anim_worker's output: an opening frame and four
    field frames per theme, a shape on the background, no solve."""
    from PIL import Image, ImageDraw
    d.mkdir()
    shares = [0.2, 0.5, 0.8, None]
    for spec in build.HERO_THEMES.values():
        for n, name in enumerate(["open"] + [f"field_{k:03d}" for k in range(len(shares))]):
            im = Image.new("RGB", (400, 220), spec["bg"])
            ImageDraw.Draw(im).ellipse([60, 70, 300, 200], fill=(40 + 50 * n, 20, 200 - 40 * n))
            im.save(d / f"{name}{spec['suffix']}.png")
    (d / "frames.json").write_text(json.dumps({
        "frames": [{"t": 100.0 * k, "file": f"field_{k:03d}", "fluid_hot_share": s}
                   for k, s in enumerate(shares)],
        "cmap": "plasma", "materials": {"fluid": "#3b7dd8", "steel": "#d9822b"},
        "t_amb": 293.15, "t_hot": 353.15}), encoding="utf-8")
    return d


def test_the_animated_hero_leaves_the_background_clean(build, tmp_path):
    from PIL import Image
    frames, out = _hero_frames(build, tmp_path / "frames"), tmp_path / "out"
    for theme, spec in build.HERO_THEMES.items():
        r = build.hero_animation(frames, out, theme)
        assert r["encoding"]["residue"] == 0 and r["bytes"] < build.HERO_MAX_BYTES
        assert r["mid_frame"] == 1 + 9 + 1                      # opening, fade, then share 0.5
        with Image.open(out / f"hero{spec['suffix']}.webp") as anim:
            assert anim.n_frames == 1 + 9 + 4              # the hold merges into the last


def test_a_planted_smudge_on_the_background_is_residue(build, tmp_path):
    from PIL import Image
    frames = _hero_frames(build, tmp_path / "frames")
    seq = [Image.open(frames / f"field_{k:03d}.png").convert("RGB") for k in range(4)]
    blank, ref = build.hero_blank(seq, "#ffffff")
    assert blank[5, 5] and not blank[135, 180]
    clean, smudged = tmp_path / "clean.webp", tmp_path / "smudged.webp"
    seq[0].save(clean, save_all=True, append_images=seq[1:], lossless=True)
    dirty = seq[2].copy()
    dirty.putpixel((20, 15), (238, 236, 200))
    (seq[:2] + [dirty] + seq[3:])[0].save(smudged, save_all=True,
                                          append_images=seq[1:2] + [dirty] + seq[3:],
                                          lossless=True)
    assert build.hero_residue(clean, blank, ref) == 0
    assert build.hero_residue(smudged, blank, ref) == 55


def test_the_social_preview_is_the_mid_front_frame(build, monkeypatch, tmp_path):
    from PIL import Image
    monkeypatch.setattr(build, "IMG", tmp_path / "img")
    with pytest.raises(SystemExit, match="--hero-anim CASE first"):
        build.run_social(tmp_path / "social.png")
    r = build.hero_animation(_hero_frames(build, tmp_path / "frames"), tmp_path / "img")
    (tmp_path / "img" / "hero.json").write_text(json.dumps({"light": r}), encoding="utf-8")
    build.run_social(tmp_path / "social.png")
    with Image.open(tmp_path / "social.png") as im:
        assert im.size == build.SOCIAL_SIZE
        assert im.getpixel((5, 5)) == (255, 255, 255)
        assert im.getpixel((640, 320)) != (255, 255, 255)        # the frame, centred


def test_planned_tasks_carry_known_features(build):
    planned = build.planned_cases({build.case_meta(c)["task"] for c in build.case_dirs()})
    # 0050, 0072 and 0079 have case directories, so none is planned
    assert not {p["task"] for p in planned} & {"0050", "0072", "0079"}
    assert all(p["features"] for p in planned)


def test_coverage_shows_unvalidated_features(build):
    # the straight-pipe cases alone: the junctions are then uncovered
    cases = [(c, build.case_meta(c)) for c in build.case_dirs()
             if Path(c).name in ("poiseuille", "heated_rod")]
    md = "\n".join(build.coverage_md(cases, []))
    assert "`wye` (none)" in md and "`duct-tap` (none)" in md
    assert "`straight` (none)" not in md


# --- stored results (task 0093) -------------------------------------------------

def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


stored = _load("stored", "validation/tools/results.py")
recheck = _load("recheck", "validation/tools/recheck.py")
where = _load("cases", "validation/tools/cases.py")
SCHEMA = json.loads((ROOT / "validation/results.schema.json").read_text(encoding="utf-8"))


def test_every_case_with_results_md_is_rechecked():
    with_results = {n for n, d in where.found().items() if (d / "RESULTS.md").exists()}
    assert with_results == set(recheck.CASES)


@pytest.mark.parametrize("case", recheck.CASES)
def test_results_json_is_valid_small_and_deterministic(case):
    path = where.path(case) / "results.json"
    raw = path.read_bytes()
    assert len(raw) <= stored.MAX_BYTES
    assert b"\r" not in raw and raw.endswith(b"\n")
    data = stored.load(path)
    jsonschema.validate(data, SCHEMA)
    assert data["case"] == case
    names = [lv["name"] for lv in data["levels"]]
    assert len(names) == len(set(names))
    assert stored.dumps(data).encode("utf-8") == raw            # as the store writes it


@pytest.mark.parametrize("case", recheck.CASES)
def test_recheck_reproduces_every_gate(case):
    """Each recheck has gates; an accepted case (``case.json``) passes
    them all; a missed one misses at least one, and its ``RESULTS.md``
    names each miss (decision 0012's note of 2026-11-18).  A case still in
    progress reports failing gates (tasks 0049 and 0072) until design
    rules on them."""
    rows = recheck.recheck(case)
    gated = [r for r in rows if r["verdict"] is not None]
    assert gated, f"{case}: no gate rechecked"
    meta = json.loads((where.path(case) / "case.json").read_text(encoding="utf-8"))
    missed = [r["quantity"] for r in gated if r["verdict"] != "pass"]
    if meta["status"] in ("accepted", "passes"):
        assert missed == []
    if meta["status"] in ("missed", "fails"):
        assert missed, f"{case}: {meta['status']}, but every gate passes"
        results = (where.path(case) / "RESULTS.md").read_text(encoding="utf-8")
        assert [q for q in missed if q not in results] == []


def test_recheck_cli_exits_nonzero_on_a_failing_gate(monkeypatch, capsys):
    real = recheck.recheck
    monkeypatch.setattr(recheck, "recheck", lambda case: [
        {**r, "verdict": "fail"} if r["verdict"] else r for r in real(case)])
    assert recheck.main(["heated_rod"]) == 1
    assert "FAIL heated_rod" in capsys.readouterr().err
    with pytest.raises(SystemExit):
        recheck.main(["no_such_case"])


def test_schema_rejects_bad_files():
    good = stored.load(ROOT / "validation/heated_rod/results.json")
    lv = good["levels"][0]
    for bad in ({**good, "format": "x"}, {**good, "levels": []},
                {**good, "levels": [{**lv, "precision": "approximately"}]},
                {**good, "levels": [{k: v for k, v in lv.items() if k != "environment"}]},
                {**good, "fields": {}}):
        with pytest.raises(jsonschema.ValidationError):
            jsonschema.validate(bad, SCHEMA)


# --- the level store -------------------------------------------------------------

ENV = {"hexmesh": "test", "gmsh": None, "openfoam": None, "runner": None,
       "python": None, "date": None}


def _case(work: Path, name: str) -> Path:
    case = work / name
    (case / "0").mkdir(parents=True)
    (case / "0/U").write_text("field\n", encoding="utf-8")
    return case


def test_a_stored_level_is_reused_and_its_work_removed(tmp_path, monkeypatch):
    monkeypatch.setattr(stored, "environment", lambda start=None: ENV)
    store = stored.Store(tmp_path / "results.json", "demo")
    work = tmp_path / "work"
    calls = []

    def run(name):
        def go():
            calls.append(name)
            _case(work, name)
            return {"x": 1.0 / 3}
        return go

    a = stored.run_level(store, "a", run("a"), work / "a")
    assert a["x"] == 1.0 / 3 and a["precision"] == stored.FULL and a["environment"] == ENV
    assert not (work / "a").exists() and not work.exists()     # the empty work/ goes too
    again = stored.Store(tmp_path / "results.json", "demo")
    assert stored.run_level(again, "a", run("a"), work / "a")["x"] == 1.0 / 3
    assert calls == ["a"]                                      # reused, not rerun
    stored.run_level(again, "b", run("b"), work / "b", keep_work=True)
    assert (work / "b/0/U").exists()


def test_a_rounded_level_is_rerun(tmp_path, monkeypatch):
    monkeypatch.setattr(stored, "environment", lambda start=None: ENV)
    store = stored.Store(tmp_path / "results.json", "demo")
    store.put("a", {"x": 0.33}, precision=stored.ROUNDED, env=ENV)
    row = stored.run_level(store, "a", lambda: {"x": 1.0 / 3}, None)
    assert row["precision"] == stored.FULL and row["x"] == 1.0 / 3
    assert [lv["name"] for lv in stored.load(tmp_path / "results.json")["levels"]] == ["a"]


@pytest.fixture
def head(monkeypatch):
    """``versions()`` reads this dict, and the runner reports v2406: a test
    moves HEAD by changing it, as the other session's commit would."""
    from hexmesh.study import manifest
    from hexmesh.study import openfoam as of
    now = {"hexmesh": "aaaaaaa", "gmsh": "4.13.1", "python": "3.12.0"}
    monkeypatch.setattr(manifest, "versions", lambda: dict(now))
    monkeypatch.setattr(of, "openfoam_version", lambda: "v2406")
    return now


def test_a_level_is_stamped_with_the_code_its_run_started_on(tmp_path, head):
    """A commit and an edit made while a level runs don't stamp it (task 0184)."""
    store = stored.Store(tmp_path / "results.json", "demo")

    def run():
        head["hexmesh"] = "bbbbbbb+local"
        return {"x": 1.0}

    row = stored.run_level(store, "a", run, None)
    assert row["environment"]["hexmesh"] == "aaaaaaa"
    assert row["environment"]["openfoam"] == "v2406"
    level, = stored.load(tmp_path / "results.json")["levels"]
    assert level["environment"] == row["environment"]
    assert stored.environment()["hexmesh"] == "bbbbbbb+local"   # a stamp of now is now's


def test_fenicsx_levels_are_stamped_with_the_start_too(tmp_path, head):
    fx = _load("fenicsx_run", "validation/exports/fenicsx/run.py")
    store = stored.Store(tmp_path / "results.json", "fenicsx_second_order")
    head["hexmesh"] = "bbbbbbb"
    env = fx._environment(store)
    assert env["hexmesh"] == "aaaaaaa" and env["fenicsx"] == fx.IMAGE and env["date"]


def test_a_failed_level_keeps_its_case(tmp_path, capsys):
    store = stored.Store(tmp_path / "results.json", "demo")
    case = _case(tmp_path / "work", "a")

    def boom():
        raise RuntimeError("solver diverged")

    with pytest.raises(RuntimeError):
        stored.run_level(store, "a", boom, case)
    assert (case / "0/U").exists()
    assert "kept in" in capsys.readouterr().out
    assert stored.load(tmp_path / "results.json") is None      # nothing stored


def test_each_level_records_its_own_wall_time(tmp_path, monkeypatch):
    """Task 0185: wall_s from each level's start; a reused level doesn't
    count toward the next; cores as the driver states them."""
    monkeypatch.setattr(stored, "environment", lambda start=None: ENV)
    # the store's start; per run_level: begin, the put, the put's end (the next start)
    clock = iter([100.0, 103.0, 110.0, 111.0, 117.0, 130.0, 131.0, 151.0, 152.0])
    monkeypatch.setattr(stored.time, "monotonic", lambda: next(clock))
    store = stored.Store(tmp_path / "results.json", "demo")
    a = stored.run_level(store, "a", lambda: {"x": 1.0}, None, cores=4)       # 103 → 110
    b = stored.run_level(store, "b", lambda: {"x": 2.0, "n_proc": 2}, None)   # 117 → 130
    assert a["wall_s"] == 7.0 and a["cores"] == 4
    assert b["wall_s"] == 13.0 and b["cores"] == 2
    c = store.put("c", {"x": 3.0})                                   # 131 (b's end) → 151
    assert c["wall_s"] == 20.0 and "cores" not in c
    on_disk = {lv["name"]: lv["wall_s"] for lv in stored.load(tmp_path / "results.json")["levels"]}
    assert on_disk == {"a": 7.0, "b": 13.0, "c": 20.0}


def test_a_supplied_wall_time_survives_and_rounded_levels_get_none(tmp_path, monkeypatch):
    monkeypatch.setattr(stored, "environment", lambda start=None: ENV)
    store = stored.Store(tmp_path / "results.json", "demo")
    assert store.put("a", {"x": 1.0, "wall_s": 13560.0})["wall_s"] == 13560.0   # resumed
    v = store.put("v", {"x": 1.0}, wall_s=42.0, cores=16)           # a volunteer's
    assert v["wall_s"] == 42.0 and v["cores"] == 16
    r = store.put("r", {"x": 0.3}, precision=stored.ROUNDED, env=ENV)
    assert "wall_s" not in r and "cores" not in r


def test_a_level_without_timing_still_loads(tmp_path):
    """Version 1 stays: older levels carry no wall_s, cores or solve_s."""
    import jsonschema
    path = tmp_path / "results.json"
    stored.write(path, {"format": stored.FORMAT, "version": 1, "case": "demo",
                        "levels": [{"name": "a", "precision": "full", "environment": ENV,
                                    "x": 1.0}], "extra": {}})
    data = stored.load(path)
    jsonschema.validate(data, json.loads((ROOT / "validation/results.schema.json")
                                         .read_text(encoding="utf-8")))
    assert stored.Store(path, "demo").level("a")["x"] == 1.0


def test_clock_s_sums_each_logs_last_clock_time():
    log1 = "Time = 1\nExecutionTime = 1.2 s  ClockTime = 2 s\nTime = 2\nClockTime = 5 s\n"
    log2 = "ExecutionTime = 3 s  ClockTime = 7 s\n"
    assert stored.clock_s(log1, log2) == 12.0
    assert stored.clock_s("no clock here") is None


def test_write_is_deterministic_and_capped(tmp_path):
    path = tmp_path / "r.json"
    data = {"case": "demo", "levels": [{"name": "a", "b": float("nan"), "a": 2}], "extra": {}}
    stored.write(path, data)
    first = path.read_bytes()
    stored.write(path, json.loads(first))
    assert path.read_bytes() == first
    assert b'"b": "nan"' in first and first.index(b'"a": 2') < first.index(b'"b"')
    with pytest.raises(ValueError, match="cap"):
        stored.write(path, {**data, "extra": {"big": "x" * stored.MAX_BYTES}})
    assert path.read_bytes() == first                          # the old file stands
    with pytest.raises(ValueError, match="results of 'demo'"):
        stored.Store(path, "other")


# --- graphs (task 0099) ---------------------------------------------------------

EXTRA_GRAPHS = ("rect_duct/img/layouts.png", "stenosis/img/centreline.png",
                "stenosis_pulsatile/img/periodic.png", "heated_rod/img/series.png")


@pytest.fixture(scope="module")
def plots():
    pytest.importorskip("matplotlib")
    pytest.importorskip("PIL")
    return _load("plots", "validation/tools/plots.py")


def _graphs():
    return [where.path(c) / "figure.png" for c in recheck.CASES] + \
        [ROOT / "validation" / g for g in EXTRA_GRAPHS]


def _case_dir(png: Path) -> Path:
    """The case directory holding *png*: ``validation/<case>`` or
    ``validation/exports/<consumer>``."""
    parts = png.relative_to(ROOT / "validation").parts
    return ROOT / "validation" / Path(*parts[:2 if parts[0] == "exports" else 1])


def test_plots_cover_every_case(plots):
    assert set(plots.CASES) == set(recheck.CASES)


@pytest.mark.parametrize("png", _graphs(), ids=lambda p: str(p.relative_to(ROOT / "validation")))
def test_every_graph_is_current_small_and_embedded(plots, png):
    assert png.exists(), f"{png.relative_to(ROOT)} missing: python3 -m validation.tools.plots"
    assert plots.stale(png) is None, plots.stale(png)
    assert png.stat().st_size < 250_000
    chunks = plots.text_chunks(png)
    assert set(chunks) == {plots.SHA_KEY, plots.SOURCES_KEY}     # no software or time
    case = _case_dir(png)
    results = (case / "RESULTS.md").read_text(encoding="utf-8")
    block = results[results.index(plots.GRAPHS_START):results.index(plots.GRAPHS_END)]
    assert png.relative_to(case).as_posix() in block


def test_a_changed_results_json_makes_its_graph_stale(plots, tmp_path, monkeypatch):
    case = tmp_path / "validation" / "poiseuille"
    (case).mkdir(parents=True)
    raw = (ROOT / "validation/poiseuille/results.json").read_bytes()
    (case / "results.json").write_bytes(raw)
    png = case / "figure.png"
    png.write_bytes((ROOT / "validation/poiseuille/figure.png").read_bytes())
    monkeypatch.setattr(plots, "ROOT", tmp_path)
    assert plots.stale(png) is None
    (case / "results.json").write_bytes(raw.replace(b'"coarse"', b'"coarse2"', 1))
    why = plots.stale(png)
    assert why and "python3 -m validation.tools.plots poiseuille" in why


def test_graphs_are_deterministic(plots, tmp_path):
    data = json.loads((ROOT / "validation/poiseuille/results.json").read_text(encoding="utf-8"))
    first = plots.poiseuille(data, tmp_path / "a")[0].read_bytes()
    assert plots.poiseuille(data, tmp_path / "b")[0].read_bytes() == first


# --- gmshToFoam's orientation test (task 0108) ---------------------------------

def unguarded_conversions(src: str) -> list[str]:
    """Each place in a driver's source that converts with gmshToFoam's
    orientation test left on unconditionally: a ``convert(…)`` call without
    ``keep_orientation=``, or a ``gmshToFoam`` command string without a
    ``{keep}`` flag after it."""
    bad = []
    for node in ast.walk(ast.parse(src)):
        if not isinstance(node, ast.Call):
            continue
        f = node.func
        name = f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", "")
        if name == "convert" and "keep_orientation" not in [k.arg for k in node.keywords]:
            bad.append(f"line {node.lineno}: convert() without keep_orientation")
        for a in node.args[:1]:
            text = ast.get_source_segment(src, a) or ""
            if "gmshToFoam" in text and "gmshToFoam{keep}" not in text:
                bad.append(f"line {node.lineno}: {text}")
    return bad


@pytest.mark.parametrize("driver", sorted(p.parent.name for p in
                                          (ROOT / "validation").glob("*/run.py")))
def test_every_driver_converts_with_keep_orientation(driver):
    src = (ROOT / "validation" / driver / "run.py").read_text(encoding="utf-8")
    assert unguarded_conversions(src) == []


def test_planted_unguarded_conversions():
    src = ('of.convert(case, msh)\n'
           'of.convert(case, msh, keep_orientation=sj > 0)\n'
           'foam(f"gmshToFoam {msh.name}", case, "log")\n'
           'foam(f"gmshToFoam{keep} {msh.name}", case, "log")\n')
    assert unguarded_conversions(src) == [
        "line 1: convert() without keep_orientation",
        'line 3: f"gmshToFoam {msh.name}"']


def test_every_case_says_how_it_converts():
    for c in sorted((ROOT / "validation").glob("*/case.json")):
        toolchain = json.loads(c.read_text(encoding="utf-8"))["tags"]["toolchain"]
        if "openfoam" in toolchain:                     # FEniCSx reads the .msh (task 0077)
            assert "-keepOrientation" in toolchain["conversion"], c.parent.name


# --- the drivers' command lines are documented (task 0144) ----------------------

_CLI_FILES = sorted([*ROOT.glob("validation/*/run.py"), *ROOT.glob("validation/tools/*.py"),
                     ROOT / "validation" / "volunteer.py"])


@pytest.mark.parametrize("path", _CLI_FILES, ids=lambda p: str(p.relative_to(ROOT)))
def test_every_command_line_option_has_help(path):
    import ast
    missing = [n.lineno for n in ast.walk(ast.parse(path.read_text(encoding="utf-8")))
               if isinstance(n, ast.Call) and getattr(n.func, "attr", "") == "add_argument"
               and not any(k.arg == "help" for k in n.keywords)]
    assert not missing, f"{path.relative_to(ROOT)}: add_argument without help= at lines {missing}"


@pytest.mark.parametrize("path", sorted(ROOT.glob("validation/*/run.py")),
                         ids=lambda p: p.parent.name)
def test_every_openfoam_driver_takes_the_shared_runner_option(path):
    text = path.read_text(encoding="utf-8")
    if "hexmesh.study" not in text or "openfoam" not in text or "fenicsx" in path.parent.name:
        pytest.skip("no OpenFOAM")
    assert "stored.add_openfoam_argument(" in text, \
        "use validation/tools/results.py's add_openfoam_argument (HEXMESH_OPENFOAM honoured)"
    assert "set_runner(args.openfoam)" in text


def test_hexmesh_openfoam_sets_the_runner_default(monkeypatch):
    import argparse
    results = _load("results_cli", "validation/tools/results.py")
    monkeypatch.delenv("HEXMESH_OPENFOAM", raising=False)
    ap = argparse.ArgumentParser()
    results.add_openfoam_argument(ap, "native")
    assert ap.parse_args([]).openfoam == "native"
    monkeypatch.setenv("HEXMESH_OPENFOAM", "path")
    ap = argparse.ArgumentParser()
    results.add_openfoam_argument(ap, "native")
    assert ap.parse_args([]).openfoam == "path"
    assert ap.parse_args(["--openfoam", "docker:x"]).openfoam == "docker:x"
