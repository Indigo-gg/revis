from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Literal

from scivis_agent.schemas.feature import SciVisFeature
from scivis_agent.schemas.migration import MigrationPlan
from scivis_agent.schemas.tool import ArtifactRef, ToolEvent


MigrationMode = Literal["unknown", "template_generate", "code_replace"]
AgentPhase = Literal[
    "init",
    "extracting_features",
    "normalizing_features",
    "matching_template",
    "generating_template",
    "analyzing_code",
    "planning_changes",
    "waiting_for_approval",
    "applying_changes",
    "finalizing",
    "failed",
]


@dataclass
class UserInput:
    user_request: str
    reference_image: str | None = None
    data_file: str | None = None
    code_file: str | None = None


@dataclass
class RuntimeLimits:
    max_turns: int = 20
    max_output_tokens: int = 4000
    max_tool_result_chars: int = 12000


@dataclass
class RecoveryState:
    retry_count: int = 0
    max_retries: int = 3
    last_error: str | None = None


@dataclass
class SciVisState:
    input: UserInput
    session_id: str = field(default_factory=lambda: uuid.uuid4().hex)
    messages: list[dict] = field(default_factory=list)
    turn_count: int = 0
    mode: MigrationMode = "unknown"
    phase: AgentPhase = "init"
    transition_reason: str | None = None
    model: str = "gpt-4.1-mini"
    features: SciVisFeature | None = None
    migration_plan: MigrationPlan | None = None
    pending_approval: bool = False
    approved_change_ids: list[str] = field(default_factory=list)
    loaded_skills: set[str] = field(default_factory=set)
    tool_events: list[ToolEvent] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    artifacts: list[ArtifactRef] = field(default_factory=list)
    limits: RuntimeLimits = field(default_factory=RuntimeLimits)
    recovery: RecoveryState = field(default_factory=RecoveryState)

    def append_user_text(self, text: str) -> None:
        self.messages.append({"role": "user", "content": text})

    def append_assistant(self, content) -> None:
        self.messages.append({"role": "assistant", "content": content})

    def add_warning(self, warning: str) -> None:
        if warning not in self.warnings:
            self.warnings.append(warning)
