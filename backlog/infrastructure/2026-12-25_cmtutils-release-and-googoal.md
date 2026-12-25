---
id: "2026-12-25_cmtutils-release-and-googoal"
title: "Release cmtutils 0.1.3 and archive googoal"
status: "Proposed"
priority: "Medium"
created: "2026-12-25"
last_updated: "2026-12-25"
category: "infrastructure"
related_cips: ["0001", "0002"]
owner: "Neil D. Lawrence"
dependencies: ["2026-12-25_finish-uv-packaging"]
tags:
- backlog
- release
- googoal
---

# Task: Release cmtutils 0.1.3 and archive googoal

## Description

CIP-0001's code changes are on `main`, but PyPI still serves 0.1.2, which depends on `googoal`. The Sheets path has not been tested against a real spreadsheet. `googoal` is still unarchived.

## Acceptance Criteria

- [ ] Sheets read/write tested with gspread-pandas credentials, or the test deferred with a note
- [ ] 0.1.3 built and published from the CIP-0002 packaging
- [ ] `googoal` repository archived, after checking the remaining references named in CIP-0001

## Implementation Notes

Do not release until CIP-0002 has removed `googoal` from the metadata. `lynguine/requirements.txt` and `conference/Measuring Impact of Papers Using Semantic Scholar.ipynb` still mention `googoal`.

## Related

- CIP: 0001, 0002

## Progress Updates

### 2026-12-25

Task created. Blocked on the packaging cutover.

### 2026-12-25

CIP-0002 packaging is on local `main`. This release task stays Proposed: Sheets credentials, 0.1.3 and the `googoal` archive are still open, and this delivery does not publish.
