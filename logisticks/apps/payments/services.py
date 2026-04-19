from django.conf import settings

from apps.payments.models import Escrow
from apps.orders.models import Order


def create_escrow_for_order(order: Order) -> Escrow:
    amount = int(order.agreed_price_uzs or order.cargo.price_uzs)
    pct = float(getattr(settings, "LOGITRACK_PLATFORM_COMMISSION_PERCENT", 10))
    commission = int(round(amount * pct / 100))
    net = max(amount - commission, 0)
    escrow, _ = Escrow.objects.update_or_create(
        order=order,
        defaults={
            "amount_uzs": amount,
            "commission_uzs": commission,
            "net_to_supplier_uzs": net,
            "status": Escrow.Status.HELD,
        },
    )
    return escrow


def release_escrow(order: Order) -> Escrow | None:
    try:
        esc = order.escrow
    except Escrow.DoesNotExist:
        return None
    from django.utils import timezone

    esc.status = Escrow.Status.RELEASED
    esc.released_at = timezone.now()
    esc.save(update_fields=["status", "released_at"])
    return esc
