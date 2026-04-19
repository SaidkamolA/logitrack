from rest_framework import serializers

from .models import Rating


class RatingSerializer(serializers.ModelSerializer):
    order_id = serializers.IntegerField(write_only=True)
    to_user_id = serializers.IntegerField(write_only=True)

    class Meta:
        model = Rating
        fields = ("id", "order_id", "to_user_id", "from_user", "to_user", "score", "comment", "created_at")
        read_only_fields = ("from_user", "to_user", "created_at")

    def validate_score(self, value):
        if value < 1 or value > 5:
            raise serializers.ValidationError("Score must be 1–5.")
        return value
