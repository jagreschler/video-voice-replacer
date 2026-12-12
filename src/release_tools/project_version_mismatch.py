class ProjectVersionMismatch(Exception):
    def __init__(self, *, expected):
        self.expected = expected
        message = f"Set version in pyproject.toml to {expected}"
        super().__init__(message)
