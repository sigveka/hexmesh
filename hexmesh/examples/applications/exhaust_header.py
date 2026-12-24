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
Exhaust header: a race engine's 4-2-1 header, four equal-length
primaries merging in pairs, then into one collector and a megaphone, in
fluid, steel and heat-wrap regions.

    python3 -m hexmesh.examples.applications.exhaust_header # writes exhaust_header.msh

**The engine is illustrative** (``_engine.py``): an inline four with
90 mm bore spacing and 40 mm primaries, sized as such engines usually
are, not one engine's drawing.  ``intake_plenum`` is the same engine's
intake side.

**4-2-1:** the primaries of cylinders 1 and 4 merge in one wye, those
of 2 and 3 in another.  Those two cylinders fire 360° apart, so each
pulse finds the other primary quiet.  Each merged pipe widens to the
50 mm secondary, the secondaries merge in a third wye, and a 60 mm
collector leads to a megaphone opening to 90 mm.

**Equal primaries:** each primary is its wye's daughter, a 22.5° bend
back to vertical, a vertical run, a 90° bend toward the head and a
straight into the port.  The 2–3 wye sits nearer the head, so its
daughters are shorter and its verticals longer.  ``build`` raises the
1–4 wye until all four primaries agree to the micrometre:
``primary_lengths`` gives them, about 797 mm from the wye's
bifurcation point to the port.

**Built from the tail:** a network grows from its first port, so the
assembly starts at the tail and splits toward the head.  The wyes are
used backwards: each wye's inlet is the merged outlet.  The open ends
are ``tail`` and ``cyl1``…``cyl4``.

**The merge angle is 45°, blunter than a real collector's** (15–30°).
A wye's shells are at most 0.65 · R · tan(angle / 2) thick, and 40° is
the narrowest wye with shells.  1 mm of steel and 3 mm of heat wrap
(4 mm) pass that rule at 40° on the 20 mm primary (the limit there is
4.7 mm).  But at 40° OpenFOAM's ``checkMesh`` finds 24 faces in the
crotches skewed past its limit of 4 (4.4), and at 45° none (3.7).

**Quality:** ``checkMesh`` says "Mesh OK" (converted with
``-keepOrientation``: gmshToFoam's own orientation test would turn 4
valid hexes inside out).  The worst cells are in the wyes' shells.
Every wye warns that the ring at its crotch is predicted at about 81°
non-orthogonality, the wye layout's own figure at any angle (decision
0043 measures alternatives); ``checkMesh`` measures 79.8°.
"""

import math

from hexmesh import Assembly, Bend, PipeSpec, Reducer, Straight, Wye
from hexmesh.examples.applications._engine import (
    COLLECTOR_BORE, PORT_Y, PRIMARY_BORE, SECONDARY_BORE, TAIL_BORE)
from hexmesh.units import mm

STEEL, WRAP = 1 * mm, 3 * mm
ANGLE = 45.0                  # every wye's: checkMesh's skewness passes at 45°, not at 40°
TURN = ANGLE / 2              # each daughter's tilt, bent back to vertical
BEND_R = 60 * mm              # the primaries' bends
TAIL_AT = (260 * mm, 0.0, -1250 * mm)
SECONDARY_23 = 20 * mm        # the 2–3 secondary's straight; 1–4's is solved
AXIAL = 12 * mm               # axial cell of the straights


def spec(bore: float) -> PipeSpec:
    """The gas, the steel tube and the heat wrap around it."""
    return (PipeSpec(n_arc=8).core("gas", radius=bore / 2, n_radial=4)
            .shell("steel", dR=STEEL, n_radial=1).shell("wrap", dR=WRAP, n_radial=1))


def _cells(length: float) -> int:
    return max(2, round(length / AXIAL))


def _daughter_length(y: float) -> float:
    """The wye daughter that, with its bend back to vertical, lands on port row *y*."""
    h = math.radians(TURN)
    return (abs(y) - BEND_R * (1 - math.cos(h))) / math.sin(h)


def _build(secondary_14: float, primaries: bool = True):
    """The header with the 1–4 secondary's straight *secondary_14*; the
    four primaries' lengths, wye centre to port.  Without *primaries*, it
    stops after each bend back to vertical (the lengths are then exact all the same)."""
    asm = Assembly(spec(TAIL_BORE), position=TAIL_AT, direction=[0, 0, 1], up=[0, 1, 0],
                   inlet_name="tail")
    end = asm.add(Straight(60 * mm, n_layers=4))
    end = asm.add(end, Reducer(spec(COLLECTOR_BORE), length=160 * mm, n_layers=10))  # the megaphone
    end = asm.add(end, Straight(120 * mm, n_layers=_cells(120 * mm)))                 # the collector
    end = asm.add(end, Reducer(spec(SECONDARY_BORE), length=40 * mm, n_layers=3))
    far, near = asm.add(end, Wye(angle=ANGLE, run_length=40 * mm, branch_length=110 * mm))
    lengths = {}
    for port, straight, pair in ((far, secondary_14, (1, 4)), (near, SECONDARY_23, (2, 3))):
        end = asm.add(port, Bend(radius=80 * mm, angle=TURN, n_layers=4,
                                 toward=[TAIL_AT[0] - port.frame.position[0], 0, 0]))
        end = asm.add(end, Straight(straight, n_layers=_cells(straight)))
        end = asm.add(end, Reducer(spec(PRIMARY_BORE), length=40 * mm, n_layers=3))
        daughter = _daughter_length(PORT_Y[pair[0] - 1])
        for side in asm.add(end, Wye(angle=ANGLE, run_length=35 * mm, branch_length=daughter,
                                     toward=[0, 1, 0])):
            cyl = pair[0] if side.frame.position[1] < 0 else pair[1]
            y = PORT_Y[cyl - 1]
            end = asm.add(side, Bend(radius=BEND_R, angle=TURN, n_layers=4,
                                     toward=[0, -math.copysign(1, y), 0]))
            rise = -BEND_R - end.frame.position[2]          # the 90° bend ends at z = 0
            run = end.frame.position[0] - BEND_R            # the straight ends at x = 0
            lengths[f"cyl{cyl}"] = (daughter + BEND_R * math.radians(TURN) + rise
                                    + BEND_R * math.pi / 2 + run)
            if primaries:
                end = asm.add(end, Straight(rise, n_layers=_cells(rise)))
                end = asm.add(end, Bend(radius=BEND_R, angle=90, n_layers=10, toward=[-1, 0, 0]))
                asm.add(end, Straight(run, n_layers=_cells(run)), names=[f"cyl{cyl}"])
    return asm, dict(sorted(lengths.items()))


def _secondary_14() -> float:
    """The 1–4 secondary's straight that makes the four primaries equal:
    raising its wye by d shortens the 1–4 primaries' verticals by d."""
    _, lengths = _build(SECONDARY_23, primaries=False)
    return SECONDARY_23 + lengths["cyl1"] - lengths["cyl2"]


def primary_lengths() -> dict[str, float]:
    """Each primary's centreline length, its wye's centre to its port."""
    return _build(_secondary_14(), primaries=False)[1]


def build() -> Assembly:
    return _build(_secondary_14())[0]


def report(asm: Assembly) -> None:
    for name, length in primary_lengths().items():
        print(f"  {name} primary: {length / mm:.1f} mm")


def gallery_cutaway() -> dict:
    """The gallery's cut-away: the collector's wye, cut along its plane of
    symmetry (y = 0) and coloured by material, so the gas, the steel and
    the wrap show through the merge."""
    o = TAIL_AT[2] + (60 + 160 + 120 + 40 + 40) * mm      # the wye's centre

    def keep(c):
        return (c[:, 1] < 0) & (c[:, 2] > o - 120 * mm) & (c[:, 2] < o + 160 * mm)

    return {"keep": keep, "direction": (0.2, 1.0, -0.3), "up": (0, 0, 1), "by_material": True}


def main(output: str = "exhaust_header.msh", **options):
    from hexmesh.examples._run import run
    options.setdefault("inspect", report)
    return run(build, output, **options)


if __name__ == "__main__":
    main()
