"""Module entrypoint for `python -m solution`."""

import sys
from solution.cli.commands import main

if __name__ == "__main__":
    sys.exit(main())
