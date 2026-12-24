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
Pot still: a whisky spirit still's swan neck, lyne arm and copper worm,
from the top of the neck to the spirit outlet.

    python3 -m hexmesh.examples.applications.pot_still # writes pot_still.msh

**Illustrative dimensions**, of a small distillery's spirit still, not
any distillery's.  The network starts at the top of the swan neck
(inlet ``neck``, 250 mm bore; the pot itself is left out).  A reducer
narrows the neck to the lyne arm's 150 mm.  A bend turns it over, and
the lyne arm runs 2.5 m sloping down 5°.  A bend takes it down into the
worm tub, where a reducer narrows it to the worm's 100 mm.  A bend
turns it into the worm: a helix of four turns, 1.2 m across with a
250 mm pitch.  Below the worm, a reducer narrows it to 50 mm, and a
straight runs out of the tub (outlet ``spirit``).

**Two regions:** the vapour (``vapour``) and a 3 mm copper wall
(``copper``), the same thickness at every bore.  The worm is shown
**without its tub**: the water around it would be a pipe inside a tank,
which hexmesh can't mesh yet.

**The worm is a true helix:** a ``SplinePipe`` through 32 points per
turn of the exact helix, clamped to the helix's tangent at both ends,
within 2e-4 bore of it.  The worm's geometry is the one checked in the
[helical-pipe validation case](../../validation/helical_pipe/README.md),
which builds its coil this way and checks it for laminar flow.  The worm's helix
starts where the bend into it ends, with the bend's direction, so the
helix is placed from the network rather than the network from it.
"""

import math

import numpy as np

from hexmesh import Assembly, Bend, PipeSpec, Reducer, SplinePipe, Straight
from hexmesh.units import mm

NECK, LYNE, WORM, TAIL = 250 * mm, 150 * mm, 100 * mm, 50 * mm     # bores
COPPER = 3 * mm
LYNE_LENGTH, LYNE_SLOPE = 2.5, 5.0          # m, degrees down
COIL_RADIUS, PITCH, TURNS = 0.6, 0.25, 4    # m, m per turn
PER_TURN = 32                               # spline points per turn
LAYERS_PER_TURN = 96                        # about 39 mm each

N_ARC, N_RADIAL = 8, 3
AXIAL = 60 * mm                             # cell length outside the worm


def spec(bore: float) -> PipeSpec:
    """The vapour and its copper wall."""
    return (PipeSpec(n_arc=N_ARC).core("vapour", radius=bore / 2, n_radial=N_RADIAL)
            .shell("copper", dR=COPPER, n_radial=1))


def _cells(length: float) -> int:
    return max(2, round(length / AXIAL))


def helix_slope() -> float:
    """The worm's descent per unit of horizontal travel, ``b / R``."""
    return PITCH / (2 * math.pi * COIL_RADIUS)


def worm(start, heading):
    """The worm's helix as a function of the angle θ, from *start*,
    first heading along the horizontal unit vector *heading*, coiling
    anticlockwise seen from above and descending.  Returns
    ``(point(θ), tangent(θ))``."""
    z = np.array([0.0, 0.0, 1.0])
    e2 = np.asarray(heading, float)
    e1 = np.cross(e2, z)                              # outward at θ = 0
    centre = np.asarray(start, float) - COIL_RADIUS * e1
    b = PITCH / (2 * math.pi)

    def point(th):
        th = np.asarray(th, float)[..., None]
        return centre + COIL_RADIUS * (np.cos(th) * e1 + np.sin(th) * e2) - b * th * z

    def tangent(th):
        th = np.asarray(th, float)[..., None]
        t = COIL_RADIUS * (-np.sin(th) * e1 + np.cos(th) * e2) - b * z
        return t / np.linalg.norm(t, axis=-1, keepdims=True)

    return point, tangent


def build() -> Assembly:
    asm = Assembly(spec(NECK), direction=[0, 0, 1], up=[1, 0, 0], inlet_name="neck")
    asm.add(Reducer(spec(LYNE), length=500 * mm, n_layers=8))
    asm.add(Bend(radius=300 * mm, angle=90 + LYNE_SLOPE, toward=[1, 0, 0], n_layers=10))
    asm.add(Straight(LYNE_LENGTH, n_layers=_cells(LYNE_LENGTH)))
    asm.add(Bend(radius=250 * mm, angle=90 - LYNE_SLOPE, toward=[0, 0, -1], n_layers=8))
    asm.add(Reducer(spec(WORM), length=300 * mm, n_layers=5))
    asm.add(Straight(200 * mm, n_layers=4))
    # into the worm: from straight down to the helix's tangent, heading +x
    slope = math.degrees(math.atan(helix_slope()))
    end = asm.add(Bend(radius=200 * mm, angle=90 - slope, toward=[1, 0, 0], n_layers=8))
    point, tangent = worm(end.frame.position, [1.0, 0.0, 0.0])
    th = np.linspace(0, 2 * math.pi * TURNS, TURNS * PER_TURN + 1)
    pts = point(th)
    pts[0] = end.frame.position                       # exactly the inlet
    asm.add(SplinePipe(points=[tuple(p) for p in pts], n_layers=TURNS * LAYERS_PER_TURN,
                       end_tangent=tuple(tangent(th[-1]))), label="worm")
    asm.add(Reducer(spec(TAIL), length=250 * mm, n_layers=5))
    asm.add(Straight(400 * mm, n_layers=_cells(400 * mm)), names=["spirit"])
    return asm


def worm_frames(asm: Assembly):
    """The worm's start and its helix (``point``, ``tangent``), as
    :func:`build` placed them."""
    edge = next(e for e in asm.edges if e.label == "worm")
    start = edge.ports[0].frame
    heading = start.normal - np.dot(start.normal, [0, 0, 1]) * np.array([0, 0, 1.0])
    return start, worm(start.position, heading / np.linalg.norm(heading))


def report(asm: Assembly) -> None:
    turn = math.hypot(2 * math.pi * COIL_RADIUS, PITCH)
    print(f"  worm: {TURNS} turns, {TURNS * turn:.1f} m of copper at {WORM / mm:.0f} mm bore")


def gallery_cutaway() -> dict:
    """The gallery's cut-away: the worm's first two turns, its near half
    removed, so the copper shows around the vapour."""
    asm = build()
    start, (point, _) = worm_frames(asm)
    centre = (point(0.0) + point(math.pi)) / 2
    z0 = start.position[2]

    def keep(c):
        return (c[:, 1] > centre[1]) & (c[:, 2] < z0 + 50 * mm) & \
            (c[:, 2] > z0 - 2 * PITCH)

    return {"keep": keep, "direction": (0.2, -1.0, 0.35), "up": (0, 0, 1),
            "by_material": True}


def main(output: str = "pot_still.msh", **options):
    from hexmesh.examples._run import run
    options.setdefault("inspect", report)
    return run(build, output, **options)


if __name__ == "__main__":
    main()
