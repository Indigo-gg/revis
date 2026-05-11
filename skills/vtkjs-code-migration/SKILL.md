---
name: vtkjs-code-migration
description: VTK.js code migration plan and replacement rules.
---

# VTK.js Code Migration Guidance

Existing user code should be modified only after a migration plan is approved.

Rules:

- Analyze first, plan second, apply last.
- Each change item needs original text, replacement text, reason, and feature source.
- Use AST-assisted edits when possible.
- Always create a backup before applying changes.
- Always report diff after applying changes.

