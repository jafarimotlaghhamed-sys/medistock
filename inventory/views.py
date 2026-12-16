from django.contrib.auth.decorators import login_required, permission_required
from django.shortcuts import render
from django.views.decorators.http import require_safe

from .services import inventory_summary


@login_required
@permission_required("inventory.view_catalogitem", raise_exception=True)
@require_safe
def summary(request):
    return render(request, "inventory_summary.html", {"items": inventory_summary()})
