from datetime import UTC, date, datetime, timedelta
from hashlib import sha256
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.sessions.models import Session
from django.core.exceptions import PermissionDenied
from django.test import RequestFactory, SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import override

from . import services as stock
from .calendars import STARTS, local_day, parse_day
from .models import Batch, StockMovement
from .operations import review, ticket_key
from .templatetags.stock_display import stock_date
from .workspace import movement_row


class CalendarTests(SimpleTestCase):
    def test_reference_days_and_boundaries(self):
        for cal, local, iso in (
            ("fa", "1300-01-01", "1921-03-21"),
            ("fa", "1403-01-01", "2024-03-20"),
            ("fa", "۱۴۰۳/۱۲/۳۰", "2025-03-20"),
            ("fa", "1404-01-01", "2025-03-21"),
            ("fa", "1404-12-29", "2026-03-20"),
            ("ar", "1402-01-01", "1981-10-28"),
            ("ar", "1403-02-17", "1982-12-02"),
            ("ar", "١٤٤٦-٠٩-٠١", "2025-03-01"),
            ("ar", "1446-09-29", "2025-03-29"),
            ("ar", "1446-10-01", "2025-03-30"),
            ("ar", "1447-09-01", "2026-02-18"),
            ("ar", "1500-12-30", "2077-11-16"),
        ):
            with self.subTest(local=local):
                day = date.fromisoformat(iso)
                self.assertEqual(parse_day(local, cal), day)
                self.assertEqual(local_day(day, cal), tuple(map(int, local.replace("/", "-").split("-"))))
        self.assertEqual(parse_day("۲۰۲۴-۰۲-۲۹", "gregorian"), date(2024, 2, 29))

    def test_month_fingerprints_and_every_supported_day(self):
        # SHA-256 of concatenated Gregorian ISO month starts including the exclusive end.
        references = {
            "fa": "85b63d47c76e2a9fd96f44af418ce944782e1474c0c65c66dd81610b7a84a2dd",
            "ar": "6bbc19155cb68be99cab3b11d840e6d953345a3bdb7cde56db2affc295e63f6b",
        }
        for cal, starts in STARTS.items():
            months = "".join(date.fromordinal(i).isoformat() for i in starts)
            self.assertEqual(sha256(months.encode()).hexdigest(), references[cal])
            for i in range(starts[0], starts[-1]):
                day = date.fromordinal(i)
                y, m, d = local_day(day, cal)
                self.assertEqual(parse_day(f"{y}-{m:02}-{d:02}", cal), day)
            for i in (starts[0] - 1, starts[-1]):
                self.assertIsNone(local_day(date.fromordinal(i), cal))

    def test_invalid_days_and_unsupported_ranges(self):
        for cal, value in (
            ("fa", "1404-12-30"), ("fa", "1403-07-31"), ("fa", "1299-12-29"),
            ("fa", "1500-01-01"), ("ar", "1446-09-30"), ("ar", "1401-12-01"),
            ("ar", "1501-01-01"), ("ar", "1445-00-05"), ("ar", "1445-01-00"),
            ("bad", "1403-01-01"), ("gregorian", "2025-02-29"), ("fa", "1403-01/01"),
            ("gregorian", "2025-1-2"), ("ar", "١٤٤٦-١٣-٠١"),
        ):
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse_day(value, cal)

    def test_outside_range_and_no_timezone_shift_of_expiry(self):
        with override("ar"), timezone.override("Pacific/Honolulu"):
            result = stock_date({}, date(2077, 11, 17))
            self.assertIn('datetime="2077-11-17"', result)
            self.assertIn("خارج نطاق", result)
            self.assertIn("ميلادي", result)
            self.assertNotIn("أم القرى", result)


class LocalizedWorkflowTests(TestCase):
    def setUp(self):
        self.actor = get_user_model().objects.create(username="sample", is_superuser=True)
        self.client.force_login(self.actor)
        stock.create_catalog_item("0001", "گاز • Test", "Synthetic", 1, actor=self.actor)
        self.day = date(2025, 3, 21)
        clock = patch.object(stock, "business_date", return_value=self.day)
        clock.start()
        self.addCleanup(clock.stop)

    def language(self, code, display="auto"):
        response = self.client.post(reverse("set_language"), {
            "language": code, "display_calendar": display, "next": "https://example.invalid/",
        })
        self.assertRedirects(response, "/", fetch_redirect_response=False)
        self.assertEqual(response.cookies[settings.LANGUAGE_COOKIE_NAME].value, code)
        self.assertTrue(response.cookies["medistock_calendar"]["httponly"])

    def test_language_matrix_and_no_change_to_fefo(self):
        a = stock.receive_new_batch("0001", "0007-A", 2, self.day, "Expired", actor=self.actor)
        b = stock.receive_new_batch("0001", "0008-B", 3, self.day + timedelta(days=1),
                                    "Original", actor=self.actor)
        self.assertEqual(len(settings.LANGUAGES), 11)
        for lang, _ in settings.LANGUAGES:
            with self.subTest(lang=lang):
                self.language(lang)
                direction = "rtl" if lang in ("ar", "fa") else "ltr"
                for route in ("home", "catalog", "batches", "history", "expiry_alerts", "low_alerts",
                              "inventory_summary", "receive", "receive_new", "issue", "dispose"):
                    page = self.client.get(reverse(route))
                    self.assertContains(page, f'<html lang="{lang}" dir="{direction}">')
                    if lang != "en":
                        self.assertNotContains(page, ">Quick navigation<")
                        self.assertNotContains(page, ">Movement history<")
                page = self.client.get(reverse("batch"), {"batch": a})
                self.assertContains(page, '<bdi dir="ltr" class="technical">0007-A</bdi>')
                self.assertContains(page, 'datetime="2025-03-21"')
                self.assertContains(page, "گاز • Test")
                if lang == "fa":
                    self.assertContains(page, "۱ فروردین ۱۴۰۴")
                if lang == "ar":
                    self.assertContains(page, "٢١ رمضان ١٤٤٦")
                preview = self.client.post(reverse("issue"), {
                    "item": "0001", "quantity": "٢", "reason": "بی‌تغییر",
                })
                self.assertEqual(preview.context["allocations"], [
                    ("0008-B", self.day + timedelta(days=1), 2, 1)
                ])
                self.assertEqual(self.client.post(reverse("dispose"), {
                    "batch": b, "quantity": 1, "reason": "Too early",
                }).status_code, 409)
        self.language("fa", "gregorian")
        page = self.client.get(reverse("batches"))
        self.assertNotContains(page, "فروردین")
        self.assertContains(page, "مارس")
        result = self.client.post(reverse("issue"), {
            "step": "confirm", "ticket": preview.context["ticket"], "quantity": 0,
        })
        self.assertContains(result, 'id="operation-status"')
        self.assertEqual(Batch.objects.get(pk=b).quantity, 1)
        self.assertEqual(Batch.objects.get(pk=a).quantity, 2)
        self.assertEqual(StockMovement.objects.get(movement_kind="ISSUE").reason, "بی‌تغییر")
        self.assertEqual(stock.reconciliation_errors(), [])

    def test_explicit_local_input_normalizes_before_preview_and_post(self):
        for code, text, iso, digits in (
            ("fa", "۱۴۰۴-۰۱-۰۱", "2025-03-21", "۹۰۰۷۱۹۹۲۵۴۷۴۰۹۹۳"),
            ("ar", "١٤٤٦/١٠/٠١", "2025-03-30", "٩٠٠٧١٩٩٢٥٤٧٤٠٩٩٣"),
        ):
            self.language(code)
            url = reverse("receive_new")
            fields = dict(item="0001", lot="0007-" + code, expiry=text, calendar=code,
                          quantity=digits, reason="Alpha آزمایش")
            preview = self.client.post(url, fields)
            self.assertContains(preview, f'datetime="{iso}"')
            self.assertContains(preview, "۲۰۲۵" if code == "fa" else "٢٠٢٥")
            self.assertFalse(Batch.objects.filter(lot_number=fields["lot"]).exists())
            result = self.client.post(url, {"ticket": preview.context["ticket"], "step": "confirm"})
            self.assertContains(result, f'datetime="{iso}"')
            obj = Batch.objects.get(lot_number=fields["lot"])
            self.assertEqual((obj.expiration_date, obj.quantity), (date.fromisoformat(iso), int(digits)))
            self.assertEqual(obj.movements.get().reason, fields["reason"])
        self.assertEqual(stock.reconciliation_errors(), [])

    def test_unknown_calendar_and_ambiguous_units_never_get_a_ticket(self):
        self.language("ar")
        self.assertEqual(self.client.post(reverse("set_language"), {
            "language": "en", "display_calendar": "unsupported",
        }).status_code, 400)
        for variation in ({"calendar": "invalid"}, {"expiry": "1446-09-30"},
                          {"quantity": "١_٢"}, {"quantity": "1.0"}, {"quantity": "٢٫٥"}):
            fields = dict(item="0001", lot="01", calendar="ar", expiry="1446-09-29",
                          quantity="١٢", reason="Fixture")
            page = self.client.post(reverse("receive_new"), {**fields, **variation})
            self.assertContains(page, 'aria-invalid="true"')
            self.assertNotIn("ticket", page.context)
        self.assertFalse(Batch.objects.exists())

    @override_settings(INVENTORY_TIME_ZONE="Asia/Tehran")
    def test_movement_uses_business_midnight_before_calendar_conversion(self):
        stock.receive_new_batch("0001", "01", 2, self.day, "Test", actor=self.actor)
        row = StockMovement.objects.get()
        row.created_at = datetime(2025, 3, 20, 20, 30, tzinfo=UTC)
        with override("fa"), timezone.override("America/New_York"):
            value = movement_row(row)[7]["value"]
            self.assertIn("۱ فروردین ۱۴۰۴", stock_date({}, value))
            self.assertIn("۳۰ اسفند ۱۴۰۳", stock_date({}, value - timedelta(seconds=1)))

    def test_stale_ticket_cannot_revive_after_balance_returns(self):
        bid = stock.receive_new_batch("0001", "01", 2, self.day + timedelta(days=2),
                                      "Test", actor=self.actor)
        url = reverse("issue")
        preview = self.client.post(url, {"item": "0001", "quantity": 1, "reason": "Preserve"})
        token = preview.context["ticket"]
        stock.stock_in(bid, 1, "Extra", actor=self.actor)
        fields = {"ticket": token, "step": "confirm"}
        stale = self.client.post(url, fields)
        self.assertContains(stale, "Nothing was posted.", status_code=409)
        self.assertContains(stale, "Preserve", status_code=409)
        self.assertFalse(Session.objects.filter(pk=ticket_key(token)).exists())
        stock.stock_out(bid, 1, "Independent issue", actor=self.actor)
        self.assertEqual(self.client.post(url, fields).status_code, 409)
        self.assertEqual(Batch.objects.get().quantity, 2)
        self.assertEqual(stock.reconciliation_errors(), [])

    def test_login_expires_between_request_authentication_and_lock(self):
        url = reverse("receive_new")
        page = self.client.post(url, dict(item="0001", lot="01", quantity=1, expiry=self.day, reason="Test"))
        token = page.context["ticket"]
        request = RequestFactory().post(url)
        request.session, request.user = self.client.session, self.actor
        Session.objects.filter(pk=request.session.session_key).update(
            expire_date=timezone.now() - timedelta(seconds=1)
        )
        with self.assertRaises(PermissionDenied):
            review(request, "receive_new", {}, token, True, 1)
        self.assertEqual(self.client.post(url, {"ticket": token, "step": "confirm"}).status_code, 302)
        self.assertFalse(Batch.objects.exists())
        self.assertFalse(StockMovement.objects.exists())
