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
