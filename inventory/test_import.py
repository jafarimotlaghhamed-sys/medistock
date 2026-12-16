import hashlib
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import patch
import sqlite3
import subprocess
import sys
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import connection, connections
from django.test import TestCase

from .test_support import SnapshotTransactionTestCase
from .services import receive_new_batch

from .legacy_import import import_synthetic_fixture
from .models import Batch, CatalogItem, Kind, LegacyImport, StockMovement


# Exercise the actual v0.3.0 schema and migration in its standalone CLI environment.
BUILD_FIXTURE = """
import sys
from pathlib import Path
import database
from medical_item import MedicalItem
database.DB_PATH = Path(sys.argv[1])
database.initialize_database()
database.insert_item(MedicalItem('0007', 'Fixture', 'Care', 5, 1, '2099-12-01'))
database.insert_item(MedicalItem('0008', 'Empty', 'Care', 0, 0, '2099-12-01'))
database.migrate_legacy_batches()
bid = database.receive_new_batch('0007', '0001', 4, '2099-11-01', 'delivery')
database.stock_out(bid, 1, 'use')
"""


class FixtureMixin:
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.source = Path(temp.name) / "fixture.sqlite3"
        subprocess.run([sys.executable, "-c", BUILD_FIXTURE, str(self.source)], cwd=settings.BASE_DIR / "src",
                       check=True, capture_output=True)
        self.execute("UPDATE stock_movements SET created_at='2020-06-01 01:02:03'")

    def execute(self, sql):
        with closing(sqlite3.connect(self.source)) as db, db:
            db.execute(sql)


class LegacyImportTests(FixtureMixin, TestCase):
    def test_import_preserves_ids_and_ledger_without_replaying_openings(self):
        digest = hashlib.sha256(self.source.read_bytes()).hexdigest()
        receipt = import_synthetic_fixture(self.source)
        self.assertEqual(receipt.source_digest, digest)
        self.assertEqual(hashlib.sha256(self.source.read_bytes()).hexdigest(), digest)
        self.assertEqual(list(Batch.objects.order_by("pk").values_list("pk", "item_id", "lot_number", "quantity")),
                         [(1, "0007", "LEGACY-UNKNOWN", 5), (2, "0008", "LEGACY-UNKNOWN", 0),
                          (3, "0007", "0001", 3)])
        rows = list(StockMovement.objects.order_by("pk"))
        self.assertEqual([(m.pk, m.batch_id, m.movement_kind) for m in rows],
                         [(1, 1, Kind.OPENING), (2, 3, Kind.RECEIPT), (3, 3, Kind.ISSUE)])
        self.assertEqual((rows[-1].reason, rows[-1].created_at), ("use", datetime(2020, 6, 1, 1, 2, 3, tzinfo=UTC)))
        with self.assertRaises(ValueError):
            import_synthetic_fixture(self.source)
        self.assertEqual(StockMovement.objects.count(), 3)

    def test_corrupt_balance_rejected(self):
        self.execute("UPDATE batches SET quantity=7 WHERE batch_id=1")
        with self.assertRaisesRegex(ValueError, "Ledger mismatch"):
            import_synthetic_fixture(self.source)
        self.assertFalse(CatalogItem.objects.exists())

    def test_import_failure_after_batch_copy_rolls_back(self):
        self.execute("UPDATE stock_movements SET created_at='' WHERE movement_id=3")
        with self.assertRaisesRegex(ValueError, "timestamp"):
            import_synthetic_fixture(self.source)
        for model in (CatalogItem, Batch, StockMovement, LegacyImport):
            self.assertFalse(model.objects.exists())

    def test_rehearsal_command(self):
        result = subprocess.run([sys.executable, "-m", "inventory.rehearse", str(self.source)],
                                cwd=settings.BASE_DIR, capture_output=True, text=True, check=True)
        self.assertIn("Verified 2 items, 3 batches, 3 movements", result.stdout)
        self.assertIn(hashlib.sha256(self.source.read_bytes()).hexdigest(), result.stdout)
        self.assertFalse(LegacyImport.objects.exists())

    def test_empty_source_and_second_source(self):
        other = self.source.with_suffix(".other")
        other.write_bytes(self.source.read_bytes())
        for table in ("stock_movements", "batches", "items"):
            self.execute(f"DELETE FROM {table}")
        import_synthetic_fixture(self.source)
        self.assertFalse(CatalogItem.objects.exists())
        for rejected in (other, self.source):
            with self.assertRaisesRegex(ValueError, "fresh"):
                import_synthetic_fixture(rejected)
        self.assertEqual(LegacyImport.objects.count(), 1)

    def test_nonempty_destination(self):
        CatalogItem.objects.create(item_id="before", name="Test", category="Test", min_stock=0)
        with self.assertRaisesRegex(ValueError, "fresh"):
            import_synthetic_fixture(self.source)
        self.assertEqual(CatalogItem.objects.get().pk, "before")
        self.assertFalse(LegacyImport.objects.exists())

    def test_sidecars_and_path_guards(self):
        for suffix in ("-wal", "-shm", "-journal"):
            sidecar = Path(str(self.source) + suffix)
            sidecar.touch()
            with self.assertRaisesRegex(ValueError, "sidecars"):
                import_synthetic_fixture(self.source)
            sidecar.unlink()
        with patch.dict(connection.settings_dict, NAME=self.source):
            with self.assertRaisesRegex(ValueError, "isolated"):
                import_synthetic_fixture(self.source)
        with patch.dict(connection.settings_dict, NAME=settings.DEV_DATABASE):
            with self.assertRaisesRegex(ValueError, "isolated"):
                import_synthetic_fixture(self.source)
        with self.settings(BASE_DIR=self.source.parent):
            protected = self.source.parent / "data"
            protected.mkdir()
            fixture = protected / "synthetic.db"
            fixture.write_bytes(self.source.read_bytes())
            with self.assertRaisesRegex(ValueError, "isolated"):
                import_synthetic_fixture(fixture)

    def test_preserve_unknown_direction_and_continue_ids(self):
        self.execute("UPDATE stock_movements SET movement_kind='UNCLASSIFIED' WHERE movement_id IN (2,3)")
        import_synthetic_fixture(self.source)
        self.assertEqual(list(StockMovement.objects.filter(movement_kind=Kind.UNCLASSIFIED).order_by("id")
                              .values_list("movement_type", flat=True)), ["IN", "OUT"])
        self.assertFalse(StockMovement.objects.exclude(historical=True, recorded_by=None).exists())
        user = get_user_model().objects.create(username="fixture", is_superuser=True)
        bid = receive_new_batch("0007", "new", 1, "2035-01-01", "receipt", actor=user)
        self.assertGreater(bid, 3)
        self.assertGreater(StockMovement.objects.get(batch_id=bid).pk, 3)

    def test_blank_legacy_text_rejected(self):
        for table, field in (("batches", "lot_number"), ("stock_movements", "reason")):
            before = self.source.read_bytes()
            self.execute(f"UPDATE {table} SET {field}=' ' WHERE rowid=3")
            with self.assertRaises(ValueError):
                import_synthetic_fixture(self.source)
            self.assertFalse(LegacyImport.objects.exists())
            self.source.write_bytes(before)


class ConcurrentImportTests(FixtureMixin, SnapshotTransactionTestCase):
    def test_one_complete_import(self):
        gate = Barrier(2)

        def attempt():
            try:
                gate.wait(timeout=10)
                try:
                    import_synthetic_fixture(self.source)
                except ValueError as exc:
                    return str(exc)
                return "imported"
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _: attempt(), range(2)))
        self.assertCountEqual(results, ["imported", "A fresh inventory destination is required."])
        self.assertEqual((LegacyImport.objects.count(), StockMovement.objects.count()), (1, 3))
        for batch in Batch.objects.all():
            self.assertEqual(batch.quantity, sum(m.quantity if m.movement_type == "IN" else -m.quantity
                                                 for m in batch.movements.all()))
