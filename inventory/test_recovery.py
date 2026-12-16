import sqlite3
from contextlib import closing

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.db import connection

from . import services
from .legacy_import import import_synthetic_fixture
from .snapshot import copy_snapshot
from .test_import import FixtureMixin
from .test_support import SnapshotTransactionTestCase


class RecoveryTests(FixtureMixin, SnapshotTransactionTestCase):
    def test_round_trip_with_live_wal_writer(self):
        self.execute("UPDATE stock_movements SET movement_kind='UNCLASSIFIED' WHERE movement_id=3")
        import_synthetic_fixture(self.source)
        actor = get_user_model().objects.create_user("operator", password="synthetic-example")
        group = Group.objects.create(name="Receivers")
        group.permissions.add(Permission.objects.get(codename="receive_stock"))
        actor.groups.add(group)
        actor.user_permissions.add(Permission.objects.get(codename="view_catalogitem"))
        db = connection.connection
        self.assertEqual(db.execute("PRAGMA journal_mode=WAL").fetchone(), ("wal",))
        services.stock_in(3, 10, "synthetic receipt", actor=actor)
        self.assertEqual(services.reconciliation_errors(), [])
        expected = list(db.iterdump())
        folder = self.source.parent
        saved, restored = folder / "backup.db", folder / "restored.db"
        db.execute("BEGIN IMMEDIATE")
        try:
            db.execute("UPDATE inventory_batch SET quantity=0")
            copy_snapshot(connection.settings_dict["NAME"], saved)
        finally:
            db.rollback()
        copy_snapshot(saved, restored)
        with closing(sqlite3.connect(restored)) as recovered:
            self.assertEqual(list(recovered.iterdump()), expected)
            for sql in ("UPDATE inventory_stockmovement SET reason='edit'",
                        "DELETE FROM inventory_stockmovement",
                        "INSERT OR REPLACE INTO inventory_stockmovement SELECT * FROM inventory_stockmovement"):
                with self.assertRaisesRegex(sqlite3.IntegrityError, "Movement"):
                    recovered.execute(sql)
                recovered.rollback()
            # Run the real ORM reconciliation against these restored pages.
            recovered.backup(db)
        self.assertEqual(services.reconciliation_errors(), [])
        self.assertTrue(get_user_model().objects.get(pk=actor.pk).has_perm("inventory.receive_stock"))

    def test_collision_and_invalid_source(self):
        folder = self.source.parent
        target = folder / "recovery.db"
        target.write_bytes(b"existing")
        with self.assertRaises(FileExistsError):
            copy_snapshot(self.source, target)
        self.assertEqual(target.read_bytes(), b"existing")
        with self.assertRaises(sqlite3.DatabaseError):
            copy_snapshot(target, folder / "fresh.db")
        self.assertFalse((folder / "fresh.db").exists())
