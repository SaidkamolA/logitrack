from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _


class Cargo(models.Model):
    class CargoType(models.TextChoices):
        GENERAL = "general", _("General")
        REFRIGERATED = "refrigerated", _("Refrigerated")
        BULK = "bulk", _("Bulk")
        HAZARDOUS = "hazardous", _("Hazardous")
        OVERSIZED = "oversized", _("Oversized")

    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        OPEN = "open", _("Open")
        ASSIGNED = "assigned", _("Assigned")
        CLOSED = "closed", _("Closed")

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="cargo_listings",
    )
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    cargo_type = models.CharField(max_length=32, choices=CargoType.choices, db_index=True)
    weight_kg = models.DecimalField(max_digits=12, decimal_places=2)
    volume_m3 = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    price_uzs = models.BigIntegerField(help_text=_("Expected price in UZS"))
    pickup_address = models.CharField(max_length=512)
    pickup_lat = models.DecimalField(max_digits=9, decimal_places=6)
    pickup_lng = models.DecimalField(max_digits=9, decimal_places=6)
    delivery_address = models.CharField(max_length=512)
    delivery_lat = models.DecimalField(max_digits=9, decimal_places=6)
    delivery_lng = models.DecimalField(max_digits=9, decimal_places=6)
    pickup_window_start = models.DateTimeField(null=True, blank=True)
    pickup_window_end = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.OPEN, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "cargo"
        indexes = [
            models.Index(fields=["cargo_type", "status"]),
            models.Index(fields=["price_uzs"]),
            models.Index(fields=["weight_kg"]),
        ]

    def __str__(self):
        return self.title
