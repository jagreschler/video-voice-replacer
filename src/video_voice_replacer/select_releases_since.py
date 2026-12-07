import json
import sys
from pathlib import Path

from video_voice_replacer.pull_request_version import pull_request_number
from video_voice_replacer.pull_request_version import version_from_tag


class SelectReleasesSince:
    def __init__(self, *, releases, current_version):
        self.releases = releases
        self.current_version = current_version

    def call(self):
        previous_tag, cutoff = self._previous_full_release()
        versions = self._pre_release_versions(cutoff)
        self._add_current_version(versions)
        return previous_tag, versions

    def _previous_full_release(self):
        current_tag = f"v{self.current_version}"
        previous = None
        previous_at = ""
        for release in self.releases:
            if release.get("isPrerelease"):
                continue
            if release.get("tagName") == current_tag:
                continue
            published = release.get("publishedAt") or ""
            if previous is None or published > previous_at:
                previous = release
                previous_at = published
        if previous is None:
            return None, None
        return previous.get("tagName"), previous_at

    def _pre_release_versions(self, cutoff):
        chosen = []
        seen = set()
        for release in self.releases:
            if not release.get("isPrerelease"):
                continue
            version = version_from_tag(release.get("tagName") or "")
            if version is None or version in seen:
                continue
            published = release.get("publishedAt") or ""
            if cutoff is not None and published <= cutoff:
                continue
            seen.add(version)
            chosen.append((published, version))
        chosen.sort()
        return [version for _published, version in chosen]

    def _add_current_version(self, versions):
        if pull_request_number(self.current_version) is None:
            return
        if self.current_version in versions:
            return
        if self._current_is_full_release():
            return
        versions.append(self.current_version)

    def _current_is_full_release(self):
        current_tag = f"v{self.current_version}"
        for release in self.releases:
            if release.get("tagName") != current_tag:
                continue
            if not release.get("isPrerelease"):
                return True
        return False


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    version = _option(args, "--version")
    text = Path(_option(args, "--releases")).read_text(encoding="utf-8")
    releases = json.loads(text)
    _previous, versions = SelectReleasesSince(
        releases=releases,
        current_version=version,
    ).call()
    for item in versions:
        print(pull_request_number(item))
    return 0


def _option(args, name):
    index = args.index(name)
    return args[index + 1]


if __name__ == "__main__":
    sys.exit(main())
