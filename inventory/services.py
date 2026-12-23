"""Inventory writes own their ledger entries and a single transaction."""
import sqlite3
from datetime import date, timedelta
from functools import wraps
from itertools import groupby
from operator import itemgetter

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.utils import timezone

from django.db import IntegrityError, OperationalError, transaction
from django.db.models import F, Q

from src.catalog import CatalogItem as CatalogFields, required_text

from .aggregates import StockSum
from .models import Batch, CatalogItem, Kind, StockMovement
from .timezones import business_timezone


MAX_QUANTITY = 2**63 - 1


class InventoryConflict(IntegrityError):
    """An item identifier or item/lot combination is already in use."""


class InventoryBusy(RuntimeError):
    """The database could not acquire the write lock. Retry the whole operation."""


def business_date():
    return timezone.localdate(timezone=business_timezone())


def permitted(permission):
    """Check current account state and grants inside the stock transaction."""
    def decorate(operation):
        @inventory_write
        @wraps(operation)
        def run(*args, actor=None, **kwargs):
            user_model = get_user_model()
            if not isinstance(actor, user_model) or actor._state.adding or actor._state.db != "default":
                raise PermissionDenied
            current = user_model.objects.filter(pk=actor.pk, is_active=True).first()
            if current is None or not current.has_perm("inventory." + permission):
                raise PermissionDenied
            return operation(*args, actor=current, **kwargs)
        return run
    return decorate


def is_sqlite_busy(error):
    code = getattr(error.__cause__, "sqlite_errorcode", 0)
    return code & 0xff in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED)


def inventory_write(operation):
    @wraps(operation)
    def run(*args, **kwargs):
        try:
            with transaction.atomic():
                return operation(*args, **kwargs)
        except IntegrityError as error:
            if getattr(error.__cause__, "sqlite_errorcode", None) in (
                sqlite3.SQLITE_CONSTRAINT_PRIMARYKEY, sqlite3.SQLITE_CONSTRAINT_UNIQUE,
            ):
                raise InventoryConflict("Duplicate inventory identifier.") from error
            raise
        except OperationalError as error:
            if is_sqlite_busy(error):
                raise InventoryBusy("Inventory is busy. Retry the transaction.") from error
            raise
    return run


@permitted("add_catalogitem")
def create_catalog_item(item_id, name, category, min_stock, *, actor):
    CatalogFields(item_id, name, category, min_stock).validate()
    return CatalogItem.objects.create(item_id=item_id, name=name, category=category, min_stock=min_stock)


@permitted("change_catalogitem")
def update_catalog_item(item_id, name, category, min_stock, *, actor):
    CatalogFields(item_id, name, category, min_stock).validate()
    return bool(CatalogItem.objects.filter(pk=item_id).update(name=name, category=category, min_stock=min_stock))


def list_catalog_items():
    return CatalogItem.objects.order_by("pk")


def search_catalog_items(query):
    needle = required_text(query, "query").casefold()
    fields = ("item_id", "name", "category", "min_stock")
    rows = list_catalog_items().values_list(*fields).iterator(chunk_size=512)
    return [CatalogItem.from_db("default", fields, row) for row in rows
            if any(needle in field.casefold() for field in row[:3])]


@permitted("delete_catalogitem")
def delete_catalog_item(item_id, *, actor):
    count, _ = CatalogItem.objects.filter(pk=required_text(item_id, "item_id")).delete()
    return bool(count)


def _batch_id(value):
    if type(value) is not int or not 1 <= value <= MAX_QUANTITY:
        raise ValueError("Expected a positive integer batch ID.")
    return value


def _stock_inputs(quantity, reason):
    if type(quantity) is not int or not 1 <= quantity <= MAX_QUANTITY:
        raise ValueError("Quantity must be a positive signed 64-bit integer.")
    return required_text(reason, "reason").strip()


def _movement(batch_id, quantity, reason, kind, actor):
    if kind not in (Kind.RECEIPT, Kind.ISSUE, Kind.DISPOSAL):
        raise ValueError("Unsupported operational movement kind.")
    StockMovement.objects.create(batch_id=batch_id, quantity=quantity, reason=reason,
                                 movement_type=Kind(kind).direction, recorded_by=actor,
                                 movement_kind=kind)


@permitted("receive_stock")
def receive_new_batch(item_id, lot_number, quantity, expiration_date, reason, *, actor):
    reason = _stock_inputs(quantity, reason)
    expiry = date.fromisoformat(expiration_date) if isinstance(expiration_date, str) else expiration_date
    if type(expiry) is not date:
        raise ValueError("Expected an expiration date.")
    if not CatalogItem.objects.filter(pk=required_text(item_id, "item_id")).exists():
        raise ValueError("Unknown catalog item.")
    batch = Batch.objects.create(item_id=item_id, lot_number=required_text(lot_number, "lot_number").strip(),
                                 expiration_date=expiry, quantity=quantity)
    _movement(batch.pk, quantity, reason, Kind.RECEIPT, actor)
    return batch.pk


@permitted("receive_stock")
def stock_in(batch_id, quantity, reason, *, actor):
    reason = _stock_inputs(quantity, reason)
    eligible = Batch.objects.filter(pk=_batch_id(batch_id), quantity__lte=MAX_QUANTITY - quantity)
    if not eligible.update(quantity=F("quantity") + quantity):
        raise ValueError("Batch missing or quantity exceeds capacity.")
    _movement(batch_id, quantity, reason, Kind.RECEIPT, actor)


def _withdraw(eligible, batch_id, quantity, reason, kind, actor):
    if not eligible.filter(pk=_batch_id(batch_id), quantity__gte=quantity).update(quantity=F("quantity") - quantity):
        raise ValueError("Insufficient stock or ineligible batch.")
    _movement(batch_id, quantity, reason, kind, actor)


@permitted("issue_stock")
def stock_out(batch_id, quantity, reason, *, actor):
    reason = _stock_inputs(quantity, reason)
    _withdraw(Batch.objects.filter(expiration_date__gt=business_date()), batch_id, quantity, reason, Kind.ISSUE, actor)


@permitted("dispose_stock")
def dispose_expired_batch(batch_id, quantity, reason, *, actor, expected_day=None):
    reason = "DISPOSAL: " + _stock_inputs(quantity, reason)
    day = business_date()
    if expected_day is not None and expected_day != day:
        raise ValueError("Business date changed.")
    _withdraw(Batch.objects.filter(expiration_date__lte=day), batch_id, quantity, reason, Kind.DISPOSAL, actor)


def fefo_plan(item_id, quantity, today):
    """Yield proposed slices in bounded pages, on the caller's snapshot."""
    eligible = Batch.objects.filter(item_id=required_text(item_id, "item_id"), expiration_date__gt=today, quantity__gt=0)
    if type(quantity) is not int or not 1 <= quantity <= MAX_QUANTITY:
        raise ValueError("Invalid issue quantity.")
    candidates = eligible.order_by("expiration_date", "pk")
    remaining = quantity
    while remaining:
        page = list(candidates.values_list("expiration_date", "pk", "quantity", "lot_number")[:128])
        for expiry, batch_id, balance, lot in page:
            used = min(remaining, balance)
            yield batch_id, lot, expiry, balance, used
            remaining -= used
            if not remaining:
                break
        if remaining:
            if len(page) < 128:
                raise ValueError("Insufficient valid stock.")
            candidates = eligible.filter(
                Q(expiration_date__gt=expiry) | Q(expiration_date=expiry, pk__gt=batch_id)
            ).order_by("expiration_date", "pk")


@permitted("issue_stock")
def stock_out_fefo(item_id, quantity, reason, *, actor, expected_day=None, collect=True):
    reason = _stock_inputs(quantity, reason)
    day = business_date()
    if expected_day is not None and expected_day != day:
        raise ValueError("Business date changed.")
    eligible = Batch.objects.filter(item_id=item_id, expiration_date__gt=day)
    allocations = []
    for batch_id, lot, expiry, balance, used in fefo_plan(item_id, quantity, day):
        _withdraw(eligible, batch_id, used, reason, Kind.ISSUE, actor)
        if collect:
            allocations.append((batch_id, used))
    return allocations


def movement_history(item_id=None):
    rows = StockMovement.objects.select_related("batch__item").order_by("-pk")
    return rows if item_id is None else rows.filter(batch__item_id=item_id)


def reconciliation_errors():
    """Report batch IDs with an impossible running balance or a mismatched final balance."""
    rows = Batch.objects.order_by("pk", "movements__pk").values_list(
        "pk", "quantity", "movements__movement_type", "movements__quantity"
    ).iterator(chunk_size=512)
    errors = []
    for batch_id, entries in groupby(rows, key=itemgetter(0)):
        balance = 0
        negative = False
        for _, stored, direction, quantity in entries:
            if direction:
                balance += quantity if direction == "IN" else -quantity
                negative |= balance < 0
        if negative or stored != balance:
            errors.append(batch_id)
    return errors


def inventory_summary(today=None):
    today = today or business_date()
    return CatalogItem.objects.annotate(
        total_stock=StockSum("batches__quantity", default=0),
        available_stock=StockSum("batches__quantity", filter=Q(batches__expiration_date__gt=today), default=0),
        blocked_stock=StockSum("batches__quantity", filter=Q(batches__expiration_date__lte=today), default=0),
    ).order_by("name", "pk")


def low_stock_alerts(today=None):
    return inventory_summary(today).filter(available_stock__lte=F("min_stock"))


def expiration_alerts(days=30, *, today=None):
    if type(days) is not int or days < 0:
        raise ValueError("Days must be a non-negative integer.")
    today = today or business_date()
    if days > (date.max - today).days:
        raise ValueError("Alert interval exceeds the supported date range.")
    cutoff = today + timedelta(days=days)
    return Batch.objects.select_related("item").filter(quantity__gt=0, expiration_date__lte=cutoff).order_by(
        "expiration_date", "pk")
