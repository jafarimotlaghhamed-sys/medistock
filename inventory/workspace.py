"""Permission-scoped, bounded inventory reads for the operational workspace."""

from datetime import date, timedelta

from django.contrib.auth.decorators import login_required, permission_required
from django.core.paginator import Paginator
from django.db import OperationalError, transaction
from django.db.models import Count, F, Func, Q, TextField, Value
from django.db.models.functions import StrIndex
from django.http import Http404
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as _
from django.views.decorators.http import require_safe

from . import services
from .aggregates import StockSum
from .models import Batch, Kind
from .timezones import business_timezone

CAT = "inventory.view_catalogitem"
LOTS = (CAT, "inventory.view_batch")
LEDGER = (*LOTS, "inventory.view_stockmovement")
HORIZON = 30


def link(name, **params):
    return reverse(name, query=params)


def cell(value, kind="text", url="", *, attention=False):
    if kind == "text":
        if isinstance(value, int):
            kind = "number"
        elif isinstance(value, date):
            kind = "date"
    return {"value": value, "kind": kind, "url": url, "attention": attention}


def stock_status(batch, day):
    if not batch.quantity:
        return _("Depleted")
    if batch.expiration_date < day:
        return _("Expired")
    if batch.expiration_date == day:
        return _("Expires today")
    return _("Available")


def allowed(request, grants):
    return request.user.has_perms(grants)


def catalog_row(item):
    return [
        cell(item.pk, "id", link("item", item=item.pk)),
        cell(item.name),
        cell(item.category),
        cell(item.total_stock),
        cell(item.available_stock),
        cell(item.blocked_stock),
        cell(item.min_stock),
        cell(
            _("Low stock") if item.available_stock <= item.min_stock else _("Above minimum"),
            "status", attention=item.available_stock <= item.min_stock,
        ),
    ]


def batch_row(batch, day):
    return [
        cell(batch.lot_number, "id", link("batch", batch=batch.pk)),
        cell(batch.item_id, "id", link("item", item=batch.item_id)),
        cell(batch.item.name),
        cell(batch.expiration_date),
        cell(batch.quantity),
        cell(stock_status(batch, day), "status", attention=batch.expiration_date <= day and batch.quantity > 0),
        cell(batch.pk, "id"),
    ]


def movement_row(row):
    return [
        cell(row.pk, "id", link("movement", movement=row.pk)),
        cell(row.batch.item_id, "id", link("item", item=row.batch.item_id)),
        cell(row.batch.lot_number, "id", link("batch", batch=row.batch_id)),
        cell(kind_names()[row.movement_kind]),
        cell(_("Inbound") if row.movement_type == "IN" else _("Outbound")),
        cell(row.quantity),
        cell(row.reason),
        cell(timezone.localtime(row.created_at, business_timezone()), "timestamp"),
        cell(row.recorded_by.get_username() if row.recorded_by_id else _("Unknown actor")),
    ]


def kind_names():
    return {
        Kind.ISSUE: _("Stock issue"),
        Kind.RECEIPT: _("Stock receipt"),
        Kind.DISPOSAL: _("Disposal"),
        Kind.OPENING: _("Opening balance"),
        Kind.UNCLASSIFIED: _("Unclassified"),
    }


def catalog_headers():
    return [
        _("Item ID"),
        _("Item name"),
        _("Category"),
        _("Total"),
        _("Available"),
        _("Blocked"),
        _("Minimum"),
        _("Status"),
    ]


def batch_headers():
    return [
        _("Lot"),
        _("Item ID"),
        _("Item name"),
        _("Expiry"),
        _("Quantity"),
        _("Status"),
        _("Batch ID"),
    ]


def history_headers():
    return [
        _("Movement ID"),
        _("Item ID"),
        _("Lot"),
        _("Movement kind"),
        _("Direction"),
        _("Quantity"),
        _("Reason"),
        _("Recorded at"),
        _("Recorded by"),
    ]


def labeled(headers, row):
    return [dict(c, label=label) for label, c in zip(headers, row, strict=True)]


def list_page(
    request, title, rows, headers, format_row, fields, filters, sorts, actions=(), note="", day=None,
    cutoff=None, scope=(),
):
    query = request.GET.get("q", "").strip()
    if query:
        # Match the domain's Unicode substring semantics before counting or slicing.
        matches = Q()
        needle = Value(query.casefold())
        for index, field in enumerate(fields):
            alias = f"search_text_{index}"
            folded = Func(F(field), function="medistock_casefold", output_field=TextField())
            # Literal INSTR avoids SQLite's escaped LIKE pattern size limit.
            rows = rows.alias(**{alias: StrIndex(folded, needle)})
            matches |= Q(**{alias + "__gt": 0})
        rows = rows.filter(matches)
    status = request.GET.get("filter", "")
    if status in filters:
        rows = rows.filter(filters[status][1])
    order = request.GET.get("sort", "")
    selected = sorts.get(order, next(iter(sorts.values())))
    page = Paginator(rows.order_by(*selected[1]), 20).get_page(request.GET.get("page"))
    return render(
        request,
        "operations/register.html",
        {
            "heading": title,
            "headers": headers,
            "rows": [labeled(headers, format_row(row)) for row in page],
            "page": page,
            "actions": actions,
            "note": note,
            "day": day,
            "cutoff": cutoff,
            "query": query,
            "scope": scope,
            "filters": [(key, value[0]) for key, value in filters.items()],
            "sorts": [(key, value[0]) for key, value in sorts.items()],
        },
    )


def item_actions(request, item=None):
    actions = []
    if item is None:
        if request.user.has_perm("inventory.add_catalogitem"):
            actions.append((_("Create item"), link("catalog_create")))
        return actions
    for grant, route, title in [
        ("change_catalogitem", "catalog_edit", _("Edit item")),
        ("delete_catalogitem", "catalog_delete", _("Delete item")),
    ]:
        if request.user.has_perm("inventory." + grant) and (
            route != "catalog_delete" or not item.batches.exists()
        ):
            actions.append((title, link(route, item=item.pk)))
    if allowed(request, LOTS):
        actions.append((_("Related lots"), link("batches", item=item.pk)))
        for perm, route, title in [
            ("receive_stock", "receive_new", _("Receive new lot")),
            ("issue_stock", "issue", _("Stock issue")),
        ]:
            if request.user.has_perm("inventory." + perm):
                actions.append((title, link(route, item=item.pk)))
    if allowed(request, LEDGER):
        actions.append((_("Movement history"), link("history", item=item.pk)))
    return actions


@login_required
@permission_required(CAT, raise_exception=True)
@require_safe
def catalog(request, alerts=False):
    day = services.business_date()
    rows = services.low_stock_alerts(day) if alerts else services.inventory_summary(day)
    return list_page(
        request,
        _("Low-stock alerts") if alerts else _("Catalog"),
        rows,
        catalog_headers(),
        catalog_row,
        ("item_id", "name", "category"),
        {"low": (_("Low stock"), Q(available_stock__lte=F("min_stock")))},
        {
            "name": (_("Item name"), ("name", "pk")),
            "id": (_("Item ID"), ("pk",)),
            "stock": (_("Available"), ("available_stock", "pk")),
        },
        item_actions(request), day=day,
    )


def number(value):
    if isinstance(value, str) and len(value) <= 19 and value.isdecimal():
        n = int(value)
        if 0 < n <= services.MAX_QUANTITY:
            return n
    raise Http404


def detail(request, title, headers, row, actions, split, day=None):
    row[0]["url"] = ""
    return render(
        request,
        "operations/detail.html",
        {"heading": title, "identity": list(zip(headers[:split], row[:split])),
         "fields": list(zip(headers[split:], row[split:])), "actions": actions, "day": day},
    )


@login_required
@permission_required(CAT, raise_exception=True)
@require_safe
def item(request):
    day = services.business_date()
    obj = get_object_or_404(services.inventory_summary(day), pk=request.GET.get("item"))
    return detail(
        request, obj.name, catalog_headers(), catalog_row(obj), item_actions(request, obj), 3, day
    )


def batch_filters(day):
    return {
        "available": (_("Available"), Q(quantity__gt=0, expiration_date__gt=day)),
        "expired": (_("Expired"), Q(quantity__gt=0, expiration_date__lt=day)),
        "today": (_("Expires today"), Q(quantity__gt=0, expiration_date=day)),
        "soon": (
            _("Next 30 days"),
            Q(
                quantity__gt=0,
                expiration_date__gt=day,
                expiration_date__lte=day + timedelta(days=HORIZON),
            ),
        ),
        "blocked": (_("Blocked"), Q(quantity__gt=0, expiration_date__lte=day)),
        "empty": (_("Depleted"), Q(quantity=0)),
    }


@login_required
@permission_required(LOTS, raise_exception=True)
@require_safe
def batches(request, alerts=False):
    day = services.business_date()
    rows = (
        services.expiration_alerts(HORIZON, today=day)
        if alerts
        else Batch.objects.select_related("item")
    )
    scope = []
    if "item" in request.GET:
        rows = rows.filter(item_id=request.GET["item"])
        scope.append(("item", _("Item ID"), request.GET["item"]))
    return list_page(
        request,
        _("Expiration alerts") if alerts else _("Batch register"),
        rows,
        batch_headers(),
        lambda b: batch_row(b, day),
        ("item__item_id", "item__name", "lot_number"),
        batch_filters(day),
        {
            "expiry": (_("Expiry"), ("expiration_date", "pk")),
            "lot": (_("Lot"), ("lot_number", "pk")),
        },
        day=day,
        scope=scope,
        cutoff=day + timedelta(days=HORIZON) if alerts or request.GET.get("filter") == "soon" else None,
        note=(
            _("Positive balances due through the next 30 days, including overdue lots.")
            if alerts
            else ""
        ),
    )


@login_required
@permission_required(LOTS, raise_exception=True)
@require_safe
def batch(request):
    obj = get_object_or_404(
        Batch.objects.select_related("item"), pk=number(request.GET.get("batch"))
    )
    day = services.business_date()
    actions = []
    if request.user.has_perm("inventory.receive_stock"):
        actions.append((_("Receive existing lot"), link("receive", batch=obj.pk)))
    if (
        obj.quantity
        and obj.expiration_date <= day
        and request.user.has_perm("inventory.dispose_stock")
    ):
        actions.append((_("Disposal"), link("dispose", batch=obj.pk)))
    if allowed(request, LEDGER):
        actions.append((_("Movement history"), link("history", batch=obj.pk)))
    return detail(request, obj.lot_number, batch_headers(), batch_row(obj, day), actions, 3, day)


@login_required
@permission_required(LEDGER, raise_exception=True)
@require_safe
def history(request):
    rows = services.movement_history(request.GET.get("item")).select_related(
        "recorded_by", "batch__item"
    )
    scope = []
    if "item" in request.GET:
        scope.append(("item", _("Item ID"), request.GET["item"]))
    if "batch" in request.GET:
        batch_id = number(request.GET["batch"])
        rows = rows.filter(batch_id=batch_id)
        scope.append(("batch", _("Batch ID"), str(batch_id)))
    return list_page(
        request,
        _("Movement history"),
        rows,
        history_headers(),
        movement_row,
        ("batch__item__item_id", "batch__lot_number", "reason", "recorded_by__username"),
        {k: (label, Q(movement_kind=k)) for k, label in kind_names().items()},
        {"recent": (_("Newest first"), ("-pk",)), "first": (_("Oldest first"), ("pk",))},
        note=str(business_timezone()),
        scope=scope,
    )


@login_required
@permission_required(LEDGER, raise_exception=True)
@require_safe
def movement(request):
    obj = get_object_or_404(
        services.movement_history().select_related("batch__item", "recorded_by"),
        pk=number(request.GET.get("movement")),
    )
    return detail(
        request,
        _("Movement details"),
        history_headers(),
        movement_row(obj),
        [(_("Movement history"), link("history"))], 3,
    )


@login_required
@require_safe
def dashboard(request):
    try:
        return _dashboard(request)
    except OperationalError as error:
        if not services.is_sqlite_busy(error):
            raise
        return render(
            request, "components/error_page.html",
            {"code": 503, "heading": _("Inventory is busy. Review the current state before trying again.")},
            status=503,
        )


def _dashboard(request):
    day = services.business_date()
    metrics = []
    recent = []
    actions = []
    # IMMEDIATE provides one consistent snapshot for the related reads on SQLite.
    if request.user.has_perm(CAT):
        actions.extend(item_actions(request))
        if allowed(request, LOTS):
            for grant, route, title in (
                ("receive_stock", "receive_new", _("Receive new lot")),
                ("receive_stock", "receive", _("Receive existing lot")),
                ("issue_stock", "issue", _("Stock issue")),
                ("dispose_stock", "dispose", _("Disposal")),
            ):
                if request.user.has_perm("inventory." + grant):
                    actions.append((title, link(route)))
        with transaction.atomic():
            metrics.append(
                (_("Low-stock items"), services.low_stock_alerts(day).count(), link("low_alerts"), "alert")
            )
            if allowed(request, LOTS):
                filters = batch_filters(day)
                measures = {"tracked": Count("pk")}
                for key in ("available", "blocked", "expired", "today", "soon"):
                    measures[key] = StockSum("quantity", filter=filters[key][1], default=0)
                totals = Batch.objects.aggregate(**measures)
                metrics.append((_("Tracked lots"), totals["tracked"], link("batches"), "layers"))
                units = {
                    "available": _("Available units"),
                    "blocked": _("Blocked units"),
                    "expired": _("Expired units"),
                    "today": _("Units expiring today"),
                    "soon": _("Units expiring in the next 30 days"),
                }
                for key, label in units.items():
                    icon = "check" if key == "available" else "clock"
                    metrics.append((label, totals[key], link("batches", filter=key), icon))
            if allowed(request, LEDGER):
                recent = [
                    labeled(history_headers(), movement_row(row))
                    for row in services.movement_history().select_related(
                        "batch__item", "recorded_by"
                    )[:5]
                ]
    return render(
        request,
        "home.html",
        {"metrics": metrics, "day": day, "recent": recent, "headers": history_headers(), "actions": actions},
    )
