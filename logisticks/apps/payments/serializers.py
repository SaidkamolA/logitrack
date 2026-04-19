from rest_framework import serializers

from .models import Escrow


class EscrowSerializer(serializers.ModelSerializer):
    class Meta:
        model = Escrow
        fields = (
            "order",
            "amount_uzs",
            "commission_uzs",
            "net_to_supplier_uzs",
            "status",
            "created_at",
            "released_at",
        )
