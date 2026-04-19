from django.db import connection
from django.db.models import Q
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, generics, permissions

from apps.core.permissions import IsSupplier

from .filters import CargoFilter
from .models import Cargo
from .serializers import CargoSerializer


class CargoListCreateView(generics.ListCreateAPIView):
    serializer_class = CargoSerializer
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_class = CargoFilter
    ordering_fields = ["created_at", "price_uzs", "weight_kg"]
    ordering = ["-created_at"]

    def get_queryset(self):
        qs = Cargo.objects.select_related("owner").filter(status=Cargo.Status.OPEN)
        q = self.request.query_params.get("search")
        if not q:
            return qs
        if connection.vendor == "postgresql":
            from django.contrib.postgres.search import SearchQuery, SearchRank, SearchVector

            vector = SearchVector("title", "description")
            query = SearchQuery(q)
            return (
                qs.annotate(rank=SearchRank(vector, query))
                .filter(rank__gte=0.01)
                .order_by("-rank")
            )
        return qs.filter(Q(title__icontains=q) | Q(description__icontains=q))

    def get_permissions(self):
        if self.request.method == "POST":
            return [permissions.IsAuthenticated(), IsSupplier()]
        return [permissions.AllowAny()]


class CargoDetailView(generics.RetrieveAPIView):
    queryset = Cargo.objects.select_related("owner")
    serializer_class = CargoSerializer
    permission_classes = [permissions.AllowAny]
