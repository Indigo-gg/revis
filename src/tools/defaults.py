from __future__ import annotations

from pathlib import Path

from scivis_agent.skills.loader import make_load_skill_handler
from scivis_agent.skills.registry import SkillRegistry
from scivis_agent.tools.code import analyze_code, apply_migration_plan, create_migration_plan
from scivis_agent.tools.image import detect_colorbar, extract_palette, normalize_features
from scivis_agent.tools.ocr import ocr_regions
from scivis_agent.tools.registry import ToolRegistry, ToolSpec
from scivis_agent.tools.templates import generate_from_template, match_template


def build_default_tool_registry(skill_registry: SkillRegistry) -> ToolRegistry:
    registry = ToolRegistry()
    registry.register(
        ToolSpec(
            name="extract_palette",
            description="Extract dominant colors and a background candidate from a local image.",
            category="extraction",
            handler=extract_palette,
            input_schema={
                "properties": {
                    "image_path": {"type": "string"},
                    "region": {"type": "object"},
                    "n_colors": {"type": "integer"},
                    "ignore_background": {"type": "boolean"},
                },
                "required": ["image_path"],
            },
        )
    )
    registry.register(
        ToolSpec(
            name="detect_colorbar",
            description="Detect and sample a likely colorbar region from a local image.",
            category="extraction",
            handler=detect_colorbar,
            input_schema={
                "properties": {
                    "image_path": {"type": "string"},
                    "region_hint": {"type": "object"},
                    "max_control_points": {"type": "integer"},
                },
                "required": ["image_path"],
            },
        )
    )
    registry.register(
        ToolSpec(
            name="ocr_regions",
            description="Run OCR over image regions when an OCR backend is available.",
            category="extraction",
            handler=ocr_regions,
            input_schema={
                "properties": {
                    "image_path": {"type": "string"},
                    "regions": {"type": "array"},
                    "language": {"type": "string"},
                },
                "required": ["image_path"],
            },
        )
    )
    registry.register(
        ToolSpec(
            name="normalize_features",
            description="Merge extraction tool outputs into the SciVisFeature shape.",
            category="extraction",
            handler=normalize_features,
            input_schema={
                "properties": {
                    "image_path": {"type": "string"},
                    "tool_outputs": {"type": "array"},
                },
                "required": ["image_path", "tool_outputs"],
            },
        )
    )
    registry.register(
        ToolSpec(
            name="match_template",
            description="Match a VTK.js template for a visualization type and data extension.",
            category="migration_template",
            handler=match_template,
            input_schema={
                "properties": {
                    "vis_type": {"type": "string"},
                    "data_type": {"type": "string"},
                },
                "required": ["vis_type", "data_type"],
            },
        )
    )
    registry.register(
        ToolSpec(
            name="generate_from_template",
            description="Generate a simple Vite + VTK.js starter from a template.",
            category="migration_template",
            handler=generate_from_template,
            input_schema={
                "properties": {
                    "template_name": {"type": "string"},
                    "params": {"type": "object"},
                    "output_dir": {"type": "string"},
                },
                "required": ["template_name", "params"],
            },
            mutates_files=True,
        )
    )
    registry.register(
        ToolSpec(
            name="analyze_code",
            description="Heuristically analyze local VTK.js code for migratable parameters.",
            category="migration_code",
            handler=analyze_code,
            input_schema={"properties": {"file_path": {"type": "string"}}, "required": ["file_path"]},
        )
    )
    registry.register(
        ToolSpec(
            name="create_migration_plan",
            description="Create a user-reviewable migration plan for existing code.",
            category="migration_code",
            handler=create_migration_plan,
            input_schema={
                "properties": {
                    "file_path": {"type": "string"},
                    "features": {"type": "object"},
                    "code_analysis": {"type": "object"},
                },
                "required": ["file_path", "features", "code_analysis"],
            },
        )
    )
    registry.register(
        ToolSpec(
            name="apply_migration_plan",
            description="Apply approved migration plan items to local code.",
            category="migration_code",
            handler=apply_migration_plan,
            input_schema={
                "properties": {
                    "plan": {"type": "object"},
                    "approved_item_ids": {"type": "array"},
                },
                "required": ["plan", "approved_item_ids"],
            },
            mutates_files=True,
            requires_approval=True,
        )
    )
    registry.register(
        ToolSpec(
            name="load_skill",
            description="Load a named skill document into the conversation.",
            category="knowledge",
            handler=make_load_skill_handler(skill_registry),
            input_schema={"properties": {"name": {"type": "string"}}, "required": ["name"]},
        )
    )
    return registry
