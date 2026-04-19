from rest_framework import serializers

from apps.chat.models import ChatRoom, Message


class MessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Message
        fields = ("id", "room", "sender", "body", "created_at")
        read_only_fields = ("sender", "room", "created_at")


class ChatSendSerializer(serializers.Serializer):
    order_id = serializers.IntegerField()
    body = serializers.CharField(max_length=4000)
