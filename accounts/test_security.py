from html.parser import HTMLParser

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse


class FormTokens(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.path = path
        self.action = None
        self.tokens = {}

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        if tag == "form" and fields.get("method", "").lower() == "post":
            self.action = fields.get("action") or self.path
        elif tag == "input" and self.action and fields.get("name") == "csrfmiddlewaretoken":
            self.tokens[self.action] = fields["value"]

    def handle_endtag(self, tag):
        if tag == "form":
            self.action = None


class SecurityRegressionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        get_user_model().objects.create_user("fixture", password="fixture-password")

    def setUp(self):
        self.client = Client(enforce_csrf_checks=True)

    def form_tokens(self, page):
        parser = FormTokens(page.wsgi_request.path)
        parser.feed(page.content.decode())
        return parser.tokens

    def test_forms_session_rotation_redirects_and_logout(self):
        session = self.client.session
        session["fixture"] = True
        session.save()
        old_key = session.session_key
        tokens = self.form_tokens(self.client.get(reverse("login")))
        language, login = tokens[reverse("set_language")], tokens[reverse("login")]
        external = "https://example.invalid/path"
        response = self.client.post(reverse("set_language"), {
            "language": "de", "next": external, "csrfmiddlewaretoken": language,
        })
        self.assertRedirects(response, "/", fetch_redirect_response=False)
        cookie = response.cookies[settings.LANGUAGE_COOKIE_NAME]
        self.assertEqual(cookie.value, "de")
        self.assertEqual(cookie["samesite"], "Lax")
        credentials = dict(username="fixture", password="fixture-password", next=external)
        self.assertEqual(self.client.post(reverse("login"), credentials).status_code, 403)
        response = self.client.post(reverse("login"), dict(credentials, csrfmiddlewaretoken=login))
        self.assertRedirects(response, "/")
        self.assertNotEqual(old_key, self.client.session.session_key)
        self.assertTrue(response.cookies[settings.SESSION_COOKIE_NAME]["httponly"])
        self.assertEqual(response.cookies[settings.SESSION_COOKIE_NAME]["samesite"], "Lax")
        tokens = self.form_tokens(self.client.get("/"))
        self.assertIn(reverse("set_language"), tokens)
        logout = tokens[reverse("logout")]
        self.assertEqual(self.client.post(reverse("logout"), {"csrfmiddlewaretoken": login}).status_code, 403)
        self.assertRedirects(self.client.post(reverse("logout"), {"csrfmiddlewaretoken": logout}), reverse("login"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_inactive_account(self):
        get_user_model().objects.update(is_active=False)
        token = self.form_tokens(self.client.get(reverse("login")))[reverse("login")]
        page = self.client.post(reverse("login"), dict(username="fixture", password="fixture-password",
                                                       csrfmiddlewaretoken=token))
        self.assertTrue(page.context["form"].errors)
        self.assertNotIn("_auth_user_id", self.client.session)
