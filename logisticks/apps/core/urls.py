from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from apps.cargo.views import CargoDetailView, CargoListCreateView
from apps.chat.views import ChatHistoryView, ChatRoomListView, ChatSendView
from apps.core.admin_views import (
    AdminAnalyticsView,
    AdminDriverApproveView,
    AdminLiveTrackingView,
    AdminOrderListView,
    AdminUserListView,
)
from apps.core.oauth_views import OneIdCallbackView, OneIdStartView
from apps.documents.views import RatingCreateView
from apps.notifications.views import NotificationListView, NotificationMarkReadView
from apps.orders.views import (
    OrderAcceptView,
    OrderDeliverView,
    OrderDetailPatchView,
    OrderListCreateView,
    OrderRejectView,
    OrderStartShipmentView,
)
from apps.payments.views import EscrowDetailView
from apps.tracking.views import LocationHistoryView, LocationUpdateView, TruckListCreateView
from apps.users.views import LoginView, ProfileMeView, RegisterView

urlpatterns = [
    path("register/", RegisterView.as_view(), name="register"),
    path("login/", LoginView.as_view(), name="login"),
    path("token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("profile/", ProfileMeView.as_view(), name="profile"),
    path("cargo/", CargoListCreateView.as_view(), name="cargo_list"),
    path("cargo/<int:pk>/", CargoDetailView.as_view(), name="cargo_detail"),
    path("order/", OrderListCreateView.as_view(), name="order_list"),
    path("order/<int:pk>/", OrderDetailPatchView.as_view(), name="order_detail"),
    path("order/accept/", OrderAcceptView.as_view(), name="order_accept"),
    path("order/reject/", OrderRejectView.as_view(), name="order_reject"),
    path("order/start/", OrderStartShipmentView.as_view(), name="order_start"),
    path("order/deliver/", OrderDeliverView.as_view(), name="order_deliver"),
    path("truck/", TruckListCreateView.as_view(), name="truck_list"),
    path("location/update/", LocationUpdateView.as_view(), name="location_update"),
    path("location/<int:order_id>/", LocationHistoryView.as_view(), name="location_history"),
    path("chat/send/", ChatSendView.as_view(), name="chat_send"),
    path("chat/rooms/", ChatRoomListView.as_view(), name="chat_rooms"),
    path("chat/<int:order_id>/", ChatHistoryView.as_view(), name="chat_history"),
    path("notifications/", NotificationListView.as_view(), name="notifications"),
    path("notifications/<int:pk>/read/", NotificationMarkReadView.as_view(), name="notification_read"),
    path("ratings/", RatingCreateView.as_view(), name="ratings"),
    path("escrow/<int:order_id>/", EscrowDetailView.as_view(), name="escrow_detail"),
    path("oauth/oneid/start/", OneIdStartView.as_view(), name="oauth_oneid_start"),
    path("oauth/oneid/callback/", OneIdCallbackView.as_view(), name="oauth_oneid_callback"),
    path("admin/users/", AdminUserListView.as_view(), name="admin_users"),
    path("admin/drivers/<int:pk>/approve/", AdminDriverApproveView.as_view(), name="admin_driver_approve"),
    path("admin/orders/", AdminOrderListView.as_view(), name="admin_orders"),
    path("admin/tracking/live/", AdminLiveTrackingView.as_view(), name="admin_tracking_live"),
    path("admin/analytics/", AdminAnalyticsView.as_view(), name="admin_analytics"),
]
