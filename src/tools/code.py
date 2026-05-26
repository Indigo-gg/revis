from __future__ import annotations

import difflib
import shutil
from pathlib import Path
from typing import Any

from scivis_agent.agent.state import SciVisState
from scivis_agent.schemas.migration import ChangeItem, MigrationPlan
from scivis_agent.schemas.tool import ArtifactRef, ToolError, ToolResult


def analyze_code(file_path: str, state: SciVisState) -> dict[str, Any]:
    path = Path(file_path)
    code = path.read_text(encoding="utf-8")
    detected = []
    for index, line in enumerate(code.splitlines(), 1):
        stripped = line.strip()
        if "background" in stripped:
            detected.append({"name": "background", "line": index, "text": stripped})
        if "setPosition" in stripped:
            detected.append({"name": "camera_position", "line": index, "text": stripped})
        if "addRGBPoint" in stripped or "ColorTransferFunction" in stripped:
            detected.append({"name": "colormap", "line": index, "text": stripped})
    state.phase = "analyzing_code"
    return {
        "file": file_path,
        "total_lines": len(code.splitlines()),
        "detected_params": detected,
        "detected_patterns": [],
        "warnings": ["AST-based analysis is planned; current analyzer is heuristic."],
        "phase": "analyzing_code",
    }


def create_migration_plan(
    file_path: str,
    features: dict[str, Any],
    code_analysis: dict[str, Any],
    state: SciVisState,
) -> MigrationPlan | ToolResult:
    if state.features is None:
        return ToolResult(
            tool_use_id="",
            tool_name="create_migration_plan",
            ok=False,
            error=ToolError("features_not_ready", "Call normalize_features before creating migration plan."),
        )
    items: list[ChangeItem] = []
    background = features.get("background_color", {}) if isinstance(features, dict) else {}
    bg_norm = background.get("normalized")
    for param in code_analysis.get("detected_params", []):
        if param.get("name") == "background" and bg_norm:
            items.append(
                ChangeItem(
                    id="change_001",
                    category="param_replace",
                    location={"line_start": param["line"], "line_end": param["line"], "symbol": "background"},
                    original=param["text"],
                    replacement=f"background: {bg_norm}",
                    reason="Apply background color extracted from the reference image.",
                    feature_source="background_color",
                )
            )
            break
    plan = MigrationPlan(
        target_file=file_path,
        summary="Apply extracted SciVis visual parameters to the VTK.js code.",
        items=items,
        requires_approval=True,
    )
    state.phase = "planning_changes"
    return plan


def apply_migration_plan(
    plan: dict[str, Any],
    approved_item_ids: list[str],
    state: SciVisState,
) -> ToolResult:
    target = Path(plan["target_file"])
    original_code = target.read_text(encoding="utf-8")
    code = original_code
    backup = target.with_suffix(target.suffix + ".bak")
    shutil.copyfile(target, backup)

    applied = []
    failed = []
    for item in plan.get("items", []):
        if item.get("id") not in approved_item_ids:
            continue
        old = item.get("original", "")
        new = item.get("replacement", "")
        if old in code:
            code = code.replace(old, new, 1)
            applied.append(item)
        else:
            failed.append({"id": item.get("id"), "reason": "original text not found"})

    target.write_text(code, encoding="utf-8")
    diff = "".join(
        difflib.unified_diff(
            original_code.splitlines(keepends=True),
            code.splitlines(keepends=True),
            fromfile=str(target) + " (before)",
            tofile=str(target) + " (after)",
        )
    )
    state.phase = "applying_changes"
    return ToolResult(
        tool_use_id="",
        tool_name="apply_migration_plan",
        ok=True,
        content={
            "applied_changes": applied,
            "failed_changes": failed,
            "backup_file": str(backup),
            "diff": diff,
            "phase": "applying_changes",
        },
        artifacts=[
            ArtifactRef(path=str(backup), kind="backup"),
        ],
    )
