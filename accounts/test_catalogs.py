"""Guard the complete set of project messages independently of Django fallbacks."""

import ast
import gettext
import re
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase
from django.urls import reverse
from django.utils.translation import gettext as translate, override, to_locale
from django.utils.translation.template import templatize

ROOT = settings.BASE_DIR


def project_messages():
    for directory in ("inventory", "accounts", "medistock_web", "prototype"):
        for path in (ROOT / directory).rglob("*.py"):
            if path.name.startswith("test"):
                continue
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if (isinstance(node, ast.Call) and getattr(node.func, "id", None)
                        in {"_", "gettext", "gettext_lazy"} and node.args
                        and isinstance(node.args[0], ast.Constant)):
                    yield node.args[0].value
    for directory in ("templates", "prototype/templates"):
        for path in (ROOT / directory).rglob("*.html"):
            pseudo = templatize(path.read_text(encoding="utf-8"), str(path))
            for match in re.finditer(r"""\bgettext\((u?(?:'[^'\n]*'|"[^"\n]*"))\)""", pseudo):
                yield ast.literal_eval(match[1])


class CatalogTests(SimpleTestCase):
    def test_all_project_messages_have_compiled_translations(self):
        messages = set(project_messages())
        self.assertIn("Page %(number)s of %(total)s", messages)
        self.assertIn("Expiry", messages)
        self.assertEqual(settings.LANGUAGE_CODE, "en")
        self.assertEqual(set(dict(settings.LANGUAGES)), {
            "en", "de", "fa", "fr", "es", "it", "pt", "ar", "tr", "zh-hans", "ru",
        })
        for lang, _ in settings.LANGUAGES:
            if lang == "en":
                continue
            with self.subTest(lang=lang), override(lang):
                folder = ROOT / "locale" / to_locale(lang) / "LC_MESSAGES"
                with (folder / "django.mo").open("rb") as stream:
                    catalog = gettext.GNUTranslations(stream)
                self.assertEqual(set(catalog._catalog), messages | {""})
                self.assertNotIn("#, fuzzy", (folder / "django.po").read_text(encoding="utf-8"))
                for key in messages:
                    text = catalog.gettext(key)
                    self.assertTrue(text.strip())
                    self.assertEqual(text, translate(key), (lang, key))
                    self.assertCountEqual(re.findall(r"%\(\w+\)s", text),
                                          re.findall(r"%\(\w+\)s", key))
                count = int(re.search(r"nplurals=(\d+)", catalog.info()["plural-forms"])[1])
                for n in (0, 1, 2, 3, 5, 11, 21, 100, 101, 1000000):
                    self.assertIn(catalog.plural(n), range(count))

    def test_localized_errors_and_form_feedback(self):
        from django.template.loader import render_to_string

        for lang, _ in settings.LANGUAGES:
            with self.subTest(lang=lang), override(lang):
                for code, heading in ((400, "Invalid request"), (403, "Access denied"),
                                      (404, "Page not found"), (500, "Service unavailable"),
                                      ("403_csrf", "Form verification failed")):
                    page = render_to_string(f"{code}.html")
                    self.assertIn(f"<h1>{translate(heading)}</h1>", page)
                self.client.cookies[settings.LANGUAGE_COOKIE_NAME] = lang
                response = self.client.post(reverse("login"), {})
                self.assertContains(response, translate("Check the form below."))
                self.assertContains(response, translate("This field is required."))
                self.assertContains(response, 'aria-invalid="true"')
                if lang != "en":
                    self.assertNotContains(response, "This field is required.")
