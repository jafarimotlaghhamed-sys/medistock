from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import connection
from django.test import Client, TestCase
from django.urls import reverse


class WebFoundationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user("test-user", password="sample-pass")

    def test_isolated_database(self):
        self.assertEqual(settings.DEV_DATABASE, settings.BASE_DIR / "data/django-development.sqlite3")
        self.assertNotEqual(connection.settings_dict["NAME"], settings.DEV_DATABASE)
        self.assertIn("medistock-test-", str(connection.settings_dict["NAME"]))
        self.assertIn("accounts_user", connection.introspection.table_names())
        self.assertNotIn("batches", connection.introspection.table_names())

    def test_login_required(self):
        self.assertRedirects(self.client.get("/"), "/accounts/login/?next=/")
        self.assertEqual(self.client.get("/accounts/register/").status_code, 404)

    def test_login_and_logout(self):
        url = reverse("login")
        response = self.client.post(url, {"username": "test-user", "password": "incorrect"})
        self.assertTrue(response.context["form"].errors)
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertNotEqual(self.user.password, "sample-pass")
        response = self.client.post(url, {"username": "test-user", "password": "sample-pass"})
        self.assertRedirects(response, "/")
        self.assertContains(self.client.get("/"), "test-user")
        self.assertEqual(self.client.get(reverse("logout")).status_code, 405)
        self.assertRedirects(self.client.post(reverse("logout")), url)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_csrf(self):
        client = Client(enforce_csrf_checks=True)
        for url in ("login", "logout", "set_language"):
            self.assertEqual(client.post(reverse(url)).status_code, 403)

    def test_language_cookie_and_layout(self):
        self.client.force_login(self.user)
        for code, direction, title in (("fa", "rtl", "صفحهٔ حساب"),
                                       ("de", "ltr", "Kontoseite"),
                                       ("en", "ltr", "Account home")):
            with self.subTest(code=code):
                response = self.client.post(reverse("set_language"), {"language": code, "next": "/"})
                self.assertEqual(response.cookies[settings.LANGUAGE_COOKIE_NAME].value, code)
                page = self.client.get("/")
                self.assertContains(page, f'<html lang="{code}" dir="{direction}">')
                self.assertContains(page, f"<title>{title} | MediStock</title>")
                self.assertContains(page, '<bdi dir="auto">test-user</bdi>')
        self.client.post(reverse("set_language"), {"language": "fa"})
        self.client.post(reverse("logout"))
        self.assertContains(self.client.get(reverse("login")), "اعمال زبان")

    def test_language_menu(self):
        login = self.client.get(reverse("login"))
        self.assertContains(login, "<option ", count=3)
        response = self.client.post(reverse("set_language"), {"language": "ar"})
        self.assertEqual(response.status_code, 400)
        self.assertNotIn(settings.LANGUAGE_COOKIE_NAME, response.cookies)

    def test_technical_values_preserve_direction_and_digits(self):
        from django.template.loader import render_to_string
        from django.utils.translation import override

        with override("fa"):
            for value in ("LOT-01", "SKU-02", "SN-003", "00012345"):
                html = render_to_string("technical_value.html", {"value": value})
                self.assertIn(f'<bdi dir="ltr" class="technical">{value}</bdi>', html)

    def test_quantity_uses_active_number_format(self):
        from decimal import Decimal
        from django.template import Context, Template
        from django.utils.translation import override

        with override("de"):
            self.assertEqual(Template("{{ quantity }}").render(Context({"quantity": Decimal("12.5")})), "12,5")
