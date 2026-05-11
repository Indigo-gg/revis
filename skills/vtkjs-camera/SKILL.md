---
name: vtkjs-camera
description: Camera parameter limits when estimating from a reference screenshot.
---

# VTK.js Camera Guidance

A single screenshot usually cannot uniquely determine camera position, distance, focal point, and view-up.

Use:

- `status: "unknown"` when no robust clue exists
- `status: "estimated"` for rough orientation only
- low confidence unless camera metadata or code is available

