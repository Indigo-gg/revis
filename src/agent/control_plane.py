from __future__ import annotations

from pathlib import Path

from scivis_agent.agent.state import MigrationMode, SciVisState, UserInput


def decide_mode(user_input: UserInput) -> MigrationMode:
    if user_input.code_file:
        return "code_replace"
    if user_input.data_file:
        return "template_generate"
    return "unknown"


def initialize_state(
    user_input: UserInput,
    *,
    model: str = "gpt-4.1-mini",
    workdir: Path | None = None,
) -> SciVisState:
    state = SciVisState(input=user_input, model=model)
    state.mode = decide_mode(user_input)
    state.features = None
    if state.mode == "unknown":
        state.add_warning("No data_file or code_file was provided; migration mode is unknown.")
    state.append_user_text(user_input.user_request)
    return state
