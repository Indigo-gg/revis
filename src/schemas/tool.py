from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Literal


ToolCategory = Literal[
    "extraction",
    "migration_template",
    "migration_code",
    "knowledge",
    "utility",
]

PhaseTag = Literal["exploration", "generation", "knowledge", "other"]


@dataclass
class ArtifactRef:
    path: str
    kind: str
    description: str = ""
    size: int | None = None


@dataclass
class ToolError:
    kind: str
    message: str
    recoverable: bool = True


@dataclass
class ToolResult:
    tool_use_id: str
    tool_name: str
    ok: bool
    content: Any = None
    error: ToolError | None = None
    artifacts: list[ArtifactRef] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    truncated: bool = False

    def to_message_content(self) -> str:
        payload: dict[str, Any] = {
            "ok": self.ok,
            "tool": self.tool_name,
            "content": self.content,
            "warnings": self.warnings,
            "artifacts": [artifact.__dict__ for artifact in self.artifacts],
            "truncated": self.truncated,
        }
        if self.error:
            payload["error"] = self.error.__dict__
        return json.dumps(payload, ensure_ascii=False, default=str)


@dataclass
class ToolEvent:
    turn: int
    tool_name: str
    ok: bool
    summary: str
    phase_tag: PhaseTag = "other"
    artifacts: list[ArtifactRef] = field(default_factory=list)
