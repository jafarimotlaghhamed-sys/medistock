from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q
from django.db.models.functions import Cast
from django.db.models.deletion import ProtectedError
from django.db.models.signals import pre_delete
from django.dispatch import receiver
from django.utils import timezone


def whole_units(field, name):
    # SQLite's integer affinity alone accepts fractional values in SQL writes.
    condition = Q(**{field: Cast(field, models.BigIntegerField())})
    return models.CheckConstraint(condition=condition, name=name)


class CatalogItem(models.Model):
    item_id = models.TextField(primary_key=True)
    name = models.TextField()
    category = models.TextField()
    min_stock = models.PositiveBigIntegerField()

    class Meta:
        constraints = [whole_units("min_stock", "inventory_whole_minimum")]


class Batch(models.Model):
    item = models.ForeignKey(CatalogItem, on_delete=models.PROTECT, related_name="batches")
    lot_number = models.TextField()
    expiration_date = models.DateField()
    quantity = models.PositiveBigIntegerField()

    class Meta:
        constraints = [
            whole_units("quantity", "inventory_whole_batch"),
            models.UniqueConstraint(fields=["item", "lot_number"], name="inventory_unique_item_lot"),
        ]
        indexes = [models.Index(fields=["item", "expiration_date", "id"])]


class Kind(models.TextChoices):
    UNCLASSIFIED = "UNCLASSIFIED"
    OPENING = "OPENING_BALANCE"
    RECEIPT = "RECEIPT"
    ISSUE = "ISSUE"
    DISPOSAL = "DISPOSAL"

    @property
    def direction(self):
        if self in (Kind.OPENING, Kind.RECEIPT):
            return "IN"
        if self in (Kind.ISSUE, Kind.DISPOSAL):
            return "OUT"
        raise ValueError("Unclassified history requires the original direction.")


class StockMovement(models.Model):
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True)
    historical = models.BooleanField(default=False)
    batch = models.ForeignKey(Batch, on_delete=models.PROTECT, related_name="movements")
    movement_type = models.CharField(max_length=3, choices=[("IN", "In"), ("OUT", "Out")])
    movement_kind = models.CharField(max_length=15, choices=Kind.choices)
    quantity = models.PositiveBigIntegerField(validators=[MinValueValidator(1)])
    reason = models.TextField()
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        permissions = [("receive_stock", "May receive stock"), ("issue_stock", "May issue stock"),
                       ("dispose_stock", "May dispose of stock")]
        constraints = [
            models.CheckConstraint(condition=Q(historical=True) | Q(recorded_by__isnull=False),
                                   name="inventory_operational_actor"),
            whole_units("quantity", "inventory_whole_movement"),
            models.CheckConstraint(condition=Q(quantity__gt=0), name="inventory_positive_movement"),
            models.CheckConstraint(
                condition=(Q(movement_type="IN", movement_kind=Kind.RECEIPT)
                           | Q(historical=True, movement_type="IN", movement_kind=Kind.OPENING)
                           | Q(movement_type="OUT", movement_kind__in=[Kind.ISSUE, Kind.DISPOSAL])
                           | Q(historical=True, movement_type__in=["IN", "OUT"], movement_kind=Kind.UNCLASSIFIED)),
                name="inventory_valid_movement",
            ),
        ]


@receiver(pre_delete, sender=StockMovement)
def protect_history(sender, instance, **kwargs):
    raise ProtectedError("Movement history must be retained.", [instance])


class LegacyImport(models.Model):
    """Receipt for the one-time bootstrap, including an empty source."""
    source_digest = models.CharField(max_length=64, unique=True)
    imported_at = models.DateTimeField(default=timezone.now)
