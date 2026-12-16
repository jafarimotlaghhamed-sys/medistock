"""Run python -m benchmarks.inventory from the repository root with the web environment."""
import gc
import os
import platform
from statistics import median
import sqlite3
import subprocess
import sys
import tracemalloc
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

import django
from django.conf import settings
from django.core.management import call_command
from django.db import connection, connections


def sample(operation):
    queries = 0

    def count(execute, sql, params, many, context):
        nonlocal queries
        queries += 1
        return execute(sql, params, many, context)

    gc.collect()
    tracemalloc.start()
    start = perf_counter()
    try:
        with connection.execute_wrapper(count):
            result = operation()
        end = perf_counter()
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    return (end - start) * 1000, queries, peak / 1024**2, result


def measure(label, operation, reset=None):
    samples = []
    for index in range(6):
        if reset:
            reset()
        elapsed, queries, peak, result = sample(operation)
        if index:
            samples.append((elapsed, queries, peak))
    times, counts, peaks = zip(*samples)
    print(f"{label}: {median(times):.1f} ms [{min(times):.1f}, {max(times):.1f}], "
          f"{min(counts)}..{max(counts)} SQL, {median(peaks):.2f} MiB Python peak")
    return result


def build_fixture(path):
    subprocess.run([sys.executable, "-c",
                    "import sys,database; from pathlib import Path; database.DB_PATH=Path(sys.argv[1]); "
                    "database.initialize_database(); database.migrate_legacy_batches()", str(path)],
                   cwd=settings.BASE_DIR / "src", check=True, capture_output=True)
    with closing(sqlite3.connect(path)) as db, db:
        count = 4000
        db.executemany("INSERT INTO items VALUES (?, ?, 'Care', 0, 0, '')",
                       [(str(i), "Straße" if i == 0 else f"Item {i}") for i in range(count)])
        db.executemany("INSERT INTO batches(item_id,lot_number,quantity,expiration_date) VALUES ('0',?,1,?)",
                       [(str(i), "2099-12-01" if i % 2 else "2000-01-01") for i in range(count)])
        db.executemany("INSERT INTO stock_movements(batch_id,movement_type,movement_kind,quantity,reason) "
                       "VALUES (?,'IN','RECEIPT',1,'fixture')", [(i+1,) for i in range(count)])


def run(directory):
    from django.contrib.auth import get_user_model
    from inventory import services
    from inventory.legacy_import import import_synthetic_fixture

    path = directory / "fixture.db"
    build_fixture(path)
    print(f"4000 items, 4000 batches, 4000 movements, {path.stat().st_size} source bytes")
    print(f"{platform.platform()}, Python {platform.python_version()}, Django {django.get_version()}, "
          f"SQLite {sqlite3.sqlite_version}. One warm-up, five measured runs. Median [min, max].")
    with closing(sqlite3.connect(":memory:")) as baseline:
        db = connection.connection
        db.backup(baseline)
        measure("import and reconcile", lambda: import_synthetic_fixture(path), lambda: baseline.backup(db))
        user = get_user_model().objects.create(username="benchmark", is_superuser=True)
        db.backup(baseline)
        for label, amount in (("one-batch FEFO", 1), ("two-page FEFO", 129)):
            result = measure(label, lambda: services.stock_out_fefo("0", amount, "sample", actor=user),
                             lambda: baseline.backup(db))
            assert len(result) == amount
        baseline.backup(db)
    def original_search():
        return [item for item in services.list_catalog_items()
                if any("strasse" in field.casefold() for field in (item.pk, item.name, item.category))]

    reference = measure("full-model search reference", original_search)
    result = measure("casefold search", lambda: services.search_catalog_items("STRASSE"))
    assert result == reference and len(result) == 1
    from inventory.models import Batch
    eligible = Batch.objects.filter(item_id="0", expiration_date__gt=services.business_date(),
                                    quantity__gt=0).order_by("expiration_date", "pk")
    measure("all FEFO candidates", lambda: list(eligible.values_list("pk", "quantity")))
    measure("first FEFO page", lambda: list(eligible.values_list("expiration_date", "pk", "quantity")[:128]))
    from unittest.mock import patch
    from django.db.models import Sum
    with patch.object(services, "StockSum", Sum):
        measure("native SUM reference", lambda: list(services.inventory_summary()))
    for label, query in (("summary", services.inventory_summary), ("low stock", services.low_stock_alerts),
                         ("expiration", services.expiration_alerts)):
        measure(label, lambda: list(query()))
    errors = measure("ledger reconciliation", services.reconciliation_errors)
    assert not errors
    for lot in ("large-a", "large-b"):
        services.receive_new_batch("0", lot, services.MAX_QUANTITY, "2099-12-01", "fixture", actor=user)
    rows = measure("overflow summary", lambda: list(services.inventory_summary()))
    assert next(row.total_stock for row in rows if row.pk == "0") == 4000 + 2 * services.MAX_QUANTITY


if __name__ == "__main__":
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "medistock_web.settings")
    with TemporaryDirectory(prefix="medistock-benchmark-") as temp:
        directory = Path(temp)
        settings.DATABASES["default"]["NAME"] = directory / "destination.sqlite3"
        django.setup()
        try:
            call_command("migrate", interactive=False, verbosity=0)
            run(directory)
        finally:
            connections.close_all()
