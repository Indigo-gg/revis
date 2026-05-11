from __future__ import annotations

from scivis_agent.schemas.migration import MigrationPlan


def plan_has_changes(plan: MigrationPlan | None) -> bool:
    return bool(plan and plan.items)
