---
id: "2026-12-25_import-review-scores-loc-loop"
title: "Replace the per-paper loc loop in Import Review Scores"
status: "Completed"
priority: "High"
created: "2026-12-25"
last_updated: "2026-12-25"
category: "bugs"
related_cips: ["0005"]
owner: "Neil D. Lawrence"
dependencies: []
tags:
- backlog
- pandas
- notebooks
---

# Task: Replace the per-paper loc loop in Import Review Scores

## Description

`Import Review Scores.ipynb` computes the span of quality scores with a Python loop that calls `reviews.reviews.loc[paper]` once per paper. On 2026-12-25 that cell timed out after 300 seconds. The table is 5194 reviews of 1811 papers. Timing 200 papers took 24.7 seconds, about 224 seconds extrapolated. The same span from `groupby(level=0).max() - groupby(level=0).min()` took 0.14 seconds and matched the loop on the first 200 papers.

The same notebook still calls `Series.iteritems()`, which pandas 3 removed.

## Acceptance Criteria

- [x] The span cell uses `groupby` rather than a per-paper `.loc` loop
- [x] `iteritems` is replaced with `items` in this notebook
- [x] The notebook runs to completion in the documented kernel
- [x] The histogram values match the previous loop on a sample of papers

## Implementation Notes

```python
quality = reviews.reviews["Quality"]
span = (quality.groupby(level=0).max() - quality.groupby(level=0).min())
```

Reindex if the histogram needs papers in numeric ID order. Search the other notebooks for `iteritems` and similar per-paper `.loc` loops as part of CIP-0005.

## Related

- CIP: 0005
- Notebook: `neurips2014/notebooks/Import Review Scores.ipynb`

## Progress Updates

### 2026-12-25

Task created after the timeout and the groupby timing. CIP-0005 is Proposed.

### 2026-12-25

CIP-0005 accepted. Status set to Ready.

### 2026-12-25

Span cell rewritten with `groupby`. `iteritems` replaced. The notebook ran to completion on the `neurips2014` kernel. First 200 span values matched the old loop. Status set to Completed.
