#        _.-------._
#    .-''     |     ''-.
#  .'  \      |      /  '.     _                                         _
# /     +-----+-----+     \   | |__   ___  __  __  _ __ ___   ___  ___  | |__
# |     |     |     |     |   | '_ \ / _ \ \ \/ / | '_ ` _ \ / _ \/ __| | '_ \
# |-----+-----+-----+-----|   | | | |  __/  >  <  | | | | | |  __/\__ \ | | | |
# |     |     |     |     |   |_| |_|\___| /_/\_\ |_| |_| |_|\___||___/ |_| |_|
# \     +-----+-----+     /
#  '.  /      |      \  .'    structured all-hex meshes for pipe networks
#    '-..     |     ..-'
#        '---------'
#
"""
Bronchial tree: the idealised symmetric airways of Weibel's model A, from
the trachea through five generations of splits to 32 outlets.

    python3 -m hexmesh.examples.applications.bronchial_tree # writes bronchial_tree.msh

**Idealised, not a patient's airways.**  Weibel's model A
(``weibel_1963``) is a regular dichotomy: every airway splits into two
equal daughters, and each generation has one diameter and one length.
The sizes here are his, generations 0 (the trachea) to 5, as Makevnina
(``makevnina_2018``, Table 1) reprints them.  Real airways split
unequally and their sizes scatter about these means.

**Each split is a wye, then a reducer:** a ``Wye``'s daughters keep its
inlet's section, so a ``Reducer`` just after each daughter narrows it
to the next generation's diameter.  The daughters diverge by 70°, and
each generation splits in a plane turned 90° from its parent's, as real
airways roughly do.  The whole tree is one loop over generations.

**Lengths:** a generation's length runs from its parent's split to its
own (the last generation's to its outlet): the wye's daughter, the
reducer, a straight and the next wye's run.  Weibel's lengths are kept
where those fit; ``LENGTHENED`` lists the generations where they don't.
A wye's daughters must be long enough to clear each other, and
generations 2 and 3 are short for their diameter.  So generation 2 is
26.3 mm, not 19.0; generation 3 is 17.8 mm, not 7.6; and generation 4
is 12.9 mm, not 12.7.  None of the tree's pieces touches another more
than two joints away.

**Quality:** OpenFOAM's ``checkMesh`` says "Mesh OK" (98 928 cells; max
skewness 2.1, non-orthogonality 75.9°).  Every wye warns that the ring
at its crotch is predicted at 75° non-orthogonality, the wye layout's
own figure (decision 0043 measures alternatives).

**Names:** the inlet is ``trachea``; each outlet is named by its path,
``g5_`` then ``L`` or ``R`` for each split from the trachea down, e.g.
``g5_LRRLR``.  The air is the only region (an airway's wall is not a
pipe wall).

See ``hexmesh.examples.networks.bifurcation_tree`` for the two-level,
one-diameter tree that shows how wyes and bends connect.
"""

import math

from hexmesh import Assembly, PipeSpec, Reducer, Straight, Wye
from hexmesh.units import mm

#: Weibel's model A, generations 0 to 5 (makevnina_2018, Table 1): the
#: diameter and the length of one airway of each generation.
DIAMETER = (18.0 * mm, 12.2 * mm, 8.3 * mm, 5.6 * mm, 4.5 * mm, 3.5 * mm)
LENGTH = (120.0 * mm, 47.6 * mm, 19.0 * mm, 7.6 * mm, 12.7 * mm, 10.7 * mm)
GENERATIONS = len(DIAMETER) - 1            # splits; 2**5 = 32 outlets
ANGLE = 70.0                               # between the daughters

N_ARC, N_RADIAL = 6, 3


def spec(g: int) -> PipeSpec:
    return PipeSpec(n_arc=N_ARC).core("air", radius=DIAMETER[g] / 2, n_radial=N_RADIAL)


def _parts(g: int) -> dict[str, float]:
    """Generation *g*'s pieces (g ≥ 1): the parent wye's daughter, the
    reducer, the straight and this generation's own wye run (none for the
    last).  The daughter is the shortest the wye allows, with a 10 %
    margin; the reducer is 0.6 diameters long; the straight takes what is
    left of Weibel's length, none if nothing is."""
    r_parent = DIAMETER[g - 1] / 2
    daughter = 1.1 * r_parent * (1 / math.tan(math.radians(ANGLE / 2)) + 1)
    reducer = 0.6 * DIAMETER[g]
    run = _run(g) if g < GENERATIONS else 0.0
    straight = max(LENGTH[g] - daughter - reducer - run, 0.0)
    return {"daughter": daughter, "reducer": reducer, "straight": straight, "run": run}


def _run(g: int) -> float:
    """Generation *g*'s wye run, inlet port to the split point."""
    return 1.2 * DIAMETER[g] / 2


def generation_length(g: int) -> float:
    """Generation *g*'s centreline length as built, parent split to own
    split (or outlet)."""
    if g == 0:
        return LENGTH[0]
    return sum(_parts(g).values())


#: generation → (Weibel's length, the length built), where they differ
LENGTHENED = {g: (LENGTH[g], generation_length(g)) for g in range(1, GENERATIONS + 1)
              if generation_length(g) > LENGTH[g] * 1.0001}


def _cells(length: float, g: int) -> int:
    return max(2, round(length / (0.6 * DIAMETER[g])))


def build() -> Assembly:
    asm = Assembly(spec(0), direction=[0, 0, -1], up=[1, 0, 0], inlet_name="trachea")
    ends = {"": asm.add(Straight(LENGTH[0] - _run(0), n_layers=_cells(LENGTH[0], 0)))}
    for g in range(1, GENERATIONS + 1):
        parts, grown = _parts(g), {}
        for path, end in ends.items():
            pair = asm.add(end, Wye(angle=ANGLE, run_length=_run(g - 1),
                                    branch_length=parts["daughter"], roll=90))
            for side, port in zip("LR", pair):
                name = [f"g{g}_{path + side}"] if g == GENERATIONS else None
                end = asm.add(port, Reducer(spec(g), length=parts["reducer"], n_layers=3),
                              names=None if parts["straight"] else name)
                if parts["straight"]:
                    end = asm.add(end, Straight(parts["straight"],
                                                n_layers=_cells(parts["straight"], g)), names=name)
                grown[path + side] = end
        ends = grown
    return asm


def report(asm: Assembly) -> None:
    for g, (weibel, built) in LENGTHENED.items():
        print(f"  generation {g}: {built / mm:.1f} mm, Weibel's {weibel / mm:.1f} mm")


def gallery_cutaway() -> dict:
    """The gallery's cut-away: the trachea's end and the first two splits,
    cut along the first split's plane (y = 0), so the wyes' blocks show."""
    z0 = -LENGTH[0]

    def keep(c):
        return (c[:, 1] < 0) & (c[:, 2] < z0 + 18 * mm) & \
            (c[:, 2] > z0 - LENGTH[1] - LENGTH[2] - 20 * mm)

    return {"keep": keep, "direction": (0.15, 1.0, 0.2), "up": (0, 0, 1)}


def main(output: str = "bronchial_tree.msh", **options):
    from hexmesh.examples._run import run
    options.setdefault("inspect", report)
    return run(build, output, **options)


if __name__ == "__main__":
    main()
