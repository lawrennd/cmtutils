---
id: "2026-12-25_finish-uv-packaging"
title: "Finish the interrupted uv packaging cutover"
status: "Completed"
priority: "High"
created: "2026-12-25"
last_updated: "2026-12-25"
category: "infrastructure"
related_cips: ["0002", "0001", "0004"]
owner: "Neil D. Lawrence"
dependencies: []
tags:
- backlog
- packaging
- uv
- pyarrow
---

# Task: Finish the interrupted uv packaging cutover

## Description

CIP-0002 started on 2026-12-19 in `~/lawrennd/cmtutils-cip0002` and stopped after `uv sync`. `main` still has Poetry metadata and `setup.py`, both listing `googoal` and omitting `pyarrow`. Until this lands, `%pip install cmtutils` pulls `googoal`, and Parquet reads fail unless `pyarrow` is installed by hand.

## Acceptance Criteria

- [x] `pyproject.toml` is PEP 621 with hatchling, declares `pyarrow`, and does not list `googoal`
- [x] `setup.py` is removed
- [x] `uv.lock` is committed
- [x] `uv sync`, `uv run pytest`, `uv build` and a wheel install in a fresh venv succeed
- [x] README describes `pip install cmtutils` and the contributor `uv` path

## Implementation Notes

Resume from the existing worktree rather than rewriting the draft. CIP-0002's proposed dependency list omitted `pyarrow`; the worktree already added it. CIP-0001's 0.1.3 release should be the first build from this packaging.

## Related

- CIP: 0002, 0001, 0004

## Progress Updates

### 2026-12-25

Task created from the 2026-12-25 verification. Worktree `cip0002-uv-packaging` still has the uncommitted packaging draft.

### 2026-12-25

Delivery started. Resume the existing worktree. Local commits only; no push or PyPI.

### 2026-12-25

Packaging merged to local `main`. Tests, build and wheel import passed. Version remains 0.1.2. Status set to Completed.
