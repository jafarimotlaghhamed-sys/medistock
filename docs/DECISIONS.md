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

تکمیل دامنهٔ D21 با تصویب مالک در Task 12H، ۲۰۲۶-۱۲-۱۹. نخستین ممیزی رسمی مستقل پیش از انتشار برای نسخهٔ کاربردی v0.5.0 انجام می‌شود و برای هر نسخهٔ کاربردی بعدی ادامه دارد. مالک بستهٔ ابزار توسعهٔ Task 12 را با شواهد موجود پذیرفت و آن را از ممیزی مستقل جداگانه معاف کرد. همهٔ الزامات جاری D21، از جمله آزمون‌های مرتبط، بررسی صحت و امنیت، حفظ حریم خصوصی و حفاظت از داده‌ها، در طول توسعه برقرارند.

Give the reviewer the candidate source and changes. Review architecture, correctness, security and authorization, database integrity and concurrency, performance, maintainability, regression risk, test quality and coverage, localization and RTL, accessibility and UI/UX where applicable, documentation, privacy and release readiness. Record severity, file references, evidence, reproduction where feasible and whether each finding is confirmed or hypothetical. Fix confirmed blockers and repeat the relevant verification on the final candidate before publication. A fresh same-model review provides context independence only. Add a human or different model family when justified. Kilo and Ollama are optional.

D22. On 2026-12-19 the owner approved the Emerald Nexus identity and the scope of Package 1, delegating UI implementation details. The implementation uses Django templates, forms, staticfiles and native browser controls to keep one rendering path for authentication, permissions and localization. A separate URLconf with the dummy database backend isolates the preview. The [capability matrix](FRONTEND.md) records the remaining integration decisions for owner review.


D23. On 2026-12-19 the owner authorized routine, reversible engineering within each expressly approved MediStock task. The local project instructions enumerate permitted operations and separate owner decisions. This removes repeated conversational confirmations while preserving host enforcement, protected data, the D20 promotion decision and the D21 independent pre-release audit.

D24. The owner authorized Package 2 on 2026-12-20 and its recovery on 2026-12-21. Within that scope the implementation uses cumulative read grants, 20-row registers and ten-minute single-use confirmations in the existing Django database session table. The separate row lets the SQLite stock transaction consume the ticket atomically without a schema migration or dependence on a later save of the login session. The [operational contract](ARCHITECTURE.md#package-2-operational-reads-and-confirmation) records scope and unknown-outcome handling. This is an implementation choice under D23. Package acceptance remains with the owner.

D25. On 2026-12-22 the owner designated the unified Package 3 instruction as the acceptance baseline for 14F, 14G and the design and dual-calendar addendum. Under D23 the implementation uses bounded, cross-checked calendar facts and explicit server-side parsing. Separate display preferences preserve Gregorian persistence and D16. The [calendar reference checks](FRONTEND.md#calendar-scope-and-reference-checks) explain the ranges, discrepancies and Gregorian fallback. No runtime package or schema change was needed. To withdraw local input, retain the Gregorian control and remove the two additional choices. Already normalized expiries require no data conversion. The owner authorized Package 4 preparation. Acceptance, independent D21 review and publication remain separate decisions.

D26. On 2026-12-23 the owner approved [lightweight reporting](AGENT_HARNESS.md#lightweight-reporting) and the corresponding context skill update. Selective retrieval and links to private evidence reduce repetition while preserving historical entries, verification depth, D20 approval and independent D21 review. The previous [handoff](HANDOFF_HISTORY.md) is archived intact.
