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
Intake plenum: a race engine's rectangular plenum, fed by a round
throttle body, with four round runners to the cylinder head.

    python3 -m hexmesh.examples.applications.intake_plenum # writes intake_plenum.msh

**The engine is illustrative** (``_engine.py``): the inline four of
``exhaust_header``, 90 mm bore spacing, 45 mm runners about 250 mm long,
a 60 mm throttle body.  Sized as such engines usually are, not one
engine's drawing.

**The plenum** is a rectangular duct, 120 × 80 mm.  The throttle body's
round section becomes the plenum's rectangle through a ``Transition``.
Four round **duct taps** leave the plenum's top face one after another,
one bore spacing apart.  Each runner rises from its tap, bends 90°
toward the head and ends at its port.  The runners are 250 mm from the
plenum's face to the port.

**Not modelled:** a bellmouth inside the plenum (the tap would have to
reach into it), and walls: duct taps are single-layer, so this is the
air alone.  The plenum's far end is a closed wall face, the group
``air_plenum_end``.

**The plenum's section is O-H, not H:** an H rectangle puts a switch
leg at each of a tap's main ports, and four taps 90 mm apart don't fit
with them (each tap then takes 233 mm of the plenum).

Inlet ``throttle``; outlets ``port1``…``port4``.
"""

import math

from hexmesh import Assembly, Bend, CircleShape, PipeSpec, Straight, Tee, Transition
from hexmesh.examples.applications._engine import (
    BORE_SPACING, CYLINDERS, RUNNER_BORE, RUNNER_LENGTH, THROTTLE_BORE)
from hexmesh.units import mm

N = 8                                  # cells per side of every section
HALF_W, HALF_H = 60 * mm, 40 * mm      # the plenum: the taps' face is the wide one
TAP_REACH = 80 * mm                    # the tap's branch: the plenum's axis to its port
RISE, BEND_R = 60 * mm, 60 * mm        # each runner: a rise, then a 90° bend

THROTTLE = PipeSpec(n_arc=N).core("air", radius=THROTTLE_BORE / 2, n_radial=4)
PLENUM = PipeSpec(n_width=N, n_height=N).core("air", half_w=HALF_W, half_h=HALF_H,
                                               layout="oh", n_radial=4)
RUNNER = CircleShape(RUNNER_BORE / 2, n_arc=N)


def _run_to_port() -> float:
    """The straight that makes a runner RUNNER_LENGTH from the plenum's
    face to its port: the tap's part outside the plenum, the rise, the
    bend, then this."""
    return RUNNER_LENGTH - (TAP_REACH - HALF_H) - RISE - BEND_R * math.pi / 2


def build() -> Assembly:
    asm = Assembly(THROTTLE, direction=[0, 1, 0], up=[0, 0, 1], inlet_name="throttle")
    end = asm.add(Straight(80 * mm, n_layers=6))
    end = asm.add(end, Transition(PLENUM, length=120 * mm, n_layers=8))
    for cyl in range(1, CYLINDERS + 1):
        end, tap = asm.add(end, Tee(branch=RUNNER, branch_length=TAP_REACH, face="wide",
                                    run_length=BORE_SPACING / 2))
        up = asm.add(tap, Straight(RISE, n_layers=5))
        up = asm.add(up, Bend(radius=BEND_R, angle=90, n_layers=8, toward=[-1, 0, 0]))
        asm.add(up, Straight(_run_to_port(), n_layers=4), names=[f"port{cyl}"])
    asm.add(end, Straight(30 * mm, n_layers=3), names=["plenum_end"])
    return asm


def gallery_cutaway() -> dict:
    """The gallery's cut-away: the plenum and the runners' first rise, cut
    along the plane through the taps' axes (x = 0), so each tap's blocks
    show where the runner leaves the plenum."""
    def keep(c):
        return (c[:, 0] < 0) & (c[:, 2] < TAP_REACH + RISE)

    return {"keep": keep, "direction": (1.0, -0.35, -0.45), "up": (0, 0, 1)}


def main(output: str = "intake_plenum.msh", **options):
    from hexmesh.examples._run import run
    return run(build, output, **options)


if __name__ == "__main__":
    main()
