"""Use explicitly with runserver on loopback. No database or session backend is used."""
from medistock_web.settings import *  # noqa: F403

ROOT_URLCONF = "prototype.urls"
DATABASES = {"default": {"ENGINE": "django.db.backends.dummy"}}
LANGUAGE_COOKIE_NAME = "medistock_preview_language"
CSRF_COOKIE_NAME = "medistock_preview_csrf"
INSTALLED_APPS = ["django.contrib.staticfiles"]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [BASE_DIR / "templates", BASE_DIR / "prototype" / "templates"],
    "OPTIONS": {
        "context_processors": ["django.template.context_processors.request"],
        "libraries": {"stock_display": "inventory.templatetags.stock_display"},
    },
}]
