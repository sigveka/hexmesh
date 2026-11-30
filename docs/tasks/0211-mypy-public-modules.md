# 0211 — Type checking: mypy on the modules behind the public API, widened by a list

- **Status:** done
- **Decision:** [0062](../decisions/0062-maintainability-before-1-0.md) (item 3)
- **Depends on:** 0209 (the lint gate lands first, so the fixes don't
  collide).
- **Blocks:** 0212.  Before 1.0.

Ground rules for all tasks: [README](README.md#ground-rules).

**Do.**
1. **Measure:** run mypy with `check_untyped_defs` on `hexmesh.core`,
   `hexmesh.sections`, `hexmesh.spec` and `hexmesh.assembly`, with
   gmsh as `Any` (`ignore_missing_imports` for gmsh only).  Record the
   count per module.
2. **Fix** to zero on those modules.
   - Where an annotation was wrong, correct it.
   - Where the code was wrong, fix it, with a test, and note it in
     *Agent notes*: those are the finds that justify the gate.
   - `Any` and `type: ignore[code]` each carry a comment.
3. **The gate:**
   - `[tool.mypy]` in `pyproject.toml`, with the checked modules as a
     list that only grows;
   - pin mypy in `dev`;
   - one CI job (Ubuntu, Python 3.11, the floor);
   - a step in `tools/local_check.py`.
4. **Widen** as far as it goes cheaply: `interchange`, `study`,
   `agent`, `io`, `errors`, `units`.  Leave out what costs more than
   a day, with the count recorded.
5. **Ship `py.typed`** if the public modules are clean, so users' type
   checkers read hexmesh's annotations.  Check the package data in the
   wheel.
6. CONTRIBUTING.md (*Working on the code*), CHANGELOG.

**Accept.**
- mypy passes in CI on the listed modules, and they include the four
  public ones.
- Code bugs found are fixed with tests and listed.
- `py.typed` is shipped, or the reason it isn't is recorded.

## Agent notes

**Measure (step 1).**  mypy 2.4.1 with `check_untyped_defs`, Python 3.11
target, gmsh as `Any`, on HEAD 1ec953b (2026-11-30; numpy 2.5.5,
scipy-stubs 1.18.1.1): 590 errors in 57 files.

| package | errors |
|---|---|
| `hexmesh.assembly` | 387 |
| `hexmesh.study` | 47 |
| `hexmesh.interchange` | 41 |
| `hexmesh.agent` | 40 |
| `hexmesh.core` | 34 |
| `hexmesh.sections` | 17 |
| top-level modules (`errors`, `_gmsh`, `_occ`, `session`, `version`) | 12 |
| `hexmesh.examples` | 7 |
| `hexmesh.io` | 5 |

`hexmesh.spec` has no source (a stale `__pycache__` only), so the
"public four" are `core`, `sections` and `assembly`: 438.  `units` was
clean.  Without scipy-stubs the first count was 458 on those three plus
what they import; the stubs took 3.

**Kinds.**  Most were `Optional` fields read after `resolve()` or a
check had set them (`n_layers`, `run_length`, `dR`, `n_arc`, a shell's
`dR`), `Shape` read as a circle or a rectangle where the layout makes
it one, a name reused with another type in one long function, and
untyped record dicts (`dict[str, Any]` now).  No `--strict`: untyped
`def`s are checked, not required to be annotated.

**Narrowing helpers** (the pattern for the rest):
- `errors.required(value, what)`: the value, or `InternalError("{what}
  is unset where it must be set")`.  Used where a field is `T | None` in
  the spec but set by then.  It infers `object` for a union argument,
  so `Tee._branch` checks `None` itself.
- `core.shape.as_outline`, `as_circle`, `as_rect`: a `Shape` as
  `CircleShape | RectShape`, a circle or a rectangle, else
  `InternalError`.  `Shape` is a runtime-checkable protocol, so members
  can't be added to it without `BlendShape` having them too
  (`isinstance` would change).
- `PipeSpec._defined_core`: (name, shape) of the core, or `spec_no_core`;
  it replaced `spec._core` unpacking in five modules.
- `TYPE_CHECKING` declarations for attributes set dynamically:
  `Profile`'s per-kind fields, `Sweep`/`_Toward`/`_AxialOutlet`'s
  subclass fields, `_Fields.args`.  `NetworkModel._undo_base` is
  written through `__dict__` (as it was read), not declared: a
  `TYPE_CHECKING` annotation in a dataclass is a field to mypy.
- Every `Any` and `# type: ignore[code]` has its reason on the line
  (`warn_unused_ignores` is on).

**Annotations that were wrong** (corrected, no behaviour change):
`_check_projection`/`_project_walls`/`_split_moves` (3-tuples, said 2),
`_revolve_high_order` (returns the moves, said `None`), `connect_aligned`
(4 items, said 3), `apply_boundary_roles_to_regions` (`None` key),
`SectionLayout.side_counts` (no default in `sections.oh`), `__exit__`
(`Literal[False]`), `SplinePipe.points` and `Drum.nozzles` (`Sequence`:
lists are the documented use and `__post_init__` makes the tuple; with
`py.typed` users' checkers would have flagged the examples).

**Code bugs found** (fixed, with tests in `tests/test_interchange.py`
and `tests/test_agent_advise.py`):
1. An unplaced port (`add_port(None)`) on a pipe, fitting or junction:
   `build`, `build_pieces` and every model operation that takes the
   tolerance (`select`, `cut`, `cut_at`, `join`) failed with numpy's `ValueError`.
   `graph._comps` now raises `part_position_missing` (new code; a
   terminal's port may still be unplaced).  `_Comp.start`/`end` stay
   `np.ndarray`: the check makes it true.
2. A tee junction without a centre: `TypeError` in placement.  The
   `junction_points_missing` check that set-ons and Y pieces had now
   runs for every junction after `_split_hosts`.
3. `agent._calibrate._classify`: a quantity whose error changes sign
   between the finest levels (Richardson "converging", last local order
   negative) gave `_k_needed` `None` and `max()` a `TypeError`.  Now out
   of range, no extrapolation.  The committed `calibration.json` is
   unchanged (`test_calibration_is_reproducible` passes).

Hardening without a reported failure (no test): the OpenFOAM readers in
`study/openfoam.py` raise `ReaderError` `openfoam_output_unparsable`
through one `_search` helper instead of `AttributeError` on `None`;
`version.py` falls back to the installed metadata when `pyproject.toml`
has a name but no version line; `bathymetry._load_route` takes any
sequence of points, as its annotation said; `_describe` names a junction
by its start when its centre is unset.

**Widen (step 4).**  It went all the way: `interchange`, `study`,
`agent`, `io`, `errors`, `units`, the top-level modules and
`examples`, about half a day.  So `[tool.mypy] packages = ["hexmesh"]`.

**The gate (step 3), refined.**  scipy-stubs 1.18 needs Python 3.12, so
the `dev` pin has a marker (`python_version >= '3.12'`): unmarked, it
would have broken `pip install -e ".[dev,study]"` in CI's 3.11 suite
jobs.  CI's `typecheck` job runs at 3.11 as the task says, so there
scipy is `Any` (an override in `[tool.mypy]`).  The job installs mypy
and numpy only (mypy reads the checkout).  numpy's types differ between
versions: 3.11 gets numpy 2.4.6, which found 5 errors 2.5.5 didn't
(fixed).  Both pass: 3.11 + numpy 2.4.6 without scipy-stubs, and 3.12 +
numpy 2.5.5 with them.  The optional extras (bathymetry's, matplotlib,
psutil) are `follow_imports = "skip"`, so the result doesn't depend on
which extras are installed.  Step `t` in `tools/local_check.py` runs
`python -m mypy` with no arguments (the pyproject config); the pre-push
hook runs `slt` for Python outside the watched paths.  No suite test
runs mypy itself (a minute cold, on six suite jobs); the CI job is the
gate.

**Regressions the typing pass made, found by the full suite** (2026-11-30;
312 failures in 13 files, all fixed before commit).  Worth knowing for
the next typing pass: mypy passing says nothing about these.
1. A `# type: ignore[code]  # reason` comment put mid-expression in
   `sections.build_face` swallowed `+ float(np.arctan2(…))`: every H
   core's ring corner angle became `rot`, so the corners coincided
   (`Could not create line`, OCC's `U1 == U2`).  Put such comments at the
   end of a line that holds no code after them.
2. A rename (`pts` → `interior`) in `place_partition_nodes` missed the
   last use, which then read the outer loop's `pts` (`IndexError`,
   `'int' object is not iterable`, every `n_outer = 8` mesh).  A shadowed
   name is invisible to mypy when both are `Any`.
3. Narrowing by `isinstance(x, CircleShape)` in `tee`, `intent` and
   `_advise` broke the DESIGN §3.1 cap (`test_shape_sites_cap`).  Now
   the shape is asked (`is_round`, `getattr(o, "arcs")`) and the
   `as_circle`/`as_outline` helpers in `core/shape.py` narrow.
4. The new `part_position_missing` check fired before a rejected part's
   own error (a PCF CROSS, whose branch ports are unplaced).  A rejected
   part's unplaced port is now NaN (it meets nothing), so
   `_reject_unsupported` still names it.

## Questions for design

## Outcome

- **Status:** done.  mypy 2.4.1 passes with `check_untyped_defs` on all
  of `hexmesh` (125 files), from 590 errors in 57; the gate is
  `[tool.mypy] packages = ["hexmesh"]`, CI's `typecheck` job (Ubuntu,
  3.11, numpy 2.4.6, scipy as `Any`), `local_check` step `t`, and the
  pre-push hook's `slt`.
- **Code bugs found** (agent notes): three, fixed with tests in
  `tests/test_interchange.py` and `tests/test_agent_advise.py`.
- **`py.typed`** ships: in `package-data`, and in a wheel built from
  the tree (`hexmesh/py.typed`).
- **Files:** 65 changed (+999 −408), and `hexmesh/py.typed`; the code in
  `core`, `sections`, `assembly`, `interchange`, `study`, `agent`, `io`,
  the top-level modules; `pyproject.toml`, the CI workflow,
  `tools/local_check.py`, the hook; API.md, `api-1.0.json`,
  CONTRIBUTING, CHANGELOG.
- **Tests:** full suite on the pass before the fixes: 4 604 passed, 312
  failed, 27 skipped (2 h 8 min with a peer's 4-core OpenFOAM run
  beside it).  After the fixes, the 312 rerun: all pass; and the full
  files around the changed modules (agent, duct tap, intent,
  interchange, PCF, tee, volunteer): 697 passed, 1 skipped.  CI runs
  the whole suite on the push.
- **Surprises:** the regressions in agent notes; scipy-stubs needs 3.12
  (the `dev` pin has a marker); numpy's types differ between 2.4 and
  2.5 (5 errors only on 2.4).
- **Follow-ups proposed:** none needed for 0212, which this unblocks.
