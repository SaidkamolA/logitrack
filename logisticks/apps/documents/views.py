from django.shortcuts import get_object_or_404
from rest_framework import permissions, status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.access import user_can_access_order
from apps.documents.models import Rating
from apps.documents.serializers import RatingSerializer
from apps.orders.models import Order
from apps.users.models import User


class RatingCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        ser = RatingSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        order = get_object_or_404(Order, pk=ser.validated_data["order_id"])
        if order.status != Order.Status.DELIVERED:
            raise ValidationError("Order must be delivered.")
        if not user_can_access_order(request.user, order):
            raise PermissionDenied()
        to_user = get_object_or_404(User, pk=ser.validated_data["to_user_id"])
        if to_user.id == request.user.id:
            raise ValidationError("Cannot rate yourself.")
        if to_user.id not in {order.buyer_id, order.supplier_id, order.driver_id}:
            raise ValidationError("Invalid party.")
        rating, created = Rating.objects.update_or_create(
            order=order,
            from_user=request.user,
            defaults={
                "to_user": to_user,
                "score": ser.validated_data["score"],
                "comment": ser.validated_data.get("comment", ""),
            },
        )
        return Response(RatingSerializer(rating).data, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)
