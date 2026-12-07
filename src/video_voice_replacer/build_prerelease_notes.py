import json
import os
import sys
from pathlib import Path

from video_voice_replacer.pull_request_version import pull_request_url
from video_voice_replacer.read_release_section import ReadReleaseSection


class BuildPreReleaseNotes:
    def __init__(self, *, body, title, pull_request_number, repository):
        self.body = body
        self.title = title
        self.pull_request_number = pull_request_number
        self.repository = repository

    def call(self):
        section = ReadReleaseSection(body=self.body).call()
        link = pull_request_url(
            repository=self.repository,
            number=self.pull_request_number,
        )
        if section is None:
            text = self.title
        else:
            text = section
        return f"{text}\n\n{link}\n"


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    payload = json.loads(Path(_option(args, "--pull-request")).read_text(encoding="utf-8"))
    number = int(_option(args, "--number"))
    notes = BuildPreReleaseNotes(
        body=payload.get("body"),
        title=payload.get("title") or "",
        pull_request_number=number,
        repository=os.environ["GITHUB_REPOSITORY"],
    ).call()
    sys.stdout.write(notes)
    return 0


def _option(args, name):
    index = args.index(name)
    return args[index + 1]


if __name__ == "__main__":
    sys.exit(main())
