# 0214 — The public API typed precisely, API.md's headings generated from it, users told

- **Status:** in progress (the design session does it, at the user's
  request, 2026-12-02)
- **Decision:** [0064](../decisions/0064-typed-public-api-and-reference.md)
- **Depends on:** 0211 (mypy on all of hexmesh), 0150 (the API inventory).
- **Blocks:** none.  Before 1.0.

Ground rules for all tasks: [README](README.md#ground-rules).

**Do.**
1. **`hexmesh.types`:** `Vec3`, `Vec3Like` and `JSONValue`, with
   docstrings, added to the API inventory.
2. **Annotate the public surface** (decision 0064 point 1): every
   callable in `docs/api-1.0.json`, its public classes' methods and
   dataclass fields, and their returns.  Inputs stay as broad as the
   runtime accepts.  mypy stays green.
3. **The test** (`tests/test_public_types.py`): it fails on an
   unannotated or bare-container public parameter or return, and lists
   any exceptions with reasons.
4. **`tools/api_headings.py`** (`--check`, `--write`): rewrites API.md's
   `### \`Name(…)\`` headings from `inspect.signature`, with types.  A
   test runs `--check`.  Fix the three drifted headings (`Straight.twist`,
   `Bend.stack_changes`, `Tee.n_radial` and `radial_grading`), and
   report a heading parameter that its section's prose doesn't mention.
5. **Docs:**
   - README, `docs/guide/install.md` and API.md's introduction: hexmesh
     ships type information, and checking a script with mypy or Pyright
     before a long run is worth it;
   - CONTRIBUTING's typing paragraph: the new test and tool;
   - CHANGELOG.

**Accept.**
- The public-types test passes with no unexplained exceptions.
- mypy, ruff, and the full suite pass.
- `api_headings.py --check` is clean.
- No example or test changes behaviour.

## Agent notes

## Questions for design

## Outcome
