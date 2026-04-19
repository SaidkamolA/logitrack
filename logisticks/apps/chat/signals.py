from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.notifications import services as notify_svc
from apps.notifications.models import Notification
from apps.orders.models import Order

from .models import Message


@receiver(post_save, sender=Message)
def notify_new_chat_message(sender, instance: Message, created, **kwargs):
    if not created:
        return
    order_id = instance.room.order_id
    order = Order.objects.select_related("buyer", "supplier", "driver").get(pk=order_id)
    recipients = [order.buyer, order.supplier]
    if order.driver:
        recipients.append(order.driver)
    recipients = [u for u in recipients if u and u.id != instance.sender_id]
    if not recipients:
        return
    notify_svc.notify_many(
        recipients,
        Notification.Kind.NEW_MESSAGE,
        "New chat message",
        instance.body[:200],
        {"order_id": order_id, "message_id": instance.id},
    )
