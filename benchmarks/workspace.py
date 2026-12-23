"""Time authenticated GET requests against an isolated, reproducible inventory."""
import os
import platform
import re
import secrets
import sqlite3
import tracemalloc
from contextlib import closing
from datetime import date, timedelta
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter

import django
from django.conf import settings
from django.core.management import call_command
from django.db import connection, connections, transaction
from django.test import Client
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils.translation import override


def measure(client, name, params):
    url = reverse(name)
    assert client.get(url, params).status_code == 200
    timings = []
    counts = set()
    for _ in range(7):
        with CaptureQueriesContext(connection) as capture:
            start = perf_counter()
            response = client.get(url, params)
            timings.append((perf_counter() - start) * 1000)
        assert response.status_code == 200
        counts.add((len(capture), sum(q["sql"].startswith("SELECT") for q in capture)))
    assert len(counts) == 1
    queries, selects = counts.pop()
    print(f"{name} {params} | {median(timings):.2f} ms "
          f"[{min(timings):.2f}, {max(timings):.2f}] | {queries} SQL, {selects} SELECT "
          f"| {len(response.content)} bytes")
    tracemalloc.start()
    try:
        assert client.get(url, params).status_code == 200
        print(f"  separate Python peak {tracemalloc.get_traced_memory()[1] / 1024:.0f} KiB")
    finally:
        tracemalloc.stop()
    return queries



def time_issue(writer, services):
    """Restore the disposable baseline for each independent preview/commit pair."""
    services.create_catalog_item("FEFO", "Synthetic", "Care", 0, actor=writer)
    for i in range(3):
        services.receive_new_batch("FEFO", str(i), 10, date(2035, 1, i + 1), "Sample", actor=writer)
    client = Client(HTTP_HOST="localhost")
    client.force_login(writer)
    url = reverse("issue")
    samples = {"preview": [], "confirm": []}
    with closing(sqlite3.connect(":memory:")) as baseline:
        db = connection.connection
        db.backup(baseline)
        for i in range(8):
            baseline.backup(db)
            data = {"item": "FEFO", "quantity": 23, "reason": "Synthetic"}
            for step in samples:
                with CaptureQueriesContext(connection) as capture:
                    start = perf_counter()
                    response = client.post(url, data)
                    elapsed = (perf_counter() - start) * 1000
                assert response.status_code == 200
                if i:
                    samples[step].append((elapsed, len(capture), len(response.content)))
                if step == "preview":
                    token = re.search(rb'name="ticket" value="([^"]+)"', response.content)[1].decode()
                    data = {"step": "confirm", "ticket": token}
                else:
                    assert b'id="operation-status"' in response.content
            assert services.inventory_summary().get(pk="FEFO").available_stock == 7
        assert not services.reconciliation_errors()
        for step, observations in samples.items():
            times, counts, sizes = zip(*observations)
            print(f"3-lot FEFO {step} | {median(times):.2f} ms [{min(times):.2f}, {max(times):.2f}] "
                  f"| {min(counts)}..{max(counts)} SQL | {median(sizes)} bytes")
        baseline.backup(db)


def calendar_cost():
    from inventory.templatetags.stock_display import day_label, stock_date

    days = [date(2025, 1, 1) + timedelta(days=n) for n in range(365)]
    for code in ("en", "fa", "ar"):
        with override(code):
            for cold in (True, False):
                times = []
                for i in range(8):
                    if cold:
                        day_label.cache_clear()
                    start = perf_counter()
                    for day in days:
                        stock_date({}, day)
                    if i:
                        times.append((perf_counter() - start) * 1_000_000 / len(days))
                print(f"{code} {'cold' if cold else 'warm'} | {median(times):.2f} µs/date")


def run():
    from django.contrib.auth import get_user_model
    from django.contrib.auth.models import Permission
    from inventory import services

    writer = get_user_model().objects.create(username="fixture-writer", is_superuser=True)
    reader = get_user_model().objects.create(username="fixture-reader")
    reader.user_permissions.add(*Permission.objects.filter(
        content_type__app_label="inventory",
        codename__in=("view_catalogitem", "view_batch", "view_stockmovement"),
    ))
    client = Client(HTTP_HOST="localhost")
    client.force_login(reader)
    print(f"Python {platform.python_version()}, Django {django.get_version()}, SQLite {sqlite3.sqlite_version}")
    print("One warm-up, seven timed requests. Read memory measured separately.")
    previous = 0
    for size in (100, 1000, 10000):
        with transaction.atomic():
            for i in range(previous, size):
                item = f"SKU-{i:04}"
                services.create_catalog_item(item, f"Sample {i:04}", "Care", 3, actor=writer)
                expiry = date(2000 if i % 4 == 0 else 2035, 1, 1)
                services.receive_new_batch(item, f"Lot-{i:04}", i + 1, expiry, item, actor=writer)
        previous = size
        print(f"{size} items, lots and receipts. One quarter expired.", flush=True)
        assert not services.reconciliation_errors()
        assert services.low_stock_alerts().count() == size // 4 + 2
        for name in ("home", "inventory_summary", "catalog", "batches", "history"):
            full_page = measure(client, name, {})
            if name in ("catalog", "batches", "history"):
                assert measure(client, name, {"q": "SKU-0001"}) == full_page
                assert measure(client, name, {"page": size // 20}) == full_page
                key = {"catalog": "low", "batches": "blocked", "history": "RECEIPT"}[name]
                measure(client, name, {"filter": key})
        # The temporary issue fixture and login are discarded before growing the dataset.
        with closing(sqlite3.connect(":memory:")) as original:
            connection.connection.backup(original)
            time_issue(writer, services)
            original.backup(connection.connection)
        with connection.cursor() as cursor:
            assert cursor.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
            assert not cursor.execute("PRAGMA foreign_key_check").fetchall()
    calendar_cost()


if __name__ == "__main__":
    os.environ["DJANGO_SETTINGS_MODULE"] = "medistock_web.settings"
    os.environ.setdefault("MEDISTOCK_DJANGO_SECRET_KEY", secrets.token_urlsafe(64))
    with TemporaryDirectory(prefix="medistock-workspace-") as scratch:
        settings.DATABASES["default"]["NAME"] = Path(scratch) / "synthetic.sqlite3"
        django.setup()
        try:
            call_command("migrate", interactive=False, verbosity=0)
            run()
        finally:
            connections.close_all()
