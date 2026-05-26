from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Any

from scivis_agent.agent.state import SciVisState
from scivis_agent.schemas.feature import SciVisFeature, rgb_to_hex, rgb_to_normalized


def _load_image(image_path: str):
    try:
        from PIL import Image
    except ImportError as exc:
        raise RuntimeError("Pillow is required for image tools.") from exc
    return Image.open(image_path).convert("RGB")


def extract_palette(
    image_path: str,
    state: SciVisState,
    region: dict[str, int] | None = None,
    n_colors: int = 8,
    ignore_background: bool = False,
) -> dict[str, Any]:
    img = _load_image(image_path)
    if region:
        img = img.crop((region["x1"], region["y1"], region["x2"], region["y2"]))
    img.thumbnail((180, 180))
    pixels = list(img.getdata())
    if not pixels:
        raise ValueError("Image has no pixels.")

    quantized = [tuple((channel // 16) * 16 for channel in pixel) for pixel in pixels]
    counts = Counter(quantized)
    total = sum(counts.values())
    common = counts.most_common(max(1, n_colors + (1 if ignore_background else 0)))

    colors = []
    for rgb, count in common:
        if ignore_background and len(colors) == 0:
            continue
        rgb_list = list(rgb)
        colors.append(
            {
                "hex": rgb_to_hex(rgb_list),
                "rgb": rgb_list,
                "normalized": rgb_to_normalized(rgb_list),
                "ratio": round(count / total, 4),
            }
        )
        if len(colors) >= n_colors:
            break

    bg_rgb = list(common[0][0])
    state.phase = "extracting_features"
    return {
        "dominant_colors": colors,
        "background_candidate": {
            "hex": rgb_to_hex(bg_rgb),
            "rgb": bg_rgb,
            "normalized": rgb_to_normalized(bg_rgb),
            "confidence": 0.7,
            "source": "extract_palette",
        },
        "image": {
            "path": image_path,
            "width": img.width,
            "height": img.height,
        },
        "phase": "extracting_features",
    }


def detect_colorbar(
    image_path: str,
    state: SciVisState,
    region_hint: dict[str, int] | None = None,
    max_control_points: int = 16,
) -> dict[str, Any]:
    img = _load_image(image_path)
    width, height = img.size
    if region_hint:
        region = region_hint
    else:
        # Simple first-pass heuristic: sample a narrow right-side band.
        region = {
            "x1": max(0, int(width * 0.88)),
            "y1": max(0, int(height * 0.12)),
            "x2": max(1, int(width * 0.94)),
            "y2": max(1, int(height * 0.88)),
        }
    crop = img.crop((region["x1"], region["y1"], region["x2"], region["y2"]))
    if crop.width <= 1 or crop.height <= 1:
        return {"status": "not_found", "confidence": 0.0, "phase": "extracting_features"}

    points = []
    steps = max(2, min(max_control_points, crop.height))
    x = crop.width // 2
    for index in range(steps):
        y = round(index * (crop.height - 1) / (steps - 1))
        rgb = list(crop.getpixel((x, y)))
        points.append(
            {
                "t": round(index / (steps - 1), 4),
                "hex": rgb_to_hex(rgb),
                "rgb": rgb,
                "normalized": rgb_to_normalized(rgb),
            }
        )

    state.phase = "extracting_features"
    return {
        "status": "detected",
        "region": region,
        "orientation": "vertical",
        "control_points": points,
        "confidence": 0.45 if region_hint is None else 0.65,
        "source": "detect_colorbar",
        "phase": "extracting_features",
    }


def normalize_features(
    image_path: str,
    tool_outputs: list[dict[str, Any]],
    state: SciVisState,
    vis_type_hint: str | None = None,
) -> dict[str, Any]:
    image = {"path": image_path}
    background_color: dict[str, Any] = {}
    colormap: dict[str, Any] = {"status": "unknown", "confidence": 0.0}
    labels: list[dict[str, Any]] = []
    warnings: list[str] = []

    for output in tool_outputs:
        if not isinstance(output, dict):
            continue
        if "image" in output:
            image.update(output["image"])
        if "background_candidate" in output:
            bg = output["background_candidate"]
            background_color = {
                "hex": bg.get("hex"),
                "rgb": bg.get("rgb"),
                "normalized": bg.get("normalized"),
                "confidence": bg.get("confidence", 0.0),
                "source": "extract_palette",
            }
        if output.get("status") == "detected" and "control_points" in output:
            colormap = {
                "status": "detected",
                "kind": "continuous",
                "orientation": output.get("orientation", "vertical"),
                "region": output.get("region"),
                "control_points": output.get("control_points", []),
                "confidence": output.get("confidence", 0.0),
                "source": "detect_colorbar",
            }
        if "items" in output:
            labels.extend(output["items"])

    if not background_color:
        warnings.append("No background color was detected.")
    if colormap.get("status") != "detected":
        warnings.append("No colorbar was detected.")

    # 推断可视化类型
    vis_type = "unknown"
    vis_type_source = "agent_inference"
    vis_type_confidence = 0.0

    if vis_type_hint:
        vis_type = vis_type_hint
        vis_type_source = "user_hint"
        vis_type_confidence = 0.7
    elif state.input.user_request:
        request_lower = state.input.user_request.lower()
        for vtype in ["volume", "isosurface", "slice", "streamline", "glyph", "wireframe", "points"]:
            if vtype in request_lower:
                vis_type = vtype
                vis_type_source = "agent_inference"
                vis_type_confidence = 0.5
                break

    features = {
        "image": image,
        "visualization_type": {
            "value": vis_type,
            "confidence": vis_type_confidence,
            "source": vis_type_source,
        },
        "background_color": background_color,
        "colormap": colormap,
        "labels": labels,
        "camera": {
            "status": "unknown",
            "position": None,
            "focal_point": None,
            "view_up": None,
            "confidence": 0.0,
            "note": "Single image camera recovery is not implemented.",
        },
        "warnings": warnings,
    }
    state.phase = "normalizing_features"
    state.features = SciVisFeature(
        image=features["image"],
        visualization_type=features["visualization_type"],
        background_color=features["background_color"],
        colormap=features["colormap"],
        labels=features["labels"],
        camera=features["camera"],
        warnings=features["warnings"],
    )
    return {
        "features": state.features.to_dict(),
        "missing_fields": [],
        "warnings": warnings,
        "phase": "normalizing_features",
    }
