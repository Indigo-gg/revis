---
name: vtkjs-colormap
description: VTK.js color transfer function and colormap migration guidance.
---

# VTK.js Colormap Guidance

Prefer explicit control points when a reference image colorbar was sampled.

Rules:

- Keep first versions small: 8 to 16 control points are enough for generated starters.
- Preserve the original sampled colors in an artifact if more samples are needed.
- Use normalized RGB values for VTK.js transfer functions.
- If OCR range is uncertain, generate code with a clear default range and warning.

