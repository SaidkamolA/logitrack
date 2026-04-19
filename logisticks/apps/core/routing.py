from django.urls import re_path

from apps.core.consumers import OrderChatConsumer, OrderTrackingConsumer

websocket_urlpatterns = [
    re_path(r"^ws/track/(?P<order_id>[^/]+)/$", OrderTrackingConsumer.as_asgi()),
    re_path(r"^ws/chat/(?P<order_id>[^/]+)/$", OrderChatConsumer.as_asgi()),
]
