# 0236 — Releases 0.9.0 and 1.0.0: the exit criteria checked, the last removal, the tags

- **Status:** in progress (part A done 2026-12-13: v0.9.0 released; part B: v1.0.0 released 2026-12-28; the Zenodo DOI, step 10, waits on the user)
- **Decision:** [0042](../decisions/0042-road-to-1-0.md) (the exit
  criteria and its notes), [0068](../decisions/0068-write-openfoam-case-out-of-1-0.md)
  (the removal), [0074](../decisions/0074-vattenfall-les-not-a-1-0-criterion.md),
  [0075](../decisions/0075-no-runs-beyond-this-machine-before-1-0.md),
  [0076](../decisions/0076-kth-duct-not-a-1-0-criterion.md)
- **Depends on:** part A: none.  Part B: [0079](0079-validation-taylor-bubble.md),
  [0188](0188-hints-from-validation.md), [0189](0189-export-check-nek.md),
  [0199](0199-case-sheets-plots-glossary.md),
  [0200](0200-validation-bundles-compare.md),
  [0232](0232-essens-toc-marking.md), [0233](0233-api-reference-review-fixes.md),
  [0235](0235-documentation-sweep-before-1-0.md),
  [0237](0237-issue-forms-and-discussions.md), [0239](0239-try-it-notebook.md),
  [0240](0240-dark-pictures.md), [0242](0242-release-guards.md),
  [0243](0243-user-guide-before-1-0.md), [0244](0244-gallery-before-1-0.md),
  [0245](0245-validation-pages-before-1-0.md),
  [0246](0246-api-reference-before-1-0.md),
  [0247](0247-volunteer-page-before-1-0.md),
  [0248](0248-cli-pages-before-1-0.md),
  [0249](0249-docs-site-before-1-0.md), [0250](0250-readme-before-1-0.md)
  (decision 0080), [0255](0255-generated-cases-table.md) (decision 0057),
  [0256](0256-dev-setup-and-pre-push-check.md) and
  [0257](0257-claude-md-skills-and-settings.md) (decision
  [0081](../decisions/0081-developer-agent-setup.md)),
  [0258](0258-gmsh-5-support.md) (decision
  [0082](../decisions/0082-gmsh-5-before-1-0.md)),
  [0266](0266-shape-variants-check-and-warm-start.md) and
  [0267](0267-centreline-graph-importer.md) (decisions
  [0084](../decisions/0084-shape-variants-one-mesh-layout.md) and
  [0085](../decisions/0085-centreline-graph-importer.md): new names outside
  the 1.0 promise, so step 6's "fixes only" holds),
  [0270](0270-head-prototype.md) (decision
  [0086](../decisions/0086-head-prototype.md): a prototype, not exported),
  [0273](0273-public-head-and-vessel-examples.md) (decision
  [0087](../decisions/0087-public-head-and-vessel-examples.md): a public
  `Head` outside the promise, and two vessel examples),
  [0275](0275-checkmesh-skewness-report.md),
  [0276](0276-wye-crotch-wall-probe.md),
  [0277](0277-least-squares-gradient-advice.md) (decision
  [0089](../decisions/0089-checkmesh-skewness-and-gradients.md):
  `checkMesh`'s skewness), [0278](0278-pot-still-pot.md) (the pot
  still's pot, after 0273), [0280](0280-junction-walls-example-wider-wye.md)
  (the `junction_walls` example's wye at 45°, after 0276),
  [0281](0281-wye-meshed-sj-reject.md) (a wye's meshed SJ refused below
  0.1, decision [0090](../decisions/0090-wye-meshed-sj-reject.md)); the others decision
  [0077](../decisions/0077-reach-at-1-0.md)), and part A.  [0238](0238-pypi-publishing.md)'s
  outcome, not its success.
- **Blocks:** 1.0.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  No task cut the releases.  `docs/RELEASING.md` puts the
promised removal (`write_openfoam_case`, task 0220 step 4) in "the last
release before 1.0", so there are two: 0.9.0 with the removal, then
1.0.0.  Design checked decision 0042's criteria on 2026-12-13, at
`main` = a0c7336:

| 0042 criterion | Met by | State |
|---|---|---|
| 1. DESIGN §9 empty; `io.readers` removed | §9 shows *(none)*; 0150 removed the path | met |
| 2. Equal tees and laterals, angled tees from PCF (0103), insulated wyes, crosses rejected | the 0.6 and 0.7 milestones; 0103 done | met |
| 3. Per-arc counts on `CircleShape` | 0147 | met |
| 4. Every fitting family validated: Štigler tee (0162), the bend (0050), 0104, 0109, the helical pipe (0075) | all done; 0162 reported as `missed` | met |
| 5. The surface reviewed and frozen | `docs/api-1.0.json`, `test_api_inventory.py` | met: see step A2 |
| 6. Wheels and sdist on each GitHub release | 0149 | met (A4 checks again) |
| 7. Hints (0111) | 0111 done | met |
| Note 2026-11-18: export checks | 0189 (Nek) | **open** |
| Note 2026-11-21 and 0075: the ladder, the hints | 0188 | **open** |
| Note 2026-11-28 and 0076: new cases 0079, 0120 | 0120 done; 0079 | **open** |
| Note 2026-11-28: the docs site live | 0137, 0172 | met |
| Note 2026-11-28: 0198, 0199, 0200 | 0198 done; 0199, 0200 | **open** |
| Note 2026-11-29: the CLI rework (0203, 0204) | both done | met |
| Note 2026-11-29: maintainability (0209–0213) | all done | met |
| 0068: `write_openfoam_case` removed | 0220 step 4 | **open**: part A |

Out of 1.0 by decision: 0180 (0076), 0186's level 2, 0187, 0168 (0075),
0202 (0074).

The surface changed after v0.8.0 in seven commits to
`docs/api-1.0.json`, each from a decision: 0061 (0204's CLI), 0062
(0211's types), 0064 (0214), 0068 (0220's deprecation), 0069 (0221,
0222).  Between 0.9.0 and 1.0.0 it changes by fixes only (0042's note
of 2026-11-16).

**Where.**  `docs/RELEASING.md` (follow it; it has the commands),
`pyproject.toml` (the version), `CHANGELOG.md`,
`hexmesh/io/writers/openfoam.py`, `hexmesh/io/__init__.py`,
`hexmesh/io/writers/__init__.py`, `tests/io_formats/test_openfoam_output.py`,
`docs/api-1.0.json`.

**Do.**

*Part A: 0.9.0, now.*
1. **The removal** (task 0220 step 4), as `RELEASING.md`'s *Before 1.0*
   checklist lists it.  Tick its box, regenerate `docs/api-1.0.json`
   (`python3 tools/api_inventory.py`), and mark 0220 done.
2. **The surface since v0.8.0.**  Diff `docs/api-1.0.json` against the
   tag (`git diff v0.8.0 -- docs/api-1.0.json`).  Every change must trace
   to one of the decisions above or be a fix with a CHANGELOG line.  List
   anything that doesn't under *Questions for design* and stop.
3. **The CHANGELOG** per `RELEASING.md` §3: *Unreleased* becomes 0.9.0,
   with a five-line summary on top.  Mark every breaking entry since
   v0.8.0 (the removal at least), found the way §3 says, with the tag
   checked out in a worktree.
4. **Release 0.9.0** per `RELEASING.md` §1–7: the version, the quick
   validation checks, the gallery, CI green on `main`, the tag and the
   GitHub release with the wheel and sdist, and the install line after.
   **The tag and the release need the user's OK.**

*Part B: 1.0.0, after the tasks under Depends on.*
5. **Check the table above again:** each open row is met, or a decision
   takes it out.  Record the check under *Outcome* with the commit.
6. **The surface since 0.9.0:** fixes only, each with a CHANGELOG line
   (`git diff v0.9.0 -- docs/api-1.0.json`).  Anything else goes to
   *Questions for design*.
7. **The 1.0 wording.**  Find text that says "before 1.0", "0.8" or
   "release candidate" on the reader pages (README, the guide, the
   validation pages, `docs/WHY.md`, the badges) and set it to 1.0.  The
   records (decisions, tasks) keep their history.
8. **Release 1.0.0** as in step 4, with the user's OK for the tag.
   `RELEASING.md` now has eight steps: §5, *gmsh releases since the
   last tag*, was added 2026-12-23 (the user).  For 1.0 it reads gmsh
   5.0.0's changelog, which task 0263 has checked, and any gmsh release
   after it.
9. **After the tag:** the README's install line and the site show 1.0.0;
   open a `## Unreleased` for 1.x.
10. **The DOI** (decision 0077 item 6): the user connects Zenodo to the
    repository (zenodo.org, log in with GitHub, switch the repository
    on) before creating the 1.0.0 release, so the release gets a DOI.
    **Done by the user on 2026-12-13:** the GitHub integration is on
    for `sigveka/hexmesh`.  After 1.0.0, check the Zenodo record's
    title, author and licence (it reads `CITATION.cff`).
    After it: the DOI in `CITATION.cff` (`doi:`) and a DOI badge in the
    README (a local image, task 0223), in a follow-up commit.
11. **The announcement:** tell the design session the tag is out, for
    task 0241's drafts.

**Accept.**
- Part A: `grep -rn write_openfoam_case hexmesh tests` finds nothing;
  `test_api_inventory.py` passes; v0.9.0 is a GitHub release with a
  wheel and sdist that install by URL.
- Part B: every row of the table is met or out by a decision; v1.0.0 is
  a GitHub release on a commit `main` carries, CI's gate green, its
  wheel installs by URL, and the site shows 1.0.0; the release has a
  Zenodo DOI, in `CITATION.cff`.

**Out of scope.**  conda-forge (0042 criterion 6; 1.x).  PyPI is task
0238 (decision 0077), which 1.0 doesn't wait on.  The 1.x tasks named above.

## Agent notes

**Part A, 2026-12-13 (coding session, from `main` = c48b956).**
- **A1, the removal:** `hexmesh/io/writers/openfoam.py` deleted (only
  the function and its private helpers were in it), with the two
  re-exports and the warning test.  A test docstring named it and is
  reworded, so `grep -rn write_openfoam_case hexmesh tests` finds
  nothing.  `docs/api-1.0.json` is unchanged: the function was already
  out of `__all__` (0220).  CONTRIBUTING's package table named the
  module for `hexmesh/io`; it names `writers/openfoam_boundary.py` now.
  RELEASING's box ticked; 0220 done.
- **A2, the surface since v0.8.0:** 40 changed paths in
  `docs/api-1.0.json`, all from the seven commits the task lists.
  - CLI (0204, decision 0061): `--json` and `--debug` on every command,
    `check` and `doctor` added, the invocation with `--json`, help texts,
    `validate`'s result "the same as check".  (0221, decision 0069):
    `build --openfoam`, `build`'s result gains `roles`, the network
    argument's help names `--spec`.
  - Codes added, none retired: `part_position_missing` and
    `openfoam_output_unparsable` (0211, decision 0062), `spec_key_invalid`
    (0221).
  - Python: `hexmesh.types` and `Fitting` (0214, decision 0064);
    `hexmesh.study.openfoam`'s five names (0222, decision 0069);
    `hexmesh.io.write_openfoam_case` gone (0220, decision 0068).
  - No signature of a name promised at v0.8.0 changed.  Nothing to put
    under *Questions for design*.
- **A3, the CHANGELOG:** *Unreleased* is 0.9.0 with a summary and a
  **Breaking:** paragraph.  Breaking, found against v0.8.0 in a worktree:
  the removal; the CLI's Markdown (already marked); spec files read
  strictly (was *Behaviour*: an unknown key that was ignored now fails);
  `convert`'s and `foam`'s keyword-only arguments (0222; the module
  wasn't promised at v0.8.0, but the arguments moved).  No code retired,
  no other public name gone; the saved description is still version 4.
  Meshes move only over a gridded seabed (0171) and for a core given
  `first_cell` in a spec file (0221); the summary says so.
  - **About twenty finished tasks had no entry** (0050, 0120, 0162,
    0190, 0195, 0197, 0210, 0212, 0223–0231, 0234): added as eleven
    grouped entries at the top of 0.9.0.
- **A4, so far:** the version is 0.9.0 in `pyproject.toml`,
  `CITATION.cff` (released 2026-12-13), the badges (`tools/badges.py`),
  the README's badge and install lines, and `docs/guide/install.md`'s
  install lines.
  - **Quick validation checks** (§4), native OpenFOAM v1912: all 21
    in one detached run (the user's OK), `-n 2`, nothing else heavy
    running: 20 passed, 1 error, 53 min.  The error was the test, not
    the flow: `test_stenosis_coarse` passes `--end-time 10`, which the
    stenosis driver lost when it was split into stages (task 0213,
    fd00000).  `--end-time` is back in `validation/stenosis/run.py`, as
    a level argument (it enters the stamps) that caps `problem.json`'s
    `max_time`; the stored levels' arguments are unchanged.  Rerun
    alone: passed (85 s).  So 21 of 21.
  - **Fast suite** (foreground batches, `-n 8`, on d76eccf plus these
    edits): validation 600 + interchange 115; agent and core 670;
    fittings 483; project 527 + examples 54; io_formats 149 and 33 of
    35 example round trips (plus rocket_injector_manifold alone);
    assembly 2 398 passed, 14 skipped.  Not run here: the
    subsea_pipeline round trip and `test_second_order.py`, each over 10
    minutes (CI runs both; nothing they exercise changed).  ruff and
    mypy clean.
  - **Gallery** (§5): no rebuild.  The only meshes that moved since
    0.8.0 are `subsea_pipeline`'s (0171), whose pictures that commit
    rebuilt (744a94f), and a spec file's graded core (0221), which no
    example uses.

**Part B, 2026-12-28 (coding session, from `main` = d7f79a6).**
- **B5, the table again:** every task under *Depends on* is done but
  0238 (PyPI), blocked on the user's account; 1.0 waits on its outcome,
  not its success (decision 0077).  The table's open rows: 0189 done;
  0188 done; 0079 done (`missed`, decision 0073); 0199 and 0200 done;
  0220's removal done in 0.9.0.  Every row met.
- **B6, the surface since v0.9.0** (`git diff v0.9.0 --
  docs/api-1.0.json`, 22 lines): two codes added,
  `write_folder_missing` (task 0233, 7484780) and `cli_command_unknown`
  (task 0248, 964909a), each with a CHANGELOG line; the help of `--spec`
  (eight commands) and `advise --inputs` reworded (0248, 964909a), which
  had no line: one sentence added to 0248's entry.  Against v0.9.0 in a
  worktree: no code retired, no promised name gone, no promised
  signature changed, the saved description still version 4.  Nothing for
  *Questions for design*.
- **B7, the 1.0 wording:** the reader pages searched for "before 1.0",
  "0.8", "0.9" and "release candidate".  `STABILITY.md`'s "Before 1.0 a
  change … is still possible" now says breaking changes, before 1.0 and
  in 2.0, are marked.  "Not promised for 1.0" stays (still true at 1.0);
  "a wye that meshed in 0.9" stays (history).  The version lines are B8.
- **B8, so far:** the version is 1.0.0 in `pyproject.toml`,
  `CITATION.cff` (released 2026-12-28, to match the tag's day), the
  badges, the README's badge and install lines, the notebook, and
  `docs/guide/install.md` (install lines and the doctor sample).  The
  CHANGELOG's *Unreleased* is 1.0.0 with a summary, and a new empty
  *Unreleased* above it: nothing breaks since 0.9.0; `mesh()`'s wye
  refusal (0281) is a tightened limit, *Behaviour* by `STABILITY.md`.
  - **gmsh releases since v0.9.0** (§5): only 5.0.0 (PyPI, 2026-12-18).
    Its changelog was read for task 0258 (supported; the suite passes on
    it) and task 0263 (its automatic sweeps don't reach junctions;
    `WHY.md` updated).  Nothing further for hexmesh.
  - **Quick validation checks** (§4), native OpenFOAM v1912, all 21 in
    one detached run (the user's OK), `-n 2`, after the gallery and with
    nothing else heavy running: **21 of 21 passed**, 36 min.  Poiseuille
    (cells scale by 8, errors decrease, fine level within 1 %,
    extrapolated within 0.1 %, observed order of u_max), mass balance,
    meshes OK, the non-orthogonality trend's meshes, the heated rod
    (graded, uniform), layered conduction (convection, fixed), the
    rectangular duct (O-H, H, control), the stenosis, the pulsatile
    stenosis's one period, Womersley.
  - **PyPI's outcome** (decision 0077 item 3; task 0238), recorded
    before the tag: 1.0 without PyPI, the user's choice; the README keeps
    the wheel URL and git lines.
  - **Gallery** (§6): rebuilt whole from f442bc0 (74663f8).  Every
    picture came out byte-identical; only build times and the footer
    moved.

## Questions for design

## Outcome

**Part A done, 2026-12-13: v0.9.0.**
- **Release commit:** aa46ff3 (`main`; CI run 49121501118, the full
  matrix, gate green; promoted with `tools/promote.py`).
- **Tag and release** (the user's OK): `v0.9.0`, annotated, on aa46ff3;
  the GitHub release's notes are the CHANGELOG's 0.9.0 section (no
  relative links to rewrite).
  <https://github.com/sigveka/hexmesh/releases/tag/v0.9.0>
- **Release workflow** (run 49131219350): built and checked the wheel
  and sdist, attached both (`hexmesh-0.9.0-py3-none-any.whl`,
  `hexmesh-0.9.0.tar.gz`), and installed the wheel by URL on Linux,
  macOS and Windows: all green.
- **The git install line** (RELEASING §7), in a fresh venv outside the
  checkout: `hexmesh @ git+…@v0.9.0` imports 0.9.0 from the venv;
  `hexmesh estimate pcf_line.pcf --spec sizes.json --insulation` (the
  sizes from *A PCF file without code*) gives 35 712 cells, as in 0.8.0.
  The venv was deleted.
- **Acceptance, part A:** `grep -rn write_openfoam_case hexmesh tests`
  finds nothing; `test_api_inventory.py` passes; v0.9.0 is a GitHub
  release with a wheel and sdist that install by URL.  Met.
- **Surprise:** about twenty finished tasks had no CHANGELOG line (A3);
  a release task is where that shows.  And the stenosis quick check had
  been broken since its driver's split (fd00000, 2026-12-01): CI doesn't
  run OpenFOAM, and no release ran the quick checks in between.

**Part B, 2026-12-28: v1.0.0** (steps 5–9 and 11 done; step 10, the
DOI, open: below).
- **Release commit:** 369d597 (`main`; CI run 52354841686, all 11 jobs
  that ran green, macOS included; promoted with `tools/promote.py
  --release`).  Docs run 52354841653 green.
- **Before it:** the local fast suite, 5658 passed and 58 skipped; the
  quick validation checks, 21 of 21; the gallery rebuilt whole; PyPI's
  outcome recorded (task 0238: 1.0 without it, the user's choice).
- **Tag and release** (the user's OK): `v1.0.0`, annotated, on 369d597,
  published 2026-12-28 22:15 UTC.  The notes open with the README's
  hero `<picture>` and its caption, then the CHANGELOG's 1.0.0 section,
  every link and image pinned at the tag.
  <https://github.com/sigveka/hexmesh/releases/tag/v1.0.0>
- **Release workflow** (run 52397042180): built, checked and attached
  `hexmesh-1.0.0-py3-none-any.whl` and `hexmesh-1.0.0.tar.gz`, and
  installed the wheel by URL on Linux, macOS and Windows: all green.
- **The git install line** (RELEASING §8), in a fresh venv outside the
  checkout: `hexmesh @ git+…@v1.0.0` imports 1.0.0 from the venv;
  `hexmesh estimate line.pcf --spec sizes.json --insulation` (the
  sample and sizes of *A PCF file without code*) gives 35 712 cells, as
  the guide says.  The venv was deleted.
- **Step 9:** the README's and the guide's install lines name 1.0.0 (B8);
  `## Unreleased` is open for 1.x.  The site's deploy follows `main`.
- **Step 11:** the design session was told the tag is out (task 0241).
- **Step 10, the DOI: not minted.**  15 minutes after the release
  (22:30 UTC), Zenodo's search finds no hexmesh record, for 1.0.0 or
  0.9.0 (its one hit for "hexmesh" is an unrelated paper), and the
  repository has no webhooks (`gh api repos/sigveka/hexmesh/hooks` is
  empty).  Zenodo archives a release through a webhook it adds when the
  repository is switched on, so the switch of 2026-12-13 seems not to
  have taken, or to have been undone.  The user's step: check the
  repository is on at zenodo.org (GitHub settings), and then how to get
  1.0.0 archived (Zenodo archives releases published after the switch).
  `CITATION.cff`'s `doi:` and the README's badge wait for it.
