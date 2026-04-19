from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from apps.notifications import services as notify_svc
from apps.notifications.models import Notification

from .models import Order


@receiver(pre_save, sender=Order)
def _cache_order_status(sender, instance, **kwargs):
    if not instance.pk:
        instance._prev_status = None
        instance._prev_driver_id = None
        return
    try:
        old = Order.objects.get(pk=instance.pk)
        instance._prev_status = old.status
        instance._prev_driver_id = old.driver_id
    except Order.DoesNotExist:
        instance._prev_status = None
        instance._prev_driver_id = None


@receiver(post_save, sender=Order)
def order_notifications(sender, instance: Order, created, **kwargs):
    prev = getattr(instance, "_prev_status", None)
    status = instance.status

    buyer = instance.buyer
    supplier = instance.supplier
    driver = instance.driver
    parties = [buyer, supplier]
    if driver:
        parties.append(driver)

    if created:
        notify_svc.notify_many(
            [buyer, supplier],
            Notification.Kind.ORDER_CREATED,
            "New order",
            f"Order #{instance.pk} created",
            {"order_id": instance.pk},
        )
        return

    prev_driver = getattr(instance, "_prev_driver_id", None)
    if instance.driver_id and instance.driver_id != prev_driver:
        notify_svc.notify_many(
            [buyer, supplier, instance.driver],
            Notification.Kind.DRIVER_ASSIGNED,
            "Driver assigned",
            f"Driver assigned to order #{instance.pk}",
            {"order_id": instance.pk, "driver_id": instance.driver_id},
        )

    if prev == status:
        return

    if status == Order.Status.ACCEPTED:
        notify_svc.notify_many(
            parties,
            Notification.Kind.ORDER_ACCEPTED,
            "Order accepted",
            f"Order #{instance.pk} accepted",
            {"order_id": instance.pk},
        )
    elif status == Order.Status.IN_TRANSIT:
        notify_svc.notify_many(
            parties,
            Notification.Kind.SHIPMENT_STARTED,
            "Shipment started",
            f"Order #{instance.pk} is in transit",
            {"order_id": instance.pk},
        )
    elif status == Order.Status.DELIVERED:
        notify_svc.notify_many(
            parties,
            Notification.Kind.DELIVERED,
            "Delivered",
            f"Order #{instance.pk} delivered",
            {"order_id": instance.pk},
        )
