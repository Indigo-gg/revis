from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from scivis_agent.agent.state import SciVisState
from scivis_agent.schemas.tool import ToolCategory


ToolHandler = Callable[..., Any]


@dataclass
class ToolSpec:
    name: str
    description: str
    input_schema: dict
    handler: ToolHandler
    category: ToolCategory
    mutates_files: bool = False
    requires_approval: bool = False
    concurrency: str = "exclusive"

    def openai_schema(self) -> dict:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {
                    "type": "object",
                    **self.input_schema,
                },
            },
        }


class ToolRegistry:
    def __init__(self):
        self._specs: dict[str, ToolSpec] = {}

    def register(self, spec: ToolSpec) -> None:
        self._specs[spec.name] = spec

    def get(self, name: str) -> ToolSpec | None:
        return self._specs.get(name)

    def available_specs(self, state: SciVisState) -> list[ToolSpec]:
        specs = list(self._specs.values())
        # 审批期间隐藏文件修改工具
        if state.pending_approval:
            specs = [s for s in specs if not s.mutates_files]
        # features 未就绪时，隐藏消费类工具
        if state.features is None:
            specs = [s for s in specs if s.category not in ("migration_template", "migration_code")]
        return specs

    def openai_tools_for_state(self, state: SciVisState) -> list[dict]:
        return [spec.openai_schema() for spec in self.available_specs(state)]
