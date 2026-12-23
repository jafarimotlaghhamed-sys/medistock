"""Server-rendered confirmation of catalog and inventory service operations."""

import hashlib
import json
import re
import secrets
from datetime import date, timedelta

from django import forms
from django.conf import settings
from django.contrib.auth import BACKEND_SESSION_KEY, HASH_SESSION_KEY, SESSION_KEY, get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.sessions.backends.db import SessionStore
from django.contrib.sessions.models import Session
from django.core.exceptions import PermissionDenied
from django.core.validators import RegexValidator
from django.db import DatabaseError
from django.shortcuts import render
from django.utils import timezone
from django.utils.crypto import constant_time_compare, salted_hmac
from django.utils.translation import get_language, gettext as _, gettext_lazy
from django.views.decorators.http import require_http_methods

from . import services as stock
from .calendars import parse_day
from .models import Batch, CatalogItem
from .workspace import CAT, LOTS, cell, link, number


NONBLANK = RegexValidator(r"\S", forms.Field.default_error_messages["required"])


class WholeUnits(forms.IntegerField):
    """Keep local decimal digits exact. Reject separators, decimals and Python underscores."""

    def to_python(self, value):
        if isinstance(value, str):
            value = value.strip()
            if value and not value.isdecimal():
                raise forms.ValidationError(self.error_messages["invalid"], code="invalid")
        return super().to_python(value)


class ItemForm(forms.Form):
    item = forms.CharField(label=gettext_lazy("Item ID"), strip=False, validators=[NONBLANK],
                           widget=forms.TextInput(attrs={"dir": "ltr"}))


class MetadataForm(ItemForm):
    name = forms.CharField(label=gettext_lazy("Item name"), strip=False, validators=[NONBLANK])
    category = forms.CharField(label=gettext_lazy("Category"), strip=False, validators=[NONBLANK])
    minimum = WholeUnits(
        label=gettext_lazy("Minimum"), min_value=0, max_value=stock.MAX_QUANTITY,
        widget=forms.TextInput(attrs={"inputmode": "numeric", "dir": "ltr"}),
    )


class QuantityForm(forms.Form):
    quantity = WholeUnits(
        label=gettext_lazy("Quantity"),
        min_value=1,
        max_value=stock.MAX_QUANTITY,
        widget=forms.TextInput(attrs={"inputmode": "numeric", "dir": "ltr"}),
    )
    reason = forms.CharField(label=gettext_lazy("Reason"), widget=forms.Textarea(attrs={"rows": 2}))


class ExistingLotForm(QuantityForm):
    batch = WholeUnits(
        label=gettext_lazy("Batch ID"), min_value=1, max_value=stock.MAX_QUANTITY,
        widget=forms.TextInput(attrs={"inputmode": "numeric", "dir": "ltr"}),
    )
    field_order = ("batch", "quantity", "reason")


class IssueForm(ItemForm, QuantityForm):
    field_order = ("item", "quantity", "reason")


class NewLotForm(IssueForm):
    lot = forms.CharField(label=gettext_lazy("Lot"), widget=forms.TextInput(attrs={"dir": "ltr"}))
    calendar = forms.ChoiceField(label=gettext_lazy("Calendar"), required=False)
    expiry = forms.CharField(
        label=gettext_lazy("Expiry"), max_length=10,
        widget=forms.TextInput(attrs={"dir": "ltr", "placeholder": "YYYY-MM-DD"}),
    )
    field_order = ("item", "lot", "calendar", "expiry", "quantity", "reason")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        choices = [("gregorian", _("Gregorian"))]
        lang = get_language()
        if lang in ("fa", "ar"):
            choices.append((lang, _("Solar Hijri") if lang == "fa" else _("Hijri (Umm al-Qura)")))
            # Keep the year bounds and the example in left-to-right reading order.
            bounds = "۱۳۰۰–۱۴۹۹" if lang == "fa" else "١٤٠٢–١٥٠٠"
            self.fields["expiry"].help_text = f"\u2066YYYY-MM-DD\u2069 · {choices[1][1]} \u2066{bounds}\u2069"
        else:
            self.fields["calendar"].widget = forms.HiddenInput()
            self.fields["expiry"].label = _("Expiry") + " · " + _("Gregorian")
            self.fields["expiry"].widget = forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"})
        self.fields["calendar"].choices = choices
        self.fields["calendar"].initial = "gregorian"
        # A language change in another tab can remove the selected calendar.
        # Never redisplay its date as a valid date in a different calendar.
        if self.is_bound and self.data.get("calendar") and self.data["calendar"] not in dict(choices):
            self.data = self.data.copy()
            self.data["calendar"] = "gregorian"
            self.data["expiry"] = ""
            self.fields["expiry"].error_messages["required"] = _(
                "Enter a valid date in the selected calendar (YYYY-MM-DD)."
            )

    def clean(self):
        data = super().clean()
        calendar = data.pop("calendar", None)
        if "expiry" in data and "calendar" not in self.errors:
            try:
                data["expiry"] = parse_day(data["expiry"], calendar or "gregorian")
            except ValueError:
                self.add_error("expiry", _("Enter a valid date in the selected calendar (YYYY-MM-DD)."))
        return data


OPERATIONS = {
    "catalog_create": (MetadataForm, "add_catalogitem", gettext_lazy("Create item")),
    "catalog_edit": (MetadataForm, "change_catalogitem", gettext_lazy("Edit item")),
    "catalog_delete": (ItemForm, "delete_catalogitem", gettext_lazy("Delete item")),
    "receive_new": (NewLotForm, "receive_stock", gettext_lazy("Receive new lot")),
    "receive": (ExistingLotForm, "receive_stock", gettext_lazy("Receive existing lot")),
    "issue": (IssueForm, "issue_stock", gettext_lazy("Stock issue")),
    "dispose": (ExistingLotForm, "dispose_stock", gettext_lazy("Disposal")),
}


class ReviewError(ValueError):
    """Localized, safe feedback about a requested operation."""


def inspect_operation(op, data, day, page=1):
    """Reconstruct evidence on the transaction snapshot, including the full FEFO plan."""
    state = {"day": day.isoformat()}
    facts = []
    preview = []
    pages = 1
    warning = ""
    if "item" in data:
        item = CatalogItem.objects.filter(pk=data["item"]).first()
        if op == "catalog_create":
            if item:
                raise ReviewError(_("Item ID already exists."))
            return state, facts, preview, pages, warning
        if item is None:
            raise ReviewError(_("Item not found."))
        state["item_name"] = item.name
        facts.append((_("Item name"), cell(item.name)))
        if op in ("catalog_edit", "catalog_delete"):
            state["metadata"] = [item.name, item.category, item.min_stock]
            facts.extend([(_("Category"), cell(item.category)), (_("Minimum"), cell(item.min_stock))])
            if op == "catalog_delete" and Batch.objects.filter(item=item).exists():
                raise ReviewError(_("An item with lots cannot be deleted."))
        elif op == "receive_new":
            if Batch.objects.filter(item=item, lot_number=data["lot"]).exists():
                raise ReviewError(_("This lot already exists for the selected item."))
            if date.fromisoformat(data["expiry"]) <= day:
                warning = _("Receipt is allowed. These units will be blocked.")
        elif op == "issue":
            digest = hashlib.sha256()
            count = 0
            try:
                for bid, lot, expiry, balance, used in stock.fefo_plan(
                    item.pk, data["quantity"], day
                ):
                    digest.update(
                        json.dumps([bid, lot, expiry.isoformat(), balance, used]).encode() + b"\n"
                    )
                    if (page - 1) * 20 <= count < page * 20:
                        preview.append((lot, expiry, used, balance - used))
                    count += 1
            except ValueError:
                raise ReviewError(_("Insufficient available stock."))
            pages = (count + 19) // 20
            if page > pages:
                raise ReviewError(_("Invalid preview page."))
            state["plan"] = digest.hexdigest()
            remaining = (
                stock.inventory_summary(day).get(pk=item.pk).available_stock - data["quantity"]
            )
            facts.append((_("Available after issue"), cell(remaining)))
            state["remaining"] = remaining
    else:
        batch = Batch.objects.select_related("item").filter(pk=data["batch"]).first()
        if batch is None:
            raise ReviewError(_("Lot not found."))
        state["batch"] = [
            batch.item_id,
            batch.item.name,
            batch.lot_number,
            batch.expiration_date.isoformat(),
            batch.quantity,
        ]
        facts.extend(
            [
                (_("Item ID"), cell(batch.item_id, "id")),
                (_("Item name"), cell(batch.item.name)),
                (_("Lot"), cell(batch.lot_number, "id")),
                (_("Expiry"), cell(batch.expiration_date)),
            ]
        )
        if op == "dispose" and (batch.expiration_date > day or batch.quantity < data["quantity"]):
            raise ReviewError(_("Lot is ineligible or its balance is insufficient."))
        if op == "receive":
            if data["quantity"] > stock.MAX_QUANTITY - batch.quantity:
                raise ReviewError(_("Quantity exceeds lot capacity."))
            if batch.expiration_date <= day:
                warning = _("Receipt is allowed. These units will be blocked.")
    return state, facts, preview, pages, warning


def execute(op, d, actor, day):
    if op in ("catalog_create", "catalog_edit"):
        method = stock.create_catalog_item if op == "catalog_create" else stock.update_catalog_item
        method(d["item"], d["name"], d["category"], d["minimum"], actor=actor)
    elif op == "catalog_delete":
        stock.delete_catalog_item(d["item"], actor=actor)
    elif op == "receive_new":
        stock.receive_new_batch(
            d["item"], d["lot"], d["quantity"], d["expiry"], d["reason"], actor=actor
        )
    elif op == "issue":
        stock.stock_out_fefo(
            d["item"], d["quantity"], d["reason"], actor=actor, expected_day=day, collect=False
        )
    elif op == "receive":
        stock.stock_in(d["batch"], d["quantity"], d["reason"], actor=actor)
    elif op == "dispose":
        stock.dispose_expired_batch(
            d["batch"], d["quantity"], d["reason"], actor=actor, expected_day=day
        )


def ticket_key(token):
    return salted_hmac("medistock.inventory.confirmation", token, algorithm="sha256").hexdigest()[
        :40
    ]


@stock.inventory_write
def review(request, op, data, token, confirm, page):
    # These separate expiring rows cannot be resurrected by SessionMiddleware
    # saving an older copy of the user's login session. SQLite locks before reading.
    session_key = request.session.session_key
    login = Session.objects.filter(session_key=session_key, expire_date__gt=timezone.now()).first()
    identity = login.get_decoded() if login else {}
    if (identity.get(SESSION_KEY) != str(request.user.pk)
            or identity.get(BACKEND_SESSION_KEY) not in settings.AUTHENTICATION_BACKENDS):
        raise PermissionDenied
    owner = salted_hmac("medistock.inventory.owner", session_key).hexdigest()
    current = get_user_model().objects.filter(pk=request.user.pk, is_active=True).first()
    grants = (CAT,) if op.startswith("catalog_") else LOTS
    # AuthenticationMiddleware may have run before a password change or revocation.
    if (current is None
            or not constant_time_compare(identity.get(HASH_SESSION_KEY, ""), current.get_session_auth_hash())
            or not current.has_perms((*grants, "inventory." + OPERATIONS[op][1]))):
        raise PermissionDenied
    if token:
        record = Session.objects.filter(
            session_key=ticket_key(token), expire_date__gt=timezone.now()
        ).first()
        saved = record.get_decoded() if record else {}
        if (saved.get("owner"), saved.get("op"), saved.get("actor")) != (
            owner,
            op,
            request.user.pk,
        ):
            raise ReviewError(
                _("Confirmation expired or already used. Check history before starting again.")
            )
        data = saved["data"]
    day = stock.business_date()
    try:
        state, facts, preview, pages, warning = inspect_operation(op, data, day, page)
    except ReviewError as error:
        if not token:
            raise
        # Return the rejection so deletion commits even if balances later revert.
        record.delete()
        error.inputs = data
        return error
    if token:
        if state != saved["state"]:
            error = ReviewError(_("Inventory changed. Review a new preview."))
            error.inputs = data
            record.delete()
            return error
        if confirm:
            execute(op, data, request.user, day)
            if op.startswith("catalog_"):
                facts = []
            record.delete()
    else:
        token = secrets.token_urlsafe(32)
        payload = dict(owner=owner, actor=request.user.pk, op=op, data=data, state=state)
        Session.objects.create(
            session_key=ticket_key(token),
            session_data=SessionStore().encode(payload),
            expire_date=timezone.now() + timedelta(minutes=10),
        )
    if op in ("receive", "dispose"):
        # Report the post-write balance under the same lock on success.
        balance = (Batch.objects.values_list("quantity", flat=True).get(pk=data["batch"])
                   if confirm else state["batch"][-1])
        facts.append((_("Current balance"), cell(balance)))
    return token, data, facts, preview, pages, warning, day


def selection(op, values, day):
    """Read a single authorized record for the entry form, never for posting."""
    if op in ("receive", "dispose"):
        raw = str(values.get("batch", ""))
        if not re.fullmatch(r"\d{1,19}", raw) or int(raw) > stock.MAX_QUANTITY:
            return []
        batch = Batch.objects.select_related("item").filter(pk=int(raw)).first()
        if batch:
            return [
                (_("Batch ID"), cell(batch.pk, "id")), (_("Lot"), cell(batch.lot_number, "id")),
                (_("Item ID"), cell(batch.item_id, "id")), (_("Item name"), cell(batch.item.name)),
                (_("Expiry"), cell(batch.expiration_date)), (_("Current balance"), cell(batch.quantity)),
            ]
    elif op != "catalog_create" and values.get("item"):
        item = stock.inventory_summary(day).filter(pk=values["item"]).first()
        if item:
            return [
                (_("Item ID"), cell(item.pk, "id")), (_("Item name"), cell(item.name)),
                (_("Available"), cell(item.available_stock)), (_("Blocked"), cell(item.blocked_stock)),
                (_("Minimum"), cell(item.min_stock)),
            ]
    return []


@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def operation(request, op):
    form_type, grant, heading = OPERATIONS[op]
    grants = (CAT,) if op.startswith("catalog_") else LOTS
    if not request.user.has_perms((*grants, "inventory." + grant)):
        raise PermissionDenied
    initial = {key: request.GET[key] for key in ("item", "batch") if key in request.GET}
    if op == "catalog_edit" and request.method != "POST":
        item = CatalogItem.objects.filter(pk=initial.get("item")).first()
        if item:
            initial.update(name=item.name, category=item.category, minimum=item.min_stock)
    form = form_type(request.POST if request.method == "POST" else None, initial=initial)
    if op in ("catalog_edit", "catalog_delete") and "item" in initial:
        form.fields["item"].disabled = True
    actions = [(_("Catalog"), link("catalog"))]
    if op in ("receive", "dispose"):
        actions.append(
            (_("Select a lot"), link("batches", filter="blocked" if op == "dispose" else ""))
        )
    ctx = dict(heading=heading, form=form, actions=actions, op=op)
    status = 200
    if request.method == "POST":
        token = request.POST.get("ticket", "")
        confirm = request.POST.get("step") == "confirm"
        if confirm and not token:
            form.add_error(None, _("Review the operation before confirming."))
            status = 400
        elif token or form.is_valid():
            data = (
                {}
                if token
                else {
                    k: v.isoformat() if isinstance(v, date) else v
                    for k, v in form.cleaned_data.items()
                }
            )
            page = number(request.POST.get("preview_page", "1"))
            try:
                result = review(
                    request, op, data, token, confirm, page
                )
                if isinstance(result, ReviewError):
                    raise result
                token, data, facts, rows, pages, warning, ctx["day"] = result
            except (ReviewError, stock.InventoryBusy, stock.InventoryConflict, ValueError) as error:
                if isinstance(error, ReviewError):
                    message = str(error)
                elif isinstance(error, stock.InventoryBusy):
                    message = _("Inventory is busy. Review the current state before trying again.")
                else:
                    message = _("Inventory changed. Review a new preview.")
                if token and hasattr(error, "inputs"):
                    recovered = form_type(dict(error.inputs, calendar="gregorian"))
                    if op in ("catalog_edit", "catalog_delete"):
                        recovered.initial["item"] = error.inputs["item"]
                        recovered.fields["item"].disabled = True
                        ctx["form_action"] = link(op, item=error.inputs["item"])
                    ctx["form"] = recovered
                    ctx["stale"] = True
                    ctx["form"].add_error(None, message)
                elif token:
                    ctx["problem"] = message
                else:
                    form.add_error(None, message)
                status = 409
            except DatabaseError:
                ctx["problem"] = _(
                    "Outcome unconfirmed. Check inventory and history before any new operation."
                )
                status = 503
            else:
                ctx["fields"] = [
                    (
                        _("Expiry") if key == "expiry" else field.label,
                        cell(date.fromisoformat(data[key]) if key == "expiry" else data[key],
                             "id" if key in ("item", "lot", "batch") else "text"),
                    )
                    for key, field in form.fields.items() if key != "calendar"
                ]
                ctx.update(facts=facts, allocations=rows, preview_page=page, preview_pages=pages)
                if confirm:
                    ctx["posted"] = True
                else:
                    ctx.update(
                        ticket=token,
                        warning=warning,
                        prev=page - 1 if page > 1 else None,
                        next=page + 1 if page < pages else None,
                    )
    if not any(key in ctx for key in ("posted", "ticket", "problem")):
        ctx["day"] = stock.business_date()
        bound = ctx["form"]
        # BoundField resolves disabled fields from the trusted initial value.
        keys = {key: bound[key].value() for key in ("item", "batch") if key in bound.fields}
        ctx["facts"] = selection(op, keys, ctx["day"])
    return render(request, "operations/operation.html", ctx, status=status)
