from __future__ import annotations

import json
from pathlib import Path

from scivis_agent.agent.state import SciVisState
from scivis_agent.skills.registry import SkillRegistry
from scivis_agent.tools.registry import ToolRegistry


class SciVisPromptBuilder:
    def __init__(
        self,
        *,
        tool_registry: ToolRegistry,
        skill_registry: SkillRegistry,
        workdir: Path,
    ):
        self.tool_registry = tool_registry
        self.skill_registry = skill_registry
        self.workdir = workdir

    def build(self, state: SciVisState) -> str:
        sections = [
            self._identity(),
            self._operating_rules(),
            self._mode_rules(),
            self._tool_listing(state),
            self._skill_listing(),
            self._state_summary(state),
            self._approval_rules(state),
        ]
        return "\n\n".join(section for section in sections if section)

    def _identity(self) -> str:
        return (
            "You are SciVis Agent, a scientific visualization extraction and VTK.js "
            f"migration agent operating in {self.workdir}."
        )

    def _operating_rules(self) -> str:
        return "\n".join(
            [
                "Core rules:",
                "- Extract visual features before migration.",
                "- Keep visual estimates explicit with confidence values.",
                "- Mark unknown information as unknown instead of inventing values.",
                "- Prefer structured JSON-like outputs for tool inputs.",
                "- Do not emit huge intermediate data; use artifacts when available.",
            ]
        )

    def _mode_rules(self) -> str:
        return "\n".join(
            [
                "Migration mode rules:",
                "- If code_file is present, use code_replace mode.",
                "- In code_replace mode, create a migration plan and wait for user approval before modifying files.",
                "- If data_file is present and no code_file is present, use template_generate mode.",
                "- If neither data_file nor code_file is present, ask the user which mode they want.",
            ]
        )

    def _tool_listing(self, state: SciVisState) -> str:
        lines = ["Available tools:"]
        for spec in self.tool_registry.available_specs(state):
            props = ", ".join(spec.input_schema.get("properties", {}).keys())
            lines.append(f"- {spec.name}({props}): {spec.description}")
        return "\n".join(lines)

    def _skill_listing(self) -> str:
        return "Available skills:\n" + self.skill_registry.describe_available()

    def _state_summary(self, state: SciVisState) -> str:
        feature_summary = state.features.to_dict() if state.features else None
        plan_summary = state.migration_plan.to_dict() if state.migration_plan else None
        payload = {
            "mode": state.mode,
            "phase": state.phase,
            "pending_approval": state.pending_approval,
            "features": feature_summary,
            "migration_plan": plan_summary,
            "warnings": state.warnings,
        }
        return "Current state:\n" + json.dumps(payload, ensure_ascii=False, indent=2)

    def _approval_rules(self, state: SciVisState) -> str:
        if not state.pending_approval:
            return ""
        return (
            "Approval is pending. Do not call any file-mutating tool. "
            "Wait for the user to approve, reject, or request changes to the migration plan."
        )
