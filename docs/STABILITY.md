# Stability

What hexmesh promises from 1.0, what isn't promised though you can import it, and how saved descriptions, error codes, limits and meshes stay stable.

**From 1.0, nothing promised breaks until 2.0.**  Before 1.0 a change
to what is promised is still possible; every breaking change is marked
**Breaking** in the [changelog](../CHANGELOG.md), with what to do.

- **What is promised** is listed in
  [`docs/api-1.0.json`](api-1.0.json), generated from the code and
  checked by a test:
  - the names in the `__all__` of `hexmesh`, `hexmesh.agent`,
    `hexmesh.assembly`, `hexmesh.core`, `hexmesh.errors`,
    `hexmesh.interchange`, `hexmesh.interchange.importers`, `hexmesh.io`,
    `hexmesh.study` and `hexmesh.units`, with every argument and default;
  - the saved description's schema (`hexmesh schema`), the CLI's
    commands and JSON envelope, and the manifest's format;
  - every error, warning and notice code.

  In 1.x a name, argument or code may be added, never removed or
  renamed.  A name may be deprecated (it warns) and is removed in 2.0
  at the earliest.
- **Importable but not promised:** everything else.  These are easy to
  reach, so they are named here:
  - `hexmesh.sections` (the face builders);
  - `hexmesh.io.writers` (use `hexmesh.io`);
  - `hexmesh.assembly.fittings` (use `hexmesh` or `hexmesh.assembly`);
  - the shapes' outline methods (`corner`, `ring_corner`, `extent`,
    `period`, …);
  - the junctions' block-layout methods (`layout`, `skeleton`, `wall`);
  - the constructors of `Interface` and `FillResult`;
  - `Head`, the vessel head ([decision 0087](decisions/0087-public-head-and-vessel-examples.md)):
    importable from `hexmesh` and `hexmesh.assembly`, saved with a
    network, and marked `"x-promised": false` in the schema;
  - any module or name starting with `_`.

  The network document isn't in 1.0.
- **Saved descriptions** (`Assembly.save`, `to_dict`) carry a format
  version.  An older one either loads, migrated on load (version 1's
  `rot` in radians is converted to degrees), or fails with
  `description_version_unsupported`, naming its version.  It is never
  misread.
- **Error codes are stable.**  A code may be added; removing or renaming
  one is a breaking change.
- **Limits may move.**  A limit's value (`hexmesh.assembly.limits`) and
  its level (warning or error) may change in 1.x as measurements justify.
  Loosening one isn't noted; tightening one, or turning a warning into an
  error, is noted in the CHANGELOG under *Behaviour*, with the
  measurement.  The limits' codes are only added.
- **Meshes are reproducible.**  The same description, hexmesh version,
  gmsh version and system give the same mesh, byte for byte; every
  gallery example is checked.  A change that moves nodes is noted in
  the CHANGELOG.

*Background:* [decision 0042](decisions/0042-road-to-1-0.md) (the promise) · [decision 0032](decisions/0032-network-interchange.md) (saved descriptions)

---

**Next:** [Installation](guide/install.md) · [The API reference](../API.md) · [Back to the guide](GUIDE.md)
