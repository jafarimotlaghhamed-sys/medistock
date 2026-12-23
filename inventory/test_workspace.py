from datetime import timedelta
from threading import Barrier, Thread
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.contrib.sessions.models import Session
from django.db import IntegrityError, connections
from django.test import Client, TestCase
from django.urls import reverse

from . import services as stock
from .models import Batch, CatalogItem, StockMovement
from .operations import OPERATIONS, ticket_key
from .test_support import SnapshotTransactionTestCase


class OperationalPagesTests(TestCase):
    def setUp(self):
        self.actor = get_user_model().objects.create(username="operator", is_superuser=True)
        self.client.force_login(self.actor)
        self.day = stock.business_date()
        self.item = "0001/A"
        stock.create_catalog_item(self.item, "Gauze", "Synthetic", 2, actor=self.actor)

    def receive(self, lot, days, qty):
        return stock.receive_new_batch(
            self.item, lot, qty, self.day + timedelta(days=days), "Fixture", actor=self.actor
        )

    def preview(self, op, **data):
        response = self.client.post(reverse(op), data)
        self.assertEqual(response.status_code, 200)
        self.assertIn("ticket", response.context)
        return response.context["ticket"]

    def confirm(self, op, ticket, **extra):
        return self.client.post(reverse(op), dict(ticket=ticket, step="confirm", **extra))

    def test_receipt_existing_new_replay_and_capacity(self):
        key = self.preview(
            "receive_new",
            item=self.item,
            lot="0007-X",
            expiry=self.day.isoformat(),
            quantity=2,
            reason="Opening",
        )
        self.assertFalse(Batch.objects.exists())
        self.assertContains(self.confirm("receive_new", key), "Operation recorded.")
        batch = Batch.objects.get()
        self.assertEqual(self.confirm("receive_new", key).status_code, 409)
        key = self.preview("receive", batch=batch.pk, quantity=3, reason="Second")
        posted = self.confirm("receive", key, quantity=999)
        self.assertContains(posted, "0007-X")
        self.assertEqual(posted.context["facts"][-1][1]["value"], 5)
        batch.refresh_from_db()
        self.assertEqual(batch.quantity, 5)
        self.assertEqual(
            self.client.post(
                reverse("receive"), dict(batch=batch.pk, quantity=stock.MAX_QUANTITY, reason="over")
            ).status_code,
            409,
        )
        self.assertEqual(
            self.client.post(
                reverse("receive_new"),
                dict(item=self.item, lot="0007-X", expiry=self.day, quantity=2, reason="duplicate"),
            ).status_code,
            409,
        )
        self.assertEqual(StockMovement.objects.filter(recorded_by=self.actor).count(), 2)
        self.assertEqual(stock.reconciliation_errors(), [])

    def test_issue_stale_preview_and_partial_disposal(self):
        expired = self.receive("old", -1, 7)
        today = self.receive("today", 0, 3)
        later = self.receive("late", 4, 6)
        ticket = self.preview("issue", item=self.item, quantity=5, reason="Use")
        first = self.receive("first", 1, 2)
        self.assertEqual(self.confirm("issue", ticket).status_code, 409)
        self.assertFalse(StockMovement.objects.filter(movement_kind="ISSUE").exists())
        self.confirm("issue", self.preview("issue", item=self.item, quantity=5, reason="Use"))
        self.assertEqual(
            list(
                StockMovement.objects.filter(movement_kind="ISSUE")
                .order_by("pk")
                .values_list("batch_id", "quantity")
            ),
            [(first, 2), (later, 3)],
        )
        self.assertEqual(
            self.client.post(
                reverse("issue"), dict(item=self.item, quantity=4, reason="Too much")
            ).status_code,
            409,
        )
        for bid, qty in ((expired, 2), (today, 3)):
            self.confirm(
                "dispose", self.preview("dispose", batch=bid, quantity=qty, reason="Expired")
            )
        self.assertEqual(Batch.objects.get(pk=today).quantity, 0)
        self.assertEqual(Batch.objects.get(pk=expired).quantity, 5)
        self.assertEqual(
            self.client.post(
                reverse("dispose"), dict(batch=later, quantity=1, reason="Too early")
            ).status_code,
            409,
        )
        self.assertEqual(stock.reconciliation_errors(), [])

    def test_rollback_of_ledger_and_ticket(self):
        bid = self.receive("a", 1, 2)
        ticket = self.preview("receive", batch=bid, quantity=4, reason="Fixture")
        with patch.object(stock, "_movement", side_effect=IntegrityError("fixture")):
            response = self.confirm("receive", ticket)
        self.assertContains(response, "Outcome unconfirmed", status_code=503)
        self.assertEqual(Batch.objects.get(pk=bid).quantity, 2)
        self.assertEqual(StockMovement.objects.count(), 1)
        self.assertTrue(Session.objects.filter(pk=ticket_key(ticket)).exists())
        self.assertEqual(stock.reconciliation_errors(), [])

    def test_permissions_direct_routes_session_binding_and_csrf(self):
        from django.test import Client

        new = get_user_model().objects.create(username="limited")
        limited = Client()
        limited.force_login(new)
        for route in [
            "catalog",
            "item",
            "batches",
            "batch",
            "history",
            "movement",
            "low_alerts",
            "expiry_alerts",
            *OPERATIONS,
        ]:
            self.assertEqual(limited.get(reverse(route)).status_code, 403)
        self.assertNotContains(limited.get("/"), self.item)
        new.user_permissions.add(Permission.objects.get(codename="view_catalogitem"))
        self.assertEqual(limited.get(reverse("catalog")).status_code, 200)
        self.assertNotContains(limited.get("/"), reverse("history"))
        key = self.preview("catalog_delete", item=self.item)
        self.assertEqual(
            limited.post(reverse("catalog_delete"), {"ticket": key, "step": "confirm"}).status_code,
            403,
        )
        other = Client()
        other.force_login(self.actor)
        self.assertEqual(
            other.post(reverse("catalog_delete"), {"ticket": key, "step": "confirm"}).status_code,
            409,
        )
        strict = Client(enforce_csrf_checks=True)
        strict.force_login(self.actor)
        self.assertEqual(
            strict.post(reverse("catalog_delete"), {"ticket": key, "step": "confirm"}).status_code,
            403,
        )
        self.assertTrue(CatalogItem.objects.filter(pk=self.item).exists())

    def test_filtered_pages_precision_and_escaped_data(self):
        self.assertContains(self.client.get(reverse("history")), "No matching records.")
        self.receive("01", 1, stock.MAX_QUANTITY)
        self.receive("02", 2, 1)
        self.assertContains(self.client.get("/"), "9,223,372,036,854,775,808")
        for i in range(22):
            stock.create_catalog_item(f"g{i:02}", "<group>", "sample", 0, actor=self.actor)
        response = self.client.get(
            reverse("catalog"), {"q": "<group>", "sort": "id", "filter": "low", "page": "2"}
        )
        self.assertContains(response, "g20")
        self.assertNotContains(response, "g19")
        self.assertContains(response, "&lt;group&gt;")
        self.assertContains(response, "filter=low")
        self.assertEqual(self.client.get(reverse("history"), {"q": "absent"}).context["rows"], [])
        self.assertEqual(
            self.client.get(reverse("batches"), {"filter": "today"}).context["rows"], []
        )
        self.assertEqual(
            len(self.client.get(reverse("batches"), {"q": self.item}).context["rows"]), 2
        )
        self.assertEqual(
            len(self.client.get(reverse("history"), {"q": self.item}).context["rows"]), 2
        )
        self.assertEqual(len(self.client.get(reverse("expiry_alerts")).context["rows"]), 2)

    def test_catalog_crud_and_identifier_roundtrip(self):
        key = "00/ß ?"
        self.confirm(
            "catalog_create",
            self.preview("catalog_create", item=key, name="Sample", category="Kit", minimum=2),
        )
        page = self.client.get(reverse("item", query={"item": key}))
        self.assertContains(page, key)
        self.confirm(
            "catalog_edit",
            self.preview("catalog_edit", item=key, name="Updated", category="Kit", minimum=3),
        )
        self.assertEqual(CatalogItem.objects.get(pk=key).min_stock, 3)
        self.confirm("catalog_delete", self.preview("catalog_delete", item=key))
        self.assertFalse(CatalogItem.objects.filter(pk=key).exists())
        self.receive("keep", 2, 2)
        self.assertEqual(
            self.client.post(reverse("catalog_delete"), {"item": self.item}).status_code, 409
        )
        self.assertEqual(stock.reconciliation_errors(), [])

    def test_invalid_quantity_reason_and_expired_confirmations(self):
        bid = self.receive("01", 1, 5)
        for quantity, reason in [
            (0, "x"),
            (-1, "x"),
            ("0.1", "x"),
            (stock.MAX_QUANTITY + 1, "x"),
            (1, " "),
        ]:
            response = self.client.post(
                reverse("receive"), dict(batch=bid, quantity=quantity, reason=reason)
            )
            self.assertTrue(response.context["form"].errors)
        ticket = self.preview("receive", batch=bid, quantity=1, reason="x")
        from django.utils import timezone

        Session.objects.filter(pk=ticket_key(ticket)).update(
            expire_date=timezone.now() - timedelta(minutes=1)
        )
        self.assertEqual(self.confirm("receive", ticket).status_code, 409)
        self.assertEqual(Batch.objects.get(pk=bid).quantity, 5)
        self.assertEqual(stock.reconciliation_errors(), [])

    def test_unicode_substring_and_blank_metadata(self):
        stock.update_catalog_item(self.item, "Straße", "Synthetic", 2, actor=self.actor)
        self.receive("01-Ä", 2, 1)
        for route, query in (("catalog", "STRASSE"), ("batches", "01-ä"), ("history", "01-ä")):
            page = self.client.get(reverse(route), {"q": query})
            self.assertEqual(len(page.context["rows"]), 1)
        for key in ("item", "name", "category"):
            fields = dict(item="001", name="Gauze", category="Synthetic", minimum=0)
            fields[key] = "   "
            page = self.client.post(reverse("catalog_create"), fields)
            self.assertIn(key, page.context["form"].errors)
            self.assertNotIn("ticket", page.context)

    def test_persian_count_round_trip_preserves_technical_identifiers(self):
        self.client.post(reverse("set_language"), {"language": "fa", "next": "/"})
        ticket = self.preview("receive_new", item=self.item, lot="0007-A", expiry=self.day.isoformat(),
                              quantity="۹۰۰۷۱۹۹۲۵۴۷۴۰۹۹۳", reason="آزمون")
        self.confirm("receive_new", ticket)
        page = self.client.get(reverse("batches"))
        self.assertContains(page, "۹٬۰۰۷٬۱۹۹٬۲۵۴٬۷۴۰٬۹۹۳")
        self.assertContains(page, '<bdi dir="ltr" class="technical">0007-A</bdi>')
        self.assertEqual(Batch.objects.get().quantity, 9007199254740993)
        self.assertEqual(stock.reconciliation_errors(), [])

    def test_preview_checks_all_pages_and_business_day(self):
        for index in range(21):
            self.receive(f"lot-{index:02}", 2, 1)
        fields = dict(item=self.item, quantity=21, reason="Fixture")
        first = self.client.post(reverse("issue"), fields)
        self.assertContains(first, "Page 1 of 2")
        token = first.context["ticket"]
        second = self.client.post(reverse("issue"), {"ticket": token, "preview_page": 2})
        self.assertContains(second, "lot-20")
        self.assertEqual(len(second.context["allocations"]), 1)
        with patch.object(stock, "business_date", return_value=self.day + timedelta(days=1)):
            self.assertEqual(self.confirm("issue", token).status_code, 409)
        last = Batch.objects.get(lot_number="lot-20")
        stock.stock_in(last.pk, 1, "Additional receipt", actor=self.actor)
        self.assertEqual(self.confirm("issue", token).status_code, 409)
        self.assertFalse(StockMovement.objects.filter(movement_kind="ISSUE").exists())
        self.assertEqual(stock.reconciliation_errors(), [])

    def test_displayed_item_identity_is_rechecked(self):
        bid = self.receive("07", 0, 3)
        ticket = self.preview("dispose", batch=bid, quantity=2, reason="Expiry")
        stock.update_catalog_item(self.item, "Different name", "Synthetic", 2, actor=self.actor)
        self.assertEqual(self.confirm("dispose", ticket).status_code, 409)
        self.assertEqual(Batch.objects.get(pk=bid).quantity, 3)
        self.assertEqual(stock.reconciliation_errors(), [])

    def test_revocation_between_preview_and_commit(self):
        reader = get_user_model().objects.create(username="receiving")
        grants = Permission.objects.filter(codename__in=["view_catalogitem", "view_batch", "receive_stock"])
        reader.user_permissions.add(*grants)
        self.client.force_login(reader)
        bid = self.receive("lot", 2, 5)
        ticket = self.preview("receive", batch=bid, quantity=3, reason="Restock")
        reader.user_permissions.remove(Permission.objects.get(codename="receive_stock"))
        self.assertEqual(self.confirm("receive", ticket).status_code, 403)
        self.assertEqual(Batch.objects.get(pk=bid).quantity, 5)
        self.assertEqual(StockMovement.objects.count(), 1)
        self.assertEqual(stock.reconciliation_errors(), [])


class DuplicateConfirmationTests(SnapshotTransactionTestCase):
    def test_concurrent_confirmation_posts_once(self):
        actor = get_user_model().objects.create(username="sample", is_superuser=True)
        self.client.force_login(actor)
        stock.create_catalog_item("001", "Sample", "Test", 0, actor=actor)
        url = reverse("receive_new")
        response = self.client.post(
            url,
            dict(
                item="001", lot="0007", expiry=stock.business_date(), quantity=5, reason="Fixture"
            ),
        )
        key = response.context["ticket"]
        barrier = Barrier(2)
        results = []

        def submit():
            try:
                client = Client()
                client.cookies.update(self.client.cookies)
                barrier.wait(timeout=10)
                results.append(client.post(url, {"step": "confirm", "ticket": key}).status_code)
            finally:
                connections.close_all()

        threads = [Thread(target=submit) for _ in range(2)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(20)
        self.assertEqual(sorted(results), [200, 409])
        self.assertEqual(Batch.objects.get().quantity, 5)
        self.assertEqual(StockMovement.objects.get().recorded_by_id, actor.pk)
        self.assertEqual(stock.reconciliation_errors(), [])
