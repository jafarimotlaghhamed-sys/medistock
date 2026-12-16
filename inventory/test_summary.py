import os
import subprocess
import sys
from datetime import date, timedelta
from unittest.mock import patch

from django.conf import settings
from django.test import SimpleTestCase, TestCase

from . import services
from .models import Batch, CatalogItem


class SummaryBoundaryTests(TestCase):
    day = date(2030, 2, 1)

    def setUp(self):
        clock = patch.object(services, "business_date", return_value=self.day)
        clock.start()
        self.addCleanup(clock.stop)

    def add_item(self, key, available, blocked, minimum):
        item = CatalogItem.objects.create(item_id=key, name=key, category="Fixture", min_stock=minimum)
        batches = [(self.day + timedelta(days=1), q) for q in available] + [(self.day, q) for q in blocked]
        Batch.objects.bulk_create([Batch(item=item, lot_number=str(i), expiration_date=expiry, quantity=q)
                                   for i, (expiry, q) in enumerate(batches)])

    def test_empty_inventory_and_item_without_batches(self):
        self.assertEqual(list(services.inventory_summary()), [])
        self.assertEqual(list(services.low_stock_alerts()), [])
        self.add_item("empty", [], [], 0)
        row = services.low_stock_alerts().get()
        self.assertEqual((row.total_stock, row.available_stock, row.blocked_stock), (0, 0, 0))

    def test_exact_boundaries_and_low_stock_in_one_query_each(self):
        maximum = services.MAX_QUANTITY
        cases = [
            ("below", [maximum - 2, 1], [], maximum - 2),
            ("equal", [maximum - 1, 1], [], maximum),
            ("above", [maximum, 1], [], maximum),
            ("mixed", [maximum], [maximum], maximum),
            ("available", [maximum, maximum], [], maximum),
            ("blocked", [], [maximum, maximum], 0),
            ("both", [maximum, 3], [maximum, 7], maximum),
        ]
        expected = {}
        alerts = {}
        for key, available, blocked, minimum in cases:
            self.add_item(key, available, blocked, minimum)
            expected[key] = (sum(available + blocked), sum(available), sum(blocked))
            if sum(available) <= minimum:
                alerts[key] = expected[key]

        def amounts(rows):
            values = {}
            for row in rows:
                totals = (row.total_stock, row.available_stock, row.blocked_stock)
                self.assertTrue(all(type(value) is int for value in totals))
                self.assertEqual(totals[0], totals[1] + totals[2])
                values[row.pk] = totals
            return values

        with self.assertNumQueries(1):
            self.assertEqual(amounts(services.inventory_summary()), expected)
        with self.assertNumQueries(1):
            self.assertEqual(amounts(services.low_stock_alerts()), alerts)


class TimezoneStartupTests(SimpleTestCase):
    def launch(self, name):
        env = os.environ.copy()
        env["DJANGO_SETTINGS_MODULE"] = "medistock_web.settings"
        if sys.platform == "win32":
            # Exercise the project's pinned tzdata package without a system database.
            env["PYTHONTZPATH"] = ""
        key = "MEDISTOCK_INVENTORY_TIME_ZONE"
        if name is None:
            env.pop(key, None)
        else:
            env[key] = name
        return subprocess.run(
            [sys.executable, "-c", "import django; django.setup(); from django.conf import settings; "
             "print(settings.INVENTORY_TIME_ZONE)"],
            cwd=settings.BASE_DIR, env=env, capture_output=True, text=True, timeout=20,
        )

    def test_missing_and_explicit_configuration(self):
        for name, expected in ((None, "UTC"), ("Asia/Tehran", "Asia/Tehran")):
            with self.subTest(name=name):
                result = self.launch(name)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.strip(), expected)

    def test_invalid_configuration_fails_during_setup(self):
        for name in ("Not/AZone", "", "../UTC"):
            with self.subTest(name=name):
                result = self.launch(name)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("ImproperlyConfigured: INVENTORY_TIME_ZONE", result.stderr)

    def test_missing_timezone_resources(self):
        from zoneinfo import ZoneInfoNotFoundError
        from django.core.exceptions import ImproperlyConfigured
        from .timezones import _resolve_zone

        with patch("inventory.timezones.ZoneInfo", side_effect=ZoneInfoNotFoundError) as zone:
            zone.no_cache.side_effect = ZoneInfoNotFoundError
            with self.assertRaisesRegex(ImproperlyConfigured, "requires IANA timezone data"):
                _resolve_zone("Missing/Resources")
