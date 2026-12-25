---
id: "2026-12-25_neurips-notebook-failures"
title: "Repair or mark archival the NeurIPS notebooks that failed on 2026-12-25"
status: "Completed"
priority: "Medium"
created: "2026-12-25"
last_updated: "2026-12-25"
category: "bugs"
related_cips: ["0005", "0001"]
owner: "Neil D. Lawrence"
dependencies: ["2026-12-25_neurips-notebook-kernel"]
tags:
- backlog
- notebooks
- pandas
---

# Task: Repair or mark archival the NeurIPS notebooks that failed on 2026-12-25

## Description

The 2026-12-25 sample run found failures beyond the slow `.loc` loop:

- `Acceptance Uplift Analysis.ipynb`: `seaborn-pastel` is not a current style; `dowhy` fails to import against current SciPy.
- `Reviewer Calibration.ipynb`: `import GPy` fails.
- `Duplicate Papers.ipynb`: calls `cu.cmt_papers_read`; the class is `CMT_Papers_read`.
- `Spreadsheet Reports.ipynb`: calls `cu.pc_groupings`, `cu.review_report`, `cu.assignment`, `cu.google_doc` and `cu.reviewerdb`.

Other chairing notebooks still use the same lowercase constructors. CIP-0005 asks whether to update those names, add aliases, or mark the notebooks archival.

## Acceptance Criteria

- [x] CIP-0005 records the decision on chairing notebooks (2026-12-25: mechanical rename when that is enough, otherwise mark archival)
- [x] Analysis notebooks that we still expect to run (`Acceptance Uplift Analysis.ipynb`) either execute or have the failing optional cells isolated
- [x] Each sampled chairing notebook is either updated to current names or marked archival in the notebook itself
- [x] A search for remaining `cu.<lowercase>` constructors and `iteritems` is recorded

## Implementation Notes

Prefer updating notebooks to current class names over adding aliases. `GPy` and `dowhy` stay notebook extras. Google Sheets repairs wait on the CIP-0001 sheets credential test.

## Related

- CIP: 0005, 0001

## Progress Updates

### 2026-12-25

Task created from the sample notebook run. CIP-0005 is Proposed.

### 2026-12-25

CIP-0005 accepted with the analysis-first chairing decision. Status set to Ready.

### 2026-12-25

`Acceptance Uplift Analysis.ipynb` uses `seaborn-v0_8-pastel` and runs without `dowhy`. `Duplicate Papers.ipynb` and the other rename-only chairing notebooks now call the current class names. Spreadsheet Reports, Import Meta Reviewer Suggestions, Add Reviewers to Database and Attention Report have archival notes. Remaining lowercase constructors sit only in those archival notebooks, plus module attributes and functions that still exist (`cmt_data_directory`, `extract_stem_words`, `old_CSV_read`). No `iteritems` remains. `Reviewer Calibration.ipynb` still needs `GPy`. Status set to Completed.
