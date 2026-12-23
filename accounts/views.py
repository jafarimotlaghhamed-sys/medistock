from django.conf import settings
from django.shortcuts import render
from django.views.decorators.http import require_POST
from django.views.i18n import set_language


@require_POST
def select_language(request):
    if request.POST.get("language") not in dict(settings.LANGUAGES):
        return render(request, "400.html", status=400)
    calendar = request.POST.get("display_calendar")
    if calendar is not None and calendar not in ("auto", "gregorian"):
        return render(request, "400.html", status=400)
    response = set_language(request)
    if calendar:
        response.set_cookie(
            "medistock_calendar", calendar, max_age=settings.LANGUAGE_COOKIE_AGE,
            httponly=True, secure=settings.LANGUAGE_COOKIE_SECURE, samesite="Lax",
        )
    return response
