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

D19. In Task 12A/B the owner authorized project-scoped adoption of Markdown skills and the existing documentation workflow. This avoids an agent runtime, hooks or a second memory store. The [harness guide](AGENT_HARNESS.md) records scope and reversal.

D20. Approved by the owner in Task 12C/D on 2026-12-18. Extend the existing project lesson index and private task report with evidence review and explicit owner approval for permanent rules. This preserves project history without a runtime dependency. Evidence-backed candidates remain advisory until approval. See the [learning workflow](AGENT_HARNESS.md#controlled-learning).

Under D20 the owner explicitly approved REV-02 on 2026-12-18 in Task 12F as a verified MediStock review practice. Its evidence, version scope and verification requirements are in the [lesson index](AGENT_HARNESS.md#lesson-index).

D21. Approved by the owner in Task 12C/D on 2026-12-18. Daily development includes task design and implementation, relevant automated tests, security and correctness checks, documentation, learning and a concise handoff. Check critical security and data integrity during development. Reserve the comprehensive independent audit for a dedicated fresh review session before publishing each future version.

Give the reviewer the candidate source and changes. Review architecture, correctness, security and authorization, database integrity and concurrency, performance, maintainability, regression risk, test quality and coverage, localization and RTL, accessibility and UI/UX where applicable, documentation, privacy and release readiness. Record severity, file references, evidence, reproduction where feasible and whether each finding is confirmed or hypothetical. Fix confirmed blockers and repeat the relevant verification on the final candidate before publication. A fresh same-model review provides context independence only. Add a human or different model family when justified. Kilo and Ollama are optional.
