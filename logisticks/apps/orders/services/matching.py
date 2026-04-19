"""
Auto-assign best driver: approved drivers with active truck capacity >= cargo weight,
closest to pickup by last known location (if any).
"""
from decimal import Decimal

from apps.cargo.models import Cargo
from apps.tracking.models import DriverLocation, Truck
from apps.users.models import User

from ..models import Order


def find_best_driver(cargo: Cargo) -> User | None:
    weight = cargo.weight_kg
    candidates = (
        User.objects.filter(
            role=User.Role.DRIVER,
            is_driver_approved=True,
            trucks__is_active=True,
            trucks__capacity_kg__gte=weight,
        )
        .distinct()
    )
    if not candidates.exists():
        return None

    best_user = None
    best_dist = None
    plat, plng = float(cargo.pickup_lat), float(cargo.pickup_lng)

    for u in candidates:
        loc = (
            DriverLocation.objects.filter(driver=u)
            .order_by("-recorded_at")
            .first()
        )
        if not loc:
            continue
        d = _quick_dist_km(plat, plng, float(loc.lat), float(loc.lng))
        if best_dist is None or d < best_dist:
            best_dist = d
            best_user = u

    if best_user:
        return best_user
    return candidates.first()


def _quick_dist_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    from .pricing import haversine_km

    return haversine_km(lat1, lon1, lat2, lon2)


def assign_driver_if_auto(order: Order) -> bool:
    """Returns True if a driver was assigned."""
    cargo = order.cargo
    driver = find_best_driver(cargo)
    if not driver:
        return False
    truck = (
        Truck.objects.filter(driver=driver, is_active=True, capacity_kg__gte=cargo.weight_kg)
        .order_by("capacity_kg")
        .first()
    )
    if not truck:
        return False
    order.driver = driver
    order.truck = truck
    order.status = Order.Status.ACCEPTED
    order.save(update_fields=["driver", "truck", "status", "updated_at"])
    return True
