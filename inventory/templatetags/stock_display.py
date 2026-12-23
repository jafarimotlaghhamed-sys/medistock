from datetime import datetime
from functools import lru_cache

from django import template
from django.utils.formats import date_format, number_format
from django.utils.html import format_html
from django.utils.translation import get_language, gettext as _

from inventory.calendars import DIGITS, MONTHS, local_day

register = template.Library()


@register.filter
def visible_identifier(value):
    """Distinguish keys that HTML whitespace collapsing would render alike."""
    text = str(value)
    result = []
    for i, char in enumerate(text):
        if char == "\\":
            result.append("\\\\")
        elif not char.isprintable() or (
            char == " " and (i == 0 or i == len(text) - 1 or text[i - 1] == " ")
        ):
            result.append(f"\\u{ord(char):04x}" if ord(char) <= 0xffff else f"\\U{ord(char):08x}")
        else:
            result.append(char)
    return "".join(result)


@register.filter
def stock_number(value):
    """Only quantities and counts pass through this filter."""
    if value in ("", None):
        return ""
    lang = get_language()
    if lang in DIGITS:
        return format(value, ",d").translate(DIGITS[lang])
    return number_format(value, force_grouping=True)


@lru_cache(maxsize=1024)
def day_label(day, lang, dual):
    gregorian = date_format(day, "DATE_FORMAT")
    if lang not in DIGITS:
        return gregorian
    gregorian = format_html("{} {}", gregorian.translate(DIGITS[lang]), _("Gregorian"))
    if not dual:
        return gregorian
    parts = local_day(day, lang)
    if parts:
        year, month, n = parts
        primary = format_html("{} {}", f"{n} {MONTHS[lang][month - 1]} {year}".translate(DIGITS[lang]),
                              _("Solar Hijri") if lang == "fa" else _("Hijri (Umm al-Qura)"))
    else:
        primary = _("Outside the local calendar range")
    return format_html('<span>{}</span><small>{}</small>', primary, gregorian)


@register.simple_tag(takes_context=True)
def stock_date(context, value):
    """Timestamps already carry the business zone from movement_row. Dates have no zone."""
    if not value:
        return ""
    request = context.get("request")
    dual = not request or request.COOKIES.get("medistock_calendar") != "gregorian"
    lang = get_language()
    day = value
    clock = ""
    if isinstance(value, datetime):
        day = value.date()
        text = date_format(value, "TIME_FORMAT")
        clock = format_html('<bdi dir="ltr">{} {}</bdi>', text.translate(DIGITS.get(lang, {})),
                            value.tzname())
    return format_html('<time class="stock-date" datetime="{}">{}{}</time>',
                       value.isoformat(), day_label(day, lang, dual), clock)
