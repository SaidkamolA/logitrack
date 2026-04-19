"""
Smart pricing suggestion: base + distance * per_km + weight * per_kg (UZS).
Distance is haversine between pickup and delivery from cargo/order context.
"""
import math
from decimal import Decimal

from django.conf import settings


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlmb = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return r * c


def suggest_price_uzs(
    pickup_lat: float,
    pickup_lng: float,
    delivery_lat: float,
    delivery_lng: float,
    weight_kg: Decimal | float,
) -> int:
    dist = haversine_km(pickup_lat, pickup_lng, delivery_lat, delivery_lng)
    w = float(weight_kg)
    base = int(getattr(settings, "LOGITRACK_PRICING_BASE_UZS", 50_000))
    per_km = int(getattr(settings, "LOGITRACK_PRICING_PER_KM_UZS", 8_000))
    per_kg = int(getattr(settings, "LOGITRACK_PRICING_PER_KG_UZS", 500))
    total = base + dist * per_km + w * per_kg
    return int(round(total))
