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

On the user-facing pages, a prose paragraph or a list item is about 60
words at most,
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
         "validation/README.md", "CONTRIBUTING.md", "docs/STABILITY.md",
         *sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / "docs" / "guide").glob("*.md")),
         "API.md",
         *sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / "docs" / "api").glob("*.md"))]
FIRST_SCREEN_ONLY = {"CONTRIBUTING.md"}     # the rest of it is for contributors at work

# (page, the paragraph's first five words): reason
LONG: dict[tuple[str, str], str] = {}

# chapter: reason
NO_FIGURE: dict[str, str] = {}

_LIST = re.compile(r"^\s*([-*+] |\d+\. |\|)")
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
        if block and _LIST.match(line):            # a list or table right after prose
            if not _NOT_PROSE.match(block[0]):
                out.append((start + 1, " ".join(block)))
            block = [line]                           # the rest of the block isn't prose
            start = i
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


def details_lines(text: str) -> set[int]:
    """1-based lines inside an API entry's **Details**: from that label to
    the next heading or **Background**.  Decision 0072 point 4 exempts
    them from the paragraph limit (not from tables)."""
    out, inside = set(), False
    for n, line in enumerate(text.split("\n"), 1):
        if line.startswith("**Details"):
            inside = True
        elif line.startswith(("#", "**Background")):
            inside = False
        if inside:
            out.add(n)
    return out


def long_paragraphs(page: str) -> list[tuple[int, str, int]]:
    text = text_of(page)
    exempt = details_lines(text) if page.startswith("docs/api/") else set()
    # list items count as paragraphs do (task 0233): a long item is a
    # paragraph with a dash in front
    units = paragraphs(text) + list_items_at(text)
    return sorted((line, key(p), len(words(p))) for line, p in units
                  if len(words(p)) > LIMIT and line not in exempt)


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


def test_an_api_entrys_details_are_exempt():
    text = "### X\n\n**Details**\n\nlong\n\n**Background:** r.\n\nafter\n\n### Y\n"
    assert details_lines(text) == {3, 4, 5, 6}


def test_the_rule_counts_what_a_reader_sees():
    text = ("Intro [a link](x.md \"t\") here.\n\n- a list\n\n| a | table |\n\n```\ncode\n```\n\n"
            "Last one.\n\nThen:\n- an item\n- another")
    assert [(n, " ".join(words(p))) for n, p in paragraphs(text)] == \
        [(1, "Intro a link here."), (11, "Last one."), (13, "Then:")]


def test_a_long_list_item_counts_as_a_paragraph(monkeypatch):
    """Task 0233: a 61-word item fails as a 61-word paragraph does; its
    sub-items count one by one, and an API entry's Details are exempt."""
    long = " ".join(["word"] * 61)
    short = " ".join(["word"] * 30)
    pages = {"a.md": f"Intro.\n\n- {long}\n- short\n",
             "b.md": f"- **Head.**\n  - {short}\n  - {short}\n",
             "docs/api/c.md": f"### X\n\n**Details**\n\n- {long}\n"}
    monkeypatch.setitem(globals(), "text_of", pages.__getitem__)
    assert [(n, w) for n, _, w in long_paragraphs("a.md")] == [(3, 61)]
    assert long_paragraphs("b.md") == []
    assert long_paragraphs("docs/api/c.md") == []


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


# --- sentences (task 0235 step 5): a ratchet, as the lint's (task 0209) ------

SENTENCE_LIMIT = 40   # words in one sentence on a reader page
SLACK = 1.0           # a page this far under its ceiling: lower the ceiling

#: words a sentence, on average, at most (task 0235's sweep, 2026-12-12, plus
#: 0.5 for small edits).  Lower a ceiling when a page improves; never raise
#: one without a reason in the task that does.
CEILING = {
    "README.md": 13.4,
    "docs/WHY.md": 12.6,
    "docs/GUIDE.md": 11.0,
    "validation/README.md": 15.4,
    "validation/VOLUNTEERS.md": 17.4,
    "docs/guide/centrelines.md": 13.4,
    "docs/guide/cli.md": 12.0,
    "docs/guide/concepts.md": 11.0,
    "docs/guide/examples.md": 10.6,
    "docs/guide/first-network.md": 12.9,
    "docs/guide/first-simulation.md": 14.1,
    "docs/guide/glossary.md": 10.0,
    "docs/guide/install.md": 10.4,
    "docs/guide/limitations.md": 14.3,
    "docs/guide/networks.md": 12.3,
    "docs/guide/pcf-without-code.md": 14.3,
    "docs/guide/plant-data.md": 15.0,
    "docs/guide/sections.md": 16.4,
    "docs/guide/solvers.md": 14.0,
    "docs/guide/studies.md": 12.9,
    "docs/guide/what-to-watch.md": 14.4,
}

_ITEM = re.compile(r"^(\s*)([-*+] |\d+\. )(.*)$")
_SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[A-Z*(`_\[])")


def list_items_at(text: str) -> list[tuple[int, str]]:
    """(1-based line, text) of each list item, its continuation lines
    joined; pictures, HTML and table rows left out."""
    out, cur, at, fence = [], None, 0, None
    for n, line in enumerate([*text.split("\n"), ""], 1):
        m = re.match(r"^\s*(`{3,}|~{3,})", line)
        if fence:
            if m:
                fence = None
            continue
        item = _ITEM.match(line)
        if m or item or not (cur is not None and line.strip() and line.startswith(" ")
                             and not line.strip().startswith(("|", "!", "<"))):
            if cur:
                out.append((at, cur))
            cur = item.group(3) if item and not m else None
            at = n
            fence = m.group(1) if m else None
            continue
        cur += " " + line.strip()
    return [(n, x) for n, x in out if not x.startswith(("![", "<", "|"))]


def list_items(text: str) -> list[str]:
    """Each list item's text (:func:`list_items_at` without the lines)."""
    return [x for _, x in list_items_at(text)]


def sentences(page: str) -> list[list[str]]:
    """The words of each sentence a reader reads: prose paragraphs and list
    items; not headings, tables, code, quotes or pictures' alt text."""
    text = text_of(page)
    out = []
    for unit in [p for _, p in paragraphs(text)] + list_items(text):
        unit = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", unit)
        out += [w for w in (words(s) for s in _SENTENCE.split(unit)) if len(w) > 2]
    return out


def average(page: str) -> float:
    found = sentences(page)
    return sum(map(len, found)) / len(found)


@pytest.mark.parametrize("page", sorted(CEILING))
def test_no_sentence_is_too_long(page):
    long = [" ".join(s[:8]) + " …" for s in sentences(page) if len(s) > SENTENCE_LIMIT]
    assert not long, f"{page}: sentences over {SENTENCE_LIMIT} words: {long}"


@pytest.mark.parametrize("page", sorted(CEILING))
def test_sentences_stay_short_on_average(page):
    got = average(page)
    assert got <= CEILING[page], (f"{page}: {got:.1f} words a sentence, over its ceiling "
                                  f"{CEILING[page]}: split the new long sentences")
    assert CEILING[page] - got <= SLACK, (f"{page}: {got:.1f} words a sentence: lower its "
                                          f"ceiling from {CEILING[page]} to {got + 0.5:.1f}")


def test_the_sentence_measure_reads_lists_and_skips_pictures():
    text = ("Intro sentence here.\n\n- one two three.  Four five six seven\n  eight.\n"
            "- ![alt text that is long](x.png)\n\n| a b c | d e f |\n")
    items = list_items(text)
    assert items == ["one two three.  Four five six seven eight."]
    split = [words(s) for s in _SENTENCE.split(items[0])]
    assert [len(w) for w in split] == [3, 5]

