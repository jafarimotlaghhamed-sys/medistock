from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from threading import Barrier
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.db import IntegrityError, connection, connections, transaction
from django.db.models.deletion import ProtectedError
from django.test import TestCase

from .test_support import SnapshotTransactionTestCase
from . import services as stock
from .models import Batch, CatalogItem, Kind, StockMovement


class ServiceTests(TestCase):
    def setUp(self):
        self.actor = get_user_model().objects.create(username="operator", is_superuser=True)
        stock.create_catalog_item("001", "Straße", "Supplies", 3, actor=self.actor)
        self.today = stock.business_date()

    def receive(self, lot="01", days=1, qty=4):
        return stock.receive_new_batch("001", lot, qty, self.today + timedelta(days=days), " delivery ", actor=self.actor)

    def test_catalog(self):
        stock.create_catalog_item("002", "Box", "Packaging", 0, actor=self.actor)
        self.assertEqual(list(stock.list_catalog_items().values_list("pk", flat=True)), ["001", "002"])
        for query in ("STRASSE", "01", "supp"):
            self.assertEqual([item.pk for item in stock.search_catalog_items(query)], ["001"])
        self.assertTrue(stock.update_catalog_item("001", "Carton", "Care", 2, actor=self.actor))
        self.assertEqual(CatalogItem.objects.get(pk="001").name, "Carton")
        self.assertTrue(stock.delete_catalog_item("002", actor=self.actor))
        self.assertFalse(stock.delete_catalog_item("002", actor=self.actor))
        with self.assertRaises(ValueError):
            stock.update_catalog_item("001", " ", "Care", 2, actor=self.actor)

    def test_constraints_and_history(self):
        bid = self.receive()
        with self.assertRaises(IntegrityError):
            self.receive()
        for change in (dict(quantity=0), dict(movement_kind=Kind.DISPOSAL), dict(movement_type="BAD")):
            with self.assertRaises(IntegrityError), transaction.atomic():
                StockMovement.objects.update(**change)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Batch.objects.update(quantity=-1)
        with self.assertRaises(IntegrityError), transaction.atomic(), connection.cursor() as cursor:
            cursor.execute("UPDATE inventory_batch SET quantity=0.5")
        stock.stock_out(bid, 4, "used", actor=self.actor)
        for delete in (lambda: stock.delete_catalog_item("001", actor=self.actor), Batch.objects.all().delete,
                       StockMovement.objects.all().delete):
            with self.assertRaises(ProtectedError), transaction.atomic():
                delete()
        self.assertEqual(stock.movement_history().count(), 2)

    def test_invalid_stock_writes(self):
        bid = self.receive(qty=stock.MAX_QUANTITY)
        for qty in (0, -1, True, 1.5, 2**63, 1):
            with self.assertRaises(ValueError):
                stock.stock_in(bid, qty, "restock", actor=self.actor)
        with self.assertRaises(ValueError):
            stock.stock_out(bid, 1, " ", actor=self.actor)
        self.assertEqual(Batch.objects.get(pk=bid).quantity, stock.MAX_QUANTITY)
        self.assertEqual(stock.movement_history().count(), 1)

    def test_boundaries_alerts_and_ledger(self):
        expired = self.receive("old", -1)
        today = self.receive("today", 0)
        future = self.receive("later", 30, 2)
        stock.stock_in(future, 1, "restock", actor=self.actor)
        for bid in (expired, today):
            with self.assertRaises(ValueError):
                stock.stock_out(bid, 1, "issue", actor=self.actor)
        with self.assertRaises(ValueError):
            stock.dispose_expired_batch(future, 1, "invalid", actor=self.actor)
        with self.assertRaises(ValueError):
            stock.stock_out(future, 4, "short", actor=self.actor)
        stock.dispose_expired_batch(today, 4, " expiry ", actor=self.actor)
        self.assertEqual(list(stock.expiration_alerts().values_list("pk", flat=True)), [expired, future])
        self.assertEqual(list(stock.expiration_alerts(29).values_list("pk", flat=True)), [expired])
        summary = stock.low_stock_alerts().get()
        self.assertEqual((summary.total_stock, summary.available_stock, summary.blocked_stock), (7, 3, 4))
        history = stock.movement_history("001")
        self.assertEqual((history[0].reason, history[0].movement_kind), ("DISPOSAL: expiry", Kind.DISPOSAL))
        self.assertEqual(sum(m.quantity if m.movement_type == "IN" else -m.quantity for m in history), 7)

    def test_fefo_and_insufficient_stock(self):
        late = self.receive(days=4)
        first = self.receive("first", 1, 2)
        second = self.receive("second", 1, 4)
        self.receive("blocked", 0)
        self.assertEqual(stock.stock_out_fefo("001", 7, "issue", actor=self.actor), [(first, 2), (second, 4), (late, 1)])
        with self.assertRaises(ValueError):
            stock.stock_out_fefo("001", 4, "short", actor=self.actor)
        self.assertEqual(stock.inventory_summary().get().available_stock, 3)
        self.assertEqual(stock.movement_history().filter(movement_kind=Kind.ISSUE).count(), 3)

    def test_fefo_crosses_page_boundary_and_captures_one_date(self):
        ids = [self.receive(str(i), qty=1) for i in range(130)]
        with patch.object(stock, "business_date", side_effect=[self.today]):
            allocations = stock.stock_out_fefo("001", 129, "issue", actor=self.actor)
        self.assertEqual(allocations, [(bid, 1) for bid in ids[:129]])
        self.assertEqual(stock.inventory_summary().get().available_stock, 1)
        self.assertEqual(stock.movement_history().filter(movement_kind=Kind.ISSUE).count(), 129)

    def test_ledger_failure_rolls_back_multiple_batches(self):
        self.receive()
        self.receive("02")
        original = stock._movement

        def fail_second(batch_id, qty, reason, kind, actor):
            if qty == 1:
                raise IntegrityError("injected ledger failure")
            original(batch_id, qty, reason, kind, actor)

        with patch.object(stock, "_movement", side_effect=fail_second), self.assertRaises(IntegrityError):
            stock.stock_out_fefo("001", 5, "issue", actor=self.actor)
        self.assertEqual(list(Batch.objects.values_list("quantity", flat=True)), [4, 4])
        self.assertEqual(StockMovement.objects.count(), 2)


class ConcurrentWithdrawalTests(SnapshotTransactionTestCase):
    def setUp(self):
        self.actor = get_user_model().objects.create(username="operator", is_superuser=True)

    def test_competing_withdrawals_persist_only_affordable_allocation(self):
        stock.create_catalog_item("S", "Sample", "Care", 0, actor=self.actor)
        expiry = stock.business_date() + timedelta(days=1)
        stock.receive_new_batch("S", "a", 3, expiry, "receipt", actor=self.actor)
        stock.receive_new_batch("S", "b", 7, expiry, "receipt", actor=self.actor)
        barrier = Barrier(2)

        def withdraw():
            try:
                connection.ensure_connection()
                barrier.wait(timeout=10)
                try:
                    stock.stock_out_fefo("S", 6, "issue", actor=self.actor)
                    return "issued"
                except ValueError as exc:
                    return str(exc)
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(lambda _: withdraw(), range(2)))
        self.assertCountEqual(outcomes, ["issued", "Insufficient valid stock."])
        connection.close()
        self.assertEqual(list(Batch.objects.order_by("pk").values_list("quantity", flat=True)), [0, 4])
        for batch in Batch.objects.all():
            ledger = list(batch.movements.order_by("pk").values_list("movement_type", "quantity"))
            self.assertEqual(ledger, [("IN", batch.quantity + 3), ("OUT", 3)])

    def test_write_lock_timeout_leaves_no_partial_receipt(self):
        stock.create_catalog_item("S", "Sample", "Care", 0, actor=self.actor)

        def try_receipt():
            try:
                with connection.cursor() as cursor:
                    cursor.execute("PRAGMA busy_timeout=25")
                stock.receive_new_batch("S", "a", 3, stock.business_date(), "receipt", actor=self.actor)
            finally:
                connections.close_all()

        with transaction.atomic(), ThreadPoolExecutor(max_workers=1) as pool:
            with self.assertRaises(stock.InventoryBusy):
                pool.submit(try_receipt).result(timeout=10)
        self.assertFalse(Batch.objects.exists())
        self.assertFalse(StockMovement.objects.exists())
        stock.receive_new_batch("S", "a", 3, stock.business_date(), "receipt", actor=self.actor)
        self.assertEqual(Batch.objects.get().quantity, StockMovement.objects.get().quantity)
