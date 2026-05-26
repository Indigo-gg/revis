from __future__ import annotations

import json
from pathlib import Path

from scivis_agent.agent.messages import MessageManager
from scivis_agent.agent.model import ModelClient
from scivis_agent.agent.prompt_builder import SciVisPromptBuilder
from scivis_agent.agent.state import SciVisState
from scivis_agent.skills.registry import SkillRegistry
from scivis_agent.tools.registry import ToolRegistry
from scivis_agent.tools.results import ToolRunner


class AgentRuntime:
    def __init__(
        self,
        *,
        model_client: ModelClient,
        tool_registry: ToolRegistry,
        skill_registry: SkillRegistry,
        workdir: Path,
    ):
        self.model_client = model_client
        self.tool_registry = tool_registry
        self.skill_registry = skill_registry
        self.messages = MessageManager()
        self.prompt_builder = SciVisPromptBuilder(
            tool_registry=tool_registry,
            skill_registry=skill_registry,
            workdir=workdir,
        )
        self.tool_runner = ToolRunner(tool_registry)

    def run(self, state: SciVisState) -> SciVisState:
        while state.turn_count < state.limits.max_turns:
            if state.pending_approval:
                state.phase = "waiting_for_approval"
                state.transition_reason = "approval_required"
                return state

            response = self.model_client.create(
                model=state.model,
                system=self.prompt_builder.build(state),
                messages=self.messages.prepare(state.messages, state),
                tools=self.tool_registry.openai_tools_for_state(state),
                max_tokens=state.limits.max_output_tokens,
            )
            assistant_message = {"role": "assistant", "content": response.content}
            if response.tool_calls:
                assistant_message["tool_calls"] = [
                    {
                        "id": call.id,
                        "type": "function",
                        "function": {
                            "name": call.name,
                            "arguments": json.dumps(call.arguments),
                        },
                    }
                    for call in response.tool_calls
                ]
                state.messages.append(assistant_message)
            else:
                state.append_assistant(response.content)
            state.turn_count += 1

            if response.stop_reason != "tool_use" or not response.tool_calls:
                state.phase = "finalizing"
                state.transition_reason = "final"
                return state

            results = self.tool_runner.execute_tool_calls(response.tool_calls, state)
            self.messages.append_tool_results(state, results)

            # 检查是否有可恢复的错误
            failed_results = [r for r in results if not r.ok and r.error and r.error.recoverable]
            if failed_results:
                state.recovery.last_error = failed_results[0].error.message
                state.recovery.retry_count += 1
                if state.recovery.retry_count <= state.recovery.max_retries:
                    state.transition_reason = "tool_error_recoverable"
                else:
                    state.transition_reason = "tool_error_exhausted"
                    state.add_warning(f"Recovery exhausted after {state.recovery.max_retries} retries.")
            else:
                state.recovery.retry_count = 0
                state.transition_reason = "tool_result"
        state.phase = "failed"
        state.add_warning("Max turns reached.")
        return state
