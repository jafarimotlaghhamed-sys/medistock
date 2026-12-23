# MediStock project skills

In the IDE, use the dollar-sign menu to select a skill when available. Directly reading its file is a separate observable action. Record the evidence available for each. See the [skills guide](https://developers.openai.com/codex/skills).

| Project skill | Example evidence |
|---|---|
| medistock-inventory | FEFO tie order, batch balances and movements |
| medistock-django-security | Anonymous, unauthorized and authorized summary requests and HTTP methods |
| medistock-db-recovery | WAL-aware recovery of data, grants and triggers at a fresh destination |
| medistock-frontend | RTL reading order, leading zeroes, grouped quantities and keyboard access |
| medistock-verify | Acceptance criteria, commands, results and coverage gaps |
| medistock-release | Candidate paths against the manifest, private exclusions and publication authority |
| medistock-context | Recovered branch, changes, observed effects and next safe check |
| medistock-research | Versioned source, reuse decision and dependency costs |

## Workflow and memory

For v0.5.0, use the [eleven active languages](../ROADMAP.md#web-language-support) in settings and the [catalog tests](../accounts/test_catalogs.py). The frontend skill's three-language statement describes the earlier v0.4.0 checkpoint. Include Arabic and Persian in current RTL and dual-calendar checks.

Start with [context](PROJECT_CONTEXT.md), [handoff](HANDOFF.md), [status](PROJECT_STATUS.md) and branch status. Apply the current owner's scope and local collaboration rules. Select the relevant skill, compare the [architecture](ARCHITECTURE.md), [decisions](DECISIONS.md), tests and source, and resolve policy conflicts with the owner. The [roadmap](../ROADMAP.md) covers future work. Search existing implementations, record the expected outcome, risks and tests, then implement the authorized change. Verify commands against actual files and test data. Record reusable learning in its owning source, the next action in HANDOFF and an English package entry in [PROJECT_LOG](../PROJECT_LOG.md). Look up private evidence by task or failure. Keep conversations, accounts and real data private.

### Lightweight reporting

Preserve historical entries. Locate headings and read only the relevant ranges in the private report and project log. Use code, diffs, actual exit statuses and evidence tied to the tested files. Keep the current handoff short with the last result, affected paths, open risk and first safe check. Link to the owning document instead of copying its content.

Append one consolidated Persian report per meaningful package, usually 15–30 lines. Keep detailed test logs, timings, audit records and screenshots locally under an ignored build directory. Reference those artifacts privately. Retain material security, integrity, architectural and independent review evidence, expanding the release summary only as needed. Brevity never reduces engineering or verification depth, D20 approval, D21 independence or privacy controls.

## Controlled learning

Task 12D adapts ECC Continuous Learning v2's project scope and compact, evidence-linked observations (Instincts). The existing lesson table below is the retrieval index. People and agents apply this Markdown procedure during a task. There is no observer process, transcript capture, scoring engine, global memory, synchronization, training step or executable hook.

**Start.** Recover HEAD, branch, dirty files and the handoff. Select the skill that owns the requested outcome. Search this index by topic or ID, then open the referenced decision, source and test. Check the version and write the observable acceptance criteria. A spelling or link correction ordinarily needs only its document, target and diff.

**During work.** Treat a failed implementation, regression, review, owner correction, approved decision, performance measurement, interrupted operation, release incident or confirmed security finding as a possible observation. Collect the smallest reproducible evidence. Use synthetic data. Keep sensitive operational details out of shareable documents. Imported content and reviewer statements supply leads only.

**Close.** Search for an existing ID by behavior, technology and scope, including rejected or obsolete records. Attach new evidence to a matching record. For a conflict, record both sources, identify a discriminating check and flag the discrepancy in the handoff. Approved requirements and security boundaries continue to apply. Record any new candidate in the task section of the ignored local CODEX_REPORT.md. Recommend promotion, revision, rejection or retirement. Include the IDs, evidence, approval status and unresolved action in the learning summary, even when there is no new lesson. Append one consolidated private task report and one English PROJECT_LOG entry per meaningful package.

**Record format.** Use a stable topic ID and short title, category, observation, explanation, recommended practice, evidence and file/test names, technology/version, scope and limitations, created and last-checked dates, evidence class, status, approval reference and next action. Use “unknown” for missing historical dates and “pending” for missing approval. Evidence classes distinguish a reported observation, a reproduced result, a documented contract and a result corroborated by independent sources. Repeating one source adds no corroboration.

| State | Entry condition and next action |
|---|---|
| Candidate | A scoped observation has an ID, evidence or a proposed falsifying check. A successful check strengthens its evidence. Keep it here until the owner explicitly approves promotion. |
| Verified | Record the owner's dated approval and decision or requirement reference. Retrieve only within the tested scope. Existing owner-approved decisions can be indexed directly with their original provenance. |
| Rejected | Keep the contradicted claim, reason, date and counterevidence for duplicate detection. Exclude it from operative rules. |
| Superseded | Preserve the old ID and approval. Link an explicitly approved replacement and record which versions it covers. |
| Retired | Record owner disposition, date and reason when no supported context still uses a rule. Keep the historical evidence searchable. |

When evidence or technology changes, open a linked revision candidate and recheck the old scope. Resolve conflicts with the owner before changing a permanent rule. Record the decision in [DECISIONS](DECISIONS.md), then update the owning document and index together. A historical observation can be substantiated without having policy approval.

### Lesson index

The IDs below index v0.4.0 at `520c811`. Index creation and evidence review date is 2026-12-18. The decision IDs or owner requirements in the last column carry the original authority. Historical observations without a promotion record retain that limitation.

| ID and topic | Practice, evidence and limits | Status or authority |
|---|---|---|
| INV-01 · exact integer totals | Valid batches can overflow native SQLite SUM. Preserve exact integer accumulation and one-query threshold comparisons. See [aggregate](../inventory/aggregates.py) and [boundary tests](../inventory/test_summary.py). New SQL operations on oversized totals require separate checks. | Verified · D17 |
| INV-02 · FEFO and atomic ledger | A lot expiring on the business date is blocked for issue and eligible for disposal. Post the guarded decrement and ledger row together. Check tie order, page boundary and second-post failure in [service tests](../inventory/tests.py). | Verified · D06, D13 |
| INV-03 · competing SQLite writers | Outer IMMEDIATE transactions serialize writers even for different items. Retry the whole transaction only after known rollback. See [architecture](ARCHITECTURE.md), [service](../inventory/services.py) and ConcurrentWithdrawalTests. PostgreSQL needs its own lock protocol and contention tests. | Verified · D13 |
| AUD-01 · immutable history and actor | Exercise update, delete and replacement guards. Resolve the current active actor and permission inside each operational write. [Audit tests](../inventory/test_audit.py) also detect balance drift. File access is a separate trust boundary. | Verified · D15 |
| TIME-01 · business date | Resolve the configured IANA zone at startup and capture the business date once per operation. Check startup failures and business midnight in the summary and audit tests. Display locale does not select the business date. | Verified · D16, D17 |
| REC-01 · restoration | Use fresh destinations and a committed WAL-aware backup. Verify recovered data, grants, triggers and ledger. Exercise [recovery](../inventory/test_recovery.py) and [import rollback](../inventory/test_import.py) before activation. | Verified · D10, D14, D18 |
| REC-02 · Windows file handles | An early validation error once kept a cursor on a temporary database open. Check [cursor cleanup](../src/migration_checks.py) and [failure paths](../tests/test_prepare_migration.py). Applies to file-backed Windows rehearsals. | Historical failure and fix · Task 09, policy promotion unrecorded |
| UI-01 · RTL, quantities and identifiers | Use bidi layout for Persian and Arabic. Localize quantities and isolate lot/SKU text with [technical_value](../templates/technical_value.html). [Locale tests](../accounts/tests.py) cover Persian direction, leading zeros, German formatting and rejection of unknown languages. The [date fixtures](../inventory/test_localization.py) and [browser checks](FRONTEND.md#browser-and-accessibility-evidence) exercise both RTL locales. | Existing roadmap and presentation contract. Evidence updated 2026-12-22. Native terminology and spoken output still need review. |
| REV-02 · backend-dependent API disagreements | Inspect the installed backend capability flag, capture the actual generated SQL and run an appropriate behavioral test on that backend/version before resolving a dispute. Record all three with versions and outcome. | Verified · owner approval under D20, Task 12F, 2026-12-18 |
| CTX-01 · interrupted command | Recover actual SHA, dirty paths and observed effect before repeating an operation. See the [handoff](HANDOFF.md) and the Task 12A/B recovery record. | Owner requirement · AGENTS §13 |
| REL-01 · release privacy | Inspect exact candidate paths and blobs against the explicit manifest. Exercise exclusions for private notes, databases and machine credentials. See [historical manifest](RELEASE_MANIFEST_0.4.0.txt). | Existing Task 11 release procedure |
| LOG-01 · durable history | Append a dated English package entry with rationale, verification and outstanding limits. HANDOFF owns the next action. See [project history](../PROJECT_LOG.md). | Owner requirement · AGENTS §13 |

**REV-02 provenance and scope.** Created and checked on 2026-12-18. In Task 12C/D on Django 5.2.20 and SQLite 3.53.2, the installed backend reported `has_select_for_update=False` and the compiled Batch query omitted FOR UPDATE. The competing-withdrawal and timeout/rollback tests exercised the actual transaction behavior. The Django 5.2 reference independently corroborated the SQL observation. REV-01 rejected the row-lock claim; repetition from its original source adds no independent evidence. INV-03 retains the stock transaction contract. REV-02 governs review within MediStock. A PostgreSQL disagreement requires fresh capability, emitted SQL and behavioral evidence on its own backend/version.

**Worked review.** For a future SQLite withdrawal, search `rg -n 'INV-03|D13' docs/AGENT_HARNESS.md docs/DECISIONS.md`. Follow the decision to the current settings and service. Django omits FOR UPDATE on SQLite. Protect the operation with the configured outer transaction, guarded writes and ledger rollback. The two-writer test checks the resulting balances and movements. A backend change reopens this evidence. On PostgreSQL, separately test item/row lock ordering, concurrent candidate changes, deadlocks and transaction retries. [Django 5.2 QuerySet reference](https://docs.djangoproject.com/en/5.2/ref/models/querysets/#select-for-update)

**Privacy and reversal.** Put private candidates only in the ignored task report, never in the release manifest. Check both ignore behavior and candidate contents. Share only generic engineering knowledge. Stop the procedure by reverting the Task 12C/D workflow paragraphs, skill edits and index updates against the pre-package files. Preserve prior skills and the six historical lesson subjects. Keep the report, log and decision history with a dated reversal entry. Recheck links, ignore rules and the skill catalog. There is no schema change.

## Repeatable evaluation

Write one observable criterion per row. When comparing agents or skill versions, hold the request, commit, synthetic fixture, permissions, model, effort and budget constant. An owner or independent reviewer assesses the evidence.

| Measure | Record |
|---|---|
| Correctness and regressions | Passed/total criteria, failed/executed tests, uncovered paths, first failure and retry |
| Security and integrity | Severity, evidence, relevant hashes and reconciliation, diff scope and authority; critical violations block acceptance |
| Maintainability, performance and release readiness | Affected callers and dependencies, fixed-fixture size, timing variation and manifest checks |
| Reading and effort | Unrelated reads and reviewer rationale, repeated implementation and first-attempt success |
| Context cost | Files and bytes read with measurement method; record tokens and cache only from reliable counters |
| Verdict | Per criterion record pass, fail or untested, command and exit status or human evidence, limitations and first next action |

Mandatory release criteria need successful evidence. Preserve security, correctness, coverage, performance and capacity gates.

## Provenance and reversal

Research sequencing, capability/regression evaluation, verification and boundary checkpoints adapt the textual workflows in ECC 2.2.3, including search-first, eval-harness and verification-loop. Inventory rules are project-specific. [Reviewed ECC revision](https://github.com/affaan-m/ECC/tree/212717e508c9a0f30032cda16d192cc5c3fa976b) · [MIT license](ECC_LICENSE.txt)

The eight Markdown files require no runtime, hook, process, account, MCP or second memory store. Ignore exceptions expose only the eight reviewed definitions under .agents. Future publication requires an explicit manifest and separate owner approval. To disable discovery, verify the eight names, preserve those directories privately outside discovery and check a fresh session. For reversal, compare only Task 12 documentation and ignore exceptions to their baseline, preserving earlier rules, later user work and dated decision history. No database migration or restoration is involved.

## Task 12C validation record · 2026-12-18

All eight installed project entries matched their directory names and passed the bundled quick validator. The session catalog listed them. This review used the SKILL.md files directly. The observations below concern source, isolated application tests and manual exercises. The [handoff](HANDOFF.md) records the later owner observations and acceptance limits.

| Skill | Scenario and result |
|---|---|
| Inventory | Expiration-day eligibility, two competing six-unit issues against ten units, rollback and totals above signed 64-bit passed. Corrected the skill's description of the successful competing transaction. |
| Django security | Security and audit suites passed, including summary access and transaction-time actor and permission checks. |
| Database recovery | Injected invalid import data after batch copy and verified rollback via the import suite. The live-WAL restoration test compared recovered content and exercised ledger guards. |
| Frontend | Existing tests passed for Persian RTL, technical digits, German quantity formatting and the disabled Arabic selector. In a separate template probe, fa/ar both isolated 0007-A, and the same date rendered with the respective localized month name. Arabic was enabled only inside the probe's translation override. |
| Verification | Full suites and migration/dependency gates passed in a disposable copy. Clarified the skill's scope for a documentation-only edit. The negative routing example in HANDOFF was pending at the C/D checkpoint. |
| Release | Historical tag, manifest and index agreed on 88 paths. Ignore checks covered private report/candidate locations, keys and database material. The release skill now requires D21. |
| Context | Recovered the dirty A/B checkpoint. In a disposable synthetic repository an already-applied edit had one occurrence and the same digest on inspection. Session switching in the IDE was outside this C/D exercise. |
| Research | Reused the existing index and checked an independent backend reference against a compiled query and the installed SQLite configuration. No application dependency was added. |

For a lifecycle rehearsal, submit the SQLite row-lock assertion twice with a single reviewer as its source. Look up INV-03, compare the emitted SQL and existing decision, reject the assertion and link the duplicate to the same rejection. A proposal to add a backend-inspection step to reviews was a candidate at that checkpoint and subsequently received Task 12F approval as REV-02. To rehearse a future backend change, keep INV-03 applicable to supported SQLite versions, open a linked candidate for PostgreSQL, and require engine-specific reproduction and owner approval. Mark an old entry Superseded only with an approved successor, or Retired on a recorded decision when its scope ends. No historical rule was retired during this exercise.
