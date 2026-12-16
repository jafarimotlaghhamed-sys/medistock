"""Copy a SQLite database to a fresh path in a private recovery directory."""
import argparse
import os
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic


def copy_snapshot(source, destination, timeout=30):
    source = Path(source).resolve(strict=True)
    destination = Path(destination)
    if destination.resolve().is_relative_to(Path(__file__).resolve().parents[1] / "data"):
        raise ValueError("Choose a private recovery directory outside project data/.")
    if any(os.path.lexists(str(destination) + suffix) for suffix in ("", "-journal", "-wal", "-shm")):
        raise FileExistsError("Destination or SQLite sidecar already exists.")

    deadline = monotonic() + timeout

    def progress(status, remaining, total):
        if status != sqlite3.SQLITE_DONE and monotonic() >= deadline:
            raise TimeoutError("SQLite snapshot exceeded its time limit.")

    with TemporaryDirectory(dir=destination.parent) as temp:
        image = Path(temp) / "snapshot.sqlite3"
        with closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as reader:
            with closing(sqlite3.connect(image)) as writer:
                reader.backup(writer, pages=128, progress=progress, sleep=0.05)
                writer.execute("PRAGMA journal_mode=DELETE")
                if writer.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                    raise ValueError("SQLite integrity check failed.")
                if writer.execute("PRAGMA foreign_key_check").fetchone():
                    raise ValueError("SQLite foreign key check failed.")
        # Publish only a closed, checked image. Atomic link fails if another copy won.
        os.link(image, destination)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    copy_snapshot(args.source, args.destination)
