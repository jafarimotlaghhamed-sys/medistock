from functools import lru_cache
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured


@lru_cache(maxsize=8)
def _resolve_zone(name):
    try:
        return ZoneInfo(name)
    except ZoneInfoNotFoundError as error:
        # UTC is shipped by the IANA database, including the Windows tzdata wheel.
        try:
            ZoneInfo.no_cache("UTC")
        except ZoneInfoNotFoundError:
            raise ImproperlyConfigured(
                "INVENTORY_TIME_ZONE requires IANA timezone data. Install system zoneinfo or tzdata."
            ) from error
        raise ImproperlyConfigured(f"INVENTORY_TIME_ZONE identifier {name!r} is unavailable.") from error
    except ValueError as error:
        raise ImproperlyConfigured(
            f"INVENTORY_TIME_ZONE must be an installed IANA timezone identifier, got {name!r}."
        ) from error


def business_timezone():
    name = settings.INVENTORY_TIME_ZONE
    if not isinstance(name, str):
        raise ImproperlyConfigured("INVENTORY_TIME_ZONE must be an IANA timezone identifier string.")
    return _resolve_zone(name)
