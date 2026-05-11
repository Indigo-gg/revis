from __future__ import annotations

from pathlib import Path

from scivis_agent.agent.control_plane import initialize_state
from scivis_agent.agent.model import ModelResponse, ModelToolCall, StaticModelClient
from scivis_agent.agent.factory import build_runtime
from scivis_agent.agent.state import UserInput
from scivis_agent.skills.registry import SkillRegistry
from scivis_agent.tools.defaults import build_default_tool_registry


ROOT = Path(__file__).resolve().parents[1]


def test_initialize_state_decides_template_mode() -> None:
    state = initialize_state(
        UserInput(
            user_request="generate",
            reference_image="examples/images/ref.png",
            data_file="examples/data/a.vti",
        )
    )
    assert state.mode == "template_generate"
    assert state.messages


def test_skill_registry_loads_documents() -> None:
    registry = SkillRegistry(ROOT / "skills")
    assert "scivis-feature-schema" in registry.documents
    assert "SciVisFeature" in registry.load("scivis-feature-schema")


def test_default_tool_registry_contains_core_tools() -> None:
    registry = build_default_tool_registry(SkillRegistry(ROOT / "skills"))
    names = {spec.name for spec in registry.available_specs(initialize_state(UserInput("x")))}
    assert {"extract_palette", "detect_colorbar", "normalize_features", "generate_from_template"} <= names


def test_runtime_executes_static_tool_call() -> None:
    model = StaticModelClient(
        [
            ModelResponse(
                content="",
                stop_reason="tool_use",
                tool_calls=[
                    ModelToolCall(
                        id="call_1",
                        name="match_template",
                        arguments={"vis_type": "volume_rendering", "data_type": "vti"},
                    )
                ],
            ),
            ModelResponse(content="done"),
        ]
    )
    runtime = build_runtime(workdir=ROOT, model_client=model)
    state = initialize_state(UserInput("match a template", data_file="a.vti"))
    final_state = runtime.run(state)
    assert final_state.transition_reason == "final"
    assert any(event.tool_name == "match_template" and event.ok for event in final_state.tool_events)
