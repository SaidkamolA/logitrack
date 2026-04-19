from rest_framework import serializers

from apps.orders.services.pricing import suggest_price_uzs

from .models import Cargo


class CargoSerializer(serializers.ModelSerializer):
    suggested_price_uzs = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Cargo
        fields = (
            "id",
            "owner",
            "title",
            "description",
            "cargo_type",
            "weight_kg",
            "volume_m3",
            "price_uzs",
            "pickup_address",
            "pickup_lat",
            "pickup_lng",
            "delivery_address",
            "delivery_lat",
            "delivery_lng",
            "pickup_window_start",
            "pickup_window_end",
            "status",
            "suggested_price_uzs",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("owner", "suggested_price_uzs", "created_at", "updated_at")

    def get_suggested_price_uzs(self, obj):
        return suggest_price_uzs(
            float(obj.pickup_lat),
            float(obj.pickup_lng),
            float(obj.delivery_lat),
            float(obj.delivery_lng),
            obj.weight_kg,
        )

    def create(self, validated_data):
        validated_data["owner"] = self.context["request"].user
        return super().create(validated_data)
