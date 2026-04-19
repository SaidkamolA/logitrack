from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions
from rest_framework.exceptions import PermissionDenied

from apps.core.access import user_can_access_order
from apps.orders.models import Order

from .models import Escrow
from .serializers import EscrowSerializer


class EscrowDetailView(generics.RetrieveAPIView):
    serializer_class = EscrowSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        order = get_object_or_404(Order, pk=self.kwargs["order_id"])
        if not user_can_access_order(self.request.user, order):
            raise PermissionDenied()
        return get_object_or_404(Escrow, order=order)
