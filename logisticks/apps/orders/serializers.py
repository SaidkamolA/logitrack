from django.utils import timezone
from rest_framework import serializers

from apps.cargo.models import Cargo
from apps.documents.services.qr import generate_order_qr
from apps.orders.models import Order, OrderStop
from apps.orders.services.pricing import suggest_price_uzs
from apps.payments.services import create_escrow_for_order
from apps.users.models import User


class OrderStopSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderStop
        fields = ("id", "sequence", "address", "lat", "lng", "planned_arrival", "reached_at")


class OrderSerializer(serializers.ModelSerializer):
    stops = OrderStopSerializer(many=True, read_only=True)
    suggested_driver_id = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Order
        fields = (
            "id",
            "cargo",
            "buyer",
            "supplier",
            "driver",
            "truck",
            "status",
            "suggested_price_uzs",
            "agreed_price_uzs",
            "qr_code",
            "notes",
            "stops",
            "suggested_driver_id",
            "created_at",
            "updated_at",
            "accepted_at",
            "started_at",
            "delivered_at",
        )
        read_only_fields = (
            "buyer",
            "supplier",
            "driver",
            "truck",
            "suggested_price_uzs",
            "qr_code",
            "created_at",
            "updated_at",
            "accepted_at",
            "started_at",
            "delivered_at",
            "suggested_driver_id",
        )

    def get_suggested_driver_id(self, obj):
        from apps.orders.services.matching import find_best_driver

        d = find_best_driver(obj.cargo)
        return d.id if d else None


class OrderCreateSerializer(serializers.ModelSerializer):
    stops = OrderStopSerializer(many=True, required=False)
    cargo_id = serializers.PrimaryKeyRelatedField(
        queryset=Cargo.objects.filter(status=Cargo.Status.OPEN),
        source="cargo",
    )
    agreed_price_uzs = serializers.IntegerField(required=False)

    class Meta:
        model = Order
        fields = ("cargo_id", "notes", "stops", "agreed_price_uzs")

    def create(self, validated_data):
        stops = validated_data.pop("stops", [])
        cargo = validated_data.pop("cargo")
        notes = validated_data.pop("notes", "")
        agreed = validated_data.pop("agreed_price_uzs", None)
        buyer = self.context["request"].user
        if buyer.role != User.Role.BUYER:
            raise serializers.ValidationError("Only buyers can create orders.")
        suggested = suggest_price_uzs(
            float(cargo.pickup_lat),
            float(cargo.pickup_lng),
            float(cargo.delivery_lat),
            float(cargo.delivery_lng),
            cargo.weight_kg,
        )
        order = Order.objects.create(
            cargo=cargo,
            buyer=buyer,
            supplier=cargo.owner,
            suggested_price_uzs=suggested,
            agreed_price_uzs=agreed if agreed is not None else cargo.price_uzs,
            notes=notes,
            status=Order.Status.PENDING,
        )
        for s in stops:
            ser = OrderStopSerializer(data=s)
            ser.is_valid(raise_exception=True)
            OrderStop.objects.create(order=order, **ser.validated_data)
        if not stops:
            OrderStop.objects.create(
                order=order,
                sequence=0,
                address=cargo.pickup_address,
                lat=cargo.pickup_lat,
                lng=cargo.pickup_lng,
            )
            OrderStop.objects.create(
                order=order,
                sequence=1,
                address=cargo.delivery_address,
                lat=cargo.delivery_lat,
                lng=cargo.delivery_lng,
            )
        return order


class OrderUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Order
        fields = ("notes", "agreed_price_uzs", "status")

    def validate(self, attrs):
        user = self.context["request"].user
        order = self.instance
        if attrs.get("status") == Order.Status.CANCELLED:
            if user.role not in (User.Role.BUYER, User.Role.SUPPLIER, User.Role.ADMIN) and not user.is_superuser:
                raise serializers.ValidationError("Not allowed to cancel.")
        return attrs


def finalize_acceptance(order: Order):
    order.status = Order.Status.ACCEPTED
    order.accepted_at = timezone.now()
    if not order.qr_code:
        f = generate_order_qr(order.pk)
        order.qr_code.save(f.name, f, save=False)
    order.save()
    create_escrow_for_order(order)
