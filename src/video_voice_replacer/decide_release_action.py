import json
import sys
from pathlib import Path


class DecideReleaseAction:
    def __init__(self, *, exists, prerelease):
        self.exists = exists
        self.prerelease = prerelease

    def call(self):
        if not self.exists:
            return "create"
        if self.prerelease:
            return "edit"
        return "skip"


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    payload = json.loads(Path(_option(args, "--release")).read_text(encoding="utf-8"))
    action = DecideReleaseAction(
        exists=True,
        prerelease=bool(payload["isPrerelease"]),
    ).call()
    print(action)
    return 0


def _option(args, name):
    index = args.index(name)
    return args[index + 1]


if __name__ == "__main__":
    sys.exit(main())
