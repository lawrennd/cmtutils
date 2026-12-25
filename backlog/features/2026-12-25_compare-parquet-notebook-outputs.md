---
id: "2026-12-25_compare-parquet-notebook-outputs"
title: "Compare analysis notebook figures with the pickle-based run"
status: "Completed"
priority: "Medium"
created: "2026-12-25"
last_updated: "2026-12-25"
category: "features"
related_cips: ["0004", "0005"]
owner: "Neil D. Lawrence"
dependencies: []
tags:
- backlog
- parquet
- notebooks
---

# Task: Compare analysis notebook figures with the pickle-based run

## Description

CIP-0004 converted the store and re-ran the Semantic Scholar notebooks without errors. It still requires a check that counts and figures match the earlier pickle-based run. The 2024-12-12 SVG files in `neurips2014/notebooks/neurips/` are the available reference for that date.

## Acceptance Criteria

- [x] Decision, citation and review counts in the re-run notebooks match the loader shapes
- [x] The 2024-12-12 citation figures are compared with the existing SVG files, allowing for the nested-year float change recorded in CIP-0004
- [x] Any material difference is written into CIP-0004

## Implementation Notes

This check can share the CIP-0005 re-run once a working kernel exists. The 2026-12-25 run already wrote those SVGs under `/tmp`; they were not compared with the December 2024 files.

## Related

- CIP: 0004, 0005

## Progress Updates

### 2026-12-25

Task created. The notebooks run; the comparison has not been done.

### 2026-12-25

Loaders: decisions 1781 × 22, semantic ids 1774 × 10, citations 2024-12-12 1120 × 23, raw responses 1120, reviews 8079 × 21, Papers 1773 × 20. The re-run 2024-12-12 figures match the reference SVGs on labels, point counts and correlations. Point positions differ because the notebook jitters each point with Laplacian noise. No material Parquet conversion difference was found. Status set to Completed.
