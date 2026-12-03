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
"""Type aliases for annotating code that uses hexmesh (decision 0064).

hexmesh ships type information (``py.typed``): mypy, Pyright and editors
check a script's calls against the annotations.  These aliases name the
shapes that recur in them::

    from hexmesh.types import Vec3Like

    def place(at: Vec3Like) -> Assembly:
        return Assembly(spec, position=at, direction=(1, 0, 0))

They are plain aliases: nothing is checked at runtime by them.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any, TypeAlias

import numpy as np
import numpy.typing as npt

#: A point or direction as hexmesh returns it: three floats, in metres
#: for a point.
Vec3: TypeAlias = tuple[float, float, float]

#: A point or direction as hexmesh accepts it: any sequence of three
#: numbers, or a NumPy array of three.  The length is checked at runtime.
Vec3Like: TypeAlias = Sequence[float] | npt.NDArray[np.floating[Any]]

#: A JSON object, as ``json.load`` gives it: a ``to_dict()``
#: description, a report, a study table.  Its values are JSON values;
#: their types aren't known statically, so they are ``Any``.
JSONObject: TypeAlias = dict[str, Any]

#: One JSON value: an error's ``value`` or ``limit``, a cell of a table.
JSONValue: TypeAlias = None | bool | int | float | str | list[Any] | dict[str, Any]

__all__ = ["JSONObject", "JSONValue", "Vec3", "Vec3Like"]
