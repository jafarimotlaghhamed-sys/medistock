# Design decisions

| ID | Decision and consequence |
|---|---|
| D01 | Start with a Python CLI, CSV and synthetic examples for incremental learning. |
| D02 | Use SQLite for persistence and integrity. Retain the version 0 CSV importer. |
| D03 | Store expiration per batch. Break FEFO ties by batch ID. |
| D04 | Keep collaboration instructions and project history in local files for continuity. |
| D05 | Operational reports use batch quantities. Retain legacy columns as migration evidence. |
| D06 | Preserve the existing expiration-day rule. Issue is blocked and disposal is allowed that day. A policy change requires review. |
| D07 | Record classified movements. Positive migrated balances get an opening movement. Historical corrections require evidence. |
| D08 | Reject deletion of items with any batch, including a zero balance. Deactivation is an open design question. |
| D09 | Start the operational CLI only with a compatible version 1 database. Keep migration explicit. |
| D10 | Prepare a checked backup and candidate at fresh paths before activation. |
| D11 | The owner authorized local educational cutover after exclusive access, baseline checks and recovery rehearsal. Preserve the legacy file for recovery. |
