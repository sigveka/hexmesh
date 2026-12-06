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
User docs are visual first (decision 0070 point 1, task 0225).

On the user-facing pages, a prose paragraph is about 60 words at most,
and each guide chapter shows a figure or a table in its first screen.
Records (decisions, tasks, integrations, RESEARCH) are exempt.

Exceptions are listed below, each with its reason.  An exception that no
longer applies fails the test, so the list only shrinks.
"""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
LIMIT = 60            # words in a prose paragraph
SCREEN = 25           # lines: a chapter's first screen

PAGES = ["README.md", "docs/WHY.md", "docs/GUIDE.md", "docs/GALLERY.md",
         "validation/README.md", "CONTRIBUTING.md",
         *sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / "docs" / "guide").glob("*.md"))]
FIRST_SCREEN_ONLY = {"CONTRIBUTING.md"}     # the rest of it is for contributors at work

# (page, the paragraph's first five words): reason
LONG = {
    ('README.md', '**One density per network.** `n_arc`'): "today's, to be cut in task 0225 step 7",
    ('README.md', 'hexmesh can be driven by'): "today's, to be cut in task 0225 step 7",
    ('README.md', '**You get** the `hexmesh` package:'): "today's, to be cut in task 0225 step 7",
    ('README.md', 'The validation cases, and the'): "today's, to be cut in task 0225 step 7",
    ('README.md', '**Windows:** - Write `py -m'): "today's, to be cut in task 0225 step 7",
    ('README.md', "That licence covers hexmesh's own"): "today's, to be cut in task 0225 step 7",
    ('docs/WHY.md', 'hexmesh is for **networks of'): "today's, to be cut in task 0225 step 7",
    ('validation/README.md', 'Each case meshes a flow'): "today's, to be cut in task 0225 step 7",
    ('validation/README.md', '**You need a clone of'): "today's, to be cut in task 0225 step 7",
    ('validation/README.md', "Each case's verdict, how many"): "today's, to be cut in task 0225 step 7",
    ('validation/README.md', '`problem.json` states the problem in'): "today's, to be cut in task 0225 step 7",
    ('validation/README.md', 'The gates compare your values'): "today's, to be cut in task 0225 step 7",
    ('validation/README.md', 'Shared code is loaded by'): "today's, to be cut in task 0225 step 7",
    ('CONTRIBUTING.md', 'Thank you for looking. hexmesh'): "today's, to be cut in task 0225 step 7",
    ('docs/guide/cli.md', 'Each prints Markdown: tables and'): "today's, to be cut in task 0225 step 7",
    ('docs/guide/first-simulation.md', '**What a converged run looks'): "today's, to be cut in task 0225 step 7",
    ('docs/guide/first-simulation.md', 'A mesh with walls and'): "today's, to be cut in task 0225 step 7",
    ('docs/guide/networks.md', '**Equal tees.** A `Tee` whose'): "today's, to be cut in task 0225 step 7",
    ('docs/guide/pcf-without-code.md', 'Each entry: - `nominal`: the'): "today's, to be cut in task 0225 step 7",
    ('docs/guide/plant-data.md', '`to_assembly` maps the PCF components'): "today's, to be cut in task 0225 step 7",
    ('docs/guide/plant-data.md', '**Branched files** are read as'): "today's, to be cut in task 0225 step 7",
    ('docs/guide/plant-data.md', '**Equal tees** are a `Tee`'): "today's, to be cut in task 0225 step 7",
    ('docs/guide/plant-data.md', '**What it does.** - Ends'): "today's, to be cut in task 0225 step 7",
    ('docs/guide/plant-data.md', "**What it doesn't do.** -"): "today's, to be cut in task 0225 step 7",
    ('docs/guide/plant-data.md', '**The default:** 0.11" (2.79 mm,'): "today's, to be cut in task 0225 step 7",
    ('docs/guide/plant-data.md', '**Why it is per reader.**'): "today's, to be cut in task 0225 step 7",
    ('docs/guide/sections.md', "Don't work in a unit"): "today's, to be cut in task 0225 step 7",
    ('docs/guide/sections.md', "`n_arc` and each layer's `n_radial`"): "today's, to be cut in task 0225 step 7",
    ('docs/guide/sections.md', 'The ratio is always the'): "today's, to be cut in task 0225 step 7",
    ('docs/guide/sections.md', 'The branch run blends the'): "today's, to be cut in task 0225 step 7",
    ('docs/guide/sections.md', 'Accuracy comes from placing nodes'): "today's, to be cut in task 0225 step 7",
    ('docs/guide/sections.md', "**What hexmesh changes in gmsh's"): "today's, to be cut in task 0225 step 7",
    ('docs/guide/solvers.md', 'Each material becomes a cellZone,'): "today's, to be cut in task 0225 step 7",
    ('docs/guide/solvers.md', '**Buoyant and CHT solvers need'): "today's, to be cut in task 0225 step 7",
    ('docs/guide/solvers.md', "**Fixed-value walls that aren't square"): "today's, to be cut in task 0225 step 7",
    ('docs/guide/solvers.md', 'These formats are **experimental**. Each'): "today's, to be cut in task 0225 step 7",
    ('docs/guide/what-to-watch.md', '**Wall functions and `refined(k)`.** *Symptom:*'): "today's, to be cut in task 0225 step 7",
    ('docs/guide/what-to-watch.md', '**Keep the wall cell out'): "today's, to be cut in task 0225 step 7",
    ('docs/guide/what-to-watch.md', '**A steady solver that stalls'): "today's, to be cut in task 0225 step 7",
    ('docs/guide/what-to-watch.md', '**Different steady algorithms, different answers'): "today's, to be cut in task 0225 step 7",
    ('docs/guide/what-to-watch.md', '**About order 1 next to'): "today's, to be cut in task 0225 step 7",
    ('docs/guide/what-to-watch.md', '**A decomposed periodic precursor that'): "today's, to be cut in task 0225 step 7",
}

# chapter: reason
NO_FIGURE = {
    'docs/guide/cli.md': "today's, to get one in task 0225 step 6",
    'docs/guide/first-simulation.md': "today's, to get one in task 0225 step 6",
    'docs/guide/glossary.md': "today's, to get one in task 0225 step 6",
    'docs/guide/limitations.md': "today's, to get one in task 0225 step 6",
    'docs/guide/pcf-without-code.md': "today's, to get one in task 0225 step 6",
    'docs/guide/plant-data.md': "today's, to get one in task 0225 step 6",
    'docs/guide/studies.md': "today's, to get one in task 0225 step 6",
    'docs/guide/what-to-watch.md': "today's, to get one in task 0225 step 6",
}

_NOT_PROSE = re.compile(r"^(#|\||[-*+] |\d+\. |>|<|!\[|---|\*\*\*|```|~~~|\s)")


def text_of(page: str) -> str:
    text = (ROOT / page).read_text(encoding="utf-8")
    if page in FIRST_SCREEN_ONLY:
        text = "\n".join(text.split("\n")[:SCREEN])
    return text


def paragraphs(text: str) -> list[tuple[int, str]]:
    """(line, text) of each prose paragraph: not a heading, list, table,
    quote, fence, picture, HTML or indented block."""
    out, fence, block, start = [], None, [], 0
    lines = text.split("\n")
    for i, line in enumerate([*lines, ""]):
        m = re.match(r"^\s*(`{3,}|~{3,})", line)
        if fence:
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence):
                fence = None
            continue
        if m:
            fence = m.group(1)
        if not line.strip() or m:
            if block and not _NOT_PROSE.match(block[0]):
                out.append((start + 1, " ".join(block)))
            block = []
            continue
        if not block:
            start = i
        block.append(line)
    return out


def words(paragraph: str) -> list[str]:
    paragraph = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", paragraph)   # a link counts as its text
    paragraph = re.sub(r"<[^>]+>", " ", paragraph)
    return paragraph.split()


def key(paragraph: str) -> str:
    return " ".join(words(paragraph)[:5])


def long_paragraphs(page: str) -> list[tuple[int, str, int]]:
    return [(line, key(p), len(words(p))) for line, p in paragraphs(text_of(page))
            if len(words(p)) > LIMIT]


def opens_with_a_figure(page: str) -> bool:
    head = text_of(page).split("\n")[:SCREEN]
    return any(line.startswith(("|", "![")) or line.strip().startswith(("```mermaid", "<img", "<picture"))
               for line in head)


CHAPTERS = [p for p in PAGES if p.startswith("docs/guide/")]


@pytest.mark.parametrize("page", PAGES)
def test_paragraphs_are_short(page):
    over = [f"line {n}: {w} words ({k!r})" for n, k, w in long_paragraphs(page) if (page, k) not in LONG]
    assert not over, f"over {LIMIT} words: make a list, a table or two paragraphs:\n" + "\n".join(over)


@pytest.mark.parametrize("page", CHAPTERS)
def test_a_chapter_opens_with_a_figure_or_table(page):
    assert opens_with_a_figure(page) or page in NO_FIGURE, \
        f"no figure or table in the first {SCREEN} lines"


def test_every_exception_still_applies():
    stale = [f"{p}: {k!r}" for p, k in LONG if k not in {k2 for _, k2, _ in long_paragraphs(p)}]
    stale += [p for p in NO_FIGURE if opens_with_a_figure(p)]
    assert not stale, "remove these exceptions:\n" + "\n".join(stale)


def test_every_exception_has_a_reason():
    assert all(r.strip() for r in [*LONG.values(), *NO_FIGURE.values()])


def test_the_rule_counts_what_a_reader_sees():
    text = "Intro [a link](x.md \"t\") here.\n\n- a list\n\n| a | table |\n\n```\ncode\n```\n\nLast one."
    assert [(n, " ".join(words(p))) for n, p in paragraphs(text)] == [(1, "Intro a link here."), (11, "Last one.")]


def test_concepts_eight_times_table_is_the_tees_count():
    # task 0225 step 4: the table's numbers are the README tee's refined(k).cell_count()
    from hexmesh import Assembly, Bend, PipeSpec, Straight, Tee
    pipe = (PipeSpec(n_arc=6).core("fluid", radius=0.1, n_radial=5, first_cell=0.01)
            .shell("steel", dR=0.008, n_radial=2).shell("insulation", dR=0.04, n_radial=3))
    asm = Assembly(pipe, direction=[1, 0, 0], up=[0, 0, 1])
    asm.add(Straight(0.5, n_layers=8))
    main, branch = asm.add(Tee(branch_length=0.3, branch_radius=0.06))
    asm.add(main, Straight(0.5, n_layers=8), names=["main_end"])
    bend = asm.add(branch, Bend(radius=0.3, angle=90, n_layers=10))
    asm.add(bend, Straight(0.3, n_layers=6), names=["branch_end"])
    text = (ROOT / "docs" / "guide" / "concepts.md").read_text(encoding="utf-8")
    rows = re.findall(r"^\| (\d) \| ([\d ]+) \| (\d+) \|$", text, re.M)
    assert [int(k) for k, _, _ in rows] == [1, 2, 3, 4]
    for k, cells, times in rows:
        assert int(cells.replace(" ", "")) == asm.refined(int(k)).cell_count()
        assert int(times) == int(k) ** 3
    assert f"| {asm.cell_count():,} |".replace(",", " ") in text     # What you get
