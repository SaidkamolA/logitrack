from django.contrib.auth import get_user_model

from apps.orders.models import Order

User = get_user_model()


def user_can_access_order(user, order: Order) -> bool:
    if not user or not user.is_authenticated:
        return False
    if getattr(user, "role", None) == User.Role.ADMIN or user.is_superuser:
        return True
    if user.id in {order.buyer_id, order.supplier_id, order.driver_id}:
        return True
    if (
        getattr(user, "role", None) == User.Role.DRIVER
        and order.status == Order.Status.PENDING
        and order.driver_id is None
    ):
        return True
    return False


def user_can_drive_order(user, order: Order) -> bool:
    if not user or not user.is_authenticated:
        return False
    if getattr(user, "role", None) != User.Role.DRIVER:
        return False
    return order.driver_id == user.id
