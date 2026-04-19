from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _


class Order(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", _("Pending")
        ACCEPTED = "accepted", _("Accepted")
        IN_TRANSIT = "in_transit", _("In transit")
        DELIVERED = "delivered", _("Delivered")
        CANCELLED = "cancelled", _("Cancelled")

    cargo = models.ForeignKey("cargo.Cargo", on_delete=models.PROTECT, related_name="orders")
    buyer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="buyer_orders",
    )
    supplier = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="supplier_orders",
    )
    driver = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="driver_orders",
    )
    truck = models.ForeignKey(
        "tracking.Truck",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="orders",
    )
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING, db_index=True)
    suggested_price_uzs = models.BigIntegerField(default=0)
    agreed_price_uzs = models.BigIntegerField(null=True, blank=True)
    qr_code = models.ImageField(upload_to="order_qr/", blank=True, null=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    accepted_at = models.DateTimeField(blank=True, null=True)
    started_at = models.DateTimeField(blank=True, null=True)
    delivered_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        indexes = [
            models.Index(fields=["status", "created_at"]),
            models.Index(fields=["buyer", "status"]),
            models.Index(fields=["driver", "status"]),
        ]

    def __str__(self):
        return f"Order {self.pk}"


class OrderStop(models.Model):
    """Multi-stop route: sequence 0 = pickup, last = delivery, intermediates optional."""
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="stops")
    sequence = models.PositiveSmallIntegerField()
    address = models.CharField(max_length=512)
    lat = models.DecimalField(max_digits=9, decimal_places=6)
    lng = models.DecimalField(max_digits=9, decimal_places=6)
    planned_arrival = models.DateTimeField(blank=True, null=True)
    reached_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ["order", "sequence"]
        unique_together = [["order", "sequence"]]
