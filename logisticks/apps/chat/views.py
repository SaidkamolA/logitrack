from django.shortcuts import get_object_or_404
from django.db.models import Q
from rest_framework import permissions, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.chat.models import ChatRoom, Message
from apps.chat.serializers import ChatSendSerializer, MessageSerializer
from apps.core.access import user_can_access_order
from apps.orders.models import Order


class ChatSendView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        ser = ChatSendSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        order = get_object_or_404(Order, pk=ser.validated_data["order_id"])
        if not user_can_access_order(request.user, order):
            raise PermissionDenied()
        room, _ = ChatRoom.objects.get_or_create(order=order)
        msg = Message.objects.create(room=room, sender=request.user, body=ser.validated_data["body"])
        self._notify_ws(order.pk, msg)
        return Response(MessageSerializer(msg).data, status=status.HTTP_201_CREATED)

    def _notify_ws(self, order_id, msg):
        from asgiref.sync import async_to_sync
        from channels.layers import get_channel_layer

        channel_layer = get_channel_layer()
        async_to_sync(channel_layer.group_send)(
            f"order_chat_{order_id}",
            {
                "type": "chat_message",
                "payload": {
                    "id": msg.id,
                    "sender_id": msg.sender_id,
                    "body": msg.body,
                    "created_at": msg.created_at.isoformat(),
                },
            },
        )


class ChatHistoryView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, order_id):
        order = get_object_or_404(Order, pk=order_id)
        if not user_can_access_order(request.user, order):
            raise PermissionDenied()
        room = ChatRoom.objects.filter(order=order).first()
        if not room:
            return Response({"order_id": order_id, "messages": []})
        qs = room.messages.select_related("sender").order_by("-created_at")[:100]
        data = MessageSerializer(qs, many=True).data
        return Response({"order_id": order_id, "messages": list(reversed(data))})


class ChatRoomListView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user
        orders = (
            Order.objects.select_related("cargo")
            .filter(Q(buyer=user) | Q(supplier=user) | Q(driver=user))
            .order_by("-updated_at")[:100]
        )
        order_ids = [o.id for o in orders]
        rooms = ChatRoom.objects.filter(order_id__in=order_ids).values_list("order_id", flat=True)
        room_set = set(rooms)

        data = []
        for order in orders:
            if order.id not in room_set:
                continue
            data.append(
                {
                    "order_id": order.id,
                    "cargo_title": order.cargo.title,
                    "unread_count": 0,
                }
            )
        return Response(data)
