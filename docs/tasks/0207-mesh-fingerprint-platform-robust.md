# 0207 — A mesh fingerprint that doesn't depend on the platform, before the `volunteer-3` tag

- **Status:** ready
- **Decision:** [0044](../decisions/0044-volunteer-runs.md) (the
  mechanical check); [0061](../decisions/0061-cli-ergonomics.md)
- **Depends on:** none.
- **Blocks:** the `volunteer-3` tag (0206).  Before 1.0.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  0206's newcomer pass found that the helical contribution
meshed on the Windows laptop recorded fingerprint `09deb19d…`.  The same
level on Linux gives `0a420c64…`.  The laptop's tree had local edits, so
the platform isn't proven to be the cause, and the user can't run the
Windows check soon (2026-11-29).  The design session's reading:
- today's fingerprint (`validation/volunteer.py`, `mesh_hash`) is
  SHA-256 over the exact `$Elements` and `$PhysicalNames` text and the
  node coordinates rounded to 1e-12;
- rounding at a fixed grid isn't robust.  A coordinate that differs in
  its last bits between two libm's (the sines and cosines of the arcs)
  flips its rounding when it lies near a grid boundary;
- with a few hundred thousand coordinates, a few such flips per mesh
  are plausible.  A fingerprint must not depend on where a value falls
  relative to an arbitrary grid.
So make it robust now, rather than wait for the test.

**Do.**
1. **Fingerprint format 2**, in the contribution and on the cards:
   - **topology, exact:** SHA-256 over the physical names, the element
     types and connectivity, and the node count, as today;
   - **geometry, with a tolerance:** per physical group, and for the
     whole mesh, the count and the sums of x, y, z, x², y², z², xy, yz,
     zx over its nodes, as float64.  Compare each against the reference
     at a relative tolerance of 1e-9 of the network's bounding-box size
     (scaled for the squared terms);
   - **the record:** `{"format": 2, "topology": sha, "moments": {…}}`.
2. **`check`:**
   - format 2 is compared as above;
   - format 1 (every older tag, and the user's own bend run on
     `volunteer-bend-2`) is compared as today;
   - if format 1 mismatches, the message says the result may have come
     from another platform.  The maintainer can accept it with
     `--accept-mesh-from <platform>` after re-meshing that level on the
     contributor's platform and matching there.  The acceptance is
     recorded in the merged level, with who and why.
3. **Show it's robust** without a Windows machine:
   - perturb every coordinate of a real level's mesh by a few ulps,
     randomly, which mimics another libm;
   - show format 1 changes, and format 2 still matches;
   - show format 2 rejects a real change: one moved node, by 1e-6 of
     the size; one swapped element; a renamed group.
4. **The cards and VOLUNTEERS** record format 2 for the levels now open.
   CHANGELOG (Development).
5. Then 0206's tag goes on the promoted commit that carries this, with
   the user's OK.

**Accept.**
- Format 2 matches under ulp perturbation and catches real changes,
  under test.
- Format 1 contributions are still checked.
- The platform acceptance path is recorded in the merged result.

## Agent notes

## Questions for design

## Outcome
