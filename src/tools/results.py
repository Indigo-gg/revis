from __future__ import annotations

from typing import Any

from scivis_agent.agent.model import ModelToolCall
from scivis_agent.agent.state import SciVisState
from scivis_agent.schemas.feature import SciVisFeature
from scivis_agent.schemas.migration import MigrationPlan
from scivis_agent.schemas.tool import ArtifactRef, PhaseTag, ToolError, ToolEvent, ToolResult
from scivis_agent.tools.registry import ToolRegistry

CATEGORY_TO_PHASE: dict[str, PhaseTag] = {
    "extraction": "exploration",
    "migration_template": "generation",
    "migration_code": "generation",
    "knowledge": "knowledge",
}


class ToolRunner:
    def __init__(self, registry: ToolRegistry):
        self.registry = registry

    def execute_tool_calls(self, calls: list[ModelToolCall], state: SciVisState) -> list[ToolResult]:
        results = []
        for call in calls:
            results.append(self.execute_one(call, state))
        return results

    def execute_one(self, call: ModelToolCall, state: SciVisState) -> ToolResult:
        spec = self.registry.get(call.name)
        if not spec:
            return ToolResult(
                tool_use_id=call.id,
                tool_name=call.name,
                ok=False,
                error=ToolError("unknown_tool", f"Unknown tool: {call.name}", recoverable=False),
            )
        if state.pending_approval and spec.mutates_files:
            return ToolResult(
                tool_use_id=call.id,
                tool_name=call.name,
                ok=False,
                error=ToolError("approval_required", "Cannot run file-mutating tools while approval is pending."),
            )
        if spec.requires_approval and not state.approved_change_ids:
            return ToolResult(
                tool_use_id=call.id,
                tool_name=call.name,
                ok=False,
                error=ToolError("approval_required", f"{call.name} requires approved change ids."),
            )
        try:
            output = spec.handler(state=state, **call.arguments)
            result = self._coerce_result(call.id, call.name, output)
        except Exception as exc:
            result = ToolResult(
                tool_use_id=call.id,
                tool_name=call.name,
                ok=False,
                error=ToolError(type(exc).__name__, str(exc)),
            )
        self._apply_state_updates(state, result)
        state.tool_events.append(
            ToolEvent(
                turn=state.turn_count,
                tool_name=call.name,
                ok=result.ok,
                summary=str(result.content)[:240],
                phase_tag=CATEGORY_TO_PHASE.get(spec.category, "other"),
                artifacts=result.artifacts,
            )
        )
        return result

    def _coerce_result(self, tool_use_id: str, tool_name: str, output: Any) -> ToolResult:
        if isinstance(output, ToolResult):
            output.tool_use_id = tool_use_id
            output.tool_name = tool_name
            return output
        return ToolResult(tool_use_id=tool_use_id, tool_name=tool_name, ok=True, content=output)

    def _apply_state_updates(self, state: SciVisState, result: ToolResult) -> None:
        state.artifacts.extend(result.artifacts)
        for warning in result.warnings:
            state.add_warning(warning)
        content = result.content
        if isinstance(content, SciVisFeature):
            state.features = content
            result.content = content.to_dict()
        elif isinstance(content, MigrationPlan):
            state.migration_plan = content
            state.pending_approval = content.requires_approval
            state.phase = "waiting_for_approval" if content.requires_approval else state.phase
            result.content = content.to_dict()
        elif isinstance(content, dict):
            if "features" in content and isinstance(content["features"], dict):
                # Keep feature dict as-is for simple handlers.
                pass
            if content.get("phase"):
                state.phase = content["phase"]
