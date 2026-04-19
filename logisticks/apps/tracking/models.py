from django.conf import settings
from django.db import models


class Truck(models.Model):
    driver = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="trucks",
    )
    plate_number = models.CharField(max_length=32, unique=True)
    capacity_kg = models.DecimalField(max_digits=12, decimal_places=2)
    truck_type = models.CharField(max_length=64, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["driver", "is_active"])]

    def __str__(self):
        return self.plate_number


class DriverLocation(models.Model):
    class Source(models.TextChoices):
        LIVE = "live", "Live"
        BUFFERED = "buffered", "Buffered"

    order = models.ForeignKey("orders.Order", on_delete=models.CASCADE, related_name="locations")
    driver = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="driver_locations",
    )
    lat = models.DecimalField(max_digits=9, decimal_places=6)
    lng = models.DecimalField(max_digits=9, decimal_places=6)
    accuracy_m = models.FloatField(null=True, blank=True)
    heading = models.FloatField(null=True, blank=True)
    speed_mps = models.FloatField(null=True, blank=True)
    recorded_at = models.DateTimeField(db_index=True)
    source = models.CharField(max_length=16, choices=Source.choices, default=Source.LIVE)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["order", "-recorded_at"]),
            models.Index(fields=["driver", "-recorded_at"]),
        ]


class DriverLocationBuffer(models.Model):
    """Raw offline batch before merge into DriverLocation."""
    order = models.ForeignKey("orders.Order", on_delete=models.CASCADE, related_name="location_buffers")
    driver = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="location_buffers",
    )
    payload = models.JSONField()
    received_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(blank=True, null=True)
