from __future__ import annotations

from typing import Any

from scivis_agent.agent.state import SciVisState


def ocr_regions(
    image_path: str,
    state: SciVisState,
    regions: list[dict[str, int]] | None = None,
    language: str = "eng",
) -> dict[str, Any]:
    try:
        from PIL import Image
        import pytesseract
    except ImportError:
        return {
            "items": [],
            "warnings": ["OCR backend is not installed. Install pytesseract and Tesseract binary to enable OCR."],
            "phase": "extracting_features",
        }

    img = Image.open(image_path)
    if not regions:
        regions = [{"x1": 0, "y1": 0, "x2": img.width, "y2": img.height}]

    items = []
    for region in regions:
        crop = img.crop((region["x1"], region["y1"], region["x2"], region["y2"]))
        text = pytesseract.image_to_string(crop, lang=language).strip()
        numbers = []
        for token in text.replace(",", " ").split():
            try:
                numbers.append(float(token))
            except ValueError:
                continue
        if text:
            items.append(
                {
                    "text": text,
                    "numbers": numbers,
                    "region": region,
                    "confidence": 0.5,
                    "source": "ocr_regions",
                }
            )
    state.phase = "extracting_features"
    return {"items": items, "phase": "extracting_features"}
