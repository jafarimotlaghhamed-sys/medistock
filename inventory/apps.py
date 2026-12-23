from django.apps import AppConfig
from django.db.backends.signals import connection_created

from .aggregates import register_stock_sum
from .timezones import business_timezone


def register_inventory_functions(sender, connection, **kwargs):
    register_stock_sum(sender, connection, **kwargs)
    if connection.vendor == "sqlite":
        connection.connection.create_function(
            "medistock_casefold", 1, lambda text: text.casefold() if text is not None else None,
            deterministic=True,
        )


class InventoryConfig(AppConfig):
    name = "inventory"

    def ready(self):
        business_timezone()
        connection_created.connect(register_inventory_functions, dispatch_uid="inventory.functions")
