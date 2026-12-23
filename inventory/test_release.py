"""Regression coverage for the v0.5.0 pre-release review."""

import sqlite3
from datetime import date
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.sessions.models import Session
from django.core.exceptions import PermissionDenied
from django.db import OperationalError, connection
from django.test import RequestFactory, TestCase
from django.urls import reverse

from . import services as stock
from .models import Batch, CatalogItem, StockMovement
from .operations import review, ticket_key
from .test_support import SnapshotTransactionTestCase


class ReleaseTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("operator", is_superuser=True)
        self.client.force_login(self.user)
        stock.create_catalog_item("0001", "Bandage", "Kit", 1, actor=self.user)
        self.receipt = dict(item="0001", lot="A", expiry="2035-01-01", quantity=2, reason="Test")

    def test_revocation_after_authentication_denies_preview_and_confirmation(self):
        url = reverse("receive_new")
        ticket = self.client.post(url, self.receipt).context["ticket"]
        request = RequestFactory().post(url)
        request.session, request.user = self.client.session, self.user
        # A separate writer invalidated authentication while this request waited.
        current = get_user_model().objects.get(pk=self.user.pk)
        current.set_unusable_password()
        current.save(update_fields=["password"])
        count = Session.objects.count()
        for token in ("", ticket):
            with self.subTest(confirm=bool(token)), self.assertRaises(PermissionDenied):
                review(request, "receive_new", self.receipt, token, bool(token), 1)
        self.assertEqual(Session.objects.count(), count)
        self.assertTrue(Session.objects.filter(pk=ticket_key(ticket)).exists())
        self.assertFalse(Batch.objects.exists())
        self.assertFalse(StockMovement.objects.exists())
        self.assertEqual(self.client.get(url).status_code, 302)

    def test_identifier_spacing_survives_links_detail_and_preview_in_both_directions(self):
        keys = ("0007-A", "0007-A ", "A B", "A  B", " A", r"A\u0020", "A\tB")
        for key in keys:
            stock.create_catalog_item(key, "Sample", "Kit", 0, actor=self.user)
        for lang in ("en", "fa", "ar"):
            self.client.cookies[settings.LANGUAGE_COOKIE_NAME] = lang
            catalog = self.client.get(reverse("catalog"))
            labels = set()
            for key in keys:
                url = reverse("item", query={"item": key})
                self.assertContains(catalog, f'href="{url}"')
                detail = self.client.get(url)
                self.assertEqual(detail.context["identity"][0][1]["value"], key)
                label = detail.content.decode().split('class="technical">', 1)[1].split("</bdi>")[0]
                labels.add(" ".join(label.split()))
                self.assertContains(catalog, f'class="technical">{label}</bdi>')
                preview = self.client.post(reverse("receive_new"), {**self.receipt, "item": key})
                self.assertContains(preview, f'class="technical">{label}</bdi>')
                self.assertEqual(preview.context["fields"][0][1]["value"], key)
            self.assertEqual(len(labels), len(keys))
        self.assertFalse(Batch.objects.exists())

    def test_calendar_switched_in_another_tab_requires_fresh_date(self):
        url = reverse("receive_new")
        for old, lang in (("fa", "en"), ("ar", "de"), ("fa", "ar")):
            with self.subTest(old=old, lang=lang):
                self.client.cookies[settings.LANGUAGE_COOKIE_NAME] = lang
                response = self.client.post(url, {**self.receipt, "calendar": old, "expiry": "1404-01-01"})
                self.assertNotIn("ticket", response.context)
                self.assertContains(response, 'href="#id_expiry"')
                self.assertContains(response, 'id="id_expiry_error"')
                form = response.context["form"]
                self.assertFalse(form["expiry"].value())
                self.assertEqual(form["calendar"].value(), "gregorian")
                self.assertEqual(form["reason"].value(), self.receipt["reason"])
                fixed = self.client.post(url, {**self.receipt, "calendar": form["calendar"].value()})
                self.assertIn("ticket", fixed.context)
                self.assertContains(fixed, 'datetime="2035-01-01"')
        self.assertFalse(Batch.objects.exists())

    def test_effective_scope_visible_and_clearable_even_when_empty(self):
        for route, query, label, value in (
            ("history", {"batch": "27"}, "Batch ID", "27"),
            ("batches", {"item": "0001"}, "Item ID", "0001"),
            ("history", {"item": "0001"}, "Item ID", "0001"),
        ):
            response = self.client.get(reverse(route), {**query, "q": "No match"})
            header = response.content.decode().split("<main", 1)[1].split("<form", 1)[0]
            self.assertIn(label, header)
            self.assertIn(f'class="technical">{value}</bdi>', header)
            self.assertIn(f'href="{reverse(route)}"', header)
            self.assertContains(response, "No matching records.")
        unrelated = self.client.get(reverse("catalog"), {"batch": "27", "item": "0001"})
        self.assertNotContains(unrelated, 'type="hidden" name="batch"')

    def test_metadata_redisplay_uses_locked_target_and_current_facts(self):
        stock.create_catalog_item("0002", "Tape", "Kit", 1, actor=self.user)
        url = reverse("catalog_edit", query={"item": "0001"})
        fields = dict(name="New", category="Kit", minimum=1)
        for override in ({}, {"item": "0002"}):
            page = self.client.post(url, {**fields, **override, "name": ""})
            self.assertEqual(page.context["facts"][0][1]["value"], "0001")
        ticket = self.client.post(url, fields).context["ticket"]
        stock.update_catalog_item("0001", "Changed", "Kit", 1, actor=self.user)
        stale = self.client.post(url, {"ticket": ticket, "step": "confirm"})
        self.assertEqual(stale.status_code, 409)
        form = stale.context["form"]
        self.assertTrue(form.fields["item"].disabled)
        self.assertEqual(form["item"].value(), "0001")
        self.assertEqual(form["name"].value(), "New")
        self.assertEqual(stale.context["facts"][1][1]["value"], "Changed")
        self.assertEqual(CatalogItem.objects.get(pk="0002").name, "Tape")

    def test_literal_search_handles_pattern_characters_and_long_input(self):
        stock.create_catalog_item("0002", "Straße_100%", "Kit", 1, actor=self.user)
        for query, count in (("_" * 27000, 0), ("STRASSE_100%", 1), ("%", 1), ("_", 1)):
            response = self.client.get(reverse("catalog"), {"q": query})
            self.assertEqual(len(response.context["rows"]), count)

    def test_decimal_route_ids_and_review_pages_only(self):
        bid = stock.receive_new_batch("0001", "A", 3, date(2035, 1, 1), "Test", actor=self.user)
        mid = StockMovement.objects.get().pk
        for route, field, pk in (("batch", "batch", bid), ("history", "batch", bid),
                                 ("movement", "movement", mid)):
            for value in (f"0_{pk}", f"+{pk}", "0", str(2**63), "1" * 5000):
                self.assertEqual(self.client.get(reverse(route), {field: value}).status_code, 404)
            self.assertEqual(self.client.get(reverse(route), {field: f"0{pk}"}).status_code, 200)
        url = reverse("issue")
        ticket = self.client.post(url, {"item": "0001", "quantity": 1, "reason": "Test"}).context["ticket"]
        response = self.client.post(url, {"ticket": ticket, "step": "confirm", "preview_page": "0_1"})
        self.assertEqual(response.status_code, 404)
        self.assertEqual(Batch.objects.get().quantity, 3)
        self.assertEqual(stock.reconciliation_errors(), [])

    def test_unrelated_database_failure_is_not_reported_as_contention(self):
        with patch.object(stock, "low_stock_alerts", side_effect=OperationalError("unrelated")):
            with self.assertRaises(OperationalError):
                self.client.get("/")


class DashboardContentionTests(SnapshotTransactionTestCase):
    def test_dashboard_busy_response_then_consistent_read(self):
        actor = get_user_model().objects.create_user("reader", is_superuser=True)
        self.client.force_login(actor)
        with connection.cursor() as cursor:
            previous = cursor.execute("PRAGMA busy_timeout").fetchone()[0]
            cursor.execute("PRAGMA busy_timeout=50")
        writer = sqlite3.connect(connection.settings_dict["NAME"])
        try:
            writer.execute("BEGIN IMMEDIATE")
            page = self.client.get("/")
            self.assertContains(page, "Inventory is busy", status_code=503)
            self.assertNotContains(page, "database is locked", status_code=503)
        finally:
            writer.close()
            with connection.cursor() as cursor:
                cursor.execute(f"PRAGMA busy_timeout={previous}")
        self.assertContains(self.client.get("/"), "Inventory overview")
        self.assertEqual(stock.reconciliation_errors(), [])
