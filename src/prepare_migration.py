"""Prepare a verified, independent MediStock database from an offline snapshot."""
import argparse
from contextlib import closing
import hashlib
import os
from pathlib import Path
import shutil
import sqlite3
from tempfile import TemporaryDirectory

from database import migrate_connection
from migration_checks import catalog_snapshot, check_integrity, verify_inventory


def digest(path):
    checksum = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            checksum.update(chunk)
    return checksum.hexdigest()


def require_offline(path):
    for suffix in ("-wal", "-shm", "-journal"):
        if os.path.lexists(str(path) + suffix):
            raise ValueError(f"SQLite sidecar found for {path}. Close all clients and investigate.")


def read_only(path):
    return sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True)


def prepare(source, backup, output):
    source, backup, output = (Path(p).absolute() for p in (source, backup, output))
    if not source.is_file() or source.is_symlink():
        raise ValueError("Provide an existing offline database file.")
    if len({p.resolve() for p in (source, backup, output)}) != 3:
        raise ValueError("Source, backup and output must be distinct.")
    for path in (source, backup, output):
        require_offline(path)
    for path in (backup, output):
        if path.name.lower().endswith(("-wal", "-shm", "-journal")):
            raise ValueError("A destination cannot be a SQLite sidecar.")
        if os.path.lexists(path) or not path.parent.is_dir():
            raise ValueError(f"Use a new filename in an existing directory: {path}")

    # Stage beside each destination. Hard links publish complete files without replacement.
    checksum = digest(source)
    with TemporaryDirectory(dir=backup.parent) as folder:
        snapshot = Path(folder) / "snapshot.db"
        shutil.copyfile(source, snapshot)
        require_offline(source)
        if digest(snapshot) != checksum or digest(source) != checksum:
            raise ValueError("Source changed or backup verification failed.")
        with closing(read_only(snapshot)) as db:
            check_integrity(db)
            version = db.execute("PRAGMA user_version").fetchone()[0]
        os.link(snapshot, backup)

    with closing(read_only(backup)) as db:
        original = catalog_snapshot(db) if version == 0 else None

    with TemporaryDirectory(dir=output.parent) as folder:
        candidate = Path(folder) / "candidate.db"
        shutil.copyfile(backup, candidate)
        if digest(candidate) != checksum:
            raise ValueError("Working copy differs from verified backup.")
        with closing(sqlite3.connect(candidate)) as db:
            db.execute("PRAGMA foreign_keys = ON")
            migrated = migrate_connection(db)
        require_offline(candidate)
        with closing(read_only(candidate)) as db:
            counts = verify_inventory(db, original)
        require_offline(source)
        if digest(source) != checksum or digest(backup) != checksum:
            raise ValueError("Source or backup changed during migration.")
        require_offline(output)
        os.link(candidate, output)
    return checksum, migrated, counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--backup", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    try:
        checksum, migrated, (items, batches, openings) = prepare(
            args.source, args.backup, args.output
        )
    except (OSError, sqlite3.Error, ValueError) as error:
        parser.exit(1, f"Preparation failed: {error}\nKeep the source and any backup for review.\n")
    print(f"Backup SHA-256: {checksum}")
    print(f"Verified version 1. Migrated: {migrated}. Items: {items}. "
          f"Batches: {batches}. Opening balances: {openings}.")
    print("Integrity, foreign keys and batch ledger verified.")


if __name__ == "__main__":
    main()
