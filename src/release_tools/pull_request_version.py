import re

_PULL_REQUEST_VERSION = re.compile(r"\A0\.(\d+)\.0\Z")


class PullRequestVersion:
    def __init__(self, *, pull_request_number):
        self.pull_request_number = pull_request_number
        self.value = f"0.{pull_request_number}.0"


def pull_request_number(version):
    if not isinstance(version, str):
        return None
    match = _PULL_REQUEST_VERSION.fullmatch(version)
    if match is None:
        return None
    return int(match.group(1))


def version_from_tag(tag):
    if not isinstance(tag, str) or not tag.startswith("v"):
        return None
    version = tag[1:]
    if pull_request_number(version) is None:
        return None
    return version


def pull_request_url(*, repository, number):
    return f"https://github.com/{repository}/pull/{number}"
