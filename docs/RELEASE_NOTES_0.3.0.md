# MediStock v0.3.0 release notes

Prepared 2026-12-15. Publication is pending.

Operators can now track several lots per item, each with its own quantity and expiration. Receipts, issues, FEFO allocations and disposals record stock movements atomically. Reports distinguish physical, available and blocked stock. Movement history supports an optional item filter.

## Upgrade from v0.2.0

Schema version 1 is required. Prepare a verified offline copy and keep a recoverable legacy snapshot before activation. Positive legacy balances each receive one opening movement for the LEGACY-UNKNOWN lot. Legacy columns remain available for verification. See the [migration guide](MIGRATION.md).

## Verification and limits

186 automated tests cover catalog, stock, CLI, safe startup, migration, rollback and ledger reconciliation. The local cutover also passed a backup recovery rehearsal. Migration requires offline files and hard-link support. Historical movements with offsetting omissions can require independent records to detect. See the [roadmap](../ROADMAP.md) for proposed work.
