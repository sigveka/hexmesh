# 0080 — The user guide before 1.0: a promise first, one way in, a way out when stuck, the first case to copy

- **Status:** accepted (2026-12-14, the user: "yes, write the decision
  and the docs task")
- **Date:** 2026-12-14
- **Tasks:** [0243](../tasks/0243-user-guide-before-1-0.md),
  [0244](../tasks/0244-gallery-before-1-0.md) (the gallery; extension of
  2026-12-14),
  [0245](../tasks/0245-validation-pages-before-1-0.md) (the validation
  pages; second extension),
  [0246](../tasks/0246-api-reference-before-1-0.md) (the API reference;
  third extension),
  [0247](../tasks/0247-volunteer-page-before-1-0.md) (the volunteer page;
  fourth extension),
  [0248](../tasks/0248-cli-pages-before-1-0.md) (the `hexmesh` command;
  fifth extension),
  [0249](../tasks/0249-docs-site-before-1-0.md) (the docs site; sixth
  extension),
  [0250](../tasks/0250-readme-before-1-0.md) (the README; seventh
  extension)
- **Amends:** [0067](0067-docs-paths-to-first-use-and-diagrams.md)
  (the guide's entry page) and
  [0070](0070-docs-visual-first-reader-grouping.md) (the README as a
  front page)
- **Relates to:** [0077](0077-reach-at-1-0.md) (reach at 1.0: the posts
  send newcomers to these pages), [0068](0068-write-openfoam-case-out-of-1-0.md)
  (no case writer), [0042](0042-road-to-1-0.md)

## Context

On 2026-12-14 the user asked the design session how enticing and how
easy to follow the user guide is for people.  The design session read
the README, `docs/GUIDE.md`, the four learning-path pages in full, and
skimmed the eleven other chapters (about 16 000 words).  It checked the
first pages' numbers against the code: the quick start's 6528 cells,
the first simulation's 4992, and the README tee's 13 164 are exact.

**What works, and stays:** a four-step path that ends with a converged
run; *Your first simulation* with every case file, the command, and
what a converged run prints; cell counts and quality you can check; the
annotated cross-section; *What to watch*, from validation, as
"you see / why / what to do"; honest limitations; the `hexmesh` start
screen.

**What gets in the way:**

| Finding | Where | Kind |
|---|---|---|
| The glossary's *interface* hover text defines the fittings' interface where the page means a material one (fluid against steel); the glossary has no material entry | `sections.md:67`, `solvers.md:78`, `first-simulation.md:240` | wrong |
| "0.8 is the release candidate" | README, *Stability* | stale |
| Five ways in on one screen: a diagram, a table that repeats it, the learning path, a chapter table, a 20-row "I want to…" table | `GUIDE.md` | choice before starting |
| The guide opens with a definition; the case for hexmesh is a three-row table at the end of *Your first network*, with an unsourced "5–10× fewer cells"; `WHY.md` isn't on the path | `GUIDE.md`, `first-network.md` | no promise |
| No word on where to ask when stuck (Discussions and the issue forms exist since 0237) | the guide | no way out |
| Seven case files typed by hand from the page | `first-simulation.md` | friction |
| The 1.5 GB OpenFOAM image unmentioned on the page that pulls it | `first-simulation.md` | surprise |
| No time per step; "Read it first" on page 3 of the path | `GUIDE.md`, `first-network.md` | small |
| Terms used without a word on them (`n_split`, "the 70°/80° tiers", R·tan(angle/2)); an ASCII sketch under the real figure | `limitations.md`, `sections.md` | density |

The 1.0 posts (0241) send first-time readers to exactly these pages.

## Options

### A. Fix only the wrong and stale lines

The two wrong lines are cheap.  The way in and the missing promise stay
as they are, for the readers the posts bring.

### B. The fixes, the way in, the promise, the copyable case, before 1.0

One docs task, after 0233.  No code, no new pages; the reference
chapters are touched only where a term is used without a word on it.

### C. B and a rewrite of the reference chapters

The reference chapters are correct; their density is the cost of
precision.  A rewrite before the tag risks errors for little gain.

## Decision

**B.**

1. **A promise first.**  The guide's opening, and the README's lines
   under the title, say in one or two sentences what hexmesh saves: a
   junction network with walls and insulation, meshed all-hex from a
   short script in seconds, where hand blocking takes hours per
   junction (`WHY.md`'s claim, with its evidence linked).  `WHY.md`
   goes on the learning path as an optional step 0.  The "5–10× fewer
   cells" row is sourced or goes.
2. **One way in.**  `GUIDE.md` keeps the learning path on top, each
   step with its time; then "I want to…"; then the chapters.  The
   diagram that repeats the "start with" table goes; the table stays
   once.  The README keeps its *Get started* table (0070).
3. **A way out when stuck.**  The guide's entry page and the end of
   each learning-path page name Discussions (Q&A) for questions and the
   issue forms for a network that won't mesh.
4. **The first case to copy.**  The seven files of *Your first
   simulation* also live as a folder in the repository, linked from the
   page (copy or download), and a test keeps folder and page identical.
   The page still shows each file: it teaches the case.  This is not
   0068's case writer: static files, one case, no API.
5. **Words that mean one thing.**  The glossary gets a *material
   interface* entry; pages that mean it link it.  A term in a reader
   page is either common CFD usage or linked to where it is explained.
6. **The try-it notebook (0239)** heads the learning path when it
   lands, as "no install".
7. **The reference chapters stay as they are,** beyond item 5 and the
   ASCII sketch going.

## Consequences

- **DESIGN.md:** none.
- **Task 0243:** the items above; before 1.0, so 0236 part B depends
  on it.  0239 places its badge; 0243 puts the notebook on the path if
  0239 is done first, or 0239's step 3 does.
- **Easier:** a newcomer from a post reads why, starts at once, can
  copy the first case, and knows where to ask.
- **Harder:** one more pair to keep in step (the case folder and the
  page), held by a test; the promise sentence must stay true as numbers
  change, so it cites `WHY.md` rather than repeating its figures.
- **Future expansions:** none affected.  Vascular networks (0018),
  flow restrictions (0021), the suite (0030) and pipe-in-pipe (0035)
  add chapters later under the same entry page; the agent SDK (0019)
  keeps its own front door (`hexmesh manifest`).

## Extension: the gallery (2026-12-14)

The user asked for the same review of the gallery (the user: "yes,
write 0244 and extend 0080").  The design session read `GALLERY.md`,
skimmed Features, Applications and Validation (about 15 000 words, all
generated by `docs/gallery/build.py`), and looked at a sample of the
pictures.

**What works, and stays:** ten applications across six industries; the
applications' sourcing (the aorta says where every dimension comes from
and which choices are modelling); predicted = meshed cell counts and
the worst cell's fitting; families linked to their validation cases;
the coverage matrix naming what has no case; one command per example.

| Finding | Where | Kind |
|---|---|---|
| No case says in words what it found; the README's *Result* (`headline`) isn't on the page | Validation | missing |
| No flow shown, though five cases have `img/flow_*.png` | Validation | missing |
| No code shown or linked, though the README promises "the code that made it" | Features, Applications | missing |
| Footer "Generated 2026-11-19 from hexmesh 3bf6edf + uncommitted changes" on every page, while Validation shows the Nek check of 2026-12-14 | all three | stale, misleading |
| The tee's note says ξ_MGb "passes … narrowly" and "lies 0.006 outside the gate's band" | Validation | contradictory |
| 37 images without alt text | Validation | accessibility |
| Grey wireframes, loosely framed (the aorta fills about a fifth of its frame) | the renders | not enticing |
| The same five lists under every example | Features, Applications | density |

**Decided:**

8. **The gallery, before 1.0 (task 0244):** each case's result in
   words and its flow picture where one exists; alt text throughout;
   each example's code linked (and shown, folded, when short); the
   tee's note reworded; the pages built from a clean commit, and a
   release build refuses "uncommitted changes".  All in the generator,
   never by hand.
9. **After 1.0:** reframed and coloured renders, with or after 0240's
   dark pictures (the same render step); folding the repeated lists if
   0244 can't do it cheaply.

**Consequences (extension):** 0236 part B depends on 0244 as well;
`RELEASING.md` §5 rebuilds the gallery from the release commit.
Future expansions: none affected.

**Checked (2026-12-14, at b92f167):** the footers; the README's
*Result* column comes from `case.json`'s `headline`
(`build.py`, `readme_validation_md`); `validation/tools/sheet.py` finds
`img/flow_*.png` and the five cases have one; `VALIDATION.md` uses none
of them and has 37 `<img>` without `alt`; no Python listing or source
link on Features or Applications.  **Assumed:** that Essens renders
`<details>` (0244 checks).

## Extension 2: the validation pages (2026-12-14)

The user asked for the same review of the validation pages (the user:
"yes, write 0245 and extend 0080").  The design session read
`validation/README.md`, `VOLUNTEERS.md`, `GLOSSARY.md`, three case
pages in full (stenosis accepted, junction_loss missed, stenosis's
RESULTS), and compared the structure of all 16 case pages and the four
export checks.

**What works, and stays:** the case sheet (0199): the question, the
verdict with its number, the conditions, the gates with value and
verdict, the sketch, the flow; the gate bars and the scorecard showing
how close each result is to its limit; misses reported as results; the
plain-words glossary with hover text; the volunteer page's open-levels
table with measured-or-estimated costs, each level's reason, steps per
system, a one-minute try-out and "This is a trial".

| Finding | Where | Kind |
|---|---|---|
| Visitors, runners and maintainers on one page (about 3 600 words): the stages, adding a case, tools and driver options beside the scorecard | `validation/README.md` | three audiences |
| The tightest gate named by internal ids (`Div a xi_PG q 0.6 (k = 3)`, `lowre_550 f`, `mu0200_k2`); no result line; "5 of 6" beside **missed** unexplained | the scorecard | jargon |
| *Run it* gives no command | every sheet | missing |
| Maintainers' commands (driver options, pytest) follow the sheet with no break | every case README | no signpost |
| A verdict ending "(task 0186)" | junction_loss | process in reader text |
| The flow picture after the gate bars and the convergence chart | every sheet | order |
| No sheet for the export checks | `validation/exports/*` | inconsistent |
| "not recorded" run times for four cases | the cases table | gaps |

**Decided:**

10. **The validation pages, before 1.0 (task 0245):** the sheet gets
    the run command and puts the flow first; a heading marks where the
    maintainers' part begins; verdicts carry no task numbers; the
    scorecard gets a result column and gates named in words; the
    maintainers' material moves to `validation/MAINTAINING.md`.  In
    `sheet.py` and `case.json`, not by hand.
11. **After 1.0:** sheets for the export checks; measuring the run
    times not recorded.

**Consequences (extension 2):** 0236 part B depends on 0245.  0244 and
0245 share `validation/tools/sheet.py`; the second rebases.  A gate may
gain an optional `label` (schema, additive).  Future expansions: the
simulation suite (0030) reads `case.json`; an added optional field
changes nothing for it.

**Checked (2026-12-14, at 7484780):** the sheet's *Run it* line in
`sheet.py` has no command; the scorecard's labels as quoted; the
junction_loss verdict text; every case README has a sheet, no export
check does; `case.json` gates carry `quantity` and `limit`, no label.

## Extension 3: the API reference (2026-12-14)

The user asked for the same review of the API reference (the user:
"yes").  The design session read `API.md`, sampled the eight pages
under `docs/api/` (about 35 000 words) at 6d21a11 (0233's pages), and
read the `Bend` and `Tee` entries in full.

**What works, and stays:** 0072's entry shape (figure, signature,
example, parameters, limits, details), the same everywhere; signatures
generated from the code; figures for geometric parameters, with full
alt text; one index of every public name; a limits table per entry
naming its constant; the errors page's worked example.

| Finding | Where | Kind |
|---|---|---|
| One parameter table for five kinds of tee: 21 parameters, about 3 100 words | `fittings.md`, `Tee` | no grouping |
| `branch_length: float \| None = None` documented as "required" | `Tee` and others | default contradicts meaning |
| `margin`, `dome`, `sheet`: "a duct tap's layout shape; resolved by `add()`"; `branch_shells` "reserved" | `Tee` | no meaning |
| About 60 task and decision numbers; *Background* lines in plain text, not links (0072 item 2.9 asks for links); "(task 0084)", "(decision 0046 rule 5…)" in the index's summaries | all pages, `API.md` | process in reader text |
| `Assembly`: "Interface-first pipe network"; `Connection`: "Port ↔ port"; `CODES`: "mapping, 333 keys" | `API.md` index | design words |
| RST markup (``` ``x`` ```, `*arg*`) beside the pages' `` `x` `` | `API.md` index | unfinished look |
| *For a fitting's author* at the top of the users' fittings page | `fittings.md` | wrong reader |

**Decided:**

12. **The API reference, before 1.0 (task 0246):** long entries'
    parameters grouped by use (the Tee first); *required* said in the
    default column; every parameter given a meaning; the index's
    summaries without process numbers and in words a user reads; RST
    markup converted; *Background* as links, as 0072 already says; the
    fitting author's note moved down.  Docstrings and
    `tools/api_headings.py` only: no signature changes, so 0042's
    "fixes only" between 0.9.0 and 1.0.0 holds.

**Consequences (extension 3):** 0236 part B depends on 0246.  Its push
changes `.py` files (docstrings), so it takes the full CI run.  Future
expansions: the agent SDK (0019) reads the manifest, not these pages;
none affected.

**Checked (2026-12-14, at 6d21a11):** the Tee entry's size and
parameters; the `branch_length` and `branch_shells` rows; the
*Background* lines quoted; the index summaries quoted; 0072 item 2.9
("decision, task and RESEARCH links, one line").

## Extension 4: the volunteer page (2026-12-14)

The user asked for the same review of the volunteer page (the user:
"yes, label created").  The design session read `validation/VOLUNTEERS.md`
in full (about 4 400 words, generated from the cards) and followed the
send-back step to GitHub.

**What works, and stays:** costs per level, each *measured* or
*estimated* with its working; why each level matters; resumable runs,
the cluster form, warnings on sleep and synced folders; exactly what is
sent back and what isn't, with `--no-machine`; the one-minute try-out
with its output; "This is a trial"; credit in the case's results.

| Finding | Where | Kind |
|---|---|---|
| "Attach it to an issue labelled `volunteer-run`": no such label; only maintainers can label; blank issues off since 0237, so the chooser's volunteer link loops back to the page | step 6, `validation/cli.py`, `validation/volunteer.py` | broken |
| Nowhere to ask before a 20–150 h run; Discussions unmentioned | the page | no way in |
| Each command written twice (Linux, Windows) for `python3` vs `python` | *Step by step* | length |
| *Where it comes from* cells up to about 80 words | the cards' tables | density |
| No "what it settles" in the open-levels table | the table | choice needs reading every card |
| Nothing on what happens after sending | step 6 | no expectation |
| `--machine` in step 5, not in the cards' commands | step 5, cards | inconsistent |

**Decided:**

13. **The volunteer page, before 1.0 (task 0247):** a "Volunteer run
    result" issue form that applies the `volunteer-run` label, linked
    from the page, the `run` message and the generator; Discussions
    for questions; one command per step with a Windows note; a
    *settles* column from a card field; one-line cost bases with the
    derivation folded; a paragraph on what happens after sending.
    Item 1 is a fix: the step never worked as written.

**Consequences (extension 4):** 0236 part B depends on 0247.  A fourth
issue form (0237's test grows to four).  The card schema gains a
`settles` field for open levels.  `.py` files change (the generator,
the CLI's message), so the push takes the full CI run.  Future
expansions: the simulation suite (0030) and its datasets will take
contributions the same way; one form per kind of contribution is the
pattern.

**Checked (2026-12-14, at 66f5aa7):** `gh label list` and
`gh api repos/sigveka/hexmesh/labels/volunteer-run`: the ten default
labels, no `volunteer-run` (404), right after the user reported
creating it; the design session then created it at the user's request
("you can create the label") and the API shows it; `config.yml` (blank issues off, three links); the three
forms' labels; the send-back text in `VOLUNTEERS.md:142`,
`validation/cli.py:876`, `validation/volunteer.py:754` and `:1250`.

## Extension 5: the `hexmesh` command (2026-12-14)

The user asked for the same review of the CLI pages (the user: "yes").
The design session read `docs/guide/cli.md`, ran the start screen and
the output and `--help` of `estimate`, `check`, `describe`, `advise` and
`build`, and tried a typo, a missing file and `advise` without inputs.

**What works, and stays:** the start screen; Markdown output that reads
in a terminal and pastes as it is; a **Next:** block after every
command and every error; errors with a code and a fix, `--debug` for
the traceback; `--help` with examples; the same options everywhere and
`--json` for agents; the agent session in the chapter, every number
real.

| Finding | Where | Kind |
|---|---|---|
| `advise`'s inputs file described nowhere a CLI user looks (`--help`: "the advisor's inputs (JSON)"); its error's fix names the missing file; code `cli_input_unreadable` for a missing option | `advise`, `cli.md` | unusable without the Python API |
| No sample output in the chapter | `cli.md` | the tool's best feature unseen |
| The chapter opens with the agents' loop and "the old names that still work" | `cli.md` | wrong reader first |
| The shipped example's outlets: `port4`, `port5` | `example.json`, `describe` | generated names in the first thing a newcomer reads |
| A typo gets argparse's raw choice list, old `validate` included | the parser | unhelpful |
| `--spec`'s help unclear (file or JSON?); `[Errno 2]` in the missing-file error | help, errors | small |

**Decided:**

14. **The `hexmesh` command, before 1.0 (task 0248):** `advise`'s
    inputs written down in the chapter, the help and the error;
    the chapter for people first with real output, agents after; the
    example's outlets named; "did you mean" for a mistyped command;
    plain words in `--spec`'s help and the missing-file error.  Fixes
    only: no command or option added (0042); an error code may be
    added (0053).

**Consequences (extension 5):** 0236 part B depends on 0248.  The
example network's group names change (a CHANGELOG *Behaviour* line).
`.py` files change, so the push takes the full CI run.  Future
expansions: the agent SDK (0019) reads the manifest, which already
describes the inputs; a written-down inputs format serves it too.

**Checked (2026-12-14, at 443ef88, from the checkout):** the outputs
and help quoted above; `advise example` without `--inputs` (the error
and code quoted); `describe example` (`port4`, `port5`); the typo's
argparse message; `inputs.json`'s only example, a Python dict in
`docs/api/agent.md`; the example's file,
`hexmesh/examples/networks/example.json`; golden outputs in
`tests/data/cli/`.

## Extension 6: the docs site (2026-12-14)

The user asked for the same review of the docs site (the user: "yes").
The design session fetched the live site (sigveka.github.io/hexmesh)
and took screenshots of the home page, the guide's entry page and the
gallery's Validation page at 1366 and 390 pixels wide, and checked its
navigation, search, titles, meta tags, sitemap and 404 page.

**What works, and stays:** the reading (type, line length, the
material colours, code coloured at build time, light and dark); the
sidebar by reader (*Start*, *Use*, *Evidence*, *Project*) with the
records folded; *On this page* marking the section read; phones (the
sidebar folds into *Contents*, nothing overflows); no outside requests
(0223); the README as the one front page.

| Finding | Where | Kind |
|---|---|---|
| No search across about 100 reader pages and the API's entries | the site | can't find |
| No `<meta name="description">`, no Open Graph or Twitter tags: a shared link shows a bare title | every page | invisible when shared (the 1.0 posts) |
| The home page's title "hexmesh · hexmesh" | `index.html` | doubled name |
| A wrong address gets "Page not found · GitHub Pages", no way back | the site | dead end, as pages move (0231, 0245) |
| No `sitemap.xml`, no `robots.txt` | the site | crawl only |
| The README's feature table's empty header row renders as a grey bar; link texts that are file names ("API.md", "validation/README") | README, guide | small |
| Every page carries the 427-entry sidebar (about 100 kB), mostly folded records | every page | grows with the records |

**Decided:**

15. **The docs site, before 1.0 (task 0249):** a description and link
    preview tags on every page, with the social preview image; `hexmesh`
    as the home page's title; a 404 page in the site's layout linking
    back; a sitemap and robots file; the README's table header and the
    file-name link texts fixed.  **Search:** Essens's answer recorded
    first; built if Essens has it or a small client-side index will do
    (no outside requests); otherwise back to design for 1.x.
16. **After 1.0:** the sidebar's size (an Essens question, or an index
    page for the records).

**Consequences (extension 6):** 0236 part B depends on 0249.  The site
build gains a sitemap, a 404 page and perhaps a search index; the
built site's tests grow.  Future expansions: none affected; a search
index serves the agent SDK (0019) no more than the manifest does.

**Checked (2026-12-14, live site, `main` = 1e3144d):** the home page's
`<title>` ("hexmesh · hexmesh"); no `meta name="description"`, no
`og:` tag, no search box (`type="search"` absent), `SEARCH.html`,
`sitemap.xml`, `robots.txt` and `404.html` all 404, and a wrong address
shows GitHub's page; the sidebar's 427 links (groups: API by area 8,
Validation cases 46, Decisions 81, Tasks 246, Integrations 13, More 1;
all folded); screenshots at both widths.  **Assumed:** that Essens has
no search today (not read in its docs: the task checks).

## Extension 7: the README (2026-12-14)

The user asked for the same review of the README (the user: "yes").
The design session read it in full that morning, and again with
0243's changes (its promise line, *Stability* without "0.8").

**What works, and stays:** the first screen (tagline, the promise, the
hero, the features); *Get started* in two commands and a page per
reader; the gallery's four thumbnails; a runnable script with its
numbers (predicted = meshed, worst cell, build time, the 8× rule, the
one-density limit); the PCF section and its picture; the agent section;
validation with numbers and misses; the licence section's plain
account of gmsh's GPL; *Citing*.

| Finding | Where | Kind |
|---|---|---|
| About 1 800 of 3 600 words repeat other pages: *Install* (`install.md`), *Validate or volunteer* (`validation/README.md`, `VOLUNTEERS.md`), *Develop* (CONTRIBUTING), *Stability* (a policy) | second half | a manual on the front page; copies drift ("0.8 is the release candidate") |
| 20 validation rows, result cells up to about 40 words | *Validated* | dense |
| "Ten lines, one checked mesh" over a block of about sixteen | the script's heading | not true |
| No line on who it's for | top | the visitor's first question unanswered |
| The hero's caption ends "rebuilt by `docs/gallery/hero_run.py`" | hero | maintainer's note |

**Decided:**

17. **The README, before 1.0 (task 0250):** a line on who it's for;
    the script's heading made true; the hero's caption without the
    maintainer's note; the validation block with a count line and
    short result cells (an optional `headline_short` per case, the
    sheets keeping the full text); the second half as short sections
    that link their pages, the stability policy moved to its own page;
    every linked README anchor kept (`#validate-or-volunteer` has 23
    links).

**Consequences (extension 7):** 0236 part B depends on 0250.  A new
user page, `docs/STABILITY.md`; `case.json` may gain an optional
`headline_short` (schema, additive).  Future expansions: none
affected.

**Checked (2026-12-14, at 2222ead):** the README's sections and word
count (3 612); 0243's diff to it; 23 links to
`README.md#validate-or-volunteer` and one to `#develop` across `.md`,
`.py` and `.yml` files; `test_readme.py` runs the script block and
checks links, badges and the PCF block.

## Verified vs. assumed

- **Checked (2026-12-14, at 8036f32):** the three cell counts (pure
  Python, from the checkout); the hover texts at the three lines named;
  the glossary's 19 entries (no material interface); the README's
  "0.8" line; the `hexmesh` start screen; `WHY.md`'s blocking claim
  ("hours of manual blocking" per junction); no Discussions link in
  `docs/guide/` or `GUIDE.md`.
- **Assumed:** that readers from the posts follow the path rather than
  the gallery (no analytics); that the "5–10×" row has no measurement
  behind it in RESEARCH (to be checked by the task, which sources it or
  removes it).
