# 0261 — Duct taps that don't move with the OCC version

- **Status:** ready (after 1.0)
- **Decision:** [0082](../decisions/0082-gmsh-5-before-1-0.md) point 6
  (moved nodes reported); found by task [0258](0258-gmsh-5-support.md)
  (*Outcome*); after 1.0 by the user, 2026-12-22.
- **Depends on:** 0258.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  Between gmsh 4.12.1 (OCC 7.6.3) and 4.15.2 or 5.0.0 (OCC
7.8.1), `hvac_branched`'s nodes move up to 7.5 % of the inlet core
radius (11 mm at r = 0.15 m), at its duct taps.  The tee, wye and
plate examples move at most 0.4 %.  `docs/integrations/gmsh.md` (*A
free plate is a different surface in each OCC version*) has the likely
cause: the tee's interior faces became Stretch B-spline fillings in
task 0145, while `DuctTap` still fills its interior faces with free
`addSurfaceFilling` plates, which differ by up to 8.2e-3 of the size
between the versions.  Both meshes pass the conformance kit, so
nothing is broken.  But which mesh a user gets depends on their OCC
build, and no one knows which is better.

**Where.**  `hexmesh/assembly/duct_tap.py` (`DuctTap` and its layout),
`hexmesh/examples/applications/hvac_branched.py`, the conformance kit
(`tests/assembly/test_fitting_conformance.py`, its four duct-tap
cases), `docs/integrations/gmsh.md`, `CHANGELOG.md`.

**Do.**
1. **Measure first**, in scratch venvs with gmsh 4.12.1 and 5.0.0:
   for `hvac_branched` and the four kit duct-tap cases, the largest
   node movement per region (interior faces, interior volume, walls,
   curves) as a fraction of the radius, and the quality on each
   version: min scaled Jacobian, max non-orthogonality, max skewness
   at the taps.  Confirm or reject that the free plates cause it.
2. **If they do**, try the tee's answer: Stretch B-spline fillings
   (`lay.filling = "Stretch"`) for the duct tap's interior faces.
   Accept it if the versions then agree to ≤ 1e-4 of the size, as
   the tee does, and quality is equal or better on both.  If Stretch
   doesn't fit the tap's faces, record why and propose the next
   option under *Questions for design*.
3. **If something else causes it**, record what in
   `docs/integrations/gmsh.md` and stop with a question for design.
4. A kit test that holds the duct taps to the agreement of step 2
   isn't possible in one gmsh, so record the measured numbers in the
   integration note, with versions and date.
5. **CHANGELOG:** if `hvac_branched`'s mesh changes on either
   version, say so with the size (promise 3 is per gmsh version, so
   it's a change, not a break).

**Accept.**
- *Outcome* has step 1's table on both versions, and step 2's if it
  was done.
- The whole fast suite passes on 4.12.1 and 5.0.0 (nox
  `tests-gmsh5` and the reference session).
- `docs/integrations/gmsh.md`'s "the duct taps still fill … a
  follow-up" is replaced by what was found.

**Out of scope.**  Moving any other fitting's surfaces.  Choosing one
OCC version for users.

## Agent notes

## Questions for design

## Outcome
