import re
import sys

from video_voice_replacer.pull_request_version import PullRequestVersion

_MERGE_SUBJECT = re.compile(r"\AMerge pull request #(\d+)\b")


class ReadMergePullRequest:
    def __init__(self, *, subject):
        self.subject = subject

    def call(self):
        match = _MERGE_SUBJECT.match(self.subject)
        if match is None:
            return None
        return int(match.group(1))


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    subject = _option(args, "--subject")
    number = ReadMergePullRequest(subject=subject).call()
    if number is None:
        return 0
    version = PullRequestVersion(pull_request_number=number)
    print(f"NUMBER={number}")
    print(f"TAG=v{version.value}")
    return 0


def _option(args, name):
    index = args.index(name)
    return args[index + 1]


if __name__ == "__main__":
    sys.exit(main())
