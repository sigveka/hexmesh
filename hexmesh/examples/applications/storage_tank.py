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
Insulated storage tank: a horizontal cylinder with 2:1 ellipsoidal heads,
its steel wall and its insulation, closed all round.

    python3 -m hexmesh.examples.applications.storage_tank # writes storage_tank.msh

**Illustrative dimensions**, not any maker's: 1.5 m inside, 4 m between
the seams, a 10 mm steel wall and 100 mm of insulation.  Saddles and
nozzles are left out.

**A drum of three fittings** (decision 0087): the network starts at the
left seam, a ``Straight`` runs 4 m to the right seam, a 2:1
ellipsoidal ``Head`` closes it there, and another is prepended at the
start.  The network has no open end.  Each head is half a cubed sphere
fitted to the ellipse: its inner block is lowered until the corner
cells keep a cube's angles.  Every layer is a shell of constant
thickness: the steel and insulation surfaces are the ellipse's offset
curves, which aren't ellipses, and their nodes are on them exactly.
``Head`` is new and not promised for 1.0.

**Three regions:** the water (``water``), the wall (``steel``) and the
insulation (``insulation``).  The outer wall is the only boundary
(``insulation_wall``).

**The physics it suits** (not run here): a hot-water store left to stand,
its stratification and cool-down through the insulation; or a cold
store warming up.  Natural convection in the water and conduction
through the wall, a conjugate case.
"""

from hexmesh import Assembly, Head, PipeSpec, Straight
from hexmesh.units import mm

DIAMETER, LENGTH = 1.5, 4.0           # m, inside; between the seams
STEEL, INSULATION = 10 * mm, 100 * mm
N_ARC = 24

SPEC = (PipeSpec(n_arc=N_ARC).core("water", radius=DIAMETER / 2, n_radial=10, radial_grading=0.9)
        .shell("steel", dR=STEEL, n_radial=1)
        .shell("insulation", dR=INSULATION, n_radial=4))

GALLERY_COLOURS = {"water": ("#2e86c1", "blue"), "steel": ("#8e979f", "grey"),
                   "insulation": ("#e8c547", "yellow")}


def build() -> Assembly:
    asm = Assembly(SPEC, direction=[1, 0, 0], up=[0, 0, 1], inlet_name="left_seam")
    end = asm.add(Straight(LENGTH, n_layers=48), names=["right_seam"])
    asm.add(end, Head("ellipsoidal_2_1"))
    asm.prepend(Head("ellipsoidal_2_1"))
    return asm


def gallery_cutaway() -> dict:
    """The gallery's cut-away: the half tank behind the vertical plane
    through its axis, coloured by material, so the three layers show
    through the shell and both heads."""
    def keep(c):
        return c[:, 1] > 0

    return {"keep": keep, "direction": (-0.5, -1.0, 0.5), "up": (0, 0, 1), "by_material": True}


def main(output: str = "storage_tank.msh", **options):
    from hexmesh.examples._run import run
    return run(build, output, **options)


if __name__ == "__main__":
    main()
