# 0209 — Lint with a ratchet: ruff's pyflakes and bugbear rules in CI

- **Status:** ready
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

## Questions for design

## Outcome
