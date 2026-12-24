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
One engine's dimensions, which ``exhaust_header`` and ``intake_plenum``
both read: an illustrative 2-litre inline four, sized as such engines
usually are, not taken from one engine's drawing.

The cylinder head's exhaust face is the plane x = 0 with the ports'
centres at z = 0, the exhaust leaving along +x; the intake face is the
plane x = 0 on the other side, the charge arriving along -x into the
head (the two examples are separate networks, each in its own frame).
"""

from hexmesh.units import mm

#: four cylinders on a line along y, centred on y = 0
CYLINDERS = 4
BORE_SPACING = 90 * mm
#: each cylinder's port centre along y, cylinder 1 first
PORT_Y = tuple((i - (CYLINDERS - 1) / 2) * BORE_SPACING for i in range(CYLINDERS))

#: the exhaust primaries' bore, and the 4-2-1 header's later bores
PRIMARY_BORE = 40 * mm
SECONDARY_BORE = 50 * mm
COLLECTOR_BORE = 60 * mm
TAIL_BORE = 90 * mm            # the megaphone's wide end

#: the intake runners: bore and length from the plenum's face to the port
RUNNER_BORE = 45 * mm
RUNNER_LENGTH = 250 * mm
THROTTLE_BORE = 60 * mm
