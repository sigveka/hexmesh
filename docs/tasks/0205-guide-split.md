# 0205 — The user guide split into chapters, with `GUIDE.md` as the entry point, and tightened

- **Status:** ready (after 0203, which edits the guide; and coordinate
  with 0188, which writes its "what to watch" section)
- **Decision:** none needed: documentation structure.
  [0049](../decisions/0049-docs-site-from-markdown.md) (the docs site)
  and [0061](../decisions/0061-cli-ergonomics.md) (the CLI's pages) bear
  on it.
- **Depends on:** 0203.
- **Blocks:** 1.0 (the docs site is a 1.0 criterion, decision 0042 note
  2026-11-28, and the guide is its main page).

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  The user (2026-11-29): "The docs/GUIDE.md is very verbose.  We
probably need to split it into more files with GUIDE.md being the entry
point."  Today it is one page of 1 222 lines and 8 568 words in 17
sections.  The largest are *Reading plant data* (207 lines),
*Cross-section specification* (158), *Physical groups* (141) and
*Resolution and cell count* (130).

**The structure** (the design session; refine it if the content
argues otherwise, and record why in *Agent notes*):

| Page | Holds (today's sections) |
|---|---|
| `docs/GUIDE.md`, the entry | what hexmesh is (three lines); a **learning path** (install → first network → your own network → into a solver); an **"I want to…"** index of the common tasks, each a link to its place; the chapter list with one line each; the current limitations, short, linking to the full list |
| `docs/guide/install.md` | *Installation*, `hexmesh doctor` |
| `docs/guide/first-network.md` | *Quick start*, *How it works* (shortened), *Why structured hex?* |
| `docs/guide/networks.md` | *Fittings*, *Building a network*, *Inlet and outlet runs*, *Starting at a drum nozzle*, *Saving a network* |
| `docs/guide/sections.md` | *Cross-section specification*, *Rectangular ducts*, *Resolution and cell count*, *One density per network* (the 8× rule kept prominent) |
| `docs/guide/solvers.md` | *Physical groups*, *Insulation gaps*, *OpenFOAM*, *Other solvers* |
| `docs/guide/plant-data.md` | *Reading plant data*, the snap tolerance, cutting, joining and merging |
| `docs/guide/studies.md` | *Running studies* (with `hexmesh study`) |
| `docs/guide/cli.md` | *The `hexmesh` command* |
| `docs/guide/what-to-watch.md` | *From our validation: what to watch* (0188's hints) |
| `docs/guide/examples.md` | *Examples*, unless it fits better in `docs/GALLERY.md`: say which |
| `docs/guide/limitations.md` | *Current limitations*, in full |

**Do.**
1. **Split, then tighten.**  Each chapter opens with a short "what this
   page covers" and one small working example, then the detail.
   - Cut repetition between chapters, and with API.md: where the guide
     restates a signature or a full parameter table that API.md has,
     link to it.
   - Keep every fact.  A fact that only API.md should hold moves there.
     Nothing is dropped.
   - Report the words before and after, per page.
2. **The entry page** should fit about one screen of the docs site: say
   under ~150 lines.  The learning path and the "I want to…" index are
   its body.
3. **Links and anchors:**
   - every link into `docs/GUIDE.md#…` from the repository (Markdown,
     docstrings, error messages such as `hexmesh/agent/cli.py`'s
     quick-start link, the manifest, CHANGELOG entries of the coming
     release) points to the new page and anchor;
   - old anchors that outside readers may have bookmarked (the main
     sections) stay on `GUIDE.md` as short "moved to" lines with the
     link.  Keep the list short and say which were kept.
4. **The docs site** (`docs/site.py`): the chapters appear under "User
   guide" in the learning-path order, not alphabetically.  Add an order
   if the site has none.
5. **Tests:**
   - `tests/test_readme.py`'s link check covers `docs/guide/*.md`;
   - `tests/test_examples.py`'s table check follows the Examples section;
   - any test that reads a guide section by heading follows it;
   - every Python block in the chapters that ran before still runs.
6. **Style:** short sentences, one idea per paragraph, tables for
   options, and the 8× cell rule kept prominent where density comes up
   (CLAUDE.md asks for it in user docs).
7. CHANGELOG (Documentation): one line.

**Accept.**
- `GUIDE.md` is a one-screen entry with the learning path and index.
- Every chapter page exists, with no fact lost (spot-checked by a
  section-by-section list in *Agent notes*).
- Word counts reported.
- Links, anchors and the site's order pass their tests.
- The full suite passes.

## Agent notes

## Questions for design

## Outcome
