from __future__ import annotations

from pathlib import Path

from scivis_agent.agent.loop import AgentRuntime
from scivis_agent.agent.model import ModelClient, OpenAIChatClient
from scivis_agent.skills.registry import SkillRegistry
from scivis_agent.tools.defaults import build_default_tool_registry


def build_runtime(
    *,
    workdir: Path,
    model_client: ModelClient | None = None,
) -> AgentRuntime:
    skills_dir = workdir / "skills"
    if not skills_dir.exists():
        skills_dir = workdir / "scivis-agent" / "skills"
    skill_registry = SkillRegistry(skills_dir)
    tool_registry = build_default_tool_registry(skill_registry)
    return AgentRuntime(
        model_client=model_client or OpenAIChatClient(),
        tool_registry=tool_registry,
        skill_registry=skill_registry,
        workdir=workdir,
    )
