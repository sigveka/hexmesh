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
The gallery in step with the cases (task 0191): the validation cases and
export checks the gallery pages and README.md name, with their statuses,
and the landing page's counts, match ``validation/*/case.json`` and
``validation/exports/*/case.json``.  No meshing, no renders: the pages are
parsed.  Only these facts are compared, not whole pages: a planned task's
status line or a rerun's date moves the pages too, and the design session
changes those often.

When this fails, run ``python3 docs/gallery/build.py --markdown-only``
(and ``--validation <case>`` for a new case's mesh images).
"""

import importlib.util
import re
from collections import Counter
from pathlib import Path

import pytest

pytest.importorskip("jsonschema")

ROOT = Path(__file__).resolve().parents[2]
FIX = "run python3 docs/gallery/build.py --markdown-only"


@pytest.fixture(scope="module")
def build():
    spec = importlib.util.spec_from_file_location("gallery_build", ROOT / "docs/gallery/build.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def truth(build):
    """{"cases": title → status, "checks": title → status}, from case.json."""
    return {"cases": {build.case_meta(c)["title"]: build.case_meta(c)["status"]
                      for c in build.case_dirs()},
            "checks": {build.case_meta(c)["title"]: build.case_meta(c)["status"]
                       for c in build.export_dirs()}}


def page_facts(validation: str) -> dict:
    """The Validation page's cases (heading, then **Status:**) and export
    checks (the table's rows), title → status."""
    # "**Status:** ✅ accepted." (task 0235: the README's marks, no task number)
    # the cases come before the export checks, whose entries have a
    # **Status:** line too (task 0244)
    head = validation.split("\n## Export checks\n")[0]
    cases = dict(re.findall(r"^### (.+)\n\n\*\*Status:\*\* \S+ ([a-z ]+?)\.", head, re.M))
    checks = dict(re.findall(r"^\| \[(.+?)\]\(\S+/README\.md\) \|.*\| \S+ (\w+) \|$",
                             validation, re.M))
    return {"cases": cases, "checks": checks}


def landing_facts(landing: str) -> dict:
    """The landing page's counts: cases, export checks, and each by status."""
    total = re.search(r"\*\* (\d+) cases solved.*?(?:and (\d+) export checks?|\.$)", landing, re.M)
    statuses = re.search(r"^Cases by status: (.+?)\.  (?:Export checks: (.+?)\.  )?", landing, re.M)

    def counted(text):
        return {s: int(n) for n, s in re.findall(r"(\d+) ([a-z][a-z ]*?)(?:,|$)", text or "")}

    return {"cases": int(total.group(1)), "checks": int(total.group(2) or 0),
            "case_status": counted(statuses.group(1)),
            "check_status": counted(statuses.group(2))}


def readme_facts(readme: str) -> dict:
    """README.md's validation block: each case's and check's row, title →
    status (the planned row left out)."""
    block = readme.split("<!-- readme:validation:start -->")[1].split("<!-- readme:validation:end -->")[0]
    rows = re.findall(r"^\| (.+?) \|.*\| \S+ ([a-z ]+) \|$", block, re.M)
    return {t: s for t, s in rows if s != "planned"}


def differ(shown: dict, true: dict) -> str:
    """What *shown* lacks, adds, or states otherwise than *true*."""
    parts = [f"missing {sorted(true.keys() - shown.keys())}" if true.keys() - shown.keys() else "",
             f"not a case {sorted(shown.keys() - true.keys())}" if shown.keys() - true.keys() else "",
             *(f"{t!r} shown {shown[t]}, is {true[t]}" for t in sorted(shown.keys() & true.keys())
               if shown[t] != true[t])]
    return "; ".join(p for p in parts if p)


def stale(build, truth, landing: str, validation: str, readme: str) -> list[str]:
    """What the pages say that case.json doesn't."""
    out = []
    page = page_facts(validation)
    for kind in ("cases", "checks"):
        if page[kind] != truth[kind]:
            out.append(f"VALIDATION.md {kind}: {differ(page[kind], truth[kind])}")
    want = {"cases": len(truth["cases"]), "checks": len(truth["checks"]),
            "case_status": dict(Counter(truth["cases"].values())),
            "check_status": dict(Counter(truth["checks"].values()))}
    got = landing_facts(landing)
    out += [f"GALLERY.md {k}: {got[k]} != {want[k]}" for k in want if got[k] != want[k]]
    rows = readme_facts(readme)
    every = {**truth["cases"], **truth["checks"]}
    if rows != every:
        out.append(f"README.md validation rows: {differ(rows, every)}")
    return out


def test_the_parsers_see_every_case(build, truth):
    """On generated text, so a parser that matches nothing can't pass."""
    pages = build.markdown_pages(*build.saved_metrics())
    assert page_facts(pages[build.VALIDATION]) == truth
    assert landing_facts(pages[build.GALLERY])["cases"] == len(truth["cases"]) >= 14
    assert len(readme_facts(build.readme_block(build.README.read_text(encoding="utf-8"),
                                               "validation", build.readme_validation_md()))
               ) == len(truth["cases"]) + len(truth["checks"])


def test_the_gallery_matches_the_cases(build, truth):
    problems = stale(build, truth, build.GALLERY.read_text(encoding="utf-8"),
                     build.VALIDATION.read_text(encoding="utf-8"),
                     build.README.read_text(encoding="utf-8"))
    assert not problems, f"{FIX}:\n" + "\n".join(problems)


def test_a_stale_page_fails(build, truth):
    """The landing page before task 0191 counted 13 cases."""
    landing = build.GALLERY.read_text(encoding="utf-8")
    old = landing.replace(f"{len(truth['cases'])} cases solved", "13 cases solved")
    assert old != landing
    problems = stale(build, truth, old, build.VALIDATION.read_text(encoding="utf-8"),
                     build.README.read_text(encoding="utf-8"))
    assert problems and problems[0].startswith("GALLERY.md cases: 13")


# --- task 0244: what each case found, its flow, alt text, the code, the footer


def test_every_validation_entry_states_its_headline(build):
    """A **Result:** line under each case's and check's status, equal to its
    case.json ``headline`` (the README's *Result* column), so they can't differ."""
    page = build.VALIDATION.read_text(encoding="utf-8")
    for c in [*build.case_dirs(), *build.export_dirs()]:
        m = build.case_meta(c)
        entry = page.split(f"\n### {m['title']}\n", 1)[1].split("\n### ", 1)[0]
        assert f"\n**Result:** {m['headline']}\n" in entry, c


def test_every_image_on_the_validation_page_has_alt_text(build):
    page = build.VALIDATION.read_text(encoding="utf-8")
    imgs = re.findall(r"<img\b[^>]*>", page)
    assert len(imgs) > 30
    assert [i for i in imgs if not re.search(r'\balt="[^"]+"', i)] == []


def test_a_case_with_a_flow_picture_shows_it_first(build):
    page = build.VALIDATION.read_text(encoding="utf-8")
    flows = sorted(p for c in build.case_dirs()
                   for p in (build.ROOT / "validation" / c / "img").glob("flow_*.png")
                   if not p.stem.endswith("-dark"))
    assert len(flows) >= 5
    for f in flows:
        case = f.parent.parent.name
        entry = page.split(f"\n### {build.case_meta(case)['title']}\n", 1)[1].split("\n### ", 1)[0]
        imgs = re.findall(r'<img src="[^"]*/([^/"]+)"', entry)
        assert imgs and imgs[0] == f.name, (case, imgs)
        assert f"*{build.flow_caption(f.name)}.*" in entry


def test_every_example_links_its_source_and_the_file_exists(build):
    from hexmesh.examples import ALL
    pages = build.FEATURES.read_text(encoding="utf-8") + build.APPLICATIONS.read_text(encoding="utf-8")
    links = re.findall(r"^Source: \[([^\]]+)\]\((\S+)\)\.$", pages, re.M)
    assert sorted(p for p, _ in links) == sorted(build.source_path(q) for q in ALL)
    for path, url in links:
        assert url == build.SOURCE_URL + path and (build.ROOT / path).is_file(), path


def test_no_generated_page_says_uncommitted_changes(build):
    for page in build.markdown_pages(*build.saved_metrics()):
        assert "uncommitted changes" not in page.read_text(encoding="utf-8"), page.name
    assert "uncommitted changes" not in build.README.read_text(encoding="utf-8")


def test_a_dirty_tree_is_refused_without_allow_dirty(build, monkeypatch):
    monkeypatch.setattr(build, "_git", lambda *a: " M hexmesh/x.py" if a[0] == "status" else "abc")
    with pytest.raises(SystemExit, match="uncommitted changes in hexmesh.*--allow-dirty"):
        build.refuse_dirty(False)
    build.refuse_dirty(True)                       # a local trial build goes on
    monkeypatch.setattr(build, "_git", lambda *a: "")
    build.refuse_dirty(False)                      # a clean tree goes on
