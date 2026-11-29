# 0207 — A mesh fingerprint that doesn't depend on the platform, before the `volunteer-3` tag

- **Status:** done (2026-11-29; the push, promotion and `volunteer-3` tag wait for
  the user's OK)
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

- **2026-11-29, the user** (via the design session): 0207 before 0205's
  tightening, and light on CPU while 0186's level 2 runs.  Everything
  here ran on one core at low priority.
- **The measurement first** (before the code): every coordinate moved by
  a random whole number of ulps in [-k, k], which mimics another libm.

  | Mesh | k | format-1 roundings flipped | first-moment Δ / size | second-moment Δ / size² |
  |---|--:|--:|--:|--:|
  | try-out (5 929 nodes) | 1-8 | **0** in 20 seeds each | ≤ 4e-13 | — |
  | helical `re3000_n24` (2 789 890 nodes) | 1 | 832-886 | ≤ 3e-14 | ≤ 4e-14 |
  | | 2 | 1 288-1 327 | ≤ 3e-14 | ≤ 2e-14 |
  | | 4 | 2 169-2 236 | ≤ 1e-13 | ≤ 4e-14 |

  - **On the helical mesh a single ulp always breaks format 1.**  That
    is a plausible cause of the Windows mismatch (0206 follow-up 1),
    though not a proof.
  - The try-out shows nothing: its coordinates are mostly round
    decimals (a straight pipe), far from the 1e-12 grid's boundaries.
    So the test of format 1's fragility builds one coordinate an ulp
    below a boundary.
  - Format 2's noise is 10⁴ times inside the tolerance, 1e-9 of the size.
  - On the real helical mesh, a 4-ulp copy: format 1 differs, format 2
    has no problems, and the worst first moment is 1e-5 of the
    tolerance.
- **Design choices within the task:**
  - the sums are `math.fsum` (exactly rounded, so order-independent and
    free of the summation's own error, which at 3e6 terms would be near
    the tolerance);
  - the groups are keyed `"<dim> <name>"` (MSH 2.2 numbers tags per
    dimension), with `"all"` for every node;
  - `size` is the bounding-box diagonal;
  - the format-2 record has no format-1 `sha256`.  `fingerprint()`
    returns both, so `check` compares either format from one mesh.
- **`check`:**
  - format 2 is compared by `fingerprint_problems`: topology exactly,
    then per group the count exactly and the moments within tolerance;
  - format 1 is compared as before.  A mismatch now says it may come
    from another platform, and names the route:
    `python3 -m validation.volunteer check --merge --accept-mesh-from
    PLATFORM --by NAME --why TEXT` (the maintainers' merge path; `--by`
    and `--why` required);
  - the merged level records
    `environment.contributed.mesh_accepted_from = {platform, by, why,
    hash_here}`;
  - `--accept-mesh-from` on a format-2 file is refused.
- **Schema:** `mesh` is `oneOf` format 1 and format 2.  `check` reports a
  `oneOf` failure by its closest branch's own message (a missing field
  still says "'sha256' is a required property", not "not valid under
  any of the given schemas").
- **Cards:** `hexmesh.fingerprint: 2`.  The page shows it per case, and
  the try-out's sample output shows the format-2 line.
- **The tag:** `TAG_READY = True` is in this commit, so the promoted
  commit is the one to tag, and its page drops the "being prepared"
  line.  If CI fails, `main` doesn't move and nothing is tagged.
- **Cost:** `fingerprint()` takes 92 s on the helical mesh (2.8 million
  nodes; the meshing takes 12.5 min).  The record is 1.5 kB.

## Questions for design

## Outcome

- **Files:**
  - `validation/volunteer.py`: `fingerprint`, `fingerprint_problems`,
    `local_fingerprint`, `mesh_record`, `FINGERPRINT_METHOD`, `check`'s
    two formats and `accept_mesh_from`, `cmd_check`'s flags, the page's
    lines, `TAG_READY = True`;
  - `validation/contrib.schema.json`;
  - the three cards;
  - `validation/VOLUNTEERS.md`;
  - `CHANGELOG.md` (Development);
  - `tests/test_volunteer.py`: 4 tests on the try-out's real mesh
    (ulps, format 1's flip, moved, swapped and renamed, and `check` with
    the platform route), with the fixture stubbing `fingerprint`.
- **Tests:** `test_volunteer`, `test_validation_cli` and `test_readme`,
  106 passed.
- **Measured:** the table in *Agent notes*.
- **Surprise:** the try-out never flips format 1.  The helical mesh flips
  it at one ulp.
- **Follow-ups:**
  - the user's Windows run on `volunteer-bend-2` (format 1) will
    probably need `--accept-mesh-from` (meshed again on that machine);
  - the tag (0206 step 4) goes on the promoted commit carrying this,
    with the user's OK.
