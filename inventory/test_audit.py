from datetime import UTC, date, datetime
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser, Permission
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, connection, transaction
from django.db.models.deletion import ProtectedError
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from . import services as stock
from .models import Batch, CatalogItem, Kind, StockMovement


class AuditTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.actor = get_user_model().objects.create(username="receiver")
        cls.actor.user_permissions.add(Permission.objects.get(codename="receive_stock"))
        cls.item = CatalogItem.objects.create(item_id="0001", name="Fixture", category="Test", min_stock=0)

    def receive(self):
        return stock.receive_new_batch(self.item.pk, " lot ", 2, date(2099, 1, 1), " arrival ", actor=self.actor)

    def test_permission_and_identity_checked_against_current_database(self):
        for actor in (None, AnonymousUser(), get_user_model()(pk=self.actor.pk)):
            with self.assertRaises(PermissionDenied):
                stock.receive_new_batch(self.item.pk, "a", 1, date.today(), "receipt", actor=actor)
        bid = self.receive()
        for operation, args in [(stock.stock_out, (bid, 1, "x")), (stock.stock_out_fefo, ("0001", 1, "x")),
                                (stock.dispose_expired_batch, (bid, 1, "x")),
                                (stock.delete_catalog_item, ("0001",)),
                                (stock.update_catalog_item, ("0001", "x", "y", 1)),
                                (stock.create_catalog_item, ("x", "x", "y", 1))]:
            with self.assertRaises(PermissionDenied):
                operation(*args, actor=self.actor)
        self.actor.user_permissions.clear()
        with self.assertRaises(PermissionDenied):
            stock.stock_in(bid, 1, "again", actor=self.actor)
        get_user_model().objects.update(is_active=False, is_superuser=True)
        with self.assertRaises(PermissionDenied):
            stock.stock_in(bid, 1, "again", actor=self.actor)
        movement = StockMovement.objects.get()
        self.assertEqual((movement.recorded_by, movement.reason, movement.historical), (self.actor, "arrival", False))
        self.assertEqual(Batch.objects.get().lot_number, "lot")
        with self.assertRaises(ProtectedError):
            self.actor.delete()

    def test_immutable_sql_and_bulk_paths(self):
        self.receive()
        movement = StockMovement.objects.get()
        movement.reason = "replacement"
        for mutate in (lambda: movement.save(update_fields=["reason"]),
                       lambda: StockMovement.objects.bulk_update([movement], ["reason"]),
                       lambda: StockMovement.objects.bulk_create([movement], update_conflicts=True,
                                                                 unique_fields=["id"], update_fields=["reason"])):
            with self.assertRaises(IntegrityError), transaction.atomic():
                mutate()
        for sql in ("UPDATE inventory_stockmovement SET reason='replacement'",
                    "DELETE FROM inventory_stockmovement",
                    "INSERT OR REPLACE INTO inventory_stockmovement SELECT * FROM inventory_stockmovement"):
            with self.assertRaises(IntegrityError), transaction.atomic(), connection.cursor() as cursor:
                cursor.execute(sql)
        self.assertEqual(StockMovement.objects.get().reason, "arrival")
        self.assertEqual(Batch.objects.get().quantity, StockMovement.objects.get().quantity)

    def test_operational_kind_and_actor_constraints(self):
        bid = self.receive()
        self.assertEqual(Kind.OPENING.direction, "IN")
        with self.assertRaises(ValueError):
            _ = Kind.UNCLASSIFIED.direction
        for kind in (Kind.UNCLASSIFIED, Kind.OPENING, "other"):
            with self.assertRaises(ValueError):
                stock._movement(bid, 1, "reason", kind, self.actor)
        with self.assertRaises(IntegrityError), transaction.atomic():
            StockMovement.objects.create(batch_id=bid, quantity=1, movement_kind=Kind.RECEIPT,
                                         movement_type="IN", reason="missing actor")

    def test_insert_constraints_survive_ledger_guards(self):
        bid = self.receive()
        for change in (dict(quantity=0), dict(movement_kind=Kind.DISPOSAL),
                       dict(movement_kind=Kind.OPENING), dict(movement_type="BAD")):
            fields = dict(batch_id=bid, quantity=1, recorded_by=self.actor, reason="test",
                          movement_type="IN", movement_kind=Kind.RECEIPT)
            fields.update(change)
            with self.assertRaises(IntegrityError), transaction.atomic():
                StockMovement.objects.create(**fields)

    def test_reconciliation_detects_direct_batch_edit(self):
        bid = self.receive()
        with self.assertNumQueries(1):
            self.assertEqual(stock.reconciliation_errors(), [])
        Batch.objects.filter(pk=bid).update(quantity=1)
        self.assertEqual(stock.reconciliation_errors(), [bid])
        self.assertEqual(StockMovement.objects.get().quantity, 2)

    @override_settings(INVENTORY_TIME_ZONE="Asia/Tehran")
    def test_business_midnight_independent_of_active_presentation_timezone(self):
        self.actor.user_permissions.add(Permission.objects.get(codename="issue_stock"),
                                        Permission.objects.get(codename="dispose_stock"))
        bid = stock.receive_new_batch("0001", "a", 2, date(2030, 1, 2), "arrival", actor=self.actor)
        with timezone.override("America/New_York"):
            with patch("django.utils.timezone.now", return_value=datetime(2030, 1, 1, 20, 29, 59, tzinfo=UTC)):
                self.assertEqual(stock.business_date(), date(2030, 1, 1))
                self.assertEqual(stock.stock_out_fefo("0001", 1, "issue", actor=self.actor), [(bid, 1)])
            with patch("django.utils.timezone.now", return_value=datetime(2030, 1, 1, 20, 30, tzinfo=UTC)):
                self.assertEqual(stock.business_date(), date(2030, 1, 2))
                self.assertEqual(stock.low_stock_alerts().get().blocked_stock, 1)
                with self.assertRaises(ValueError):
                    stock.stock_out(bid, 1, "late", actor=self.actor)
                stock.dispose_expired_batch(bid, 1, "expiry", actor=self.actor)
        self.assertEqual(Batch.objects.get().quantity, 0)
        with self.assertRaises(ValueError):
            stock.expiration_alerts(10**100)

    def test_catalog_and_receipt_input_boundaries(self):
        self.actor.user_permissions.add(Permission.objects.get(codename="add_catalogitem"))
        for args in ((" ", "n", "c", 1), ("k", " ", "c", 1), ("k", "n", " ", 1),
                     ("k", "n", "c", True), ("k", "n", "c", 2**63)):
            with self.assertRaises(ValueError):
                stock.create_catalog_item(*args, actor=self.actor)
        with self.assertRaises(stock.InventoryConflict):
            stock.create_catalog_item("0001", "x", "x", 0, actor=self.actor)
        for lot, reason in ((" ", "x"), ("lot", "\t")):
            with self.assertRaises(ValueError):
                stock.receive_new_batch("0001", lot, 1, date.today(), reason, actor=self.actor)
        self.assertFalse(Batch.objects.exists())

    def test_localized_read_only_summary(self):
        path = reverse("inventory_summary")
        self.assertRedirects(self.client.get(path), reverse("login") + "?next=" + path)
        self.client.force_login(self.actor)
        self.assertEqual(self.client.get(path).status_code, 403)
        self.actor.user_permissions.add(Permission.objects.get(codename="view_catalogitem"))
        self.receive()
        for lang, direction, title in (("en", "ltr", "Inventory summary"), ("de", "ltr", "Bestandsübersicht"),
                                       ("fa", "rtl", "خلاصهٔ موجودی")):
            self.client.post(reverse("set_language"), {"language": lang, "next": path})
            page = self.client.get(path)
            self.assertContains(page, f'<html lang="{lang}" dir="{direction}">')
            self.assertContains(page, f'<h1 id="summary-title">{title}</h1>')
            self.assertContains(page, 'role="region" aria-labelledby="summary-title" tabindex="0"')
            self.assertContains(page, '<bdi dir="ltr" class="technical">0001</bdi>')
            self.assertContains(page, "<td>۲</td>" if lang == "fa" else "<td>2</td>", count=2)
        self.assertEqual(self.client.post(path).status_code, 405)
        with self.assertNumQueries(1):
            self.assertEqual([(i.pk, i.total_stock) for i in stock.inventory_summary()], [("0001", 2)])
        stock.receive_new_batch(self.item.pk, "0002", 1200, date(2000, 1, 1), "blocked", actor=self.actor)
        for language, total, blocked in (("de", "1.202", "1.200"), ("en", "1,202", "1,200"),
                                         ("fa", "۱٬۲۰۲", "۱٬۲۰۰"), ("ar", "١٬٢٠٢", "١٬٢٠٠")):
            self.client.post(reverse("set_language"), {"language": language, "next": path})
            page = self.client.get(path)
            available = {"fa": "۲", "ar": "٢"}.get(language, "2")
            self.assertContains(page, f"<td>{total}</td><td>{available}</td><td>{blocked}</td>")
        stock.receive_new_batch(self.item.pk, "large", stock.MAX_QUANTITY, date(2099, 1, 1),
                                "synthetic receipt", actor=self.actor)
        self.client.post(reverse("set_language"), {"language": "en", "next": path})
        page = self.client.get(path)
        self.assertContains(page, "<td>9,223,372,036,854,777,009</td>"
                                  "<td>9,223,372,036,854,775,809</td><td>1,200</td>")
        self.actor.user_permissions.clear()
        self.assertEqual(self.client.get(path).status_code, 403)
        self.client.post(reverse("logout"))
        self.assertRedirects(self.client.get(path), reverse("login") + "?next=" + path)
