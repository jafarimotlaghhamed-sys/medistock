from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import Client, SimpleTestCase, TestCase, override_settings
from django.template.loader import render_to_string
from django.urls import NoReverseMatch, reverse
from django.utils.translation import override

from prototype import settings as preview_settings


class WorkspaceTests(TestCase):
    def test_login_has_dedicated_layout_and_native_password_field(self):
        page = self.client.get(reverse("login"), {"next": reverse("inventory_summary")})
        self.assertNotContains(page, 'id="sidebar"')
        self.assertNotContains(page, 'id="quick-dialog"')
        self.assertContains(page, 'id="language"')
        self.assertContains(page, 'id="theme-options"')
        self.assertContains(page, 'type="password"')
        self.assertContains(page, 'aria-controls="id_password"')
        self.assertContains(page, 'name="next" value="/inventory/summary/"')

    def test_navigation_follows_current_grant(self):
        user = get_user_model().objects.create_user("workspace-fixture")
        self.client.force_login(user)
        summary = reverse("inventory_summary")
        self.assertNotContains(self.client.get("/"), f'href="{summary}"')
        self.assertContains(self.client.get(summary), "Access denied", status_code=403)
        permission = Permission.objects.get(codename="view_catalogitem")
        user.user_permissions.add(permission)
        self.assertContains(self.client.get("/"), f'href="{summary}"')
        self.assertContains(self.client.get(summary), "No catalog items.")
        user.user_permissions.clear()
        self.assertNotContains(self.client.get("/"), f'href="{summary}"')

    def test_public_urls_exclude_preview(self):
        for name in ("demo_overview", "demo_inventory", "demo_receipt"):
            with self.assertRaises(NoReverseMatch):
                reverse(name)
        for path in ("/lots/", "/receipt/"):
            self.assertContains(self.client.get(path), "Page not found", status_code=404)
        self.assertNotContains(self.client.get(reverse("login")), "Synthetic demo")

    def test_csrf_failure_page_keeps_status(self):
        page = Client(enforce_csrf_checks=True).post(reverse("login"))
        self.assertContains(page, "Form verification failed", status_code=403)

    def test_invalid_language_has_localized_error_and_keeps_preference(self):
        url = reverse("set_language")
        self.client.post(url, {"language": "fa", "next": "/"})
        page = self.client.post(url, {"language": "xx"})
        self.assertContains(page, '<html lang="fa" dir="rtl">', status_code=400)
        self.assertContains(page, "<h1>درخواست نامعتبر</h1>", status_code=400)
        self.assertNotIn(settings.LANGUAGE_COOKIE_NAME, page.cookies)


@override_settings(ROOT_URLCONF="prototype.urls", TEMPLATES=preview_settings.TEMPLATES,
                   MIDDLEWARE=preview_settings.MIDDLEWARE,
                   CSRF_COOKIE_NAME=preview_settings.CSRF_COOKIE_NAME,
                   LANGUAGE_COOKIE_NAME=preview_settings.LANGUAGE_COOKIE_NAME)
class PrototypeTests(SimpleTestCase):
    # SimpleTestCase forbids database access throughout these request/response tests.
    def test_supported_locales_dates_and_lots(self):
        for language, direction, title in (
            ("en", "ltr", "Inventory overview"),
            ("de", "ltr", "Bestandsüberblick"),
            ("fa", "rtl", "نمای کلی موجودی"),
        ):
            with self.subTest(language=language):
                self.client.post(reverse("set_language"), {"language": language, "next": "/"})
                page = self.client.get("/")
                self.assertContains(page, f'<html lang="{language}" dir="{direction}">')
                self.assertContains(page, f"<h1>{title}</h1>")
                self.assertContains(page, '<bdi dir="ltr" class="technical">0007-A</bdi>')
                self.assertContains(page, 'datetime="2030-04-18"')
                if language == "de":
                    self.assertContains(page, "18. April 2030")
                    self.assertContains(page, "15.440")
        self.assertEqual(self.client.post(reverse("set_language"), {"language": "xx"}).status_code, 400)
        self.assertEqual(preview_settings.DATABASES["default"]["ENGINE"], "django.db.backends.dummy")

    def test_arabic_layout_and_selector(self):
        with override("ar"):
            page = render_to_string("prototype/overview.html", {"demo": True})
        self.assertIn('<html lang="ar" dir="rtl">', page)
        self.assertIn('value="ar"', page)

    def test_error_foundations_render_without_database(self):
        for code in (400, 403, 404, 500):
            page = render_to_string(f"{code}.html")
            self.assertIn(f"<p>{code}</p>", page)
            self.assertIn("<h1>", page)

    def test_register_navigation(self):
        url = reverse("demo_inventory")
        page = self.client.get(url)
        self.assertContains(page, "Page 1 of 2")
        self.assertNotContains(page, "0045-D")
        last = self.client.get(url, {"page": 2})
        self.assertContains(last, "0045-D")
        self.assertNotContains(last, "0007-A")
        self.assertEqual(self.client.post(url).status_code, 405)

    def test_preview_requires_csrf_validates_and_preserves_exact_quantity(self):
        client = Client(enforce_csrf_checks=True)
        url = reverse("demo_receipt")
        self.assertEqual(client.post(url).status_code, 403)
        client.get(url)
        fields = {"csrfmiddlewaretoken": client.cookies[settings.CSRF_COOKIE_NAME].value,
                  "lot": "0007-A", "quantity": "9007199254740993", "reason": "Synthetic receipt"}
        page = client.post(url, fields)
        self.assertContains(page, 'role="status"')
        self.assertContains(page, "9,007,199,254,740,993")
        for change in ({"quantity": "0"}, {"quantity": str(2**63)}, {"quantity": "1.5"},
                       {"lot": "other"}, {"reason": "   "}):
            with self.subTest(change=change):
                page = client.post(url, {**fields, **change})
                self.assertContains(page, 'aria-invalid="true"')
                self.assertContains(page, 'role="alert"')
                self.assertNotContains(page, 'role="status"')
        self.assertNotContains(client.get(url), 'role="status"')
