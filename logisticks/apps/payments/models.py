from django.db import models


class Escrow(models.Model):
    class Status(models.TextChoices):
        HELD = "held", "Held"
        RELEASED = "released", "Released"
        REFUNDED = "refunded", "Refunded"

    order = models.OneToOneField("orders.Order", on_delete=models.CASCADE, related_name="escrow")
    amount_uzs = models.BigIntegerField()
    commission_uzs = models.BigIntegerField(default=0)
    net_to_supplier_uzs = models.BigIntegerField(default=0)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.HELD, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    released_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        verbose_name_plural = "escrows"
