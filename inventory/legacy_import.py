"""One-time rehearsal with an offline synthetic v1 SQLite fixture."""
import hashlib
import sqlite3
from itertools import batched
from contextlib import closing
from datetime import UTC, date, datetime
from pathlib import Path

from django.conf import settings
from django.core.management.color import no_style
from django.db import connection

from src.catalog import required_text
from src.migration_checks import verify_inventory

from .models import Batch, CatalogItem, LegacyImport, StockMovement
from .services import inventory_write


def import_synthetic_fixture(source):
    source = Path(source).resolve(strict=True)
    data = (settings.BASE_DIR / "data").resolve()
    target = Path(connection.settings_dict["NAME"]).resolve()
    if source.is_relative_to(data) or target.is_relative_to(data) or source == target:
        raise ValueError("Rehearse with an isolated fixture and destination outside data/.")
    if source.stat().st_nlink > 1 or (target.exists() and target.stat().st_nlink > 1):
        raise ValueError("Rehearse with an isolated fixture and destination outside data/.")
    if any(Path(str(source) + suffix).exists() for suffix in ("-wal", "-shm", "-journal")):
        raise ValueError("An offline fixture without sidecars is required.")
    snapshot = source.read_bytes()
    with closing(sqlite3.connect(":memory:")) as legacy:
        legacy.deserialize(snapshot)
        legacy.execute("PRAGMA query_only=ON")
        verify_inventory(legacy, allow_unclassified=True)
        return _copy(legacy, hashlib.sha256(snapshot).hexdigest())


def _copy_rows(model, fields, rows):
    fields = fields.split()
    for chunk in batched(rows, 256):
        objects = [model(**dict(zip(fields, row, strict=True))) for row in chunk]
        model.objects.bulk_create(objects)
        keys = [obj.pk for obj in objects]
        copied = model.objects.filter(pk__in=keys).order_by("pk").values_list(*fields)
        if tuple(copied) != chunk:
            raise ValueError(f"Destination reconciliation failed for {model.__name__}.")


def _timestamp(value):
    # v1 CURRENT_TIMESTAMP is a UTC date and time. Reject incomplete evidence.
    if not isinstance(value, str) or len(value) < 19 or value[10] not in (" ", "T"):
        raise ValueError("Invalid legacy timestamp.")
    stamp = datetime.fromisoformat(value)
    return stamp if stamp.tzinfo else stamp.replace(tzinfo=UTC)


@inventory_write
def _copy(legacy, digest):
    if LegacyImport.objects.exists() or CatalogItem.objects.exists():
        raise ValueError("A fresh inventory destination is required.")
    _copy_rows(CatalogItem, "item_id name category min_stock", legacy.execute(
        "SELECT item_id,name,category,min_stock FROM items ORDER BY item_id"))
    batches = ((bid, key, required_text(lot, "lot_number"), qty, date.fromisoformat(expiry)) for bid, key, lot, qty, expiry
               in legacy.execute("SELECT batch_id,item_id,lot_number,quantity,expiration_date "
                                 "FROM batches ORDER BY batch_id"))
    _copy_rows(Batch, "id item_id lot_number quantity expiration_date", batches)
    movements = ((mid, bid, direction, kind, qty, required_text(reason, "reason"), _timestamp(stamp), True)
                 for mid, bid, direction, kind, qty, reason, stamp in legacy.execute(
        "SELECT movement_id,batch_id,movement_type,movement_kind,quantity,reason,created_at "
        "FROM stock_movements ORDER BY movement_id"))
    _copy_rows(StockMovement, "id batch_id movement_type movement_kind quantity reason created_at historical", movements)
    with connection.cursor() as cursor:
        for sql in connection.ops.sequence_reset_sql(no_style(), [Batch, StockMovement]):
            cursor.execute(sql)
    return LegacyImport.objects.create(source_digest=digest)
