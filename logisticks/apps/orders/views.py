from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.access import user_can_access_order
from apps.core.permissions import IsBuyer, IsDriver
from apps.documents.services.waybill import generate_waybill_pdf
from apps.documents.models import Document
from apps.payments.services import release_escrow
from apps.tracking.models import Truck
from apps.users.models import User

from .models import Order
from .serializers import (
    OrderCreateSerializer,
    OrderSerializer,
    OrderUpdateSerializer,
    finalize_acceptance,
)


class OrderListCreateView(generics.ListCreateAPIView):
    def get_serializer_class(self):
        if self.request.method == "POST":
            return OrderCreateSerializer
        return OrderSerializer

    def get_permissions(self):
        if self.request.method == "POST":
            return [permissions.IsAuthenticated(), IsBuyer()]
        return [permissions.IsAuthenticated()]

    def get_queryset(self):
        u = self.request.user
        base = Order.objects.select_related("cargo", "buyer", "supplier", "driver", "truck").prefetch_related(
            "stops"
        )
        if u.role == User.Role.ADMIN or u.is_superuser:
            return base.all()
        if u.role == User.Role.DRIVER:
            return base.filter(
                Q(buyer=u) | Q(supplier=u) | Q(driver=u) | Q(status=Order.Status.PENDING, driver__isnull=True)
            )
        return base.filter(Q(buyer=u) | Q(supplier=u) | Q(driver=u))


class OrderDetailPatchView(generics.RetrieveUpdateAPIView):
    queryset = Order.objects.select_related("cargo", "buyer", "supplier", "driver", "truck").prefetch_related(
        "stops"
    )
    serializer_class = OrderSerializer

    def get_serializer_class(self):
        if self.request.method in ("PATCH", "PUT"):
            return OrderUpdateSerializer
        return OrderSerializer

    def get_permissions(self):
        return [permissions.IsAuthenticated()]

    def get_object(self):
        obj = super().get_object()
        if not user_can_access_order(self.request.user, obj):
            raise PermissionDenied()
        return obj


class OrderAcceptView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsDriver]

    def post(self, request):
        order_id = request.data.get("order_id")
        order = get_object_or_404(Order, pk=order_id)
        if order.status != Order.Status.PENDING:
            return Response({"detail": "Order not pending."}, status=status.HTTP_400_BAD_REQUEST)
        if not request.user.is_driver_approved:
            return Response({"detail": "Driver not approved."}, status=status.HTTP_403_FORBIDDEN)
        truck_id = request.data.get("truck_id")
        truck = get_object_or_404(Truck, pk=truck_id, driver=request.user)
        order.driver = request.user
        order.truck = truck
        finalize_acceptance(order)
        return Response(OrderSerializer(order).data)


class OrderRejectView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        order_id = request.data.get("order_id")
        order = get_object_or_404(Order, pk=order_id)
        u = request.user
        if u.role in (User.Role.BUYER, User.Role.SUPPLIER, User.Role.ADMIN) or u.is_superuser:
            if not user_can_access_order(u, order):
                return Response(status=status.HTTP_403_FORBIDDEN)
            order.status = Order.Status.CANCELLED
            order.save(update_fields=["status", "updated_at"])
            return Response({"detail": "Cancelled."})
        return Response(status=status.HTTP_403_FORBIDDEN)


class OrderStartShipmentView(APIView):
    """Driver marks in_transit + generates waybill PDF."""

    permission_classes = [permissions.IsAuthenticated, IsDriver]

    def post(self, request):
        order = get_object_or_404(Order, pk=request.data.get("order_id"))
        if order.driver_id != request.user.id:
            return Response(status=status.HTTP_403_FORBIDDEN)
        if order.status != Order.Status.ACCEPTED:
            return Response({"detail": "Must be accepted first."}, status=status.HTTP_400_BAD_REQUEST)
        from django.utils import timezone

        order.status = Order.Status.IN_TRANSIT
        order.started_at = timezone.now()
        order.save(update_fields=["status", "started_at", "updated_at"])
        pdf = generate_waybill_pdf(order)
        Document.objects.create(order=order, doc_type=Document.DocType.WAYBILL, file=pdf)
        return Response(OrderSerializer(order).data)


class OrderDeliverView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsDriver]

    def post(self, request):
        order = get_object_or_404(Order, pk=request.data.get("order_id"))
        if order.driver_id != request.user.id:
            return Response(status=status.HTTP_403_FORBIDDEN)
        if order.status != Order.Status.IN_TRANSIT:
            return Response({"detail": "Not in transit."}, status=status.HTTP_400_BAD_REQUEST)
        from django.utils import timezone

        order.status = Order.Status.DELIVERED
        order.delivered_at = timezone.now()
        order.save(update_fields=["status", "delivered_at", "updated_at"])
        release_escrow(order)
        return Response(OrderSerializer(order).data)
