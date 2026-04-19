from django.conf import settings
from django.db import models


class Notification(models.Model):
    class Kind(models.TextChoices):
        ORDER_CREATED = "order_created", "Order created"
        ORDER_ACCEPTED = "order_accepted", "Order accepted"
        DRIVER_ASSIGNED = "driver_assigned", "Driver assigned"
        SHIPMENT_STARTED = "shipment_started", "Shipment started"
        DELIVERED = "delivered", "Delivered"
        NEW_MESSAGE = "new_message", "New message"
        GEOFENCE = "geofence", "Geofence alert"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    kind = models.CharField(max_length=32, choices=Kind.choices, db_index=True)
    title = models.CharField(max_length=255)
    body = models.TextField(blank=True)
    payload = models.JSONField(default=dict, blank=True)
    read_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["user", "read_at"])]
