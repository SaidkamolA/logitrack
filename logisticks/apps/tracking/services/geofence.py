from django.conf import settings
from django.core.cache import cache

from apps.notifications import services as notify_svc
from apps.notifications.models import Notification
from apps.orders.models import Order


def check_destination_geofence(order: Order, lat: float, lng: float) -> bool:
    radius_km = float(getattr(settings, "LOGITRACK_GEOFENCE_RADIUS_KM", 2))
    dest_lat = float(order.cargo.delivery_lat)
    dest_lng = float(order.cargo.delivery_lng)
    from apps.orders.services.pricing import haversine_km

    d = haversine_km(lat, lng, dest_lat, dest_lng)
    return d <= radius_km


def maybe_alert_geofence(order: Order, lat: float, lng: float):
    if not check_destination_geofence(order, lat, lng):
        return
    key = f"geofence_alert:{order.pk}"
    if cache.get(key):
        return
    parties = [order.buyer, order.supplier]
    if order.driver:
        parties.append(order.driver)
    notify_svc.notify_many(
        parties,
        Notification.Kind.GEOFENCE,
        "Approaching destination",
        f"Vehicle for order #{order.pk} is near delivery point",
        {"order_id": order.pk, "lat": lat, "lng": lng},
    )
    cache.set(key, 1, timeout=86400)
