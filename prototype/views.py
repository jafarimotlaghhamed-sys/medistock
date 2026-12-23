"""Fixed design fixtures. Preview requests validate input without persistence."""
from dataclasses import dataclass
from datetime import date

from django import forms
from django.core.paginator import Paginator
from django.shortcuts import render
from django.utils.translation import gettext_lazy as _
from django.views.decorators.http import require_http_methods, require_safe


@dataclass(frozen=True)
class SampleLot:
    lot: str
    item: str
    name: str
    expiry: date
    units: int
    blocked: bool = False


SAMPLE_DATE = date(2030, 4, 18)
LOTS = (
    SampleLot("0007-A", "MS-0018", _("Examination gloves"), date(2031, 2, 14), 8640),
    SampleLot("0012-B", "MS-0024", _("Sterile gauze"), date(2030, 8, 7), 3200),
    SampleLot("0031-F", "MS-0041", _("Surgical masks"), SAMPLE_DATE, 180, True),
    SampleLot("0008-C", "MS-0056", _("Alcohol wipes"), date(2030, 9, 12), 2400),
    SampleLot("0045-D", "MS-0062", _("Medical tape"), date(2030, 3, 5), 56, True),
    SampleLot("0019-E", "MS-0073", _("Cotton swabs"), date(2031, 6, 21), 1200),
)


class ReceiptPreview(forms.Form):
    lot = forms.ChoiceField(label=_("Lot"), choices=[(row.lot, row.lot) for row in LOTS],
                            widget=forms.Select(attrs={"dir": "ltr"}))
    quantity = forms.IntegerField(label=_("Quantity"), min_value=1, max_value=2**63 - 1,
                                  widget=forms.TextInput(attrs={"inputmode": "numeric", "dir": "ltr"}))
    reason = forms.CharField(label=_("Reason"), max_length=160)


@require_safe
def overview(request):
    return render(request, "prototype/overview.html", {
        "demo": True, "day": SAMPLE_DATE, "lots": LOTS[:3],
        "available": sum(row.units for row in LOTS if not row.blocked),
        "blocked": sum(row.units for row in LOTS if row.blocked), "lot_count": len(LOTS),
    })


@require_safe
def inventory(request):
    page = Paginator(LOTS, 4).get_page(request.GET.get("page"))
    return render(request, "prototype/inventory.html", {"demo": True, "lots": page, "page": page})


@require_http_methods(["GET", "HEAD", "POST"])
def receipt(request):
    form = ReceiptPreview(request.POST if request.method == "POST" else None)
    preview = form.cleaned_data if form.is_bound and form.is_valid() else None
    return render(request, "prototype/receipt.html", {"demo": True, "form": form, "preview": preview})
