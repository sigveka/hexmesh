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
Storage sphere: a pressurised sphere of liquid, its steel shell and its
insulation, closed all round.

    python3 -m hexmesh.examples.applications.storage_sphere # writes storage_sphere.msh

**Illustrative dimensions**, not any plant's: 4 m inside, a 25 mm steel
shell and 100 mm of mineral wool.  Supports, legs and nozzles are left
out.

**Two heads on the equator** (decision 0087): the network starts at the
equator, a circular O-H face through the centre.  One hemispherical
``Head`` is added upwards from it and the other is prepended
downwards, so the start is closed from both sides and the network has
no open end.  Each head is half a cubed sphere: an inner block on the
face's core, side blocks on its ring and a cap.  Every layer is a shell
of constant thickness, and the nodes of every wall and material
interface are on their exact spheres.  ``Head`` is new and not
promised for 1.0.

**Three regions:** the liquid (``liquid``), the shell (``steel``) and
the insulation (``insulation``).  The outer wall is the only boundary
(``insulation_wall``), and the two interfaces are named as everywhere.

**The physics it suits** (not run here): a closed tank cooling through
its insulation, natural convection in the liquid against the cooling
shell, and conduction through steel and wool, a conjugate case.
"""

from hexmesh import Assembly, Head, PipeSpec
from hexmesh.units import mm

RADIUS = 2.0                    # m, inside
STEEL, INSULATION = 25 * mm, 100 * mm
N_ARC = 24

SPEC = (PipeSpec(n_arc=N_ARC).core("liquid", radius=RADIUS, n_radial=16, radial_grading=0.9)
        .shell("steel", dR=STEEL, n_radial=2)
        .shell("insulation", dR=INSULATION, n_radial=4))

GALLERY_COLOURS = {"liquid": ("#2e86c1", "blue"), "steel": ("#8e979f", "grey"),
                   "insulation": ("#e8c547", "yellow")}


def build() -> Assembly:
    asm = Assembly(SPEC, direction=[0, 0, 1], up=[1, 0, 0], inlet_name="equator")
    asm.add(asm.inlet, Head("hemispherical"))          # the upper half
    asm.prepend(Head("hemispherical"))                 # the lower half: closes the start
    return asm


def gallery_cutaway() -> dict:
    """The gallery's cut-away: the sphere with a quarter taken out
    (between two vertical planes through the centre), coloured by
    material, so the three layers show through both heads and the
    equator."""
    def keep(c):
        return ~((c[:, 0] > 0) & (c[:, 1] < 0))

    return {"keep": keep, "direction": (1.0, -1.0, 0.55), "up": (0, 0, 1), "by_material": True}


def main(output: str = "storage_sphere.msh", **options):
    from hexmesh.examples._run import run
    return run(build, output, **options)


if __name__ == "__main__":
    main()
