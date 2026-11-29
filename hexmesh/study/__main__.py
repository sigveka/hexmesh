"""``python3 -m hexmesh.study``, and the ``hexmesh-study`` console script:
the study command (:mod:`hexmesh.study.cli`)."""

import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main())
