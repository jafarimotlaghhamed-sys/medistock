from django.contrib.auth.decorators import login_required, permission_required
from django.shortcuts import render
from django.core.paginator import Paginator
from django.views.decorators.http import require_safe

from .services import inventory_summary


@login_required
@permission_required("inventory.view_catalogitem", raise_exception=True)
@require_safe
def summary(request):
    page = Paginator(inventory_summary(), 20).get_page(request.GET.get("page"))
    return render(request, "inventory_summary.html", {"items": page, "page": page})
