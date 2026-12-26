# Design decisions

One record per design decision: what was decided, why, and what was
rejected.  Records are written in design sessions, and they are the only way
`DESIGN.md` changes.

| Document | Holds | Changed by |
|---|---|---|
| [`DESIGN.md`](../../DESIGN.md) | Rules | Design session, only through an accepted decision |
| [`RESEARCH.md`](../RESEARCH.md) | Evidence: sources, formulas, measurements | Design session |
| `decisions/NNNN-*.md` | Why: options, choice, consequences | Design session |
| [`tasks/NNNN-*.md`](../tasks/) | What: work, acceptance, findings | Design session writes; coding agent refines and reports |

## Index

| Decision | Title | Status |
|---|---|---|
| [0001](0001-complete-assembly-prototype.md) | Complete A5/A7 in the assembly prototype | accepted |
| [0002](0002-equipment-nozzle-boundaries.md) | Equipment nozzles as network boundaries | accepted |
| [0003](0003-drum-body-and-shell-nozzles.md) | Drum bodies, shell nozzles and density changes | proposed |
| [0004](0004-retire-legacy-api.md) | Retire the legacy API | accepted |
| [0005](0005-n-outer-as-sub-partition.md) | `n_outer = 8` as a sub-partition of the 4-corner grid | accepted (exact core cuts required) |
| [0006](0006-layer-stack-changes-in-sweeps.md) | Layer-stack changes inside sweep fittings | accepted |
| [0007](0007-alternative-realisation-backends.md) | Alternative realisation backends (Cubit rejected) | proposed |
| [0008](0008-profiled-sweep.md) | Profiled sweep: a varying-radius fitting | accepted |
| [0009](0009-rectangular-sections-and-transitions.md) | Rectangular sections and circle ↔ rectangle transitions | accepted |
| [0010](0010-section-symmetry-period.md) | Corner identity by index and the section symmetry period P | accepted |
| [0011](0011-port-face-signatures-and-switch-strategies.md) | Port-face signatures and topology-switch strategies | accepted |
| [0012](0012-openfoam-validation-cases.md) | OpenFOAM verification and validation cases | accepted |
| [0013](0013-openfoam-group-names-and-boundary-roles.md) | OpenFOAM output: group names and boundary roles | accepted |
| [0014](0014-test-infrastructure.md) | Test infrastructure: parallel runs and shared-machine rules | accepted |
| [0015](0015-exact-straight-slabs-and-convergence-studies.md) | Exact walls in straight slabs, and how convergence is judged | accepted |
| [0016](0016-class-1-granularity-and-grading-changes.md) | Class-1 granularity, and grading changes across a sweep | accepted |
| [0017](0017-wye-junction-prototype.md) | Y-junction (wye): prototype first, quality limit after measurement | accepted |
| [0018](0018-future-vascular-networks.md) | Future expansion: idealised vascular networks | proposed (future) |
| [0019](0019-future-agent-sdk.md) | Future expansion: an agent SDK (hexmesh driven by AI tool calls) | proposed (future) |
| [0020](0020-build-time-scaling-and-parallelism.md) | Build time grows linearly with the model; parallelism only across jobs | accepted |
| [0021](0021-future-flow-restrictions.md) | Future expansion: flow restrictions (orifices, nozzles, venturis, and beyond) | proposed (future) |
| [0022](0022-oh-core-convergence-order.md) | Convergence order of the O-H section, and a self-similar core square | proposed |
| [0023](0023-pcf-branched-networks-insulation-equipment.md) | PCF input: branched networks, junctions, insulation and equipment | accepted |
| [0024](0024-api-ergonomics.md) | API ergonomics: port names, absolute orientation, angle units, axial cell size | accepted |
| [0025](0025-study-runner.md) | Study runner: many variants from one template, in parallel jobs | accepted |
| [0026](0026-layer-outlines.md) | Layer outlines: shells of any shape | accepted |
| [0027](0027-duct-tees.md) | Tees in rectangular ducts | accepted |
| [0028](0028-multi-layer-junctions.md) | Multi-layer junctions: insulation and pipe walls through tees and wyes | accepted |
| [0029](0029-wall-exactness-by-node-projection.md) | Wall exactness by node projection where no exact OCC surface fits | accepted |
| [0030](0030-future-simulation-suite.md) | Future expansion: hexmesh as one generator in a multi-domain study and surrogate suite | proposed (future) |
| [0031](0031-general-branch-junctions.md) | General branch junctions: laterals, offset taps and arbitrary roll | accepted |
| [0032](0032-network-interchange.md) | Network interchange: importers, a network model, a network document, one builder | proposed (work in progress) |
| [0033](0033-duct-tap-topology.md) | Junction layout for duct taps narrower than their face (and round taps on ducts) | accepted (B, pillowed tap) |
| [0034](0034-secondary-solvers.md) | Secondary solvers for code-to-code comparison (FEniCSx, Nek5000/NekRS), and second-order mesh export | accepted in part (FEniCSx, second-order export; Nek proposed) |
| [0035](0035-future-pipe-in-pipe-and-multi-core-sections.md) | Future expansion: pipe-in-pipe and multi-core sections (umbilicals, bundles) | proposed (future) |
| [0036](0036-cartesian-rectangular-section.md) | A Cartesian (H) rectangular section, and the O-H ↔ H switch | accepted (H the default duct face) |
| [0037](0037-capability-boundaries.md) | Capability boundaries: sections own their layout, shapes own their behaviour | accepted (`sections` its own package) |
| [0038](0038-mesh-files-carry-their-recipe.md) | Mesh files carry their recipe (a `$Comments` block: logo, generated by, the assembly description) | accepted (with the logo; OpenFOAM banner and network source deferred) |
| [0039](0039-platform-support.md) | Platform support: meshing on Linux, macOS, Windows; OpenFOAM through Linux, WSL or Docker | accepted |
| [0040](0040-user-agents-network-design-and-resolution.md) | Agents for users: network design and resolution first (decision 0019's first stage) | accepted |
| [0041](0041-per-side-counts-on-rectangles.md) | Per-side counts on rectangles next to circles and shells | accepted |
| [0042](0042-road-to-1-0.md) | The road to 1.0: what 1.0 promises, and what must be true first | accepted |
| [0043](0043-wye-layout-redesign.md) | The wye-layout redesign: equal tees, asymmetric and unequal daughters, creases | accepted (measure first) |
| [0044](0044-volunteer-runs.md) | Volunteer runs: heavy validation cases that others can run and we can check | accepted |
| [0045](0045-rounded-branch-intersections.md) | Rounded branch intersections: forged tees with a radiused crotch | proposed |
| [0046](0046-gmsh-meshes-hexmesh-corrects.md) | gmsh meshes; hexmesh corrects node positions and says so | accepted |
| [0047](0047-length-units.md) | Length units: plain constants in `hexmesh.units`, metres underneath | accepted |
| [0048](0048-branches-on-curved-vessels.md) | Branches on curved vessels: placing junctions along a centreline | proposed |
| [0049](0049-docs-site-from-markdown.md) | A docs site rendered from the Markdown by Essens | accepted |
| [0050](0050-documents-as-units.md) | Documentation as units: features, applications and validation cases | accepted |
| [0051](0051-design-9-remaining-rows.md) | DESIGN §9's last rows: the pipe tee's circular shells, for 1.0 | accepted |
| [0052](0052-ci-gates-main.md) | CI gates `main`; platform rules as tests | accepted |
| [0053](0053-api-hardening-before-freeze.md) | Three API changes before the freeze: keyword-only arguments, copy-on-write specs, named outlets | accepted |
| [0054](0054-validation-needs-a-checkout.md) | Validation runs from a source checkout; the docs say so first, on every platform | accepted |
| [0055](0055-cards-for-every-case-ci-without-openfoam.md) | A card for every validation case and one command to re-run it; CI without OpenFOAM, a local check | accepted (other solvers: proposed) |
| [0056](0056-other-solvers-mesh-formats.md) | Meshes for other solvers: `.unv` experimental, checked with code_saturne; CGNS checked; no Fluent writer for now | accepted |
| [0057](0057-two-kinds-validation-and-export-checks.md) | Two kinds of checks: validation (OpenFOAM) and export checks (one consumer per format: FEniCSx, code_saturne, SU2); export checks before 1.0 | accepted |
| [0058](0058-diagnosis-ladder-and-user-hints.md) | When a validation case misses: a diagnosis ladder (converged, setup, solver, model, discretisation), and its findings as user hints; before 1.0 | accepted |
| [0059](0059-after-1-0-roadmap.md) | After 1.0: F (mesh quality), then C's additive part (vascular, pipe-in-pipe), then B (geometry) in 1.x; the general section makes 2.0; D (agent SDK, surrogate suite) after it | accepted (open items) |
| [0060](0060-validation-readable-and-solver-neutral.md) | Validation people can read and other solvers can run: a case sheet, standard plots, a staged pipeline (mesh, setup, run, extract, evaluate, plot), bundles | accepted |
| [0061](0061-cli-ergonomics.md) | Two clear front doors (`hexmesh`, `python3 -m validation`), Markdown output with `--json` for agents, a next step after every command; validation and volunteer levels as one story; before 1.0 | accepted |
| [0062](0062-maintainability-before-1-0.md) | Maintainability before 1.0: ruff lint ratchet, a reading map, mypy on the public modules, the long geometry functions split, one validation driver interface | accepted |
| [0063](0063-gates-at-realised-conditions-compare-series.md) | Gates judged at the conditions a run realised (flow, Re; geometry as specified), for every solver; `compare` takes whole series and never mixes solvers' levels | accepted |
| [0064](0064-typed-public-api-and-reference.md) | The public API's types as a promise: complete, precise annotations (`hexmesh.types`), API.md's headings generated from them, users told; before 1.0 | accepted |
| [0065](0065-docs-site-visual-profile.md) | The docs site's visual profile: Essens's stylesheet with hexmesh's material colours (fluid, steel, insulation), system faces, the O-H mark; simple.css goes (supersedes 0049 item 5) | accepted |
| [0066](0066-ci-fast-path-for-records-and-docs-deploy.md) | Record-only pushes (decisions, tasks, integration notes, RESEARCH, CHANGELOG) get one fast CI job behind a `tests passed` gate; the docs site is checked on `next` and deployed from `main` (amends 0052) | accepted |
| [0067](0067-docs-paths-to-first-use-and-diagrams.md) | Every kind of reader gets a path that ends with something running (a first simulation and a no-code PCF page added), one install story, a user glossary; diagrams as Mermaid fences, pictures for geometry | accepted |
| [0068](0068-write-openfoam-case-out-of-1-0.md) | `write_openfoam_case` writes no runnable case: deprecated, out of the 1.0 promise, removed before 1.0; *Your first simulation* shows the case files instead | accepted |
| [0069](0069-no-code-path-follow-ups.md) | After the first-use pages: `hexmesh build --openfoam` (MSH 2.2 + roles), strict spec files (every API key read, unknown keys rejected), five `hexmesh.study.openfoam` helpers in the 1.0 promise; `split_regions` uses `-cellZonesOnly` | accepted |
| [0070](0070-docs-visual-first-reader-grouping.md) | User docs visual first (figures, lists, tables; short paragraphs, checked by a test); the site's sidebar grouped by reader; a *Concepts* page; first simulation earlier in the path; the README as a front page | accepted |
| [0071](0071-ci-docs-tier.md) | CI: a *docs* tier (records and user pages only) runs lint, the docs tests on one runner and the site build, which its gate includes; amends 0066 | accepted |
| [0072](0072-api-reference-readable.md) | The API reference readable at a glance: short headings with the generated signature below (amends 0064), one entry shape (parameter tables, limits tables, *Details*, *Background*), pages by area under `docs/api/`, figures for geometric entries; 0070's rule extends to it | accepted |
| [0073](0073-missed-before-volunteer-level-and-gate-references.md) | A validation case may be `missed` before its volunteer level when every stored level misses and refinement moves away; a quantity is gated only against a reference that resolves the gate, else reported (task 0079's U_B); amends 0012 | accepted |
| [0074](0074-vattenfall-les-not-a-1-0-criterion.md) | The Vattenfall LES (task 0202) doesn't hold 1.0: the case ships `in progress` with k1 reported and the card offered; stage (a), task 0120, still does; amends 0042 and 0059 | accepted |
| [0075](0075-no-runs-beyond-this-machine-before-1-0.md) | No run beyond the project's machine (about two days on 4 cores) holds 1.0: the tee's fixed-wall level 2 (0186) and its diagnosis (0187) move to 1.x; the tee ships as reported with its open question stated, its picture and bundle on level 1; amends 0042 and 0058 | accepted |
| [0076](0076-kth-duct-not-a-1-0-criterion.md) | The KTH duct (task 0180) doesn't hold 1.0: it ships `planned` and lands in 1.x; 1.0's new cases are 0079 and 0120; amends 0042 and 0075 | accepted |
| [0077](0077-reach-at-1-0.md) | Reach at 1.0: issue forms and Discussions, PyPI tried again, a try-it notebook, dark pictures, a Zenodo DOI, posts at the tag; a JOSS paper after; amends 0042 and 0059 | accepted |
| [0078](0078-after-1-0-flexibility-modularity-studies.md) | After 1.0: theme G first (convergence assessment in `hexmesh.study`, caching by fingerprint), then F → C → B → 2.0 → D; local refinement within the structured limit; modularity through 0030's layers, no rewrite; amends 0059 | accepted (tasks after 1.0) |
| [0079](0079-advise-wall-functions-in-theme-g.md) | Wall functions in `advise` after 1.0, with theme G: Spalding only, y⁺ 25–50 (refused below 20), the wall cell held across study levels, junctions warned; amends 0040 | accepted (task after 1.0) |
| [0080](0080-user-guide-before-1-0-promise-one-way-in.md) | The user guide before 1.0, after a review: a promise first (`WHY.md` on the path), one way in on `GUIDE.md`, where to ask when stuck, the first case as a folder to copy, a *material interface* glossary entry; extended to the gallery (each case's result and flow, the examples' code, a clean footer) the validation pages (sheet, scorecard, a maintainers' page) the API reference (parameters by use, every parameter explained, summaries in words) the volunteer page (a form to send a result, a place to ask) the `hexmesh` command (`advise`'s inputs written down, output shown, named outlets) the docs site (link previews, a 404 page, a sitemap, search decided) and the README (a front page that ends at *Documentation*, who it's for); amends 0067 and 0070 | accepted |
| [0081](0081-developer-agent-setup.md) | Agent setup for hexmesh developers: CLAUDE.md for every developer (Claude Code only, no `AGENTS.md`), the machine's rules in a git-ignored `CLAUDE.local.md`, the checks before a push as code, five skills including push and promote, a read-only allow-list, in CONTRIBUTING; before 1.0 | accepted |
| [0082](0082-gmsh-5-before-1-0.md) | gmsh 5 supported before 1.0, next to 4.12 and up: gmsh's arrays adapted in one place, every written format set explicitly, the *Volume 4* failure understood first, CI on both, `gmsh>=4.12,<6`; amends 0042 | accepted |
| [0083](0083-ci-macos-not-gating.md) | CI: macOS runs on every full push but doesn't gate promotion (GitHub's macOS arm64 capacity); a release still needs it green; amends 0052 | accepted |
| [0084](0084-shape-variants-one-mesh-layout.md) | Shape variants on one mesh layout: a preflight check that a sweep keeps one topology key, a warm start from a neighbouring variant's solution, the docs; outside the 1.0 promise | accepted |
| [0085](0085-centreline-graph-importer.md) | Networks from a centreline graph: a plain JSON format first (VMTK later), junction rules from the skeleton literature, a writer for round trips; outside the 1.0 promise | accepted |
| [0086](0086-head-prototype.md) | A `Head` prototype before 1.0: half a cubed sphere on the O-H port, three profiles measured, not exported; settles 0003 case 1 in part | accepted |
| [0087](0087-public-head-and-vessel-examples.md) | A public `Head` before 1.0, outside the promise (hemispherical, ellipsoidal, torispherical as they pass 0270; closes an outlet or the inlet; closed networks valid; constant-thickness layers), and two insulated vessels: a sphere and a tank | accepted |
| [0088](0088-visitor-numbers.md) | Visitor numbers: archive GitHub's 14-day repository traffic daily on a `traffic` branch before the 1.0 posts (option B); no counter on the site | accepted |
| [0089](0089-checkmesh-skewness-and-gradients.md) | Before 1.0: report `checkMesh`'s skewness (interior and boundary) and warn past 4; probe the wye's crotch wall, which fails it as `n_arc` rises; advise the least-squares gradient | accepted |
| [0090](0090-wye-meshed-sj-reject.md) | Before 1.0: `mesh()` refuses a wye whose meshed corner SJ is below `PREDICTED_SJ_MIN` (reject tier only, option A); task 0276 found the 120° wye falling to 0.004 unwarned | accepted |
| [0091](0091-separation-plane-wye-probe.md) | After 1.0: probe the separation-plane wye (Decroocq's topology, Marcinnó's geometry) on `n_outer = 8` ports, which already carry the midline split; gates fixed now (worst SJ ≥ 0.3, `checkMesh` skewness < 4 at `n_arc` 16, exact crease) | accepted |

## Future expansions

Directions the user wants kept open, recorded as `proposed` decisions
with no tasks.  Each lists constraints that new decisions are checked
against (template, *Consequences*).

| Decision | Expansion |
|---|---|
| [0018](0018-future-vascular-networks.md) | Idealised vascular networks (centrelines + radius, bifurcations, VMTK input) |
| [0019](0019-future-agent-sdk.md) | Agent SDK: tool interface over the network JSON (schema, structured errors, preview, build jobs) |
| [0021](0021-future-flow-restrictions.md) | Flow restrictions, staged: profiles (stage 0) → orifice plates → bevels and rounded entries → eccentric, segmental, cone meters → non-swept devices |
| [0030](0030-future-simulation-suite.md) | A multi-domain study and surrogate suite with hexmesh as one generator (layers: generators, solver adapters, study engine, datasets, surrogates, V&V; versioned contracts) |
| [0035](0035-future-pipe-in-pipe-and-multi-core-sections.md) | Pipe-in-pipe (second fluid layer, bulkheads) → multi-core sections (cell-decomposed, per-inclusion stacks) → routes and helical lay; no junctions |

On hold, not yet recorded (discussed 2026-10-26): drum heads and closed
vessels (a `Head` fitting as half a cubed-sphere O-grid; spheres as two
heads), split from decision 0003 option A.

## The loop

1. **Design session.**  Discuss.  When a question is settled, write or
   update a decision record and the tasks that follow from it.  An
   unsettled question stays a `proposed` decision, or an entry in DESIGN
   §10 "Open decisions"; it gets no tasks.
2. **Coding session.**  The coding agent works `ready` tasks (see
   [`tasks/README.md`](../tasks/README.md#working-a-task-coding-agent)).  It
   may refine a task's steps, but not decisions or `DESIGN.md`.  Design
   questions and proposed DESIGN wording go in the task's **Questions for
   design**, and the task becomes `blocked`.
3. **Next design session.**  Start by reading every task that is `blocked`
   or newly `done`.  Move measurements into `RESEARCH.md`, answer
   questions, update or supersede decisions, and apply accepted DESIGN
   wording.

A task without a link to an accepted decision or a DESIGN rule is not
ready.

## Statuses

- `proposed`: under discussion; no tasks may depend on it.
- `accepted`: in force; tasks may be written from it.
- `rejected`: kept for the reasoning; say why.
- `superseded by NNNN`: replaced; kept for history.

## Template

```markdown
# NNNN — Title

- **Status:** proposed | accepted | rejected | superseded by NNNN
- **Date:** YYYY-MM-DD
- **Tasks:** NNNN, … | none

## Context

The problem and constraints.  Link DESIGN.md and RESEARCH.md sections.

## Options

### A. …
Trade-offs.

### B. …
Trade-offs.

## Decision

What was chosen and why.  For `proposed`: the recommendation and what
must be settled first.

## Consequences

DESIGN.md changes (exact sections), new tasks, what becomes harder.
Effect on future expansions (see "Future expansions"): none, or which
constraint is affected and how.

## Verified vs. assumed

Which claims are measured or checked, and which are reasoning or
unverified.
```
