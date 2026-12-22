"""validation/tools/sheet.py: each case's sheet, from data (task 0199)."""
from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("sheet", ROOT / "validation/tools/sheet.py")
sheet = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sheet)
CASES = [c for c in sheet._load("rc", "validation/tools/recheck.py").CASES
         if "exports" not in sheet.where.rel(c, ROOT)]


def test_every_glossary_entry_has_an_anchor_and_a_sentence():
    gl = sheet.glossary()
    assert {"Gate", "Miss", "V1–V4", "GCI", "Observed order", "Export check"} <= set(gl)
    text = (ROOT / "validation/GLOSSARY.md").read_text(encoding="utf-8")
    for heading, (anchor, first) in gl.items():
        assert f"](#{anchor})" in text, heading            # the contents list links it
        assert 10 < len(first) < 200 and '"' not in first, heading


def test_a_term_is_a_link_with_its_explanation_as_title():
    gl = sheet.glossary()
    assert sheet.term("gates", "Gate", gl) == (
        '[gates](../GLOSSARY.md#gate "A pass/fail limit on a result, written down before '
        'any run.")')


def test_a_bibtex_key_reads_as_its_authors_and_year():
    bib = sheet.bibliography()
    assert sheet.cite("stigler_and_klas_etal_2014", bib) == (
        "[Štigler, Klas & Šperka (2014)](https://doi.org/10.1051/epjconf/20146702110)")


@pytest.mark.parametrize("case", CASES)
def test_every_case_has_its_question_and_conditions(case):
    meta = json.loads((sheet.where.path(case, ROOT) / "case.json").read_text(encoding="utf-8"))
    assert meta["question"].endswith("?") and meta["conditions"]


@pytest.mark.parametrize("case", CASES)
def test_every_case_readme_holds_its_current_sheet(case):
    """The sheet in the README is what the generator writes now: regenerate
    with ``python3 -m validation.tools.sheet <case>``."""
    text = (sheet.where.path(case, ROOT) / "README.md").read_text(encoding="utf-8")
    assert sheet.START in text, f"no sheet in {case}'s README"
    got = text[text.index(sheet.START):text.index(sheet.END) + len(sheet.END)]
    assert got == sheet.markdown(sheet.content(case)), \
        f"{case}'s sheet is stale: python3 -m validation.tools.sheet {case}"


@pytest.mark.parametrize("case", CASES)
def test_the_sheet_links_only_what_exists(case):
    here = sheet.where.path(case, ROOT)
    md = sheet.markdown(sheet.content(case))
    gl = {a for a, _ in sheet.glossary().values()}
    for target in re.findall(r'\]\(([^)\s"]+)', md) + re.findall(r'src="([^"]+)"', md):
        if target.startswith("https://"):
            continue
        path, _, anchor = target.partition("#")
        assert (here / path).exists(), (case, target)
        if path.endswith("GLOSSARY.md") and anchor:
            assert anchor in gl, (case, anchor)


@pytest.mark.parametrize("gate, value, want", [
    ("within 0.1 % of exact", "-0.007%", 0.07),
    ("within 1% of 50000 (decision 0063)", "49679 (-0.64%)", 0.64),
    ("within 0.030 of 0.500", "0.605", 3.5),           # the tee's miss: 3.5 bands out
    ("|e| <= 0.05 (task 0049)", "+0.0055", 0.11),
    ("< 1 %", "-0.258%", 0.258),
    ("≥ 1.5", "1.91", 1.5 / 1.91),
    ("near 2 (± 0.2)", "1.93", 0.35),
    ("converging", "", None),
    ("present, as in the DNS", "5 of 5 present", None),
])
def test_a_gate_margin_is_the_share_of_its_band_used(gate, value, want):
    got = sheet.used(gate, value)
    assert got == (None if want is None else pytest.approx(want))


def test_the_bar_fills_with_the_share_used_and_says_a_miss():
    assert sheet.bar(0.0) == "▱" * 10 + " 0%"
    assert sheet.bar(0.64) == "▰" * 6 + "▱" * 4 + " 64%"
    assert sheet.bar(3.5) == "▰" * 10 + " 3.5× the band"
    assert sheet.bar(None) == "—"


def test_the_scorecard_lists_every_case_and_its_current_state():
    """validation/README.md holds the current scorecard: regenerate with
    ``python3 -m validation.tools.sheet``."""
    card = sheet.scorecard()
    for case in sheet._load("rc", "validation/tools/recheck.py").CASES:
        assert f"[{case}](" in card, case
    text = (ROOT / "validation/README.md").read_text(encoding="utf-8")
    assert card in text, "stale scorecard: python3 -m validation.tools.sheet"


_pspec = importlib.util.spec_from_file_location("plots", ROOT / "validation/tools/plots.py")
plots = importlib.util.module_from_spec(_pspec)
_pspec.loader.exec_module(plots)


@pytest.mark.parametrize("case", CASES)
def test_the_gates_chart_is_there_current_and_small(case):
    """Every case with a numeric gate has ``gates.svg``, drawn from its
    current results (``python3 -m validation.tools.plots <case>``)."""
    svg = sheet.where.path(case, ROOT) / plots.GATES_SVG
    numeric = any(sheet.used(g["limit"], g["value"]) is not None
                  for g in sheet.content(case)["gates"])
    assert svg.exists() == numeric, case
    if numeric:
        assert plots.svg_stale(svg, case) is None
        assert svg.stat().st_size < 100_000


def test_the_bend_has_a_current_history_chart():
    svg = ROOT / "validation/turbulent_bend" / plots.HISTORY_SVG
    assert plots.svg_stale(svg, "turbulent_bend") is None and svg.stat().st_size < 150_000
    assert plots.history_chart("stenosis") is None              # no history stored


_kspec = importlib.util.spec_from_file_location("sketch", ROOT / "validation/tools/sketch.py")
sketch = importlib.util.module_from_spec(_kspec)
_kspec.loader.exec_module(sketch)


@pytest.mark.parametrize("case", sketch.cases())
def test_the_geometry_sketch_is_current_and_small(case):
    """Drawn from the case's ``mesh.py`` (``python3 -m validation.tools.sketch
    <case>``); a changed mesh.py shows as stale."""
    assert sketch.stale(case) is None
    assert (sheet.where.path(case, ROOT) / sketch.SKETCH).stat().st_size < 60_000


def test_the_schema_holds_the_question_and_conditions():
    """``case.json``'s fields for the sheet (task 0199) are in the schema,
    which refuses a question that isn't a sentence and a condition without
    its place."""
    jsonschema = pytest.importorskip("jsonschema")
    schema = json.loads((ROOT / "validation/case.schema.json").read_text(encoding="utf-8"))
    good = json.loads((ROOT / "validation/poiseuille/case.json").read_text(encoding="utf-8"))
    jsonschema.validate(good, schema)
    for bad in ({"question": "Δp?"},                                   # too short to say anything
                {"question": 42},
                {"conditions": []},
                {"conditions": [{"what": "No slip, a fixed temperature."}]},   # no "where"
                {"conditions": [{"where": "wall", "what": "No slip.", "solver": "x"}]}):
        with pytest.raises(jsonschema.ValidationError):
            jsonschema.validate({**good, **bad}, schema)


#: the flow pictures task 0199 lists as done; the tee's waits for its rerun
FLOW = {"stenosis", "turbulent_bend", "square_bend", "helical_pipe"}


def test_every_flow_picture_is_a_stored_level_and_small():
    found = sorted(p for p in (ROOT / "validation").glob("*/img/flow_*.png")
                   if not p.stem.endswith("-dark"))                 # twins: below (task 0240)
    assert {p.parents[1].name for p in found} >= FLOW
    for png in found:
        case = png.parents[1]
        level = png.stem.removeprefix("flow_")
        names = {lv["name"] for lv in json.loads((case / "results.json")
                                                 .read_text(encoding="utf-8"))["levels"]}
        assert level in names, f"{png.relative_to(ROOT)}: no stored level {level!r}"
        assert png.stat().st_size < 100_000, f"{png.relative_to(ROOT)}: keep it under 100 kB"
        twin = png.with_name(png.stem + "-dark.png")
        assert twin.is_file() and twin.stat().st_size < 100_000, twin
        assert f"img/{png.name}" in sheet.content(case.name)["flow"], png


# --- task 0245: the run command, the flow first, plain words, the maintainers' page

def _sheet_of(case: str) -> str:
    text = (sheet.where.path(case, ROOT) / "README.md").read_text(encoding="utf-8")
    return text[text.index(sheet.START):text.index(sheet.END)]


@pytest.mark.parametrize("case", CASES)
def test_the_sheet_says_how_to_run_it(case):
    """The command for the level ``run`` picks, or why there is none; then
    the break before the maintainers' notes."""
    s = _sheet_of(case)
    q = sheet.quick(case)
    if q:
        assert f"\npython3 -m validation run {case}   # its quickest level, {q['level']}" in s
        assert f"`py -m validation run {case}`" in s
    else:
        assert "No level runs from `python3 -m validation run` yet" in s
    assert s.rstrip().endswith("how the case is run and checked.")
    assert "\n## For maintainers: how this case runs\n" in s


@pytest.mark.parametrize("case", CASES)
def test_the_flow_picture_comes_before_the_charts(case):
    s = _sheet_of(case)
    imgs = re.findall(r'<img src="([^"]+)"', s)
    flows = [i for i, f in enumerate(imgs) if "/flow_" in f]
    charts = [i for i, f in enumerate(imgs) if f in ("gates.svg", "history.svg", "figure.png")]
    if flows and charts:
        assert max(flows) < min(charts), imgs


@pytest.mark.parametrize("case", CASES)
def test_the_sheet_cites_no_task_or_decision(case):
    """Verdicts, notes and gates in words: a visitor can't read a record number."""
    assert not re.search(r"\b(task|decision)s? 0\d{3}", _sheet_of(case), re.I)


def test_the_scorecard_says_what_each_case_found_in_words():
    card = (ROOT / "validation/README.md").read_text(encoding="utf-8")
    card = card[card.index(sheet.SCORE_START):card.index(sheet.SCORE_END)]
    assert "| Case | Reference | Verdict | Result | Gates met |" in card
    assert "passes only if it meets every gate" in card
    rows = re.findall(r"^\| \[(\w+)\][^|]*\|[^|]*\|[^|]*\| ([^|]*) \|[^|]*\| ([^|]*) \|$",
                      card, re.M)
    assert len(rows) >= 20
    for case, result, tight in rows:
        meta = json.loads((sheet.where.path(case, ROOT) / "case.json").read_text(encoding="utf-8"))
        assert result == sheet._cell(meta.get("headline")), case
        # no internal ids: an ASCII name with an underscore, a level id, a set-up id
        assert not re.search(r"[A-Za-z]_|\bk\d+\b|\bmu\d", tight), (case, tight)


def test_the_maintainers_material_has_its_own_page():
    readme = (ROOT / "validation/README.md").read_text(encoding="utf-8")
    page = (ROOT / "validation/MAINTAINING.md").read_text(encoding="utf-8")
    moved = ["Running a case", "How a case runs", "Run a case in your own solver",
             "Adding a case", "Tools"]
    for h in moved:
        assert f"\n## {h}\n" in page and f"\n## {h}\n" not in readme, h
        assert f'<a id="{sheet.slug(h)}"></a>' in readme, h      # old links still land
    assert "](MAINTAINING.md)" in readme


# --- the cases tables (task 0255) ---------------------------------------------------

def _table(start: str, end: str) -> str:
    text = (ROOT / "validation/README.md").read_text(encoding="utf-8")
    return text[text.index(start):text.index(end) + len(end)]


def test_the_cases_tables_are_current():
    """Both tables are generated: ``python3 -m validation.tools.sheet``."""
    val, exp = sheet.cases_tables()
    assert _table(sheet.CASES_START, sheet.CASES_END) == val, "stale: python3 -m validation.tools.sheet"
    assert _table(sheet.EXPORTS_START, sheet.EXPORTS_END) == exp, "stale: python3 -m validation.tools.sheet"


def test_every_case_with_a_case_json_is_in_its_table_once():
    val, exp = sheet.cases_tables()
    found = {n: d for n, d in sheet.where.found(ROOT).items() if (d / "case.json").exists()}
    assert len(found) >= 20
    for name, d in found.items():
        table = exp if "exports" in d.relative_to(ROOT).parts else val
        assert len(re.findall(rf"^\| \[{re.escape(name)}\]\(", table, re.M)) == 1, name
        meta = json.loads((d / "case.json").read_text(encoding="utf-8"))
        assert "run_time" in meta, f"{name}: no run_time in case.json"
        if meta.get("kind") != "export":
            assert meta.get("subject"), f"{name}: no subject in case.json"


def test_the_readme_has_no_hand_written_case_row():
    """Outside the generated blocks, *The cases* has no table row."""
    text = (ROOT / "validation/README.md").read_text(encoding="utf-8")
    sec = text.split("\n## The cases\n", 1)[1].split("\n## ", 1)[0]
    for a, b in ((sheet.CASES_START, sheet.CASES_END), (sheet.EXPORTS_START, sheet.EXPORTS_END)):
        sec = sec[:sec.index(a)] + sec[sec.index(b) + len(b):]
    assert not re.search(r"^\|", sec, re.M), sec


def test_a_planted_case_appears_in_the_table(tmp_path):
    """A new case's ``case.json`` is enough: no README edit."""
    meta = json.loads((ROOT / "validation/poiseuille/case.json").read_text(encoding="utf-8"))
    meta.update(subject="a planted case", run_time={"quick": {"time": "9 s", "upper_bound": True},
                                                  "everything": {"time": "1 h", "note": "`--np 4`"}})
    (tmp_path / "validation" / "planted").mkdir(parents=True)
    (tmp_path / "validation" / "planted" / "case.json").write_text(json.dumps(meta), encoding="utf-8")
    val, _ = sheet.cases_tables(tmp_path)
    assert ("| [planted](planted/README.md) | a planted case | exact (V1) | native "
            "| 9 s* | 1 h (`--np 4`) |") in val


def test_a_time_shows_its_upper_bound_and_note():
    assert sheet.run_time({"time": "45 s", "note": "lowre_550", "upper_bound": True}) == "45 s* (lowre_550)"
    assert sheet.run_time({"time": "5 s"}) == "5 s"
    assert sheet.run_time(None) == "not recorded"


@pytest.mark.parametrize("case", CASES)
def test_the_sheets_quick_time_is_the_tables(case):
    """The sheet's quick time is ``case.json``'s, as the table shows it."""
    q = sheet.quick(case)
    row = re.search(rf"^\| \[{re.escape(case)}\]\(.*\| ([^|]*) \| [^|]* \|$",
                    _table(sheet.CASES_START, sheet.CASES_END), re.M)
    assert row, case
    if q and q["time"]:
        assert q["time"] == row.group(1).replace("`", ""), case
        when = f": about {q['time']}" if not q["for"] else f"; quick, for {q['for']}: {q['time']}"
        assert f"# its quickest level, {q['level']}{when}\n" in _sheet_of(case)
    elif q:
        assert row.group(1) == "not recorded", case
