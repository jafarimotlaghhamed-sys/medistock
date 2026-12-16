"""Exact stock totals for SQLite's signed 64-bit SQLite/Python interface."""
from django.db.models import Sum


class SQLiteStockSum:
    def __init__(self):
        self.total = 0

    def step(self, quantity):
        if quantity is not None:  # LEFT JOIN for an item without batches
            self.total += quantity

    def finalize(self):
        if self.total <= 2**63 - 1:
            return self.total
        # A BLOB compares above every INTEGER min_stock without numeric coercion.
        # 39 decimal digits cover a full rowid space of signed-bigint quantities.
        # Equal width also preserves ORDER BY among oversized totals. Django's
        # integer-field converter decodes the decimal bytes as an exact int.
        return f"{self.total:039d}".encode("ascii")


def register_stock_sum(sender, connection, **kwargs):
    if connection.vendor == "sqlite":
        connection.connection.create_aggregate("medistock_stock_sum", 1, SQLiteStockSum)


class StockSum(Sum):
    def as_sqlite(self, compiler, connection, **extra_context):
        return self.as_sql(compiler, connection, function="medistock_stock_sum", **extra_context)
