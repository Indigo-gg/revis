from __future__ import annotations

from scivis_agent.agent.state import SciVisState
from scivis_agent.skills.registry import SkillRegistry


def make_load_skill_handler(registry: SkillRegistry):
    def load_skill(name: str, state: SciVisState) -> dict:
        state.loaded_skills.add(name)
        return {"skill": name, "content": registry.load(name)}

    return load_skill
