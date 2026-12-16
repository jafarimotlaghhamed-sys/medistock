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

D12. Task 07 authorizes Django with a separate development database and a custom user in the first migration. This preserves the CLI schema and enables future account extensions.

D13. Task 08 authorizes D4 and D5 in the existing Django database. Use an atomic ORM service as the stock write interface, IMMEDIATE transactions on SQLite and guarded quantity updates. This preserves the v0.3.0 ledger and issue rules under contention.

D14. Bootstrap an empty rehearsal inventory from a verified synthetic v1 snapshot in one transaction. Preserve original IDs and compare imported rows before recording the digest. The destination can be discarded and rebuilt from the same fixture. Facility membership and role authorization are scheduled for v0.6.0.

D15. Task 09 authorizes an append-only SQLite ledger, protected nullable actor history and operation-specific Django permissions. Triggers cover ordinary SQL and conflict replacement. The trusted rehearsal marks historical rows explicitly. New operational writes recheck the account and permission inside the transaction. This supports attribution while preserving original evidence.

D16. Task 09 requires an explicit business timezone. D6 defaults to the existing Django UTC setting and supports an IANA zone override. The facility-specific production choice requires owner confirmation.

D17. Task 10 authorizes exact per-item sums and startup timezone validation. Keep report ordering, single-query reads, and the UTC default. Register a SQLite aggregate to preserve exact totals and low-stock comparisons without retrying a failed transaction. Windows uses the existing tzdata dependency.

D18. The D7 rehearsal uses online SQLite backup and fresh destination names. This preserves committed WAL transactions and historical data that an older schema cannot represent. Operational activation and publication require owner decisions.
