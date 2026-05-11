from __future__ import annotations

from pathlib import Path


class WorkspacePolicy:
    def __init__(self, workdir: Path):
        self.workdir = workdir.resolve()

    def safe_path(self, path: str) -> Path:
        resolved = (self.workdir / path).resolve()
        if not resolved.is_relative_to(self.workdir):
            raise ValueError(f"Path escapes workspace: {path}")
        return resolved
