# 0209 — Lint with a ratchet: ruff's pyflakes and bugbear rules in CI

- **Status:** done
- **Decision:** [0062](../decisions/0062-maintainability-before-1-0.md) (item 1)
- **Depends on:** none.
- **Blocks:** 0211.  Before 1.0.

Ground rules for all tasks: [README](README.md#ground-rules).

**Do.**
1. **Measure:** run `ruff check --select F,B` (the pinned ruff 0.17.6)
   on `hexmesh`, `validation`, `tools` and `tests`, and record the
   count per rule and per area in *Agent notes*.
2. **Fix what is real:** unused imports and names, undefined names,
   mutable defaults, loop-variable capture, `except` that swallows
   everything, assert on a tuple, and the like.  Commit by area, small.
   Check each fix that touches behaviour with the suite.
3. **List the rest:** what is deliberate goes under
   `[tool.ruff.lint.per-file-ignores]` with a comment giving the reason.
   A `noqa` gets a reason on the same line.  The list only shrinks.
4. **The gate:**
   - add a `[tool.ruff.lint]` select of `F` and `B` in
     `pyproject.toml`;
   - `tools/local_check.py` runs the lint as its own step, and keeps the
     syntax guard at the Python floor (task 0194) as it is;
   - CI runs it in one job (Ubuntu, Python 3.x);
   - the ruff version stays pinned in the `dev` extra.
5. **No import sorting or formatter** (decision 0062).
6. CONTRIBUTING.md: one line under *Working on the code*.  CHANGELOG
   (Development).

**Accept.**
- `ruff check` passes in CI with `F` and `B` selected.
- Every ignore has a reason.
- Counts before and after are recorded.

## Agent notes

- **Before (2026-11-30, ruff 0.17.6, `--select F,B`): 317 findings.**

  | rule | hexmesh | validation | tools | tests | total |
  |---|---|---|---|---|---|
  | B905 zip without `strict=` | 117 | 46 | 1 | 38 | 202 |
  | F401 unused import | 27 | 9 | | 14 | 50 |
  | B023 closure uses loop variable | 21 | | | 1 | 22 |
  | F841 unused variable | 5 | 8 | | 2 | 15 |
  | B007 unused loop variable | 5 | 4 | 1 | | 10 |
  | F821 undefined name | 6 | | | | 6 |
  | F811 redefined while unused | 3 | | | 2 | 5 |
  | B904 raise without `from` in `except` | 4 | | | | 4 |
  | F541 f-string without placeholders | 2 | | | | 2 |
  | B017 `pytest.raises(Exception)` | | | | 1 | 1 |
  | **total** | 190 | 67 | 2 | 58 | 317 |

- **After: 0 with the config; 93 fixed, 224 listed** (B905 202, B023 22).
- **One real bug (F821):** `interchange._build._elbow_params` raised
  `AssemblyError` without importing it, so a file's bend with no corner
  point, a corner on an end point, or straight legs failed with
  `NameError`, not `bend_geometry_invalid`.  Fixed with the module's
  lazy import; `tests/test_interchange.py` checks the three cases.  The
  other F821s were annotations only (`TYPE_CHECKING` imports now).
- **F401:** dead imports removed.  Names other modules import through a
  module that only passes them on now come from where they are defined
  (`FillResult` from `sweep`, `AssemblyTypeError` from `errors`).
  Deliberate re-exports use the `X as X` form: `hexmesh.__version__`,
  the `sections` facade, `io.writers`, and pcf's `TOL_RELATIVE` and
  `INSULATION` (kept for code from before task 0066's move).
  `study.STATUS` dropped (not in `__all__`, unused).  `_build`'s
  imports of the model's `Reducer`/`Straight`, shadowed by the
  assembly's in `_place_chain`, removed.
- **F841:** leftovers.  The Y-piece stem check's unused `d2` is right:
  an asymmetric Y piece is rejected further on (`ypiece_asymmetric`).
- **B904:** bathymetry's four optional-dependency `ImportError`s chain
  the original (`from err`).  **B017:** the test asserts `SpecError`.
- **B023 (listed):** all 22 are closures called within the iteration
  that defines them (sort keys, `re.sub` callbacks, per-iteration
  helpers); nine files in `per-file-ignores`.
- **B905 (listed, the user, 2026-11-30):** 202 sites, ~46 deliberately
  offset (`zip(rows, rows[1:])`); ignored project-wide with the reason,
  over `strict=True` reviewed per site or ruff's `strict=False`
  everywhere.  A later task can turn it on.
- **Refinements to the steps:** step 4's `local_check` lint is step `l`
  (default `slabcde`; the pre-push hook runs `sl` for Python outside
  the watched paths).  CI's `lint` job installs the `dev` extra's pin
  by `grep` on `pyproject.toml`, so the pin stays in one place; a test
  keeps the job's paths and `LINT_PATHS` equal.  The suite also lints
  (`test_the_code_passes_the_lint`) wherever ruff is installed.
- **Outside the four areas** (not gated): 11 findings in `benchmarks/`,
  `docs/gallery/build.py`, `docs/site.py` and
  `docs/integrations/evidence/` (left as they are: evidence scripts).

## Questions for design

## Outcome

Done 2026-11-30 (coding session).

- **Files:** `pyproject.toml` (`[tool.ruff.lint]`: select F, B; B905
  ignored, B023 per file, each with its reason; the `dev` pin's comment),
  `.github/workflows/tests.yml` (a `lint` job), `tools/local_check.py`
  (step `l`, `LINT_PATHS`, `lint_argv`), `tools/hooks/pre-push`
  (comment), CONTRIBUTING.md (one line), CHANGELOG (Development); the
  fixes in 26 files under `hexmesh/`, 9 under `validation/`, 1 under
  `tools/` and 16 under `tests/` (besides the two with new tests).
- **Counts:** 317 findings before; 0 after with the config (93 fixed,
  224 listed under two rules).
- **Tests:** +3 (`test_elbow_params_bad_corner_raises_coded_error`),
  +4 in `tests/test_local_check.py` (the lint's arguments, its failure
  report, CI and the local check lint the same paths, the code passes).
  Full suite here: 4 917 passed, 18 skipped (3 workers, 2 h 6 min beside
  task 0186's level 2).
- **Surprises:** one real bug (F821, above), on a path no test reached.
  A broken `noqa` (`# noqa: BLE001: …`) in
  `tests/test_export_formats.py` was fixed so ruff reads it.
- **Follow-ups proposed:** B905 per site, if the design session wants
  `strict=True` where lengths must match; the 11 findings outside the
  four areas (`benchmarks/`, `docs/`), if those join the lint.

