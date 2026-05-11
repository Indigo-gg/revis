from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass
class ModelToolCall:
    id: str
    name: str
    arguments: dict[str, Any]


@dataclass
class ModelResponse:
    content: str
    tool_calls: list[ModelToolCall] = field(default_factory=list)
    stop_reason: str = "final"


class ModelClient(Protocol):
    def create(
        self,
        *,
        model: str,
        system: str,
        messages: list[dict],
        tools: list[dict],
        max_tokens: int,
    ) -> ModelResponse:
        ...


class OpenAIChatClient:
    def __init__(self, *, api_key: str | None = None, base_url: str | None = None):
        from openai import OpenAI

        self.client = OpenAI(api_key=api_key or os.getenv("OPENAI_API_KEY"), base_url=base_url or os.getenv("OPENAI_BASE_URL"))

    def create(
        self,
        *,
        model: str,
        system: str,
        messages: list[dict],
        tools: list[dict],
        max_tokens: int,
    ) -> ModelResponse:
        openai_messages = [{"role": "system", "content": system}] + messages
        response = self.client.chat.completions.create(
            model=model,
            messages=openai_messages,
            tools=tools,
            max_tokens=max_tokens,
        )
        choice = response.choices[0]
        message = choice.message
        calls: list[ModelToolCall] = []
        for call in message.tool_calls or []:
            args = json.loads(call.function.arguments or "{}")
            calls.append(ModelToolCall(id=call.id, name=call.function.name, arguments=args))
        return ModelResponse(
            content=message.content or "",
            tool_calls=calls,
            stop_reason="tool_use" if calls else "final",
        )


class StaticModelClient:
    def __init__(self, responses: list[ModelResponse]):
        self.responses = responses
        self.index = 0

    def create(self, **kwargs) -> ModelResponse:
        if self.index >= len(self.responses):
            return ModelResponse(content="No more static responses.")
        response = self.responses[self.index]
        self.index += 1
        return response
