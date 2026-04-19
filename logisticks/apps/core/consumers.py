import json

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer
from django.contrib.auth.models import AnonymousUser

from apps.core.access import user_can_access_order
from apps.orders.models import Order


@database_sync_to_async
def _order_participant(user, order_id: int) -> bool:
    try:
        order = Order.objects.get(pk=order_id)
    except Order.DoesNotExist:
        return False
    return user_can_access_order(user, order)


class OrderTrackingConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.order_id = int(self.scope["url_route"]["kwargs"]["order_id"])
        user = self.scope["user"]
        if isinstance(user, AnonymousUser) or not await _order_participant(user, self.order_id):
            await self.close()
            return
        self.group = f"order_tracking_{self.order_id}"
        await self.channel_layer.group_add(self.group, self.channel_name)
        await self.accept()

    async def disconnect(self, code):
        await self.channel_layer.group_discard(self.group, self.channel_name)

    async def gps_ping(self, event):
        await self.send(
            text_data=json.dumps(
                {
                    "type": "gps",
                    "lat": event["lat"],
                    "lng": event["lng"],
                    "ts": event["ts"],
                }
            )
        )


class OrderChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.order_id = int(self.scope["url_route"]["kwargs"]["order_id"])
        user = self.scope["user"]
        if isinstance(user, AnonymousUser) or not await _order_participant(user, self.order_id):
            await self.close()
            return
        self.group = f"order_chat_{self.order_id}"
        await self.channel_layer.group_add(self.group, self.channel_name)
        await self.accept()
        history = await self._history()
        await self.send(text_data=json.dumps({"type": "history", "messages": history}))

    async def disconnect(self, code):
        await self.channel_layer.group_discard(self.group, self.channel_name)

    @database_sync_to_async
    def _history(self):
        from apps.chat.models import ChatRoom, Message

        room = ChatRoom.objects.filter(order_id=self.order_id).first()
        if not room:
            return []
        qs = room.messages.select_related("sender").order_by("-created_at")[:50]
        out = []
        for m in reversed(list(qs)):
            out.append(
                {
                    "id": m.id,
                    "sender_id": m.sender_id,
                    "body": m.body,
                    "created_at": m.created_at.isoformat(),
                }
            )
        return out

    async def receive(self, text_data=None, bytes_data=None):
        if not text_data:
            return
        try:
            payload = json.loads(text_data)
        except json.JSONDecodeError:
            return
        if payload.get("type") != "message":
            return
        body = (payload.get("body") or "").strip()
        if not body:
            return
        user = self.scope["user"]
        msg = await self._persist_message(user.id, body)
        await self.channel_layer.group_send(
            self.group,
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

    async def chat_message(self, event):
        await self.send(text_data=json.dumps({"type": "message", **event["payload"]}))

    @database_sync_to_async
    def _persist_message(self, user_id: int, body: str):
        from apps.chat.models import ChatRoom, Message

        room, _ = ChatRoom.objects.get_or_create(order_id=self.order_id)
        return Message.objects.create(room=room, sender_id=user_id, body=body)
