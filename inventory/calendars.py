"""Bounded civil-day lookups for presentation and explicitly selected receipt input."""

import re
from bisect import bisect_right
from datetime import date
from itertools import accumulate

from .calendar_data import LEAP_YEARS, UMM_AL_QURA

MONTHS = {
    "fa": "فروردین اردیبهشت خرداد تیر مرداد شهریور مهر آبان آذر دی بهمن اسفند".split(),
    "ar": ("محرم", "صفر", "ربيع الأول", "ربيع الآخر", "جمادى الأولى", "جمادى الآخرة",
           "رجب", "شعبان", "رمضان", "شوال", "ذو القعدة", "ذو الحجة"),
}
DIGITS = {
    "fa": str.maketrans("0123456789,", "۰۱۲۳۴۵۶۷۸۹٬"),
    "ar": str.maketrans("0123456789,", "٠١٢٣٤٥٦٧٨٩٬"),
}
FIRST_YEAR = {"fa": 1300, "ar": 1402}
# The last boundary is exclusive. Never extrapolate a month from its neighbors.
STARTS = {
    "fa": tuple(accumulate(
        (length for year in range(1300, 1500)
         for length in (31,) * 6 + (30,) * 5 + (29 + (year in LEAP_YEARS),)),
        initial=date(1921, 3, 21).toordinal(),
    )),
    "ar": tuple(accumulate(
        (29 + int(bit) for bit in UMM_AL_QURA), initial=date(1981, 10, 28).toordinal(),
    )),
}


def local_day(day, calendar):
    ordinal = day.toordinal()
    starts = STARTS[calendar]
    if not starts[0] <= ordinal < starts[-1]:
        return None
    index = bisect_right(starts, ordinal) - 1
    year, month = divmod(index, 12)
    return FIRST_YEAR[calendar] + year, month + 1, ordinal - starts[index] + 1


def parse_day(text, calendar):
    """No calendar inference from the magnitude of the year or the current locale."""
    if not re.fullmatch(r"\d{4}([-/])\d{2}\1\d{2}", text):
        raise ValueError
    year, month, day = map(int, re.split("[-/]", text))
    if calendar == "gregorian":
        return date(year, month, day)
    if calendar not in STARTS or not 1 <= month <= 12:
        raise ValueError
    starts = STARTS[calendar]
    index = (year - FIRST_YEAR[calendar]) * 12 + month - 1
    if not 0 <= index < len(starts) - 1 or not 1 <= day <= starts[index + 1] - starts[index]:
        raise ValueError
    return date.fromordinal(starts[index] + day - 1)
