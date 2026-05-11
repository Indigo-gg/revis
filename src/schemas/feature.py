from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


def rgb_to_hex(rgb: list[int] | tuple[int, int, int]) -> str:
    r, g, b = [max(0, min(255, int(v))) for v in rgb]
    return f"#{r:02x}{g:02x}{b:02x}"


def rgb_to_normalized(rgb: list[int] | tuple[int, int, int]) -> list[float]:
    return [round(max(0, min(255, int(v))) / 255, 4) for v in rgb]


@dataclass
class SciVisFeature:
    image: dict[str, Any] = field(default_factory=dict)
    visualization_type: dict[str, Any] = field(default_factory=dict)
    background_color: dict[str, Any] = field(default_factory=dict)
    colormap: dict[str, Any] = field(default_factory=dict)
    labels: list[dict[str, Any]] = field(default_factory=list)
    camera: dict[str, Any] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "image": self.image,
            "visualization_type": self.visualization_type,
            "background_color": self.background_color,
            "colormap": self.colormap,
            "labels": self.labels,
            "camera": self.camera,
            "warnings": self.warnings,
        }

    @classmethod
    def empty(cls, image_path: str = "") -> "SciVisFeature":
        return cls(
            image={"path": image_path},
            visualization_type={
                "value": "unknown",
                "confidence": 0.0,
                "source": "system",
            },
            camera={
                "status": "unknown",
                "position": None,
                "focal_point": None,
                "view_up": None,
                "confidence": 0.0,
                "note": "Camera parameters were not estimated.",
            },
        )
