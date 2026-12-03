# 0214 — The public API typed precisely, API.md's headings generated from it, users told

- **Status:** done (2026-12-03, the design session at the user's
  request; the last quarter of the suite left to CI, see *Outcome*)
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

- **`JSONObject` is `dict[str, Any]`.**  JSON data's values aren't
  known statically (`json.load` gives `Any`).  The test rejects a
  written `Any` or a bare `dict`, so JSON data goes through the named
  alias.  Errors' `value` and `limit` take `object` (anything;
  `to_dict()` makes it JSON).
- **`hexmesh.Fitting`** (a public runtime union: `Sweep | Switch | Tee |
  Wye`, so `isinstance` works) was added for `Assembly.add` and `close`.
  `add` is overloaded, so `run, branch = asm.add(tee)` checks as
  `TeeOutlets` and `add(bend)` as `Interface`.  A plain union return would
  have made users' unpacking a type error.
- **The test also rejects** a bare `set`, `Sequence`, `Iterable`,
  `Mapping` or `Callable`.  That found four more (`Drum.nozzles`,
  `SplinePipe.points`, `read_bathymetry`'s `route`, `register_formatter`).
- **What the precise types exposed, fixed without changing behaviour:**
  - loop variables reused for two types (`operations._prefixed`,
    `Drum.__post_init__`);
  - `isinstance` filters in comprehensions that mypy doesn't narrow
    (`Drum._check_overlaps`: `cast`);
  - optional values set by an invariant (`Closure`'s outlet frame, a
    `Mesh`'s assembly, `_meets`' port positions: `errors.required`);
  - a `getattr` check (`_preview`);
  - `Straight.path` read `self.n_layers` where `_n_layers` (resolved) is
    meant;
  - one example (`rocket_injector_manifold`) passed `Interface | None`
    to `add()`.  A user's checker would flag the same, so the example now
    asserts it, saying why.
- **A latent trap avoided:** `study.stages._counts` took any field whose
  annotation *contains* "int" as a count.  With `stack_changes:
  Sequence[tuple[int, PipeSpec]]` that would have counted it.  It now
  matches `int` or `int | None` exactly (same fields as before, checked
  over all 11 fitting types).
- **The agent schema is unchanged.**  It reads field annotations, but the
  vector and `stack_changes` fields take their schema by name
  (`_VALUES`).  `api_inventory --check` shows additions only
  (`hexmesh.types`, `Fitting`).
- **Five exceptions** in the test, each forwarding or user-defined:
  `NetworkModel.add_port`/`add_part` `**kw` and
  `to_assembly`/`to_assemblies` `**options` (forwarded to typed
  constructors or `build`), and `Study.function`'s return (the user's
  function).
- **`tools/api_headings.py`** keeps a heading's own default text when it
  evaluates to the real default (`snap_tolerance=0.11 * inch`), and
  strips a forward reference's quotes.  It rewrote 27 headings.  Its
  report of parameters a section never mentions lists 42, mostly shared
  ones documented once for all fittings (`axial_grading`, `n_layers`);
  Bend's `stack_changes` now has a pointer to **Layer termination**.
- **mypy here** has one error that HEAD has too (`blocks.py:629`, with
  the system NumPy 1.26; CI's NumPy differs).

## Questions for design

## Outcome

- **Files:**
  - new: `hexmesh/types.py`, `tests/test_public_types.py`,
    `tests/test_api_headings.py`, `tools/api_headings.py`;
  - 35 modules under `hexmesh/` annotated (384 lines added, 206
    removed), and `Fitting` exported from `hexmesh` and
    `hexmesh.assembly`;
  - docs: API.md (27 headings regenerated, a Types section, a pointer in
    Bend's section), README.md, `docs/guide/install.md`,
    CONTRIBUTING.md, CHANGELOG.md, `docs/api-1.0.json` (additions only);
  - `tests/test_architecture.py`: `hexmesh.types` is a shared leaf.
- **Measured:**
  - of the 229 missing or loose public annotations found at the start
    (the first count, 156, missed methods and bare generics), 0 remain,
    with 5 listed exceptions;
  - mypy is clean but for the line HEAD has too (`blocks.py:629`, the
    system NumPy); ruff is clean;
  - the targeted tests pass: 177 (public types, headings, API
    inventory, architecture, agent schema);
  - **the suite in four batches** (the full run was stopped by the
    machine's memory reaper, not by a failure): batches 1–3, 76 of 100
    test files, 4 377 passed and 27 skipped (15, 57 and 26 minutes, with
    the tee's OpenFOAM run, 0186, loading the machine).  Batch 4 (24
    files: `test_switch` … `test_wye`, the validation tooling) was not
    run locally, at the user's call (2026-12-03): CI runs it on the push
    to `next`, before `main` moves (decision 0052).
- **Surprises:** the precise types exposed six latent narrowing gaps and
  one example passing `Interface | None` to `add()` (see *Agent notes*);
  none changed behaviour.
- **Follow-ups (proposed):**
  - the headings report's 42 parameters that their section doesn't
    mention: most are shared and documented once, but a pass could add
    pointers as for Bend;
  - the `local_check` (OpenFOAM steps) before the push, as for any
    change under `hexmesh/`.
