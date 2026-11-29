"""Try one command: python3 -m guard "rm -rf build"  (needs OPENROUTER_API_KEY in .env)"""
import json
import sys

from guard.decide import decide
from guard.jev import JevClient


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    print(json.dumps(decide(sys.argv[1], JevClient().system_one).to_dict(), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
