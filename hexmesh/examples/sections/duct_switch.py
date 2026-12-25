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
Duct switch: an H duct switches to O-H for a row of close duct taps, then
back to a graded H duct.

    python3 -m hexmesh.examples.sections.duct_switch # writes duct_switch.msh

**When to add a `Switch` by hand:** when a stretch of duct needs the O-H
face throughout, such as several duct taps close together.  A tap on an
H duct embeds a switch leg at each of its main ports, so taps sit at
least 130 mm apart on this 200 × 100 mm duct.  On an O-H stretch they
can sit 80 mm apart, so switch once before the row and once after it.
Elsewhere `Transition` and the duct taps embed the switches they need.

The duct is 200 × 100 mm, 8 cells along each side.  An H run comes
first, then a `Switch` to the O-H face (``outlet=`` the O-H spec, with
its ``n_radial``; a switch from H needs it).  Three round taps follow,
90 mm apart, then a `Switch` back to the H face.  That switch's
``outlet=`` grades the H walls to a 4 mm first cell, so it is longer:
on a graded face the side nodes shift between the two faces, and the
length rule (``switch.min_length``) keeps that shear small.  The
outlet is ``outlet``, and the taps' ends are ``tap1`` to ``tap3``.

The pictures show the inlet's H face, the O-H face after the first
switch, and the graded H face after the second.  The cut-away opens the
first switch along its plane of symmetry, so the cap block (the pillow
that ends the O-H ring sheets) shows.
"""

from hexmesh import Assembly, CircleShape, PipeSpec, Straight, Switch, Tee
from hexmesh.units import mm

N = 8                                         # cells along each side
HALF_W, HALF_H = 100 * mm, 50 * mm
H = PipeSpec(n_width=N, n_height=N).core("air", half_w=HALF_W, half_h=HALF_H)
OH = PipeSpec(n_width=N, n_height=N).core("air", half_w=HALF_W, half_h=HALF_H,
                                          layout="oh", n_radial=3)
GRADED_H = PipeSpec(n_width=N, n_height=N).core("air", half_w=HALF_W, half_h=HALF_H,
                                                first_cell=4 * mm)
TAP = CircleShape(25 * mm, n_arc=N)
TAPS, TAP_SPACING = 3, 90 * mm

RUN = 250 * mm
SWITCH_IN, SWITCH_OUT = 40 * mm, 90 * mm      # the graded one is longer


def build() -> Assembly:
    asm = Assembly(H, direction=[1, 0, 0], up=[0, 0, 1])
    asm.add(Straight(RUN, n_layers=8))
    end = asm.add(Switch(length=SWITCH_IN, n_layers=2, outlet=OH), label="switch_to_oh")
    for k in range(1, TAPS + 1):
        end, tap = asm.add(end, Tee(branch=TAP, branch_length=80 * mm, face="wide",
                                    run_length=TAP_SPACING / 2))
        asm.add(tap, Straight(100 * mm, n_layers=4), names=[f"tap{k}"])
    end = asm.add(end, Switch(length=SWITCH_OUT, n_layers=4, outlet=GRADED_H),
                  label="switch_to_h")
    asm.add(end, Straight(RUN, n_layers=8), names=["outlet"])
    return asm


def gallery_sections(asm: Assembly) -> dict:
    """The gallery's extra sections: the face after each switch."""
    switch = {e.label: e for e in asm.edges if e.label}
    return {"oh": switch["switch_to_oh"].ports[1],
            "graded_h": switch["switch_to_h"].ports[1]}


def gallery_cutaway() -> dict:
    """The gallery's cut-away: the first switch and a little of the H duct
    before it, its near half removed (y < 0), so the cap block shows
    where the O-H ring sheets end."""
    x0 = RUN

    def keep(c):
        return (c[:, 1] > 0) & (c[:, 0] > x0 - 25 * mm) & (c[:, 0] < x0 + SWITCH_IN)

    return {"keep": keep, "direction": (0.35, -1.0, 0.3), "up": (0, 0, 1)}


def main(output: str = "duct_switch.msh", **options):
    from hexmesh.examples._run import run
    return run(build, output, **options)


if __name__ == "__main__":
    main()
