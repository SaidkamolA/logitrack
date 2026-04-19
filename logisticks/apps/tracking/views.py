from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.core.cache import cache
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework import generics, permissions, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.access import user_can_access_order, user_can_drive_order
from apps.core.permissions import IsDriver
from apps.orders.models import Order
from apps.tracking.models import DriverLocation, DriverLocationBuffer
from apps.tracking.services.geofence import maybe_alert_geofence

from .serializers import TruckSerializer


class TruckListCreateView(generics.ListCreateAPIView):
    serializer_class = TruckSerializer
    permission_classes = [permissions.IsAuthenticated, IsDriver]

    def get_queryset(self):
        return self.request.user.trucks.all()


class LocationUpdateView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsDriver]

    def post(self, request):
        order_id = request.data.get("order_id")
        order = get_object_or_404(Order.objects.select_related("cargo"), pk=order_id)
        if not user_can_drive_order(request.user, order):
            raise PermissionDenied()
        points = request.data.get("points")
        if points:
            DriverLocationBuffer.objects.create(
                order=order,
                driver=request.user,
                payload=points,
            )
            lat = lng = None
            for p in points:
                lat = float(p["lat"])
                lng = float(p["lng"])
                ts = p.get("recorded_at")
                recorded = parse_datetime(ts) if ts else timezone.now()
                DriverLocation.objects.create(
                    order=order,
                    driver=request.user,
                    lat=lat,
                    lng=lng,
                    recorded_at=recorded,
                    source=DriverLocation.Source.BUFFERED,
                )
                maybe_alert_geofence(order, lat, lng)
            if lat is not None:
                self._broadcast_throttled(order.pk, lat, lng)
            return Response({"detail": "Buffered points recorded."}, status=status.HTTP_201_CREATED)

        lat = float(request.data["lat"])
        lng = float(request.data["lng"])
        recorded_at = request.data.get("recorded_at")
        recorded = parse_datetime(recorded_at) if recorded_at else timezone.now()
        DriverLocation.objects.create(
            order=order,
            driver=request.user,
            lat=lat,
            lng=lng,
            accuracy_m=request.data.get("accuracy_m"),
            heading=request.data.get("heading"),
            speed_mps=request.data.get("speed_mps"),
            recorded_at=recorded,
            source=DriverLocation.Source.LIVE,
        )
        maybe_alert_geofence(order, lat, lng)
        self._broadcast_throttled(order.pk, lat, lng)
        return Response({"detail": "ok"}, status=status.HTTP_201_CREATED)

    def _broadcast_throttled(self, order_id: int, lat: float, lng: float):
        key = f"gps_ws_throttle:{order_id}"
        if cache.get(key):
            return
        cache.set(key, 1, timeout=7)
        channel_layer = get_channel_layer()
        async_to_sync(channel_layer.group_send)(
            f"order_tracking_{order_id}",
            {
                "type": "gps_ping",
                "lat": lat,
                "lng": lng,
                "ts": timezone.now().isoformat(),
            },
        )


class LocationHistoryView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, order_id):
        order = get_object_or_404(Order, pk=order_id)
        if not user_can_access_order(request.user, order):
            raise PermissionDenied()
        qs = DriverLocation.objects.filter(order=order).order_by("-recorded_at")[:200]
        data = [
            {
                "lat": float(x.lat),
                "lng": float(x.lng),
                "recorded_at": x.recorded_at.isoformat(),
                "source": x.source,
            }
            for x in qs
        ]
        return Response({"order_id": order_id, "points": data})
