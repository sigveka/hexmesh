"""``python3 -m validation`` (``py -m validation`` on Windows): the
validation command (:mod:`validation.cli`)."""

import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main())
