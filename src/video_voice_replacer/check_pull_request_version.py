import os
import sys
from pathlib import Path

from video_voice_replacer.project_version_mismatch import ProjectVersionMismatch
from video_voice_replacer.pull_request_version import PullRequestVersion
from video_voice_replacer.read_project_version import ReadProjectVersion


class CheckPullRequestVersion:
    def __init__(self, *, version, pull_request_number):
        self.version = version
        self.pull_request_number = pull_request_number

    def call(self):
        expected = PullRequestVersion(
            pull_request_number=self.pull_request_number,
        )
        if self.version == expected.value:
            return
        raise ProjectVersionMismatch(expected=expected.value)


def main(argv=None):
    del argv
    number = int(os.environ["PR_NUMBER"])
    path = Path(os.environ.get("PYPROJECT", "pyproject.toml"))
    text = path.read_text(encoding="utf-8")
    version = ReadProjectVersion(text=text).call()
    try:
        CheckPullRequestVersion(
            version=version,
            pull_request_number=number,
        ).call()
    except ProjectVersionMismatch as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
