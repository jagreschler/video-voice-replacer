import argparse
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


def main(argv):
    options = _parsed(argv)
    if options.missing:
        exists = False
        prerelease = False
    else:
        text = Path(options.release).read_text(encoding="utf-8")
        payload = json.loads(text)
        exists = True
        prerelease = bool(payload["isPrerelease"])
    action = DecideReleaseAction(exists=exists, prerelease=prerelease).call()
    print(action)
    return 0


def _parsed(argv):
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--release")
    group.add_argument("--missing", action="store_true")
    return parser.parse_args(argv)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
