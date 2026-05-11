from __future__ import annotations

from scivis_agent.agent.state import SciVisState
from scivis_agent.schemas.tool import ToolError


class RecoveryManager:
    def can_retry(self, state: SciVisState) -> bool:
        return state.recovery.retry_count < state.recovery.max_retries

    def note_error(self, state: SciVisState, error: ToolError | Exception | str) -> None:
        message = error.message if isinstance(error, ToolError) else str(error)
        state.recovery.last_error = message
        state.recovery.retry_count += 1
        state.add_warning(message)

    def reset(self, state: SciVisState) -> None:
        state.recovery.retry_count = 0
        state.recovery.last_error = None
