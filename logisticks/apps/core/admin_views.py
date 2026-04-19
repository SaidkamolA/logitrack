from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.permissions import IsAdminRole
from apps.orders.models import Order
from apps.orders.serializers import OrderSerializer
from apps.tracking.models import DriverLocation
from apps.users.models import User
from apps.users.serializers import UserSerializer


class AdminUserListView(generics.ListAPIView):
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdminRole]
    queryset = User.objects.select_related("profile").all()


class AdminDriverApproveView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsAdminRole]

    def post(self, request, pk):
        user = get_object_or_404(User, pk=pk)
        if user.role != User.Role.DRIVER:
            return Response({"detail": "Not a driver."}, status=status.HTTP_400_BAD_REQUEST)
        user.is_driver_approved = True
        user.save(update_fields=["is_driver_approved"])
        return Response(UserSerializer(user).data)


class AdminOrderListView(generics.ListAPIView):
    serializer_class = OrderSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdminRole]
    queryset = Order.objects.select_related("cargo", "buyer", "supplier", "driver", "truck").prefetch_related(
        "stops"
    )


class AdminLiveTrackingView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsAdminRole]

    def get(self, request):
        active = Order.objects.filter(status=Order.Status.IN_TRANSIT).values_list("id", flat=True)
        out = []
        for oid in active:
            loc = DriverLocation.objects.filter(order_id=oid).order_by("-recorded_at").first()
            if loc:
                out.append(
                    {
                        "order_id": oid,
                        "lat": float(loc.lat),
                        "lng": float(loc.lng),
                        "recorded_at": loc.recorded_at.isoformat(),
                        "driver_id": loc.driver_id,
                    }
                )
        return Response({"active_orders": out})


class AdminAnalyticsView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsAdminRole]

    def get(self, request):
        total = Order.objects.count()
        active_shipments = Order.objects.filter(status=Order.Status.IN_TRANSIT).count()
        completed = Order.objects.filter(status=Order.Status.DELIVERED).count()
        return Response(
            {
                "total_orders": total,
                "active_shipments": active_shipments,
                "completed_deliveries": completed,
            }
        )
