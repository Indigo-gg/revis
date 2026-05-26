from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from scivis_agent.agent.state import SciVisState
from scivis_agent.schemas.tool import ArtifactRef, ToolResult


SUPPORTED_TEMPLATES = {
    "volume_rendering": {
        "description": "Simple VTK.js volume rendering starter.",
        "data_types": ["vti", "vtk"],
        "vis_types": ["volume_rendering", "volume", "体渲染"],
    },
    "slice_plane": {
        "description": "Simple VTK.js slice plane starter.",
        "data_types": ["vti", "vtk"],
        "vis_types": ["slice_plane", "slice", "切面"],
    },
    "isosurface": {
        "description": "Simple VTK.js isosurface starter.",
        "data_types": ["vtp", "vtk", "vti"],
        "vis_types": ["isosurface", "contour", "等值面"],
    },
}


def match_template(vis_type: str, data_type: str, state: SciVisState) -> dict[str, Any]:
    if state.features is None:
        return {
            "error": "features_not_ready",
            "message": "SciVisFeature is not available. Call normalize_features first.",
            "phase": state.phase,
        }
    candidates = []
    lowered = vis_type.lower()
    for name, meta in SUPPORTED_TEMPLATES.items():
        type_match = any(token.lower() in lowered for token in meta["vis_types"])
        data_match = data_type.lower().lstrip(".") in meta["data_types"]
        score = int(type_match) * 2 + int(data_match)
        candidates.append(
            {
                "template": name,
                "description": meta["description"],
                "score": score,
                "required_params": ["data_file_path"],
                "optional_params": ["background_color", "colormap", "color_range"],
            }
        )
    candidates.sort(key=lambda item: item["score"], reverse=True)
    state.phase = "matching_template"
    return {"candidates": candidates[:3], "phase": "matching_template"}


def generate_from_template(
    template_name: str,
    params: dict[str, Any],
    state: SciVisState,
    output_dir: str = "scivis-agent/generated",
) -> ToolResult:
    if template_name not in SUPPORTED_TEMPLATES:
        raise ValueError(f"Unknown template: {template_name}")
    if "data_file_path" not in params:
        return ToolResult(
            tool_use_id="",
            tool_name="generate_from_template",
            ok=True,
            content={
                "status": "incomplete",
                "missing_params": ["data_file_path"],
                "warnings": ["data_file_path is required."],
            },
        )

    out = Path(output_dir) / template_name
    out.mkdir(parents=True, exist_ok=True)
    package_json = {
        "scripts": {"dev": "vite", "build": "vite build"},
        "dependencies": {"@vitejs/plugin-legacy": "latest", "vite": "latest", "@kitware/vtk.js": "latest"},
        "devDependencies": {},
    }
    (out / "package.json").write_text(json.dumps(package_json, indent=2), encoding="utf-8")
    (out / "index.html").write_text('<div id="app"></div><script type="module" src="/src/main.js"></script>\n', encoding="utf-8")
    src = out / "src"
    src.mkdir(exist_ok=True)
    (src / "main.js").write_text(_render_main_js(template_name, params), encoding="utf-8")

    artifacts = [
        ArtifactRef(path=str(out / "package.json"), kind="generated_file"),
        ArtifactRef(path=str(out / "index.html"), kind="generated_file"),
        ArtifactRef(path=str(src / "main.js"), kind="generated_file"),
    ]
    state.phase = "generating_template"
    return ToolResult(
        tool_use_id="",
        tool_name="generate_from_template",
        ok=True,
        content={
            "status": "ready",
            "template": template_name,
            "generated_files": [artifact.path for artifact in artifacts],
            "unfilled_params": [],
            "warnings": ["Generated template is a simple starter and should be visually checked."],
            "phase": "generating_template",
        },
        artifacts=artifacts,
    )


def _render_main_js(template_name: str, params: dict[str, Any]) -> str:
    config = json.dumps(params, indent=2)
    return f"""import '@kitware/vtk.js/Rendering/Profiles/Geometry';
import vtkFullScreenRenderWindow from '@kitware/vtk.js/Rendering/Misc/FullScreenRenderWindow';

const CONFIG = {config};

const fullScreenRenderer = vtkFullScreenRenderWindow.newInstance({{
  background: CONFIG.background_color || [0.08, 0.08, 0.1],
}});
const renderer = fullScreenRenderer.getRenderer();
const renderWindow = fullScreenRenderer.getRenderWindow();

// Template: {template_name}
// Data path: ${{CONFIG.data_file_path}}
// This is a generated starter. Add the matching vtk.js reader and actor pipeline here.

renderer.resetCamera();
renderWindow.render();
"""
