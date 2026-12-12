import re

_HEADING = re.compile(r"\A#{1,6}\s+(.*?)\s*\Z")
_SECTION_NAME = "What this does and why"


class ReadReleaseSection:
    def __init__(self, *, body):
        self.body = body

    def call(self):
        if self.body is None:
            return None
        lines = self.body.splitlines()
        start = self._section_start(lines)
        if start is None:
            return None
        collected = []
        for line in lines[start:]:
            if _HEADING.match(line):
                break
            collected.append(line)
        text = "\n".join(collected).strip()
        if text == "":
            return None
        return text

    def _section_start(self, lines):
        for index, line in enumerate(lines):
            match = _HEADING.match(line)
            if match is None:
                continue
            if match.group(1) == _SECTION_NAME:
                return index + 1
        return None
