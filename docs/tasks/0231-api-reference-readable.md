# 0231 — The API reference, readable at a glance: short headings, one entry shape, pages by area, figures

- **Status:** done (2026-12-10)
- **Decision:** [0072](../decisions/0072-api-reference-readable.md)
- **Depends on:** 0224 (Essens 0.1.6: `<details>`), 0230 (the TOC)

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  The user finds most of `API.md` hard to take in at a glance;
the top figure works.  Decision 0072's *Context* has the findings:
signature headings, one 2 600-line page, prose entries, numbers in
sentences, records in the text, one figure.

**Where.**  `API.md`, new `docs/api/*.md`, `tools/api_headings.py`,
`tests/project/test_api_headings.py`, the API inventory test,
`tests/project/test_docs_form.py`, `docs/site.py` (`GROUPS`, `ORDER`),
`tools/ci_changes.py` (user pages), `docs/gallery/build.py`, pages that
link `API.md#…`, figure scripts.

**Do.**  One commit per step, the site and tests passing after each.
1. **Measure first:** per section, its lines, inline record citations,
   and paragraphs over decision 0070's limit.  Table under *Agent
   notes*.
2. **The tool:** `tools/api_headings.py` writes short headings and the
   signature block under each, one parameter per line; `--check` and
   the test read the blocks.  Run it on today's `API.md` first, in one
   commit, so the change is reviewable on its own.
3. **The split:** `API.md` becomes the figure plus an index table (every
   public name, one line, its page).  Move the sections to the pages of
   decision 0072 point 3, unchanged in text.
   - Hidden anchors in `API.md` for every old heading, pointing on; the
     link check proves each lands.
   - Update the 24 inbound `API.md#…` links and the gallery's.
   - The sidebar: an *API* group under *Use*, in reading order.
   - `tools/ci_changes.py`: `docs/api/*.md` are user pages.
4. **The entry shape,** page by page (decision 0072 point 2):
   parameter tables, *Returns* and *Raises*, *Limits* tables, *Details*,
   *Background*.  Meaning unchanged; no new claims.  Check whether
   Essens 0.1.6 renders `<details>` from Markdown; if not, use a plain
   subsection and say so.
5. **The figures** (point 5): scripts beside the gallery's, alt text,
   readable in light and dark.  Reuse 0219's cross-section and gallery
   thumbnails where they fit.
6. **The form test** covers `docs/api/*.md`, *Details* exempt from the
   paragraph limit.

**Accept.**
- No heading in the API pages is longer than its name; every signature
  block matches the code (`--check`).
- `API.md` is the figure and the index; every old anchor lands.
- Every entry has a parameter table; numbers are in tables; no inline
  record citation outside *Background*.
- The inventory (`docs/api-1.0.json`) is unchanged.
- *Outcome*: step 1's table before and after; the figures and their
  scripts; screenshots of the Tee entry, light and dark.

**Out of scope.**  Changing the API; docstrings (task 0188's area);
`hexmesh describe` output.

## Agent notes

**Step 1, before** (`API.md` at 0103701, 2026-12-09).  Per `##` and `###`
section: its lines; inline record citations (decision or task numbers,
RESEARCH, links into `docs/decisions/`, `docs/tasks/`, the
integrations); prose paragraphs over 60 words, by the form test's own
`paragraphs`; list items over 60 words (the entries are mostly bullet
prose, which the form test doesn't count); the heading's length.

| section | level | lines | citations | long paragraphs | long list items | heading chars |
|---|---|---|---|---|---|---|
| Length units (`hexmesh.units`) | 2 | 31 | 3 | 1 | 0 | 30 |
| Types (`hexmesh.types`) | 2 | 24 | 1 | 0 | 0 | 23 |
| Session | 2 | 1 | 0 | 0 | 0 | 7 |
| `Session(name: str = "hexmesh", verbose: bool =… | 3 | 18 | 1 | 0 | 0 | 55 |
| Meshing without a Session: `Assembly.to_mesh()`… | 2 | 1 | 0 | 0 | 0 | 58 |
| `Assembly.to_mesh(*, dim: int = 3, order: int =… | 3 | 27 | 0 | 0 | 0 | 85 |
| `Mesh` | 3 | 23 | 0 | 0 | 0 | 6 |
| Assembly | 2 | 1 | 0 | 0 | 0 | 8 |
| `Assembly(spec: PipeSpec, *, position: Vec3Like… | 3 | 112 | 12 | 3 | 0 | 186 |
| `AssemblyError` | 3 | 5 | 0 | 0 | 0 | 15 |
| `Interface` | 3 | 7 | 0 | 0 | 0 | 11 |
| `Frame(position: np.ndarray, normal: np.ndarray… | 3 | 7 | 0 | 0 | 0 | 65 |
| Equipment (`hexmesh.assembly.equipment`) | 2 | 4 | 1 | 0 | 0 | 40 |
| `Drum(name: str, *, diameter: float, length: fl… | 3 | 26 | 0 | 0 | 0 | 267 |
| `Nozzle(name: str, *, spec: PipeSpec, location:… | 3 | 8 | 0 | 0 | 0 | 66 |
| `Assembly.from_nozzle(drum: Drum, nozzle: str, … | 3 | 9 | 1 | 0 | 0 | 95 |
| Cross-section specification | 2 | 1 | 0 | 0 | 0 | 27 |
| `PipeSpec(*, n_arc: int ¦ None = None, n_width:… | 3 | 256 | 21 | 7 | 5 | 155 |
| Fittings | 2 | 82 | 3 | 1 | 0 | 8 |
| `Straight(length: float, *, n_layers: int ¦ Non… | 3 | 37 | 2 | 1 | 2 | 157 |
| `Bend(radius: float, angle: float, *, n_layers:… | 3 | 17 | 0 | 1 | 0 | 198 |
| `Elbow(angle: float = 90.0, schedule: str = "lo… | 3 | 4 | 0 | 0 | 0 | 160 |
| `MiterBend(radius: float, angle: float, *, n_cu… | 3 | 13 | 0 | 0 | 0 | 137 |
| `Reducer(outlet: PipeSpec, *, length: float, n_… | 3 | 56 | 4 | 2 | 0 | 159 |
| `Transition(outlet: PipeSpec, *, length: float,… | 3 | 35 | 4 | 0 | 2 | 105 |
| `Switch(*, length: float, n_layers: int ¦ None … | 3 | 43 | 2 | 0 | 3 | 87 |
| `SplinePipe(*, points: Sequence[Vec3Like], n_la… | 3 | 20 | 1 | 0 | 1 | 137 |
| `Tee(*, run_length: float ¦ None = None, branch… | 3 | 239 | 22 | 0 | 16 | 619 |
| `Wye(*, angle: float, run_length: float, branch… | 3 | 60 | 7 | 0 | 5 | 197 |
| `Closure(*, n_layers: int ¦ None = None, tensio… | 3 | 11 | 0 | 1 | 0 | 91 |
| Quality | 2 | 1 | 0 | 0 | 0 | 7 |
| `Assembly.check_quality(quality_name: str = "mi… | 3 | 29 | 1 | 0 | 0 | 129 |
| `QualityReport` | 3 | 14 | 0 | 0 | 0 | 15 |
| What hexmesh changes in gmsh's mesh: `Assembly.… | 3 | 34 | 4 | 0 | 2 | 59 |
| Notices: `Assembly.notices` | 3 | 10 | 1 | 1 | 0 | 27 |
| `HexVolumeQuality`, `hex_all_metrics` | 3 | 6 | 0 | 0 | 0 | 37 |
| The `.msh` recipe block (`hexmesh.io.writers.ms… | 2 | 32 | 1 | 0 | 0 | 59 |
| OpenFOAM boundary roles (`hexmesh.io.writers.op… | 2 | 22 | 0 | 0 | 0 | 64 |
| Readers (`hexmesh.interchange.importers`) | 2 | 5 | 2 | 0 | 0 | 41 |
| `pcf.read_pcf(path: str ¦ os.PathLike[str] ¦ li… | 3 | 54 | 1 | 0 | 0 | 265 |
| `NetworkSpec.to_model() -> NetworkModel` | 3 | 11 | 0 | 1 | 0 | 40 |
| `NetworkSpec.to_assembly(spec: PipeSpec ¦ Calla… | 3 | 87 | 6 | 4 | 0 | 292 |
| `NetworkSpec.to_assemblies(spec: PipeSpec ¦ Cal… | 3 | 10 | 0 | 1 | 0 | 268 |
| `bathymetry.read_bathymetry(surface_path: str ¦… | 3 | 15 | 0 | 1 | 0 | 281 |
| Network interchange (`hexmesh.interchange`) | 2 | 24 | 1 | 0 | 0 | 43 |
| The model (`hexmesh.interchange.model`) | 3 | 27 | 1 | 0 | 0 | 39 |
| Operations: select, cut, join, merge (task 0066) | 3 | 38 | 0 | 0 | 0 | 48 |
| `build(model: NetworkModel, spec: PipeSpec ¦ Ca… | 3 | 20 | 0 | 1 | 0 | 335 |
| `build_pieces(model: NetworkModel, spec: PipeSp… | 3 | 6 | 0 | 0 | 0 | 276 |
| Study runner (`hexmesh.study`) | 2 | 144 | 5 | 0 | 0 | 30 |
| Errors (`hexmesh.errors`) | 2 | 405 | 10 | 0 | 0 | 25 |
| Schema and limits (`hexmesh.agent`, `hexmesh.as… | 2 | 94 | 1 | 0 | 0 | 62 |
| Describe and preview (`hexmesh.agent`) | 2 | 61 | 0 | 0 | 0 | 38 |
| Resolution advice (`hexmesh.agent.advise`, `app… | 2 | 149 | 7 | 0 | 0 | 73 |
| Manifest (`hexmesh.agent.manifest`, `hexmesh ma… | 2 | 29 | 3 | 1 | 0 | 55 |
| Physical groups | 2 | 8 | 0 | 0 | 0 | 15 |
| **total** | | 2513 | 129 | 27 | 36 | |


**Step 2** (2026-12-09).
- `tools/api_headings.py`: an entry is `### Name` with a `python` block
  in its section whose first line is `Name(`.  The tool writes the
  block from `inspect.signature`, one parameter a line (one line for
  none), keeping a written default that evaluates to the same value
  (`0.11 * inch`).  `--check` compares the blocks; the parameters the
  prose doesn't mention are listed, outside the block.
- The old form (the whole signature as the heading) is rewritten
  once: a hidden `<a id>` with the old heading's anchor, a blank line,
  `### Name` and the block.  The blank line matters: an HTML block
  runs on to the next blank line, so it would swallow the heading.
- All 27 signature headings were rewritten; a second run changes
  nothing.  Of the 151 links into `API.md#…` in the tree, every one
  lands (the site's check), except 2 that weren't links before
  either: a `sed` command in task 0115, and `build.py`'s docstring.
  The links in the user pages move in step 3, where the sections move.
- `docs/gallery/build.py`'s `api_anchors` reads the short headings, so
  FEATURES and APPLICATIONS link `API.md#bend`, … (rebuilt with
  `--markdown-only`).  `test_examples.py` checks for `### Name`.
- **Found:** the gallery found no case since task 0213, which moved
  `meshes()` into `mesh.py`.  `--validation` meshed nothing, and the
  next rebuild would have dropped the tee's picture from VALIDATION.md.
  Fixed in its own commit, before this step.

**Step 3** (2026-12-09).
- **The pages,** `docs/api/`, each its `##` sections moved whole, by a
  one-time script.  The text is unchanged, with two exceptions: links
  rewritten for the new folder, and on the fittings page `## Fittings`
  became `## Overview`, under the page's `# Fittings` (which keeps the
  `#fittings` anchor).

  | Page | Sections | Lines |
  |---|---|---|
  | `network.md` (Building a network) | units, types, Session, meshing without a Session, Assembly, equipment | 383 |
  | `cross-sections.md` | cross-section specification | 270 |
  | `fittings.md` | fittings | 767 |
  | `meshing.md` (Meshing and quality) | quality, the `.msh` recipe block, OpenFOAM roles, physical groups | 171 |
  | `interchange.md` (Readers and interchange) | readers, network interchange | 386 |
  | `study-runner.md` (Studies) | the study runner | 144 |
  | `errors.md` (Errors and codes) | errors | 405 |
  | `agent.md` (Agent and CLI) | schema and limits, describe and preview, advice and the CLI, the manifest | 338 |

  Units and types went to *Building a network*, the first page a script
  needs.
- **Two names changed:** `cross-sections.md` and `study-runner.md`, not
  `sections.md` and `studies.md`.  Essens names a document by its file
  name, and the guide has both (lint: `AlreadyExists`, duplicate
  document ids).
- **`API.md`:** the intro, the figure, a table of the pages, and
  *Every public name*: the 87 old anchors, then the index, which the
  tool generates and `--check` compares.  The index has the 118 names of
  `docs/api-1.0.json`, each once, with its modules.  For a class or
  function, the first sentence of its own docstring; for a value, its
  kind from the inventory.  The link goes to its entry, a heading that
  names it in code, or the section of its module's page that mentions
  it most.  20 names no section mentions link their module's page:
  `BoundaryType`, `BundleSpec`, `CrossSection`, `LayerSpec`,
  `MaterialGraph`, `Shape` (`hexmesh.core`); `FillResult`;
  `FORMATTERS`, `PART_TYPES`; `jsonable`; and `canonical`,
  `case_stage`, `port_type`, `preflight`, `run_stage`, `STAGES`,
  `status`, `Study`, `topology_key`, `variant_hash` (`hexmesh.study`).
  Step 4 can give them a line where they belong.
- **The old anchors land on GitHub, not on the site.**  Essens 0.1.6
  still drops an `<a id>` (as 0.1.5 did, the Essens note).  So do the
  GUIDE's hidden anchors (decision 0070's form), which no link uses.
  On the site, the one link to an old anchor from a page was the
  CHANGELOG's (`API.md#errors-hexmesherrors`); it now points to
  `docs/api/errors.md`.  The links in records are in code spans, not
  links.  Old links from outside the repository go to GitHub's
  `API.md`, where the anchors work.
- **Inbound links:** 149 links into `API.md#…` in the README and the
  guide now go to the pages; the gallery's `api_anchors` reads the
  pages.  Records keep theirs.
- **Sidebar:** `API.md`, then *API by area*, folded, in reading order
  (`ORDER`).  `ci_changes`: `docs/api/*.md` are user pages, and the
  four tests that read them are docs tests: `test_api_headings`, the
  limits table, the error codes, and the fittings check.

**Step 4, the tools** (2026-12-09).
- **`<details>` on Essens 0.1.6** (the release archive, not the local
  source build): not folded, `HtmlNotRead`, the summary a stray
  paragraph (the Essens note).  So *Details* is a plain subsection,
  `**Details**`, as decision 0072's *Verified vs. assumed* provides.
- **Parameter tables are generated in part.**  Under `**Parameters**`,
  a table `| Name | Type | Default | Meaning |`: `api_headings.py`
  writes Type and Default from the signature ("required" without a
  default), keeps Meaning, and `--check` fails when the rows' names
  aren't the signature's, in order.  So a table can't drift from the
  code, as the blocks can't.  The interchange page's one table
  (`to_assembly`) was converted first.
- **The examples run:** `tests/project/test_api_examples.py` runs each
  page's `python` blocks in order, in one namespace and a temporary
  folder, signature blocks and doctests aside.  Two are exempt, with
  their reasons: the study runner's (it needs a study file) and the
  PCF model's (a PCF file).  Five failed at first; four lacked an
  import or an assembly, now given.  The errors example said
  `"fitting": 1`; the code says 0 for the first fitting, now shown.
- **Found:** `write_openfoam("foam/pipe.msh")` into a missing folder
  fails in the role manifest, `FileNotFoundError` on a temporary name
  (`foam/.pipe.roles.json.…`).  `write` raises gmsh's `Unable to open
  file`.  The example writes into the current folder.  Proposed
  follow-up: both raise one `AssemblyError` naming the folder (out of
  scope here: no API change).

**Step 4, fittings** (2026-12-10).  Every entry: one line, the
signature, a minimal example (each validates; the page's examples start
from one shared block), **Parameters** (all rows; types and defaults
generated), **Returns**, **Raises** where the text named codes,
**Limits** tables, **Details**, **Background**.
- The overview's grading, termination and switch-class prose became
  three short sections with tables.  The tee's equal-tee and duct-tap
  material became `####` subsections under it.
- Numbers moved to tables: the lateral ratios, the offset-tap and
  full-width-tap SJ, the switch's shear table, the wye's shell limits
  and chord errors, the miter quality, the twist tiers.
- Records: 37 inline citations on the page before, now in one
  **Background** line per entry.
- Removed as history: "`twist=0` meshes exactly as before", the same
  for `offset=0`, "the form before 0.8", "planned for 1.x", "until its
  layout redesign".
- Checked by diff: every number of the old page is on the new one.

**Step 4, cross-sections** (2026-12-10).  The four long `####
\`.core(…)\`` headings are one entry, `PipeSpec.core`, with short
subsections (circular core, `first_cell` under refinement, rectangular
core, H core, O-H rectangle).  New entries with generated signatures:
`PipeSpec.shell`, `PipeSpec.with_radii`, `PipeSpec.to_dict`,
`PipeSpec.from_dict`, `CircleShape`, `RectShape`; the tool now looks in
`hexmesh.core.shape` (where `RectShape` lives).  The fitting support
scattered over four paragraphs is one table, and the cell counts another.
The old page put `Tee` in both "every outline circular" and "rectangular
cores (duct taps)"; the table says `Tee` as a pipe tee for the first.
Removed as history: "Since 0.4.0", "the default before 0.4.0",
"`.square_shell()` is gone" (a saved one still loads, kept).

**Step 4, building a network** (2026-12-10).  The `Assembly` method
tables held whole paragraphs in cells (`mesh`'s was one cell of about
330 words).  Entries now: `Assembly.add`, `close`, `prepend`,
`extend_open_ends`, `validate`, `mesh`, `to_mesh`, `write`,
`write_openfoam`, `refined`, `from_nozzle`, with generated signatures;
the small members stay in one table under `Assembly`, and the saved
file's versions are a table.  `Mesh`, `AssemblyError` and `Interface`
lost their backticked headings.  `refined(k)`'s fields are a table.
Found: the tool wrote `API.md` first, so its index read the pages before
their rewrite and a second run changed it; now `API.md` is last.

**Step 4, meshing and quality** (2026-12-10).  Entries: `check_quality`,
`QualityReport`, `Assembly.corrections` (its keys a table),
`Assembly.notices`, `hex_all_metrics` and `read_recipe` (generated
signatures).  The examples mesh a tee in a `Session` and read its
recipe.  The boundary-role helpers aren't in the 1.0 inventory, so they
stay a table under their module.  The quality targets and the physical
groups are tables.

**Step 4, studies** (2026-12-10).  Entries: `load_study`, `run`,
`status`, `export`; the stages, statuses, manifest, aligned arrays and
OpenFOAM runners are tables, and the other names (`Study`, `STAGES`,
`preflight`, `case_stage`, `run_stage`, `variant_hash`, `canonical`,
`topology_key`) one table.  The example now writes its own study (a
JSON template with a `$L` placeholder, a two-length grid) and runs
preflight, so its exemption in `test_api_examples.py` is gone.  `run`'s
`keep_going` and `log` are described from its docstring.

**Step 4, readers and interchange** (2026-12-10).  Every entry has a
parameter table now; `read_bathymetry`'s meanings come from its
docstring (the page had none).  Units, junction kinds, `to_model`'s
mapping and the join errors are tables.  The page's examples start from
a short PCF line they write themselves, and a seabed grid, so the last
exemption in `test_api_examples.py` is gone.  **Found:** the old
operations example passed the selection to `build` positionally
(`ix.build(m, pipe, m.select(…))`), but `selection` is keyword-only: it
would raise `TypeError`.  The example now says `selection=`.

**Step 4, errors and codes** (2026-12-10).  The prose before the codes
table is entries: `HexmeshError` (its fields), the classes,
`InternalError`, `GmshUnavailable` (what works without gmsh, a table),
`HexmeshWarning` (an example that catches `angle_looks_like_radians`).
The codes table stays under `## Errors`, where `test_errors` reads it.
**Exception to "no inline record citation":** nine rules in the codes
table cite tasks (`(task 0147)`, …).  The table's rule text is
`hexmesh.errors.CODES`' own, library data like docstrings, which this
task leaves alone; the table says so.  Proposed follow-up with 0188's
docstring work: drop record citations from `CODES`.

**Step 4, agent and CLI** (2026-12-10).  Entries `agent.schema`,
`agent.describe`, `agent.preview`, `agent.advise`, `agent.apply`,
`agent.manifest`, with signatures; the limits, CLI and manifest tables
carried over byte for byte (`test_agent_schema` reads the limits).  The
`>>>` doctests referred to a `wye_example` and an `asm` they never made,
and the examples test skips doctests, so nothing ran them; they are now
examples that run, outputs as comments (checked).  `preview` shows the
CLI line instead: it needs matplotlib, from an extra.  Two tool fixes:
- **Ambiguous names.**  `### describe` resolved to
  `hexmesh.interchange.describe`, and `### manifest` to the
  `hexmesh.study.manifest` module (the search order).  The tool now
  passes over modules, and takes an `agent.` prefix as it takes `pcf.`.
- **Index links to entries.**  A dotted entry heading ending in the name
  (`agent.advise`) now counts as the name's entry; before, `advise`,
  `apply` and `manifest` linked the `##` section whose heading named them
  in code.

**Step 6, the form test** (2026-12-10).  `test_docs_form.PAGES` adds
`API.md` and `docs/api/*.md`.  Prose under an entry's **Details** (to
the next heading or **Background**) is exempt from the 60-word limit, as
decision 0072 point 4 allows, with a test of that rule.  Six paragraphs
were over and became tables or lists: the H core's grading
(cross-sections), and in fittings the reducer's profiles, the equal
tee's quality, and the duct taps' full-width, shoe and H-main notes.  No
exceptions added.  The site builds (397 pages, links and anchors
checked).

**Step 5, the figures** (2026-12-10).  `docs/gallery/api_figures.py`
draws four, `docs/gallery/img/api_{tee,bends,wye,reducer}.png`, from the
library's own geometry and without GMSH: the fittings are added to an
assembly, and each picture is the stations' outer outlines (a mitre cut
stretched by its path's `stretch`), the centrelines and the open ends'
patch names, projected on a plane, with the parameters' dimensions.  So
they change with the code; two runs give the same bytes (no software
tag).  White cards, as the gallery's, for light and dark pages; alt
text says what each shows.
- `Tee`: the ports, `run_length`, `branch_length`, `branch_radius`;
  `angle=60`; `offset` and `roll` seen down the inlet.
- `Bend`: `radius`, `angle`, `roll`; `Elbow` long and short (1.5 D,
  1 D); `MiterBend` with one cut and three.  `Elbow` and `MiterBend`
  link to it.
- `Wye`: the ports, `angle`, the lengths; `roll` seen down the inlet.
- `Reducer`: a cone, `Profile.cosine(0.25)`; `Transition` from above and
  down the inlet.  `Transition` links to it.
- `PipeSpec`: 0219's annotated cross-section, reused with its alt text.
The script reads two private helpers (`agent._describe.junction_centre`,
`agent._preview.outline`), as `docs/gallery` scripts may.  The gallery's
mesh thumbnails were not reused: they show the mesh, not the
parameters.

**CI on 199bec6** (2026-12-10): `test_api_headings` failed everywhere
else.  Python 3.15 gives a dataclass without a docstring a lazy
`_AutoDocstring` object, not a str, so `cleandoc` raised; 3.11 gives a
str, the signature, which the index printed as `Study`'s summary.  The
tool now treats both as no docstring (`Study`: —).  On Windows the
tool's "…" came out in the console code page and the test read UTF-8:
the tool now writes UTF-8 and the test reads it so.  Checked locally on
3.12 and on 3.14 (uv); 3.15 isn't installed here.

## Questions for design

## Outcome

Done 2026-12-10, in commits after 0103701 (one per step, one per
page in step 4).

**Files.**  `API.md` (the figure, the pages, the index of every public
name); `docs/api/{network,cross-sections,fittings,meshing,interchange,
study-runner,errors,agent}.md`; `tools/api_headings.py` (short headings,
signature blocks, parameter tables' types and defaults, the index;
`--check`); `docs/gallery/api_figures.py` and
`docs/gallery/img/api_{tee,bends,wye,reducer}.png`; tests
`test_api_examples.py` (new: every page's examples run, in order, none
exempt), `test_api_headings.py`, `test_docs_form.py` (the API pages,
*Details* exempt); `docs/site.py` (the *API* group);
`tools/ci_changes.py` (user pages, the docs tests); the Essens note.

**Step 1's table, after** (the same measure; citations outside fences,
and those outside a *Background* line):

| page | lines | entries | longest heading | citations | outside Background | long paragraphs | long list items |
|---|---|---|---|---|---|---|---|
| `API.md` | 171 | 0 | 17 | 18 | 18 | 0 | 0 |
| `docs/api/agent.md` | 471 | 8 | 73 | 9 | 0 | 0 | 3 |
| `docs/api/cross-sections.md` | 480 | 8 | 27 | 14 | 0 | 0 | 5 |
| `docs/api/errors.md` | 442 | 6 | 25 | 8 | 6 | 0 | 0 |
| `docs/api/fittings.md` | 1145 | 14 | 17 | 23 | 0 | 0 | 15 |
| `docs/api/interchange.md` | 570 | 9 | 43 | 6 | 1 | 0 | 2 |
| `docs/api/meshing.md` | 276 | 6 | 23 | 5 | 0 | 0 | 0 |
| `docs/api/network.md` | 867 | 19 | 40 | 18 | 0 | 0 | 3 |
| `docs/api/study-runner.md` | 281 | 6 | 43 | 4 | 1 | 0 | 1 |
| **total** | 4703 | 76 | | 105 | 26 | 0 | 29 |

| | before | after |
|---|---|---|
| pages | 1 | 9 |
| lines | 2 513 | 4 703 (tables, signature blocks, examples) |
| longest heading | 619 characters (`Tee`'s signature) | 17 for an entry; 73 for a `##` section |
| record citations | 129, in the text | 105; 26 outside *Background* (below) |
| prose paragraphs over 60 words | 27 | 0 (the form test) |
| list items over 60 words | 36 | 29 |
| examples run by a test | none | all, on every page |

**Acceptance.**
- Headings: every entry heading is its name (`agent.`, `pcf.` and
  `Assembly.` prefixes as qualified names); `--check` passes.
- `API.md` is the figure and the index, 118 names, each once.  **Old
  anchors land on GitHub, not on the site:** Essens 0.1.6 drops `<a id>`
  (step 3; the Essens note).  No link in the tree uses one.
- 59 entries with a signature, each with a parameter table (no-parameter
  ones say so); numbers are in tables.  **26 citations stay outside
  *Background*,** none hand-written prose: 18 in the index's summaries,
  the docstrings' first sentences (task 0188's area); 6 in the codes
  table, `CODES`' own rule text; 2 links to the PCF and OpenFOAM
  integration notes, which are references, not records.
- `docs/api-1.0.json`: unchanged (`git diff 0103701` is empty).
- The figures: step 5.  Screenshots of the Tee entry on the site
  (headless Chromium, 1 400 px; the site's figure is a white card in
  both): ![Tee, light](img/0231-tee-light.png)
  ![Tee, dark](img/0231-tee-dark.png)

**Measurements.**  Site: 397 pages, links and anchors checked.  Tests:
the docs tests, `tests/agent` and `tests/core/test_errors.py` pass (271
in the last run).  The figures redraw to the same bytes.

**Surprises.**
- The doctests on the agent page used objects they never made; nothing
  ran them (step 4).
- `### describe` resolved to `hexmesh.interchange.describe`, and
  `### manifest` to a module; the tool now skips modules and takes an
  `agent.` prefix.
- Headless Chromium paints a blank frame when it scrolls to a fragment;
  the screenshots are crops of a full-height one.

**Proposed follow-ups.**
1. Essens: keep `<a id>` (old anchors on the site); the Essens note has
   it.
2. Task 0188: drop record citations from the docstrings' first
   sentences and from `CODES`' rules.
3. `write_openfoam` and `write` into a missing folder: one coded
   `AssemblyError` naming the folder (step 4).
4. The form test counts prose paragraphs only; 29 list items run over
   60 words, 15 of them in `fittings.md`.  Count list items too?
5. 10 names no section mentions still link their module's page:
   `BoundaryType`, `BundleSpec`, `CrossSection`, `FillResult`,
   `FORMATTERS`, `jsonable`, `LayerSpec`, `MaterialGraph`,
   `PART_TYPES`, `port_type` (20 before step 4).
