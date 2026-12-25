---
id: "2026-12-25_neurips-notebook-kernel"
title: "Provide a working Jupyter kernel for the NeurIPS notebooks"
status: "Completed"
priority: "High"
created: "2026-12-25"
last_updated: "2026-12-25"
category: "infrastructure"
related_cips: ["0005", "0002"]
owner: "Neil D. Lawrence"
dependencies: ["2026-12-25_finish-uv-packaging"]
tags:
- backlog
- jupyter
- neurips2014
---

# Task: Provide a working Jupyter kernel for the NeurIPS notebooks

> CIP-0005 was accepted on 2026-12-25. Start this after the packaging task so the kernel can install from the new metadata. Create a named kernel; do not replace the leftover `/tmp/smoke2` `python3` kernel.

## Description

The default Jupyter `python3` kernel runs `/tmp/smoke2`, which cannot import `cmtutils`. A documented Python 3.11 or 3.12 environment with local or released `cmtutils`, `pyarrow`, `plotly`, `kaleido` and `mlai` is needed before the analysis notebooks can be opened and run.

## Acceptance Criteria

- [x] A named kernel imports `cmtutils` and loads the 2024-12-12 citation Parquet
- [x] The `neurips2014` README says how to create or select that kernel
- [x] The named kernel is documented; the leftover `/tmp/smoke2` `python3` kernel is left in place

## Implementation Notes

Depends on CIP-0002 for a normal install. Notebook extras stay out of `cmtutils` itself.

## Related

- CIP: 0005, 0002

## Progress Updates

### 2026-12-25

Task created. CIP-0005 is Proposed, so this stays Proposed until that CIP is accepted.

### 2026-12-25

CIP-0005 accepted. Status set to Ready.

### 2026-12-25

Named kernel `neurips2014` created from `neurips2014/.venv`. Loaders, including 2024-12-12 citations, succeed. README documents the kernel. The leftover `python3` kernel still points at `/tmp/smoke2`. Status set to Completed.
