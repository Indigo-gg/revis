from __future__ import annotations

from pathlib import Path

from PIL import Image

from scivis_agent.agent.control_plane import initialize_state
from scivis_agent.agent.state import UserInput
from scivis_agent.tools.image import detect_colorbar, extract_palette, normalize_features
from scivis_agent.tools.templates import generate_from_template, match_template


ROOT = Path(__file__).resolve().parents[1]


def test_image_tools_extract_and_normalize(tmp_path: Path) -> None:
    image_path = tmp_path / "ref.png"
    img = Image.new("RGB", (20, 20), (20, 20, 30))
    for y in range(20):
        for x in range(17, 20):
            img.putpixel((x, y), (y * 10, 0, 255 - y * 10))
    img.save(image_path)

    state = initialize_state(UserInput("extract", reference_image=str(image_path)))
    palette = extract_palette(str(image_path), state)
    colorbar = detect_colorbar(str(image_path), state, region_hint={"x1": 17, "y1": 0, "x2": 20, "y2": 20})
    normalized = normalize_features(str(image_path), [palette, colorbar], state)

    assert palette["background_candidate"]["hex"]
    assert colorbar["status"] == "detected"
    assert normalized["features"]["colormap"]["control_points"]
    assert state.features is not None


def test_template_generation_writes_vite_starter(tmp_path: Path) -> None:
    from scivis_agent.schemas.feature import SciVisFeature

    state = initialize_state(UserInput("generate", data_file="thermal.vti"))
    # 预设 features，让 match_template 可以正常执行
    state.features = SciVisFeature(
        image={},
        visualization_type={"value": "volume_rendering", "confidence": 0.8, "source": "test"},
        background_color={},
        colormap={},
        labels=[],
        camera={},
        warnings=[],
    )
    match = match_template("volume_rendering", "vti", state)
    assert match["candidates"][0]["template"] == "volume_rendering"

    result = generate_from_template(
        "volume_rendering",
        {"data_file_path": "thermal.vti", "background_color": [0.1, 0.1, 0.1]},
        state,
        output_dir=str(tmp_path),
    )
    assert result.ok
    assert (tmp_path / "volume_rendering" / "package.json").exists()
    assert (tmp_path / "volume_rendering" / "src" / "main.js").exists()
