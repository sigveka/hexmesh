# 0211 — Type checking: mypy on the modules behind the public API, widened by a list

- **Status:** ready (after 0209)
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

## Questions for design

## Outcome
