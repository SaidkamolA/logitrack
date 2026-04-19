from django.conf import settings
from django.db import models


class Rating(models.Model):
    order = models.ForeignKey("orders.Order", on_delete=models.CASCADE, related_name="ratings")
    from_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="ratings_given",
    )
    to_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="ratings_received",
    )
    score = models.PositiveSmallIntegerField()
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["order", "from_user"], name="unique_rating_per_party"),
        ]


class Document(models.Model):
    class DocType(models.TextChoices):
        WAYBILL = "waybill", "Waybill"
        INVOICE = "invoice", "Invoice"
        OTHER = "other", "Other"

    order = models.ForeignKey("orders.Order", on_delete=models.CASCADE, related_name="documents")
    doc_type = models.CharField(max_length=32, choices=DocType.choices, default=DocType.WAYBILL)
    file = models.FileField(upload_to="waybills/")
    checksum = models.CharField(max_length=64, blank=True)
    meta = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
