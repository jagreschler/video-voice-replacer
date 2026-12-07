import os
import sys
import tomllib
from pathlib import Path


class ReadProjectVersion:
    def __init__(self, *, text):
        self.text = text

    def call(self):
        parsed = tomllib.loads(self.text)
        project = parsed.get("project")
        if not isinstance(project, dict):
            raise ValueError("pyproject.toml has no project version")
        version = project.get("version")
        if not isinstance(version, str) or version == "":
            raise ValueError("pyproject.toml has no project version")
        return version


def main(argv=None):
    del argv
    path = Path(os.environ.get("PYPROJECT", "pyproject.toml"))
    text = path.read_text(encoding="utf-8")
    version = ReadProjectVersion(text=text).call()
    print(version)
    return 0


if __name__ == "__main__":
    sys.exit(main())
