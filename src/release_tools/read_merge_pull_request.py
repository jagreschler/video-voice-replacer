import re
import sys

from release_tools.parse_options import parse_options
from release_tools.pull_request_version import PullRequestVersion

_MERGE_SUBJECT = re.compile(r"\AMerge pull request #(\d+)\b")


class ReadMergePullRequest:
    def __init__(self, *, subject):
        self.subject = subject

    def call(self):
        match = _MERGE_SUBJECT.match(self.subject)
        if match is None:
            return None
        return int(match.group(1))


def main(argv):
    options = parse_options(argv, "--subject")
    number = ReadMergePullRequest(subject=options.subject).call()
    if number is None:
        return 0
    version = PullRequestVersion(pull_request_number=number)
    print(f"NUMBER={number}")
    print(f"TAG=v{version.value}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
