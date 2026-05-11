from __future__ import annotations

from scivis_agent.agent.state import SciVisState
from scivis_agent.schemas.tool import ToolResult


class MessageManager:
    def prepare(self, messages: list[dict], state: SciVisState) -> list[dict]:
        prepared: list[dict] = []
        for message in messages:
            role = message.get("role", "user")
            content = message.get("content", "")
            if role == "tool":
                prepared.append(message)
            elif "tool_calls" in message:
                prepared.append(message)
            elif isinstance(content, str):
                prepared.append({"role": role, "content": content})
            else:
                prepared.append({"role": role, "content": str(content)})
        return prepared

    def append_tool_results(self, state: SciVisState, results: list[ToolResult]) -> None:
        for result in results:
            state.messages.append(
                {
                    "role": "tool",
                    "tool_call_id": result.tool_use_id,
                    "content": result.to_message_content(),
                }
            )
