# Tasks

One file per unit of work for the coding agent.  Every task traces back to
an **accepted** decision in [`../decisions/`](../decisions/) or to a rule in
[`DESIGN.md`](../../DESIGN.md).  The process is described in
[`../decisions/README.md`](../decisions/README.md#the-loop).

## Index

Two tables.  A task is **validation** when its file carries a
`- **Category:** Vn` line (decision 0012; the gallery's coverage matrix
reads it); everything else is **development**.  Numbers are shared.

### Development

| Task | Title | Status | Decision |
|---|---|---|---|
| [0000](0000-keep-face-grading.md) | Keep face-builder grading through meshing (bug fix) | done | 0001 |
| [0001](0001-axial-grading.md) | Axial grading per fitting | done | 0001 |
| [0002](0002-first-cell-height.md) | Radial grading from first-cell height | done | 0001 |
| [0003](0003-cell-count.md) | Exact cell count before GMSH | done | 0001 |
| [0004](0004-quality-per-fitting.md) | Quality report per fitting, with hex metrics | done | 0001 |
| [0005](0005-openfoam-output.md) | OpenFOAM-compatible output | done | 0001 |
| [0006](0006-intent-serialization.md) | Save and load the network description (Intent layer) | done | 0001 |
| [0007](0007-topology-invariance-test.md) | Test that topology is unchanged across geometry variants | done | 0001 |
| [0008](0008-open-end-extensions.md) | Inlet and outlet extensions | done | 0001 |
| [0009](0009-per-fitting-wall-patches.md) | Per-fitting wall patches | done | 0001 |
| [0010](0010-equipment-nozzle-boundaries.md) | Equipment nozzles as network boundaries | done | 0002 |
| [0011](0011-assembly-independent-of-legacy.md) | Assembly independent of legacy code | done | 0004 |
| [0012](0012-miter-bend-and-elbow.md) | Miter bends and standard elbows | done | 0004 |
| [0013](0013-reducer-expander.md) | Reducer, expander and transition | done | 0004 |
| [0014](0014-spline-pipe.md) | Spline pipe | done | 0004 |
| [0015](0015-io-on-assembly.md) | PCF and bathymetry readers build an Assembly | done | 0004 |
| [0016](0016-public-api-and-examples.md) | Public API, examples and docs on the assembly | done | 0004 |
| [0017](0017-delete-legacy.md) | Delete the legacy code | done | 0004 |
| [0018](0018-layer-termination-in-sweep.md) | Layer termination in `Sweep` (insulation stops and starts) | done | 0006 |
| [0019](0019-port-face-signatures-and-classifier.md) | Port-face signatures and the topology-switch classifier | done | 0011 |
| [0021](0021-pcf-reader-spec-conformance.md) | PCF reader: conform to the PCF reference guide (bug fixes) | done | 0004 |
| [0022](0022-rename-interface-groups.md) | Rename material-interface groups to `interface_<inner>_<outer>` | done | 0013 |
| [0023](0023-boundary-role-manifest-and-retyping.md) | Boundary-role manifest and OpenFOAM patch retyping | done | 0013 |
| [0024](0024-parallel-test-suite.md) | Parallel test suite (pytest-xdist) and registered markers | done | 0014 |
| [0025](0025-ruled-straight-slabs.md) | Ruled side surfaces for straight slabs, and a wall-exactness check | done | 0015 |
| [0026](0026-assembly-refined.md) | `Assembly.refined(k)`: uniform refinement for convergence studies | done | 0015 |
| [0027](0027-grading-change-across-sweeps.md) | Grading-only changes across a sweep (wall-resolved reducers) | done | 0016 |
| [0028](0028-rectangular-cores.md) | Rectangular cores in the assembly (single-layer ducts) | done | 0009, 0010 |
| [0029](0029-transition-circle-rectangle.md) | `Transition`: circle ↔ rectangle and rectangle ↔ rectangle sweeps | done | 0009 |
| [0030](0030-wye-prototype.md) | Wye prototype: symmetric Y-junction as a block layout | done | 0017 |
| [0031](0031-profiled-reducer.md) | Profiled `Reducer`: constrictions, venturis and nozzles | done | 0008 |
| [0036](0036-linear-build-time.md) | Linear build time: fewer `synchronize` calls, and a build benchmark | done | 0020 |
| [0037](0037-pcf-branched-networks.md) | PCF reader: branched networks and junctions | done | 0023 |
| [0038](0038-pcf-insulation-and-equipment.md) | PCF reader: insulation and equipment connections | done | 0023 |
| [0039](0039-interface-degree-and-session-guard.md) | Two validation bugs: overlapping fittings on one interface, GMSH calls outside a session | done | 0024 |
| [0040](0040-port-names-orientation-angle-units.md) | Named ports, absolute orientation (`toward=`, junction roll), `rot` in degrees | done | 0024 |
| [0041](0041-assembly-axial-cell.md) | `Assembly(axial_cell=…)`: `n_layers` from a target cell size | done | 0024 |
| [0042](0042-study-runner-core.md) | Study runner: study file, sampling, preflight, mesh stage, manifest | done | 0025 |
| [0043](0043-study-openfoam-stages.md) | Study runner: OpenFOAM case and run stages, shared OpenFOAM helpers | done | 0025 |
| [0044](0044-demo-study-laminar-bend.md) | Demonstration study: laminar 90° bend, loss chart and aligned dataset | ready (after 0043) | 0025 |
| [0045](0045-layer-outlines.md) | Layer outlines: circle and rectangle in either order, and rectangle in rectangle | done | 0026 |
| [0046](0046-multi-layer-transition.md) | Multi-layer `Transition`: every outline blends along the axis | done | 0026 |
| [0047](0047-skewed-rectangle-quality-limit.md) | Quality limit for rings with skewed corner lines (aspect-ratio sweep) | done | 0026 |
| [0048](0048-layer-outline-examples.md) | Examples for layer outlines and multi-layer transitions | done | 0026 |
| [0051](0051-exact-junction-walls.md) | Exact junction walls (tee and wye) | done | 0028, 0029 |
| [0052](0052-multi-layer-tee.md) | Multi-layer tee: shells as offset levels of the junction | done | 0028 |
| [0053](0053-multi-layer-wye.md) | Multi-layer wye: shells as offset level sets | done | 0028 |
| [0054](0054-insulated-junctions-end-to-end.md) | Insulated junctions end to end: PCF, example, docs | done | 0028, 0023 |
| [0055](0055-cosine-bulge.md) | Cosine profile bulges: `("cosine", s0)` with s0 ≤ 0 | done | 0008 |
| [0056](0056-projection-limits-and-wye-axial-counts.md) | Projection follow-ups: inversion check, move warning, wye axial counts | done | 0029 |
| [0057](0057-duct-tee-rectangular-tap.md) | Duct tee: full-width rectangular tap on a rectangular duct | done | 0027 |
| [0058](0058-duct-tee-round-tap.md) | Duct tee: round tap on a rectangular duct | superseded by 0070 | 0027 |
| [0059](0059-branched-hvac-example.md) | Example: a branched HVAC supply | done | 0027 |
| [0060](0060-tee-angle-laterals.md) | General branches, stage 1: `Tee(angle=…)`, laterals | done | 0031 |
| [0061](0061-tee-offset-taps.md) | General branches, stage 2: `Tee(offset=…)`, tangential and offset taps | done | 0031, 0023 |
| [0062](0062-straight-twist.md) | General branches, stage 3: `Straight(twist=…)`, and `toward=` at any roll | done | 0031, 0029 |
| [0063](0063-duct-shoe-taps.md) | General branches, stage 4: shoe taps on ducts | done | 0031, 0027 |
| [0064](0064-pcf-reader-robustness.md) | PCF reader robustness: annotations, unknown inline components, several networks | done | 0023 |
| [0065](0065-network-model-and-builder.md) | Network interchange 1a: the network model, and the builder out of `pcf.py` | done | 0032 |
| [0066](0066-network-model-operations.md) | Network interchange 1b: select, cut, join, merge, and the public API | done | 0032 |
| [0069](0069-duct-tap-pillow-prototype.md) | Prototype: duct tap with a pillowed ring (hole on the wall) | done (Q1 answered: B adopted, decision 0033) | 0033 |
| [0070](0070-duct-tap-merge-into-tee.md) | Duct taps: the pillowed tap in `Tee` | done | 0033, 0027 |
| [0073](0073-validation-metadata-and-coverage.md) | Validation metadata (`case.json`), categories and a coverage matrix in the gallery | done (Q1, not blocking: `conduction` tag) | 0012 |
| [0076](0076-second-order-export.md) | Second-order mesh export: `Assembly.mesh(order=2)` | done | 0034, 0029 |
| [0078](0078-readme-generated-sections.md) | README: generated numbers, validation table, hero image and checks | done | — |
| [0080](0080-installable-package.md) | Installable package: extras, version, console command, install smoke test | done | — |
| [0081](0081-architecture-tests-and-contracts.md) | Architecture tests (DESIGN §3.1), and the cross-package leaks | done | 0037 |
| [0082](0082-sections-package-oh-layout.md) | `hexmesh.sections`: the O-H layout described once | done | 0037 |
| [0083](0083-shape-protocol.md) | Shapes own their behaviour: the shape protocol | done | 0037 |
| [0084](0084-h-section-layout-and-sweeps.md) | The H section: the layout, `layout=` on the spec, and every sweep | done | 0036, 0037 |
| [0085](0085-oh-h-switch-and-transition.md) | The O-H ↔ H switch, and `Transition` to an H rectangle | done | 0036, 0011 |
| [0086](0086-h-ports-on-duct-junctions-and-shells.md) | H ports on duct junctions, and shells around an H core | done | 0036, 0026 |
| [0087](0087-h-default-flip.md) | Make H the default rectangular core (version 0.4.0) | done | 0036 |
| [0088](0088-n-outer-sub-partition.md) | `n_outer = 8` as a sub-partition of the O-H face (exact core cuts) | done | 0005, 0010 |
| [0089](0089-richardson-growing-differences.md) | `richardson()`: no order when differences grow; recheck accepted cases | done | 0015 |
| [0090](0090-shared-parallel-openfoam-runs.md) | Parallel OpenFOAM runs in the shared helpers, used by every driver | done | 0012, 0025 |
| [0091](0091-msh-recipe-block.md) | The `.msh` recipe block: logo, generated by, the assembly description | done | 0038 |
| [0092](0092-platform-support.md) | Platform support: portable meshing, a portable Docker runner, CI on three systems | done | 0039 |
| [0093](0093-validation-results-json.md) | Each validation case keeps its full-precision results next to RESULTS.md | done | 0012, 0015 |
| [0094](0094-structured-errors.md) | Structured errors: a code, a location, the value and the limit | done | 0040, 0019 |
| [0095](0095-limits-and-schema.md) | Limits with units, and a JSON Schema generated from the registries | done | 0040, 0019 |
| [0096](0096-pcf-line-numbers.md) | PCF errors name the line: record `Provenance.line` | done | 0040, 0032 |
| [0097](0097-describe-and-preview.md) | `describe` and `preview`: what a network is, without GMSH | done | 0040, 0019 |
| [0098](0098-advise-and-cli.md) | `advise` (the resolution advisor) and the `hexmesh` CLI | done | 0040 |
| [0100](0100-trace-tied-rectangle-counts.md) | Trace why rectangle side counts are tied next to circles and shells | done | 0041 |
| [0101](0101-untie-rectangular-shell-counts.md) | Unequal side counts through a stack of rectangular outlines | done | 0041, 0026 |
| [0102](0102-agent-manifest.md) | `hexmesh manifest`: one machine-readable account of the suite | done | 0040 |
| [0103](0103-network-angled-tees.md) | The network builder takes angled tees | done | 0031 |
| [0104](0104-junction-nonorthogonality-prediction.md) | Junctions predict non-orthogonality in `validate()` | done | 0031 |
| [0105](0105-windows-ci-green.md) | CI green again: the Windows gmshToFoam test | done | 0039 |
| [0106](0106-error-coverage-and-hints.md) | Every user-facing error coded, and hints where they help | done | 0040 |
| [0107](0107-light-commands-without-gmsh.md) | The light commands load neither gmsh nor scipy | done | 0040 |
| [0110](0110-readme-agent-primer-checked.md) | The README's agent primer: its numbers checked | done | 0040 |
| [0111](0111-hints-equipment-study.md) | Hints for equipment and study errors; the layout errors reviewed | done | 0040 |
| [0112](0112-wye-layout-cache.md) | Cache the wye's layout, so the light commands stay light | done | 0040 |
| [0113](0113-python-floor-311.md) | Python 3.11 is the oldest supported; CI green again | done | 0039 |
| [0114](0114-pcf-sample-and-cli-insulation.md) | A committed PCF sample, and insulation from the `hexmesh` commands | done | 0032, 0040 |
| [0115](0115-release-0-5-0.md) | Release 0.5.0: the launch version, its install line and a stability statement | done | — |
| [0116](0116-wye-redesign-measurement.md) | The wye redesign, measured: the hub generalised, and the published topology's feasibility | done | 0043, 0042 |
| [0117](0117-written-junction-nodes-experiment.md) | Written nodes (route B3): one hex block placed by hexmesh, between two transfinite straights | done | 0043 |
| [0118](0118-junction-cube-probe.md) | The oriented junction cube, measured: equal tees and laterals on 6-faced blocks | done | 0043 |
| [0119](0119-volunteer-tool-and-helical-card.md) | Volunteer runs: the tool, the runners, and the helical pipe's card | done | 0044, 0012 |
| [0121](0121-idealised-aorta-example.md) | Example: an idealised aorta (arch, branches, taper and the iliac bifurcation) | done | 0018, 0043 |
| [0122](0122-equal-tee-oriented-cube.md) | Equal tees and equal laterals: the oriented junction cube behind `Tee` | done | 0043, 0031, 0046 |
| [0123](0123-report-what-hexmesh-changed.md) | Report what hexmesh changed in gmsh's mesh: corrections recorded, written elements stated | done | 0046 |
| [0124](0124-wye-written-nodes-opt-in.md) | Written nodes for `Wye`, opt-in: measure a B3 layout, and offer it only where it beats the hub | held (after 0122, 0123) | 0046, 0043 |
| [0125](0125-pcf-tee-run-length-hint.md) | PCF tees too short for their run: a hint a PCF user can act on | done | 0042 |
| [0126](0126-projection-blend-into-internal-faces.md) | Carry the wall projection's move into the internal faces: the equal tee's slide, equal laterals, second order | done | 0046, 0029, 0043 |
| [0127](0127-equal-tee-fine-nang-tier.md) | The equal tee at fine `nang`: a measured tier in `validate()`, before gmsh | done | 0043 |
| [0128](0128-units-module.md) | `hexmesh.units`: length constants, and an audit of absolute tolerances | done (2 questions for design) | 0047, 0018 |
| [0129](0129-spline-and-roll-error-hints.md) | Two error messages that say where and what to do: a too-tight spline, a roll with no straight | done | 0042 |
| [0130](0130-record-bend-arc-placement.md) | Record a bend's second-order arc placement; say what second order is verified for | done | 0046, 0034 |
| [0131](0131-branch-radial-grading.md) | A tee branch with its own radial grading (and the Reducer pattern documented) | done | 0028, 0016 |
| [0132](0132-one-density-stated-up-front.md) | One density per network: say so up front, in the docs and in the error | done | 0003, 0042 |
| [0133](0133-density-change-probe.md) | Probe: two density changes meshed by gmsh (+1 radial ring, ×2 nang slab), and a small nozzle on a vessel shell (conformal, with a density change, non-conformal) | ready (after 1.0) | 0003, 0046, 0018 |
| [0134](0134-remove-cube-probe-and-gallery-render-helper.md) | Housekeeping: one render helper in the gallery builder (`_cube_probe.py` stays) | done | 0043 |
| [0135](0135-library-deduplication.md) | De-duplicate four repeated blocks in the library | done | 0042 |
| [0136](0136-split-assembly-internally.md) | Split `Assembly` into internal modules behind the same class | done | 0042 |
| [0137](0137-docs-site.md) | The docs site: Essens pages, our navigation and template, GitHub Pages | done (2026-12-05; live, linked from the README) | 0049 |
| [0138](0138-snap-tolerance-per-reader.md) | The snap tolerance: one per reader, carried by the model, and documented | done | 0128 (Q2), 0018 |
| [0139](0139-relative-plate-tolerance.md) | Interior plates' tolerance relative to the face (scale) | done | 0128 (Q1), 0018, 0046 |
| [0140](0140-rocket-injector-manifold.md) | Example: a liquid-rocket propellant feed line and ring injector manifold | done | — |
| [0141](0141-tee-fill-fails-at-rounding-level-direction.md) | Bug: a tee's fill fails when its direction is 1e-16 off an axis | done | — |
| [0142](0142-gallery-three-pages.md) | The gallery as three pages and a landing page, by family | done | — |
| [0143](0143-merge-warns-on-snap-tolerance-mismatch.md) | `merge` warns when the two models' snap tolerances differ | done | — |
| [0144](0144-validation-docs-for-people.md) | Validation documentation for people: install, run, read, send back | done | — |
| [0145](0145-ci-green-on-gmsh-4-15.md) | CI green: three junction tests fail on gmsh 4.15.2 (what pip installs) | done | 0042 |
| [0146](0146-release-0-6-0.md) | Release 0.6.0: junction completeness, and a release checklist | done | 0042, 0050 |
| [0147](0147-per-arc-counts-on-circles.md) | Per-arc counts on `CircleShape` | done | 0041, 0042 |
| [0148](0148-deprecate-io-readers.md) | Deprecate `hexmesh.io.readers` (removed in 0.8) | done | 0042, 0037 |
| [0149](0149-wheels-on-github-releases.md) | A wheel and an sdist on every GitHub release | done | 0042 |
| [0150](0150-api-review-and-freeze.md) | The API review, then the freeze (0.8) | done (v0.8.0, 2026-11-18) | 0042, 0051 |
| [0151](0151-pipe-tee-circle-reads.md) | The pipe tee's circle reads through one helper: the shape-site cap to 0 | done | 0051 |
| [0152](0152-example-micromixer.md) | Example: a lipid-nanoparticle T-mixer with a twisted mixing channel | done | — |
| [0153](0153-example-subsea-pipeline.md) | Example: a subsea pipeline over a sandwave field (the bathymetry reader) | done | 0032 |
| [0154](0154-example-buried-pipe.md) | Example: a buried district-heating pipe with graded soil; example colours in the gallery | done | — |
| [0155](0155-branch-spec-keeps-dr.md) | A tee's branch keeps its shells' given thicknesses exactly | done | — |
| [0156](0156-ci-on-next-promote-to-main.md) | CI on a `next` branch; `main` moves only to a green commit | done | 0052 |
| [0157](0157-platform-rules-as-tests.md) | Platform rules as architecture tests; a `posix_only` marker | done | 0052 |
| [0158](0158-pre-commit-hook.md) | An opt-in pre-commit hook: the architecture tests | done | 0052 |
| [0159](0159-nox-gmsh-versions.md) | Local test sessions against both gmsh versions (`nox`) | done | 0052 |
| [0160](0160-volunteer-cli-for-people.md) | The volunteer command line, for people: names checked first, a readable `list`, help with the commands | done | 0044 |
| [0161](0161-ci-runs-once-preflight-without-clock.md) | CI runs once per commit; the preflight test without a wall-clock limit | done | 0052 |
| [0163](0163-write-twice-in-one-session.md) | Writing an assembly twice in one session (the second `mesh()` re-meshes and fails) | done | 0042 |
| [0164](0164-api-hardening-before-freeze.md) | Keyword-only arguments, copy-on-write `PipeSpec`, named outlets from `add` (before the 0.8.0 tag) | done | 0053 |
| [0165](0165-profile-type-and-section-kind.md) | A public `Profile` for reducers; a section kind in the description (before the 0.8.0 tag) | done | 0053 |
| [0166](0166-rename-jargon-arguments.md) | Rename the mesh-jargon names (`nang` → `n_arc`, `nrad` → `n_radial`, `mprg` → `radial_grading`, …; `lc` removed) | done | 0053 |
| [0167](0167-build-without-session.md) | Meshing without managing `Session`: a spike, then the API | done | 0053 |
| [0168](0168-volunteer-card-junction-loss.md) | A volunteer card for the junction-flow benchmark (one level per point) | ready (after 0186; retargeted to the fixed-wall family: level 3 and the sweep) | 0044 |
| [0169](0169-volunteer-card-turbulent-bend.md) | A volunteer card for the turbulent bend | superseded by 0190 (2026-11-27) | 0044 |
| [0170](0170-validation-setup-docs.md) | Validation needs a checkout: three setups in the docs, Windows forms, a test of the boundary | done | 0054 |
| [0171](0171-bathymetry-platform-independent.md) | The bathymetry reader gives the same route on every platform (bilinear on grids; a platform test over the examples) | done | — |
| [0172](0172-docs-site-next-essens.md) | The docs site on the next Essens release: `--layout`, MathML in place of KaTeX, decision 0065's visual profile; CONTRIBUTING names v0.1.4 now | done (2026-12-05) | 0049, 0065 |
| [0173](0173-windows-volunteer-run.md) | Windows volunteer run: gmsh clobbers `PATH`, `mpirun` as root, processor symlinks, a stopped Docker reported as "no OpenFOAM" | done | 0039 |
| [0174](0174-windows-volunteer-tool-gaps.md) | Volunteer tool off Linux: peak memory without `/proc`, generated files with LF, the POSIX-tool scan widened | done | 0039, 0044 |
| [0175](0175-volunteer-machine-record.md) | Volunteer runs record the machine (an allow-list) and the solver time | done | 0044 |
| [0176](0176-volunteer-try-out-card.md) | A try-out volunteer card: Poiseuille on 2 processes, the whole workflow in about 2 minutes, run in CI | done | 0044, 0054 |
| [0177](0177-caller-gmsh-before-load.md) | gmsh started by the caller before hexmesh loads it counts as a session (0167 bug; `test_build_sync.py` alone fails) | done (in 0.8.0) | — |
| [0178](0178-ci-without-openfoam-local-check.md) | CI without OpenFOAM; `tools/local_check.py` (runner tests, the cheapest case end to end) and an opt-in pre-push hook | done | 0055 |
| [0179](0179-case-cards-and-rerun-command.md) | A card for every validation case, and `python3 -m validation run <case>` / `list` | ready (its `run` command moves to 0198, decision 0060) (after 0176) | 0055, 0044 |
| [0181](0181-unv-experimental-code-saturne.md) | Export check: `.unv` in code_saturne (import, Poiseuille, MMS on the fittings); experimental label until it passes; does the pip gmsh write CGNS? | done | 0056, 0057 |
| [0182](0182-export-checks-framework.md) | Export checks: `kind` in the case schema, `validation/exports/`, FEniCSx moved there, two tables | done | 0057 |
| [0183](0183-export-check-su2.md) | Export check: `.su2` in SU2 (format test, Poiseuille with its order) | done | 0057 |
| [0184](0184-stamp-environment-at-run-start.md) | `results.json` records the code that ran: the environment taken at the start of a run (drivers, volunteer `prepare`/`collect`, FEniCSx) | done | — |
| [0185](0185-level-run-length.md) | Every level in `results.json` records how long its run took (`wall_s`; `cores` and `solve_s` where known) | done | 0044 |
| [0186](0186-tee-fixed-wall-cell.md) | The tee benchmark with the wall cell fixed: is 0162's order 1.9 a mesh convergence? (y⁺ fell as 1/k) | in progress (fixed-wall level 1 stored; level 2 needs more hardware than the project has: 1.x, decision 0075) | 0012, 0015, 0058 |
| [0187](0187-tee-diagnosis-ladder.md) | The tee's miss, diagnosed: setup sensitivity, code_saturne SST on the same mesh, k-ε on the fixed-wall level | ready (after 0186; 1.x, decision 0075) | 0058 |
| [0188](0188-hints-from-validation.md) | Hints from validation: a GUIDE section, docstrings at the traps, `lessons` for agents | done (2026-12-14; a question for design, not blocking) | 0058 |
| [0189](0189-export-check-nek.md) | Export check: Hex27 in Nek5000 or NekRS (the ladder's higher-order step), with a stop rule | done (2026-12-14) | 0058, 0057, 0034 |
| [0190](0190-bend-level-3-volunteer-card.md) | The bend's level 3 as a volunteer card (resumable transient, mapFields from level 2); `ddtCorr` off to test the algorithm spread | done | 0044, 0055, 0058 |
| [0191](0191-gallery-in-step-with-cases.md) | The gallery in step with the cases: regenerate, fix the printed path, a stale test | done | — |
| [0192](0192-animated-hero-for-1-0.md) | An animated hero for 1.0: a hot front through the insulated network (CHT), two versions (B: field; C: mesh fading into field) for the user to pick | done | — |
| [0193](0193-hero-polish-dark-mode-ghosting.md) | The animated hero, polished: no ghosting, a matching still, a dark-theme version, `--social` | done | — |
| [0194](0194-syntax-guard-311.md) | A syntax guard at the Python floor (3.11): catch 3.12-only syntax (PEP 701) before a push | done | 0039 |
| [0195](0195-local-check-test-temp-dirs.md) | A local-check test leaves an empty temporary directory on every run | done | — |
| [0196](0196-bend-volunteer-empty-history.md) | Volunteer runs under NumPy 2 write `np.float64(…)` into OpenFOAM dictionaries (all drivers); the bend then crashes on an empty history; resume, `volunteer-bend-2` | done | 0044, 0055 |
| [0197](0197-volunteer-cards-stenosis.md) | Volunteer cards for the two stenosis cases: steady k5/k6 (the series is oscillatory), pulsatile k4 (k1 is outside the asymptotic range) | done | 0044, 0055 |
| [0198](0198-validation-stage-pipeline.md) | The validation stage pipeline (mesh, setup, run, extract, evaluate, plot), `problem.json`, `samples.csv`, stamps; proved on Poiseuille | done | 0060 |
| [0199](0199-case-sheets-plots-glossary.md) | Case sheets, standard plots (gate band, convergence, time history, flow pictures), a glossary and a scorecard for every case | done (2026-12-14) | 0060 |
| [0200](0200-validation-bundles-compare.md) | Bundles for other solvers and `validation compare`: Poiseuille, the bend and the tee | done (2026-12-14) | 0060, 0063 |
| [0201](0201-validation-stages-remaining.md) | The remaining validation cases on stages, with bundles | ready (after 1.0) | 0060 |
| [0202](0202-validation-vattenfall-stage-b-les.md) | Validation: the Vattenfall T-junction, stage (b): the LES by a volunteer, and the comparison | ready (after 0120; 1.x, not before 1.0: decision 0074) | 0012, 0044, 0042, 0074 |
| [0203](0203-validation-cli.md) | The validation command: one front door (`doctor`, `list`, `show`, `run`, `check`, `dev`), Markdown output, a next step after each command; "levels open to volunteers" | done (2026-11-29) | 0061, 0060 |
| [0204](0204-hexmesh-cli.md) | The `hexmesh` command for people: a start-here screen, real help, `doctor`, `study`, `check`; Markdown by default, `--json` for agents | done (2026-11-29) | 0061, 0040 |
| [0205](0205-guide-split.md) | The user guide split into chapters (`docs/guide/`), `GUIDE.md` as a one-screen entry with a learning path and an "I want to…" index; tightened, no fact lost | done | 0049, 0061 |
| [0206](0206-volunteer-page-front-door.md) | The volunteer page teaches only `python3 -m validation`: one shared tag (`volunteer-3`) for every open level; old tags still accepted | done (`volunteer-3` on babe7aa) | 0061, 0044 |
| [0207](0207-mesh-fingerprint-platform-robust.md) | A mesh fingerprint that doesn't depend on the platform: topology exact, coordinates by moments with a tolerance; before the `volunteer-3` tag | done (tagged `volunteer-3`) | 0044, 0061 |
| [0208](0208-windows-cleanup-and-synced-folders.md) | Volunteer runs on Windows: a failed clean-up (`WinError 5`) mustn't stop a run; record before tidying; `doctor` warns about OneDrive/Dropbox/iCloud work folders; a run folder can be moved | done (tagged `volunteer-3`) | 0044, 0061 |
| [0209](0209-lint-ratchet.md) | Lint with a ratchet: ruff's pyflakes and bugbear rules in CI and local_check; every ignore has a reason | done | 0062 |
| [0210](0210-contributor-reading-map.md) | A reading map in CONTRIBUTING.md: what a human reads first, what is history, a map of the code | done | 0062 |
| [0211](0211-mypy-public-modules.md) | mypy in CI on the modules behind the public API, widened by a list; `py.typed` | done | 0062 |
| [0212](0212-long-geometry-functions.md) | The six longest geometry functions split into named steps with docstrings; fingerprints unchanged | done | 0062 |
| [0213](0213-validation-driver-interface.md) | One validation driver interface on 0198's stages: shared parts once, all 14 drivers ported; recheck unchanged | done (2026-12-04) | 0062, 0060 |
| [0214](0214-typed-public-api.md) | The public API typed precisely (`hexmesh.types`, a test), API.md's headings generated from the signatures, users told | done (2026-12-03; the last quarter of the suite left to CI) | 0064 |
| [0215](0215-ci-fast-path-for-records.md) | A fast CI path for record-only pushes behind one `tests passed` gate; `promote.py` and branch protection follow | done (2026-12-06) | 0066, 0052 |
| [0216](0216-docs-site-triggers.md) | The docs site checked on every push to `next`, deployed when `main` moves; the README links it (finishes 0137) | done (2026-12-05) | 0066, 0049 |
| [0217](0217-docs-paths-install-first-chapter.md) | Paths to first use: one install story, the README's *Get started*, a slimmer *Your first network*, a user glossary | done (2026-12-06) | 0067 |
| [0218](0218-docs-first-simulation-and-pcf-without-code.md) | Two guide pages: *Your first simulation* (mesh to a converged OpenFOAM run and ParaView) and *From an isometric, without code* | done (2026-12-06) | 0067 |
| [0219](0219-docs-diagrams-and-cross-section-picture.md) | Diagrams in Mermaid (paths, pipeline, network graph, mesh to solver, CLI loop) and the annotated cross-section picture | done (2026-12-06) | 0067, 0065 |
| [0220](0220-deprecate-write-openfoam-case.md) | Deprecate `write_openfoam_case`, drop it from the 1.0 promise; remove it before 1.0 | done (2026-12-13; removed in 0.9.0) | 0068 |
| [0221](0221-cli-openfoam-and-strict-specs.md) | `hexmesh build --openfoam`, strict spec files, and the CLI bugs from the PCF page (*Next:*, error text, warning text) | done (2026-12-06; step 2's `hexmesh retype` proposed under *Questions for design*) | 0069 |
| [0222](0222-openfoam-helpers-promised-cellzonesonly.md) | Five OpenFOAM helpers the guide teaches enter the 1.0 promise; `split_regions` uses `-cellZonesOnly` | done (2026-12-06) | 0069 |
| [0223](0223-site-local-badges-phone-nav.md) | The docs site: local badge files (no request leaves the site, with a build check), and the sidebar folded on phones | done | 0049, 0065 |
| [0224](0224-essens-0-1-6-pin.md) | The docs site on Essens 0.1.6: one shared `assets/`, no faces, the full `<picture>` hero, print links; the integration note verified | done (2026-12-08) | 0049, 0065 |
| [0225](0225-docs-visual-first-concepts-grouping.md) | User docs visual first: a *Concepts* page, the sidebar by reader, a figure for every chapter, a front-page README, the form test | done | 0070 |
| [0226](0226-site-animated-hero-stopgap.md) | The docs site's animated hero restored (`site.py` puts the README's `<picture>` back) until Essens 0.1.6 | done | 0049, 0065 |
| [0227](0227-ci-docs-tier.md) | CI: the *docs* tier, gated on the site build | done | 0071 |
| [0228](0228-site-code-highlighting.md) | The docs site colours code blocks with Pygments at build time (Essens colours only Essens code), in the palette at 4.5:1 | done | 0049, 0065 |
| [0229](0229-code-saturne-export-after-mms-split.md) | The code_saturne export check, broken by the MMS split (`_centroids`, `_errors` moved), and a guard test for every export driver | done | — |
| [0230](0230-site-toc-current-section.md) | The docs site: *On this page* marks the section being read (a short script, `aria-current`, the palette) | done (2026-12-09) | 0049, 0065 |
| [0231](0231-api-reference-readable.md) | The API reference readable at a glance: short headings, one entry shape, pages under `docs/api/`, figures | done | 0072 |
| [0232](0232-essens-toc-marking.md) | The docs site on Essens's own current-entry marking: `toc.js` goes (a small script keeps the marked entry in sight), the stable selector restyled; old `API.md` anchors checked (Essens 0.1.7) | done (before 1.0) | 0049, 0065 |
| [0233](0233-api-reference-review-fixes.md) | The API reference after review: the wye figure mirrored, the API's port names, dense list items, unnamed names, a missing folder's error | done (2026-12-14) | 0072, 0070 |
| [0234](0234-readme-contents-and-site-github-link.md) | The README without its *Contents* list; a GitHub link in the site's header | done | 0070, 0065 |
| [0235](0235-documentation-sweep-before-1-0.md) | The documentation before 1.0: the tee's convergence claim, stale limits, the site's banner and clipped diagram, process notes on reader pages, readability page by page | done | 0070, 0075, 0042 |
| [0236](0236-releases-0-9-and-1-0.md) | Releases 0.9.0 and 1.0.0: decision 0042's exit criteria checked, `write_openfoam_case` removed in 0.9.0, the tags | in progress (part A done: v0.9.0 released 2026-12-13; part B after its dependencies, among them 0077's 0237, 0239, 0240 and 0242) | 0042, 0068, 0076, 0077 |
| [0237](0237-issue-forms-and-discussions.md) | Issue forms (bug, "my network won't mesh", feature), Discussions, a code of conduct | done (2026-12-13; Discussions on 2026-12-14) | 0077 |
| [0238](0238-pypi-publishing.md) | hexmesh on PyPI: trusted publishing from the release workflow; `pip install hexmesh` | blocked (on the user's PyPI account) | 0077, 0042 |
| [0239](0239-try-it-notebook.md) | A try-it notebook that opens in Colab: the insulated tee, its cell count, a picture | done (before 1.0) | 0077 |
| [0240](0240-dark-pictures.md) | Pictures in dark mode: a dark version of every generated picture; sketches on transparent backgrounds | done (before 1.0) | 0077, 0065 |
| [0241](0241-launch-posts.md) | Announcing 1.0: posts for CFD Online, r/CFD and LinkedIn (drafts in the task; the user posts) | ready (at the 1.0 tag) | 0077 |
| [0242](0242-release-guards.md) | Two release guards: the quick checks' options, and a CHANGELOG line for every done task | done (2026-12-13) | 0042 |
| [0243](0243-user-guide-before-1-0.md) | The user guide before 1.0: a promise first, one way in, where to ask, the first case to copy, the glossary's *material interface*, the stale and wrong lines | done (2026-12-14) | 0080 |
| [0244](0244-gallery-before-1-0.md) | The gallery before 1.0: each case's result in words and its flow picture, alt text, each example's code linked, the tee's note, a clean footer | done (2026-12-14) | 0080 |
| [0245](0245-validation-pages-before-1-0.md) | The validation pages before 1.0: the sheet's run command and flow first, verdicts without task numbers, a readable scorecard, `validation/MAINTAINING.md` | done (2026-12-15) | 0080 |
| [0246](0246-api-reference-before-1-0.md) | The API reference before 1.0: the Tee's parameters by use, *required* said, every parameter explained, index summaries in words, *Background* as links | done (before 1.0) | 0080, 0072 |
| [0247](0247-volunteer-page-before-1-0.md) | The volunteer page before 1.0: a *Volunteer run result* form (the send-back step never worked), Discussions, one command per step, what each level settles, shorter cost cells | done (before 1.0) | 0080, 0044 |
| [0248](0248-cli-pages-before-1-0.md) | The `hexmesh` command before 1.0: `advise`'s inputs written down (chapter, help, error), the chapter for people first with real output, named outlets in the example, "did you mean" | done (before 1.0) | 0080, 0061 |
| [0249](0249-docs-site-before-1-0.md) | The docs site before 1.0: link previews (description, Open Graph), `hexmesh` as the home title, a 404 page, a sitemap, search decided (Essens, or a small index), the README's table header | done (before 1.0) | 0080, 0049, 0065 |
| [0250](0250-readme-before-1-0.md) | The README before 1.0: the second half as links (install, validation, develop; the stability policy to `docs/STABILITY.md`), who it's for, a validation count line and short results, "Ten lines" true | done (before 1.0) | 0080, 0070 |
| [0251](0251-example-race-engine-header-and-plenum.md) | Examples: a race engine's 4-2-1 exhaust header (equal-length primaries, wyes, steel and heat wrap) and its intake plenum (a rectangular plenum, round duct taps, a transition) | done | — |
| [0252](0252-example-bronchial-tree.md) | Example: an idealised bronchial tree (Weibel's symmetric model, 16 or 32 outlets from wyes and reducers in a loop) | done | — |
| [0253](0253-example-pot-still.md) | Example: a whisky pot still's neck, lyne arm and helical worm, vapour and copper (the helical-pipe geometry) | done | — |
| [0254](0254-example-switch.md) | Example: a `Switch` (when to add one by hand; H ↔ O-H with a graded wall), so every fitting on the Fittings page has a picture | done | — |
| [0255](0255-generated-cases-table.md) | The validation cases table generated from `case.json` (it lists 12 of 16 cases and 1 of 4 export checks); run times into `case.json` | done | 0057 |
| [0256](0256-dev-setup-and-pre-push-check.md) | A developer's setup in one command (`tools/dev_setup.py`), and `local_check.py --before-push`: missing ruff/mypy fail loudly, the whole suite, links in changed records, derived files | done | 0081 |
| [0257](0257-claude-md-skills-and-settings.md) | CLAUDE.md for every developer, the machine's rules in a git-ignored `CLAUDE.local.md`, five skills (coding, design, pre-push, push and promote, integration note), a read-only `.claude/settings.json`, agents in CONTRIBUTING | done | 0081 |
| [0258](0258-gmsh-5-support.md) | gmsh 5: the suite passes on 5.x and on 4.12.1 (tuples for arrays, MSH 4.2 by default, *Volume 4 does not exist*); one adapter, explicit formats, `<6` | done | 0082 |
| [0259](0259-scorecard-from-found-cases.md) | The validation scorecard and the cases tables from one list of cases (`cases.found()`), so a new case can't miss the scorecard | ready (after 1.0) | 0060 |
| [0260](0260-weekly-newest-gmsh-job.md) | A weekly, non-gating CI job on gmsh's newest release, pre-releases included: one Ubuntu job, the fast suite, the gmsh and OCC versions in its summary | done | 0082 |
| [0261](0261-duct-tap-plates-across-occ.md) | Duct taps that don't move with the OCC version: measure `hvac_branched`'s 7.5 % between gmsh 4.12.1 and 5.0.0, then Stretch fillings for the tap's interior faces as the tee has | ready (after 1.0) | 0082 |
| [0262](0262-essens-0-1-8.md) | The docs site on Essens 0.1.9: the pin in the workflow, `site.py` and CONTRIBUTING (every anchor already checked equal to the page ids, on 0.1.8 and 0.1.9) | done | 0049 |
| [0263](0263-gmsh-5-automatic-hex-vs-why.md) | What gmsh 5's automatic sweeps mesh as hex (pipes, bends, layers: yes; tee junctions: tets and pyramids), and WHY.md to match | done | 0082 |
| [0264](0264-ci-macos-not-gating.md) | macOS out of the gate, still in every run: the gate and `promote.py` skip macOS's outcome, report a macOS failure, and a release still needs it green | done | 0083 |
| [0265](0265-before-push-builds-the-site.md) | The check before a push builds the site when a push touches `site.py`, its setup or adds a Markdown path; passes with a note without Essens | done | 0081 |
| [0266](0266-shape-variants-check-and-warm-start.md) | Shape variants on one mesh layout: `"layout": "fixed"` checked in preflight, a warm start between variants with one topology key, *One mesh layout, many shapes* in the studies page | done | 0084 |
| [0267](0267-centreline-graph-importer.md) | Networks from a centreline graph: `read_centrelines` / `write_centrelines`, tee or wye by angle, high-valence nodes split on request | done | 0085 |
| [0268](0268-junction-benchmark-against-moola.md) | The wye and tee against Moola et al.'s junction table: min, mean and P10 scaled Jacobian at their angles, full section and the outer layer alone | done | — |
| [0269](0269-irregular-edge-report.md) | Where the irregular edges are: lines per fitting, the worst cell next to each, `hexmesh check --irregular`; equal across a topology key | done | — |
| [0270](0270-head-prototype.md) | A `Head` prototype (`_head_probe.py`): six blocks per layer on the O-H port, exact walls, hemispherical, 2:1 ellipsoidal and torispherical measured; a closed drum | done | 0086 |
| [0271](0271-junction-corner-optimisation-probe.md) | Probe: optimise the junction templates' free block corners (classy_blocks' idea) and measure the worst cells before and after; templates unchanged | done | — |
| [0272](0272-block-preview.md) | `hexmesh check --blocks out.vtk`: one cell per block, with fitting, material, counts and worst corner, without gmsh | done | — |
| [0273](0273-public-head-and-vessel-examples.md) | A public `Head` (outside the promise) and two insulated storage vessels in the gallery: a sphere and a tank with heads | done | 0087 |
| [0274](0274-traffic-archive.md) | Keep GitHub's traffic numbers: a daily workflow commits views, clones, paths and referrers to a `traffic` branch | in progress (steps 1, 2, 4 and 6 done, and step 5's permission found; the workflow is on `main` since 2026-12-27, and its run without the secret is green with the notice; step 3 and the rest wait for the user's `TRAFFIC_TOKEN` secret) | 0088 |
| [0275](0275-checkmesh-skewness-report.md) | Report `checkMesh`'s skewness from the meshed cells (interior and boundary) and warn past 4, under an existing code | done | 0089 |
| [0276](0276-wye-crotch-wall-probe.md) | Probe: why the wye's crotch wall cells fail `checkMesh` as `n_arc` rises, and which fix works | done | 0089 |
| [0277](0277-least-squares-gradient-advice.md) | *What to watch*: the least-squares gradient on junction-heavy meshes, with hexmesh's MMS numbers | done | 0089 |
| [0278](0278-pot-still-pot.md) | The pot still gains its pot: a dished bottom `Head`, a body and a domed shoulder of cone reducers below the swan neck | ready (after 0273; before 1.0) | none (0087's `Head`) |
| [0279](0279-centreline-curved-edges-at-junctions.md) | Centreline graphs: re-fit a curved edge next to a junction's ball, so the aorta meshes from its graph | ready (after 1.0) | 0085 |
| [0280](0280-junction-walls-example-wider-wye.md) | The `junction_walls` example's wye at 45°, so it passes `checkMesh` (its 30° wye fails skewness, task 0275) | done | — |
| [0281](0281-wye-meshed-sj-reject.md) | Reject a wye whose meshed corner SJ falls below `PREDICTED_SJ_MIN` (the 120° wye's bug, task 0276), with a hint; no warning tier | done | 0090 |
| [0282](0282-separation-plane-wye-probe.md) | Probe: the separation-plane wye on `n_outer = 8` ports, against today's hub, with decision 0091's gates | ready (after 1.0) | 0091 |
| [0283](0283-reducing-tee-station-placement-probe.md) | Probe: a closed-form placement rule for the reducing tee's station corners (task 0271's steady gain, r/R 0.5 0.258 → 0.396), bare and shelled | ready (after 1.0) | — |

### Validation

| Task | Title | Category | Status | Decision |
|---|---|---|---|---|
| [0020](0020-validation-poiseuille.md) | Validation: laminar Hagen–Poiseuille pipe, three refinement levels | V1 | done | 0012, 0015 |
| [0032](0032-validation-stenosis.md) | Validation: smooth cosine constriction (Varghese et al.), Re = 500 | V2 | done | 0008, 0012 |
| [0033](0033-validation-heated-rod.md) | Validation: solid rod with uniform heat generation | V1 | done | 0012, 0015 |
| [0034](0034-validation-layered-conduction.md) | Validation: conduction through a heated multi-layer cylinder (CHT, solids) | V1 | done | 0012 |
| [0035](0035-validation-heated-pipe-cht.md) | Validation: heated multi-layer pipe with laminar flow (full CHT) | V1 | done | 0012 |
| [0049](0049-validation-turbulent-pipe.md) | Validation: fully developed turbulent pipe flow (RANS, k-ω SST) | V2 | done | 0012, 0015 |
| [0050](0050-validation-turbulent-bend.md) | Validation: turbulent flow in a 90° bend (PTB LDA, Re 5 × 10⁴; Sudo et al. 1998 the ideal) | V3 | done (two levels reported; level-3 volunteer card proposed) | 0012, 0015 |
| [0067](0067-validation-womersley.md) | Validation: Womersley flow (pulsatile laminar pipe flow, exact solution) | V1 | done | 0012, 0015 |
| [0068](0068-validation-pulsatile-stenosis.md) | Validation: pulsatile flow through the cosine stenosis (Varghese et al., Part 2) | V2 | done | 0012, 0015 |
| [0071](0071-validation-rectangular-duct.md) | Validation: fully developed laminar flow in rectangular ducts | V1 | done | 0012, 0015 |
| [0072](0072-validation-laminar-square-bend.md) | Validation: laminar 90° square-duct bend (Taylor et al., Re 790) | V3 | done | 0012, 0015 |
| [0074](0074-validation-mms-conduction.md) | Verification: manufactured solutions for conduction on every fitting's mesh | V1 | done | 0012, 0015 |
| [0075](0075-validation-helical-pipe.md) | Validation: laminar flow in a helical pipe (spline pipe) | V3 | done (accepted 2026-11-18: f within 0.6 % of Ito at n_arc 24, every gate passes) | 0012, 0015 |
| [0077](0077-validation-fenicsx-second-order.md) | Verification: FEniCSx toolchain, and second-order export checked end to end | V1 | done | 0034, 0012, 0015 |
| [0079](0079-validation-taylor-bubble.md) | Validation: a Taylor bubble rising in stagnant liquid (VOF) | V3 | done (2026-12-13: missed on U_B at k = 2) | 0012, 0015 |
| [0099](0099-validation-graphs.md) | Validation results as graphs: convergence, layouts, the stenosis against DNS | docs | done | 0012, 0015, 0036 |
| [0120](0120-validation-vattenfall-tjunction-stage-a.md) | Validation: the Vattenfall T-junction (thermal mixing), stage (a): case, mesh, data and volunteer card | V3 | done (2026-12-13; tag `volunteer-5`) | 0012, 0044 |
| [0108](0108-gmshtofoam-inversion-audit.md) | Audit the validation cases for gmshToFoam's silent inversions | V1 | done | 0012 |
| [0109](0109-mms-wall-slope.md) | MMS: does the order track the wall slope? | V1 | done | 0012 |
| [0180](0180-validation-kth-duct-dns.md) | Validation: turbulent rectangular ducts against the KTH DNS (Reynolds-stress RANS here; wall-resolved LES as a volunteer card) | V2 | ready (Q1 answered: SST, a bounded LienCubicKE trial, then set B; 1.x, decision 0076) | 0012, 0015, 0044, 0055 |
| [0162](0162-validation-junction-flow-stigler.md) | Validation: loss coefficients of equal-diameter tees and laterals (Štigler et al. 2014) | V3 | done (missed: ξ_PG 0.605 against 0.50, grid-converged; k–ε 0.575, with nutkWallFunction 0.567) | 0042, 0012, 0015 |


### Order

**Current order (2026-12-02, design).**  It replaces the order of
2026-11-03, whose tasks are all done.  Work the first `ready` item in
track 1 whose prerequisites are done.  Pick from track 3 when track 1
waits on a long run or on the user.

1. **Finish what's in progress:**
   - **0199** (case sheets): step 4, the flow pictures; step 6, the
     newcomer check;
   - **0200** (bundles, `compare`): the SU2 series test (step 8), then
     code_saturne if its image fits the disk (check `df -h .`, about
     20 GB).  The tee's parts wait for track 2;
   - then **0191** (the gallery in step with the cases) and **0197**
     (stenosis volunteer cards).  Both use 0199's tools.
2. **The tee chain is 1.x** (decision 0075: level 2 needs more
   hardware than the project has): **0186** (level 2) → **0187**
   (diagnosis ladder) → **0168** (its volunteer card).  Before 1.0, the
   tee's parts of **0199** and **0200** use fixed-wall level 1, and
   **0188** finishes without 0187.
3. **New validation cases before 1.0**, one at a time, the long runs
   under CLAUDE.md's shared-machine and disk rules: **0079** (Taylor
   bubble); **0120** (Vattenfall, stage (a)) is done.  **0202** (stage
   (b), the volunteer's LES) isn't before 1.0 (decision 0074), nor is
   **0180** (KTH ducts, decision 0076).  **0189** (Nek export check, with
   its stop rule) can go in between.
4. **Small, any time:** **0170** (validation setups in the docs),
   **0179** (a card for every case).
5. **The docs site and CI (decision 0066):** **0216** (the docs
   workflow on `next` and `main`, the first deploy, the README link),
   which finishes **0137**; **0215** (the fast path for record-only
   pushes; the user changes branch protection).
6. **Docs that lead to first use (decision 0067):** **0218** (the first
   simulation, PCF without code) first, as it closes the main audience's
   gap; **0217** (paths, install, first chapter, glossary); **0219**
   (diagrams and the cross-section picture).
7. **Reach (decision 0077), before 1.0:** **0237** (issue forms),
   **0239** (the notebook), **0240** (dark pictures), **0242** (release
   guards); **0238** (PyPI) when the user's account exists; **0241**
   (the posts) at the tag.
8. **The releases:** **0236**.  Part A (0.9.0) is done; part B (1.0.0)
   after the tasks above.
9. **After 1.0:** **0201** (the other cases on stages), **0133**,
   **0180** (KTH ducts).

Runs that write more than ~1 GB follow CLAUDE.md's disk rule.  Long
OpenFOAM runs follow its shared-machine rule (`pgrep -af pytest` first).

## Ground rules

These apply to every task.

- Read `DESIGN.md` first.  Changes must follow it and must **not** add rows
  to its "Current deviations" table.
- Work only in `hexmesh/assembly/` (and other packages where the task
  states them).  Respect the capability order and rules of DESIGN §3.1.
- Anything computable without GMSH must be computed without GMSH (DESIGN
  P3/P4): in `ports()`, `validate()` or `Assembly.validate()`, never in
  `fill()`.
- Every task adds tests.  New fittings or fill changes must still pass the
  conformance kit, `tests/test_fitting_conformance.py`.
- Run tests with `python3 -m pytest` (never `python`).  Gate: no new
  failures before and after each task.  The full suite has no known
  failures.
  - Since task 0024 (2026-10-25), this runs **in parallel** (`-n auto`,
    from `pyproject.toml`) and **skips OpenFOAM tests**.  Serial for
    debugging: `-n 0`.
    Expected time (8 cores, 2026-10-27): about 4 min in parallel,
    12 min serial.
  - OpenFOAM tests are opt-in: `python3 -m pytest -m openfoam`.  Run
    them too when a task touches OpenFOAM output (e.g. 0009, 0022, 0023).
  - Follow `CLAUDE.md`, "Both sessions, shared machine", before long
    runs.
- **Pushing** (since 2026-11-13, decision 0052): to `next`, then
  `tools/promote.py` moves `main` to the green commit.  See CLAUDE.md,
  "Both sessions, pushing".
- **Stored results stay reproducible** (since 2026-11-23, decision 0055
  note).
  - A task that changes what hexmesh meshes runs `python3
    tools/local_check.py` before it is marked done.  That covers
    `hexmesh/` mesh code, fitting fills, specs and refinement.
  - Any case or export check whose stored levels no longer match is
    rerun in the same task, and its RESULTS and figures are updated.
  - If that is too costly (long levels), open a follow-up task before
    the push and name the stale levels in the *Outcome*.
  - The local check covers coarse levels only.  When a change reaches
    a case's fine levels too, say so and rerun what is affordable.
- **Validation cases show their meshes** (since 2026-10-28).
  `validation/<case>/run.py` defines `meshes()`, returning
  `(label, caption, build)` per mesh to show; the first gets an overview
  image.  Pick a few that tell the story (e.g. the refinement levels, or
  each series).  Then `python3 docs/gallery/build.py --validation <case>`
  renders `validation/<case>/img/` and writes the README's "Mesh" section
  between `<!-- mesh:start -->` / `<!-- mesh:end -->`.  It is inserted
  after "## Case" the first time; don't edit inside the markers.  Re-run
  it when the meshes change.  See `poiseuille` and `heated_rod`.
- **Every validation case ships a `case.json`** (since 2026-10-30, task
  0073): category V1–V4, references, tags (regime, physics, features
  from decision 0012's list, toolchain), status, gates and task, valid
  against `validation/case.schema.json`.  Update its `status` with
  RESULTS'.  The gallery stops on a missing or invalid one.  A planned
  validation task carries a `- **Category:** Vn` line and a
  `- **Features:**` line (feature names in backticks), which give its
  column in the coverage matrix.  Formulas in `case.json` (references,
  gates) and in example docstrings are LaTeX math (`$…$`), so
  `docs/GALLERY.md` typesets them; module docstrings with backslashes
  are raw strings (`r"""…"""`).  (2026-10-31, the user.)
- **The logo header** (since 2026-11-02, the user).  Every `.py` file
  in `hexmesh/`, `validation/`, `tests/` and `docs/gallery/` carries
  `docs/ascii-logo.txt` as a header.  Add it to each file you create or
  edit that lacks it.  Don't sweep untouched files.
  - A block of `# ` comment lines (`# ` + the logo line, no trailing
    spaces), then one blank `#` line, at the very top.  The only lines
    above it are a `#!` shebang and a `coding:` line, which must stay
    first.
  - Never in a docstring.  Its backslashes give `SyntaxWarning` in a plain
    one, and in a raw one it would become the module docstring, which
    eleven scripts use for `--help`.
  - Not in Markdown, generated output (OpenFOAM dictionaries, `.msh`) or
    data files.
  - Copy it byte for byte from `docs/ascii-logo.txt`, so a future check
    can match it exactly.
- **Disk space** (since 2026-11-02, the user): follow CLAUDE.md's
  rule.  A task's *Outcome* states the disk space its runs used, and
  that their outputs were removed.
- Keep each task a separate, reviewable change.  Match the surrounding code
  style: dataclasses, numpy, short docstrings that cite DESIGN rules.

### Not part of any task

Don't fold these into a task: wye work beyond task 0030's symmetric
prototype (decision 0017), tee generalisation (multi-layer, laterals, offset taps, exact tee
walls), `n_outer = 8` core filling, or anything in `docs/RESEARCH.md` §8.
They are design decisions, not low-hanging fruit.  (The tee side-corner
arc split is no longer needed: the block-layout tee places its saddle
corners on the branch diagonals, DESIGN §7.1.)

## Working a task (coding agent)

1. Pick a `ready` task whose dependencies are `done`.  Set its status to
   `in progress` here and in the task file.
2. You may refine **Do** and **Accept** with what you learn from the code.
   Record what you changed and why under **Agent notes**.
3. You may not change a decision record or edit `DESIGN.md`.  If the work
   needs a design choice, or shows that a decision is wrong:
   - write the question, with options and evidence, under **Questions for
     design**;
   - set the status to `blocked`;
   - stop, or move to another task.
   You may *propose* exact DESIGN.md wording there; the design session
   applies it.
4. When finished, fill in **Outcome**: what changed (files), test results
   (counts, and any known failures), measurements, surprises, and proposed
   follow-up tasks.  Set the status to `done`.

New tasks found while working go in **Outcome** as proposals.  The design
session turns them into task files.

## Task template

```markdown
# NNNN — Title

- **Status:** ready | in progress | blocked | done
- **Decision:** [NNNN — title](../decisions/NNNN-slug.md)  (or a DESIGN.md rule)
- **Depends on:** NNNN, … | —

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  The problem, with evidence (file:line, measurements).

**Where.**  Files and functions involved.

**Do.**  Numbered steps.

**Accept.**  Tests or measurements that prove it is done.

**Out of scope.**  (optional)

## Agent notes

## Questions for design

## Outcome
```
