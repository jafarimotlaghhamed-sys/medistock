from django.apps import AppConfig
from django.db.backends.signals import connection_created

from .aggregates import register_stock_sum
from .timezones import business_timezone


class InventoryConfig(AppConfig):
    name = "inventory"

    def ready(self):
        business_timezone()
        connection_created.connect(register_stock_sum, dispatch_uid="inventory.stock_sum")
