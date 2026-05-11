---
name: scivis-feature-schema
description: SciVisFeature fields, confidence rules, and source attribution.
---

# SciVisFeature Schema Guidance

Use `SciVisFeature` as the stable contract between extraction and migration.

Rules:

- Every visual estimate must include `confidence`.
- Every extracted field must include `source`.
- Unknown values should be `null` or `"unknown"`.
- Camera values from a single image should usually be `estimated` or `unknown`.
- Color fields should include hex, RGB, and normalized RGB when possible.

