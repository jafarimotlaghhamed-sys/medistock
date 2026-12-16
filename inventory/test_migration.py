from datetime import date

from django.db import IntegrityError, connection, transaction
from django.db.migrations.executor import MigrationExecutor

from .models import StockMovement
from .test_support import SnapshotTransactionTestCase


class LedgerUpgradeTests(SnapshotTransactionTestCase):
    def test_existing_actorless_ledger_survives_upgrade(self):
        old = [("inventory", "0001_initial")]
        executor = MigrationExecutor(connection)
        executor.migrate(old)
        apps = executor.loader.project_state(old).apps
        item = apps.get_model("inventory", "CatalogItem").objects.create(
            item_id="0009", name="Synthetic", category="Test", min_stock=0)
        batch = apps.get_model("inventory", "Batch").objects.create(
            item=item, lot_number="0001", quantity=4, expiration_date=date(2099, 1, 1))
        row = apps.get_model("inventory", "StockMovement").objects.create(
            batch=batch, movement_type="IN", movement_kind="RECEIPT", quantity=4, reason="original")
        MigrationExecutor(connection).migrate([("inventory", "0002_ledger_audit")])
        upgraded = StockMovement.objects.get(pk=row.pk)
        self.assertEqual((upgraded.quantity, upgraded.reason, upgraded.created_at), (4, "original", row.created_at))
        self.assertTrue(upgraded.historical)
        self.assertIsNone(upgraded.recorded_by)
        with self.assertRaises(IntegrityError), transaction.atomic():
            StockMovement.objects.update(reason="changed")
