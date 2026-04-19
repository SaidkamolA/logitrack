from rest_framework import serializers

from apps.tracking.models import Truck


class TruckSerializer(serializers.ModelSerializer):
    class Meta:
        model = Truck
        fields = ("id", "driver", "plate_number", "capacity_kg", "truck_type", "is_active", "created_at")
        read_only_fields = ("driver", "created_at")

    def create(self, validated_data):
        validated_data["driver"] = self.context["request"].user
        return super().create(validated_data)
