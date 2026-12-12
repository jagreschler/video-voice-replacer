import json
import os
import sys
from pathlib import Path

from release_tools.parse_options import parse_options
from release_tools.pull_request_version import pull_request_number
from release_tools.pull_request_version import pull_request_url
from release_tools.select_releases_since import SelectReleasesSince


class BuildFullReleaseNotes:
    def __init__(self, *, previous_tag, changes):
        self.previous_tag = previous_tag
        self.changes = changes

    def call(self):
        if self.previous_tag is None:
            heading = "Changes since the start"
        else:
            heading = f"Changes since {self.previous_tag}"
        lines = []
        for change in self.changes:
            title = " ".join(change["title"].split())
            line = f"- v{change['version']}: {title} ({change['url']})"
            lines.append(line)
        if not lines:
            return heading + "\n"
        body = "\n".join(lines)
        return f"{heading}\n\n{body}\n"


def main(argv):
    options = parse_options(argv, "--version", "--releases", "--pull-requests")
    text = Path(options.releases).read_text(encoding="utf-8")
    releases = json.loads(text)
    previous_tag, versions = SelectReleasesSince(
        releases=releases,
        current_version=options.version,
    ).call()
    titles = _titles(Path(options.pull_requests))
    repository = os.environ["GITHUB_REPOSITORY"]
    changes = []
    for item in versions:
        number = pull_request_number(item)
        url = pull_request_url(repository=repository, number=number)
        changes.append(
            {
                "version": item,
                "title": titles.get(number, ""),
                "url": url,
            }
        )
    notes = BuildFullReleaseNotes(
        previous_tag=previous_tag,
        changes=changes,
    ).call()
    sys.stdout.write(notes)
    return 0


def _titles(folder):
    titles = {}
    if not folder.exists():
        return titles
    for path in folder.glob("*.json"):
        data = json.loads(path.read_text(encoding="utf-8"))
        number = data.get("number")
        if not isinstance(number, int):
            continue
        titles[number] = data.get("title") or ""
    return titles


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
