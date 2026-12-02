# 0064 — The public API's types as a promise: complete annotations, an API reference generated from them, and users told

- **Status:** accepted (2026-12-02, the user)
- **Date:** 2026-12-02
- **Tasks:** 0214 (before 1.0)

## Context

Decision 0062 put mypy in CI on all of `hexmesh` (task 0211), and
hexmesh ships `py.typed`.  So users' type checkers and editors already
read our annotations: they are part of what users see.  The user
(2026-12-02) asked whether the documentation should be reworked now that
the code is typed.

**What the design session found** (2026-12-02, at 8849f56):
- **Contributors are covered.**  CONTRIBUTING.md (task 0211) says the type
  check passes, how to annotate, and that an `Any` or `type: ignore`
  carries its reason.
- **Users aren't told.**  README.md, the install guide and API.md never
  say that hexmesh is typed, nor that a script can be checked with mypy
  or Pyright before a long meshing run.
- **API.md's headings are hand-written and have drifted.**  Of the 17
  headings that name a top-level callable:
  - `Straight` lacks `twist`;
  - `Bend` lacks `stack_changes`, and its section never mentions it;
  - `Tee` lacks `n_radial` and `radial_grading`.
  The headings carry no types.  Nothing tests them against the code.
- **The public annotations are loose.**  Of the 708 parameters of the
  callables in the frozen surface (`docs/api-1.0.json`, task 0150):
  - 63 have no annotation, e.g. `Assembly(position=, direction=, up=)`,
    the errors' `value` and `limit`, `build(spec=)`;
  - 93 are a bare `tuple`, `dict` or `list`, e.g. `Bend.toward: tuple |
    None` where three floats are meant.
  The fittings' protocol methods (`fill`, `ports`, `resolve`,
  `layers_ok`, `centreline_length`) are public names on public classes,
  and are mostly unannotated.
- **Vector inputs** go through `np.asarray`: a tuple, a list and a NumPy
  array all work today.

Tightening an annotation changes no behaviour.  But after 1.0 it can
fail a user's type check that passed before, so it belongs before the
freeze.

## Options

- **A. Docs only:** say that hexmesh is typed, and fix the three
  headings by hand.  The loose annotations stay part of 1.0, and the
  headings drift again.
- **B. Complete the annotations, generate the headings from them, tell
  users (chosen).**
- **C. A generated reference** (Sphinx autodoc, pdoc) in place of API.md.
  It would fight the docs site, which is Essens from the Markdown
  (decision 0049).  And only 22 docstrings in the package have parameter
  sections, so API.md's prose, the limits and the error codes would be
  lost.

## Decision

**B.**  Its parts:

1. **Every public signature is annotated, and precisely.**
   - "Public" means the frozen surface: every callable in
     `docs/api-1.0.json`, the methods and dataclass fields of its public
     classes, and their returns.
   - No parameter or return is left unannotated.  No bare `tuple`,
     `list` or `dict` where the element types are known.
   - **Shared aliases in a public module `hexmesh.types`:**
     - `Vec3 = tuple[float, float, float]`, for what hexmesh returns;
     - `Vec3Like`, for what it accepts: a sequence of floats or a NumPy
       array, three components checked at runtime as now;
     - `JSONValue`, for JSON-shaped data (errors' `where`, `value` and
       `limit`; descriptions).
     They make an annotation readable where the raw form wouldn't be.
   - **Inputs broad, outputs exact.**  A parameter accepts what the
     runtime accepts.  No call that runs today becomes a type error.
   - **A test enforces it:** it fails on an unannotated or bare-container
     public parameter or return.  An exception is listed in the test
     with its reason.
2. **API.md's signature headings are generated from the code, with
   types.**
   - A tool (`tools/api_headings.py`) rewrites each `### \`Name(…)\``
     heading from `inspect.signature`;
   - a test fails when a heading differs from the code, naming the tool;
   - the prose stays hand-written.  A parameter in a heading but not in
     its section's prose is reported, not failed.
3. **Users are told:**
   - the README (one line, near the install), the install guide and
     API.md's introduction say that hexmesh ships type information;
   - they also say that `mypy` or Pyright checks a script's calls before
     a long meshing run.
4. **Who does it.**  The user asked the design session to do task 0214
   itself (2026-12-02).  That is an exception to the session split, for
   this task only.  The coding session is told, and keeps off the files
   the task touches while it runs.

## Consequences

- **DESIGN.md:** no change.
- **`docs/api-1.0.json`** gains `hexmesh.types`.  Adding a public module
  before 1.0 is allowed (task 0150's inventory).
- **CONTRIBUTING.md** names the new test and the headings tool.  Its
  typing paragraph says that public annotations are a promise to users.
- **Harder:** a new public parameter needs a precise annotation and a
  regenerated heading.  The tests say both.
- **Future expansions:**
  - The agent SDK (0019) gains most: typed signatures are what tool
    schemas are built from;
  - the simulation suite (0030) and its versioned contracts gain the
    same way;
  - vascular networks (0018), flow restrictions (0021) and pipe-in-pipe
    (0035) are not constrained.  Their new fittings are annotated like
    the others.

## Verified vs. assumed

- **Measured at 8849f56:** the 708, 63 and 93 counts (an `inspect` pass
  over `docs/api-1.0.json`'s callables), the three drifted headings, and
  `np.asarray` on vector inputs (`assembly/fittings.py`).
- **Assumed:** that no annotation needs to narrow what the runtime
  accepts.  The task records any place where it would have to.
