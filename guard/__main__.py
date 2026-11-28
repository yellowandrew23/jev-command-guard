"""Try one command: python3 -m guard "rm -rf build"

Uses Jev when its key is in .env; otherwise only the hard rules decide.
"""
import json
import sys

from guard.decide import decide
from guard.jev import JevClient, JevError


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    try:
        send = JevClient().system_one
    except JevError:
        send = None
    print(json.dumps(decide(sys.argv[1], send=send).to_dict(), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
