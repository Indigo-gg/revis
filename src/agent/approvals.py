from __future__ import annotations

import re

from scivis_agent.agent.state import SciVisState


def render_plan_for_user(state: SciVisState) -> str:
    if not state.migration_plan:
        return "No migration plan is available."
    lines = [f"Migration plan for {state.migration_plan.target_file}", state.migration_plan.summary, ""]
    for index, item in enumerate(state.migration_plan.items, 1):
        lines.extend(
            [
                f"{index}. [{item.category}] {item.location}",
                f"   Original: {item.original}",
                f"   Replacement: {item.replacement}",
                f"   Reason: {item.reason}",
            ]
        )
    lines.append("")
    lines.append("Please approve all, reject all, or approve specific item numbers.")
    return "\n".join(lines)


def apply_user_approval(state: SciVisState, user_message: str) -> SciVisState:
    if not state.migration_plan:
        state.add_warning("Approval was received but no migration plan exists.")
        return state
    text = user_message.lower()
    if any(token in text for token in ["reject", "拒绝", "不改", "取消"]):
        for item in state.migration_plan.items:
            item.status = "rejected"
        state.pending_approval = False
        return state
    if any(token in text for token in ["all", "全部", "都改", "可以"]):
        for item in state.migration_plan.items:
            item.status = "approved"
        state.approved_change_ids = [item.id for item in state.migration_plan.items]
        state.pending_approval = False
        return state
    numbers = {int(match) for match in re.findall(r"\d+", text)}
    for index, item in enumerate(state.migration_plan.items, 1):
        if index in numbers:
            item.status = "approved"
            state.approved_change_ids.append(item.id)
    state.pending_approval = False
    return state
