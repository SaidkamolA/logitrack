import django_filters

from .models import Cargo


class CargoFilter(django_filters.FilterSet):
    min_price = django_filters.NumberFilter(field_name="price_uzs", lookup_expr="gte")
    max_price = django_filters.NumberFilter(field_name="price_uzs", lookup_expr="lte")
    min_weight = django_filters.NumberFilter(field_name="weight_kg", lookup_expr="gte")
    max_weight = django_filters.NumberFilter(field_name="weight_kg", lookup_expr="lte")
    pickup_lat_min = django_filters.NumberFilter(field_name="pickup_lat", lookup_expr="gte")
    pickup_lat_max = django_filters.NumberFilter(field_name="pickup_lat", lookup_expr="lte")
    pickup_lng_min = django_filters.NumberFilter(field_name="pickup_lng", lookup_expr="gte")
    pickup_lng_max = django_filters.NumberFilter(field_name="pickup_lng", lookup_expr="lte")

    class Meta:
        model = Cargo
        fields = ["cargo_type", "status"]
