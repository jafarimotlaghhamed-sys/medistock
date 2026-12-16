# MediStock migration and recovery

## Prepare an offline copy

1. Close all database clients. Use a trusted, independent SQLite copy in a private rehearsal directory. Stop if a WAL, SHM or journal file exists. Have the database owner resolve it before copying. Never delete sidecars to bypass this check.
2. Keep the original and existing backups offline. Choose fresh backup and output names in existing directories on filesystems supporting hard links. Allow space for both files. Run from the repository root with the project environment active.

```powershell
python src/prepare_migration.py rehearsal/legacy.db --backup rehearsal/before.db --output rehearsal/ready.db
Get-FileHash rehearsal/legacy.db,rehearsal/before.db -Algorithm SHA256
```

3. Require exit code 0, identical SHA-256 values and the expected counts. Save the hash separately. Version 0 requires an items table and no existing batches or movements. Each item gets one legacy lot. Only positive quantities produce an opening movement. The tool checks identifiers, metadata, quantities, expiration dates, foreign keys, integrity, version 1 and every batch ledger before and after commit. A version 1 source is checked without replaying openings. Use new paths for every run.
4. Test a disposable copy of the output. The normal CLI uses `data/medistock.db` in its own project directory. Use an isolated project copy for manual testing. Never replace the live file during rehearsal. Check an issue, its movement, totals and alerts after reopening.

## Stop and recover

On any error, leave the source untouched. Retain the error and any backup. Quarantine any output from a failed run. Investigate missing history, unknown movement kinds or conflicting batches against independent records. Never invent transactions or edit the version to force success.

To rehearse recovery, verify the backup against the saved hash, copy it to a new offline filename, verify the copy's hash and repeat preparation with fresh destinations. Compare counts and balances with the first run. If a working database has received new writes, preserve it and its sidecars for reconciliation before considering restoration. Restoring an older snapshot alone loses later changes. Record hashes and obtain authorization for each database activation or recovery.

## Start an empty educational checkout

From a fresh project directory, confirm data/medistock.db is absent. Create an empty version 0 source at a fresh name, then prepare its version 1 output. Run these PowerShell commands from that directory.

```powershell
python -c "import sys; from pathlib import Path; sys.path.insert(0,'src'); import database; p=Path('data/empty-source.db'); p.touch(exist_ok=False); database.DB_PATH=p; database.initialize_database()"
python src/prepare_migration.py data/empty-source.db --backup data/empty-backup.db --output data/medistock.db
python src/main.py
```

## Activate a verified local copy

Stop writers and verify exclusive filesystem access and absence of SQLite sidecars. Match the source digest to the backup and compare every item with the candidate. Rebuild a second candidate from a restored backup and verify the same inventory. Keep the original under a fresh recovery name. Hold the operating-system guard against readers and writers through same-volume atomic replacement. Reopen the operational database, inspect summary, alerts and history, reconcile each batch, and confirm the digest after read-only checks. Record recovery paths and digests privately.

## Django rehearsal for an offline synthetic v0.3.0 fixture

Use a synthetic version 1 file created by the CLI in a temporary directory outside data/. Close its writers and check for sidecars. With the web environment active and the development secret set, run `python -m inventory.rehearse PATH_TO_SYNTHETIC_FIXTURE`. The command migrates a fresh temporary Django database, reports counts and a source SHA-256, closes connections and discards the destination. Run `python manage.py test inventory.test_import` to build and exercise a fixture end to end.

The importer reads the offline bytes into an in-memory SQLite snapshot, verifies schema version, integrity, foreign keys, running ledger balances and opening evidence, and requires an empty destination inventory. It copies original keys, lots, timestamps, reasons and movements with their original directions. SQLite CURRENT_TIMESTAMP values are UTC. It compares all destination rows to the verified source projection and records the digest inside the same transaction. An import receipt also protects an empty import from replay. The Django rehearsal retains an explicit UNCLASSIFIED kind with its original IN or OUT direction when the ledger and opening evidence reconcile. The CLI preparation workflow retains its strict classification check. Inconsistent balances, blank reasons or lots, and invalid timestamps require investigation against independent evidence. Source size must fit memory. Operational migration requires separate authorization and recovery planning.

The tested short-text synthetic envelope was a 569,344-byte offline fixture with 4,000 items, batches and movements each. Import and full reconciliation took 1.225 seconds, including about 1.095 seconds from acquisition attempt of the destination transaction through return. The measured Python peak was 3.69 MiB. Snapshot bytes, SQLite native memory, validation maps, journals and the destination file add resource costs. Use a disposable destination outside data/, reserve memory and disk headroom, and benchmark larger counts or longer text independently before expanding the envelope. Source and destination hard-link aliases are rejected. The copy stage inserts and compares groups of 256 rows in one atomic destination transaction. Empty sources also receive a receipt.

## Django SQLite snapshot and recovery

Use a private recovery directory with restricted OS permissions and hard-link support. Treat the snapshot as sensitive account and inventory data. Choose fresh paths for both steps. Run from the project root, substituting your authorized source and an existing recovery directory.

```powershell
python -m inventory.snapshot PATH_TO_SOURCE PRIVATE_DIR/before.sqlite3
Get-FileHash PRIVATE_DIR/before.sqlite3 -Algorithm SHA256
python -m inventory.snapshot PRIVATE_DIR/before.sqlite3 PRIVATE_DIR/restored.sqlite3
python manage.py test inventory.test_recovery inventory.test_migration
```

Record the digest independently and check it before recovery. The online backup API reads a committed snapshot through SQLite, including WAL content. Keep SQLite and its journal files together. Copying the main file with active clients can lose committed transactions. A busy or slow copy has a 30-second progress deadline. The tool checks integrity and foreign keys, closes a private temporary file and links the finished image to a fresh destination outside project data/. Use exclusive control of the recovery directory throughout. Investigate failures and retry with a fresh name.

For verification, open the recovered image in an isolated checkout with matching code. For a fresh checkout with no Django database, copy the closed restored image exclusively to its unused development path. Run `python manage.py migrate --check` and the ledger health check below before permitting writes. Compare catalog metadata, ledger entries, actors, timestamps, import receipts, migration records and permission grants with the trusted snapshot inventory. The synthetic recovery test compares the full schema and data dump and exercises UPDATE, DELETE and REPLACE on the recovered ledger. Retain the old file and all later writes for investigation before any separately authorized activation.

```powershell
python manage.py shell -c "from inventory.services import reconciliation_errors; errors = reconciliation_errors(); print('Mismatched batch IDs', errors); raise SystemExit(bool(errors))"
```

A nonzero exit indicates a mismatch or a failed check. Reconciliation checks running balances and final quantities. It cannot authenticate a fabricated but balanced history. Protect the database, sidecars and backups with OS access controls. Verify backup digests and restrict schema-changing access.

Automatic schema downgrade after importing historical UNCLASSIFIED movements is unsupported. The earlier schema cannot represent those rows or D6 actor attribution. Restore a verified pre-upgrade backup into an isolated location and account for subsequent writes. Keep historical movements and their original classification intact.
