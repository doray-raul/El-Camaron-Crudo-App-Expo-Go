"""Filters of the lists (django-filter). Each filter becomes a query parameter.

Example: /api/menu/dishes/?category=Tostadas&max_spice=1&min_price=50
lookup_expr: gte = greater or equal, lte = less or equal, iexact = equal ignoring case,
icontains = contains ignoring case. distinct=True avoids repeated rows when filtering through a relation.
?highlighted=true -> the "Destacados" section of the app: featured by the admin OR among the best
sellers. "highlighted" is not a column: the view computes it with annotate (add_highlights in views.py).
"""

import django_filters
from django.db.models import F

from .models import Dish, Product, Supply


class SupplyFilter(django_filters.FilterSet):
    """Filters of /api/inventory/supplies/: ?type= ?supplier= ?active= ?low_stock="""
    low_stock = django_filters.BooleanFilter(method='filter_low_stock')

    def filter_low_stock(self, queryset, name, value):
        """low_stock=true -> stock at or below the minimum; false -> the rest."""
        low = queryset.filter(current_stock__lte=F('min_stock'))
        return low if value else queryset.exclude(pk__in=low.values('pk'))

    class Meta:
        model = Supply
        fields = ['type', 'supplier', 'active', 'low_stock']


class DishFilter(django_filters.FilterSet):
    """Filters of /api/menu/dishes/: ?category= ?max_spice= ?min_price= ?max_price= ?supply= ?available=
    ?featured= (only the ones the admin featured) ?highlighted= (featured + best sellers)"""
    highlighted = django_filters.BooleanFilter(field_name='highlighted')
    min_price = django_filters.NumberFilter(field_name='presentations__price', lookup_expr='gte', distinct=True)
    max_price = django_filters.NumberFilter(field_name='presentations__price', lookup_expr='lte', distinct=True)
    category = django_filters.CharFilter(field_name='category__name', lookup_expr='iexact')
    max_spice = django_filters.NumberFilter(field_name='spice', lookup_expr='lte')
    supply = django_filters.CharFilter(field_name='presentations__recipe__supply__name',
                                       lookup_expr='icontains', distinct=True)

    class Meta:
        model = Dish
        fields = ['available', 'featured', 'highlighted', 'category', 'min_price', 'max_price', 'max_spice', 'supply']


class ProductFilter(django_filters.FilterSet):
    """Filters of /api/store/products/: ?category= ?in_stock= ?min_price= ?max_price= ?available=
    ?featured= (only the ones the admin featured) ?highlighted= (featured + best sellers)"""
    highlighted = django_filters.BooleanFilter(field_name='highlighted')
    min_price = django_filters.NumberFilter(field_name='variants__price', lookup_expr='gte', distinct=True)
    max_price = django_filters.NumberFilter(field_name='variants__price', lookup_expr='lte', distinct=True)
    category = django_filters.CharFilter(field_name='category__name', lookup_expr='iexact')
    in_stock = django_filters.BooleanFilter(method='filter_in_stock')

    def filter_in_stock(self, queryset, name, value):
        """in_stock=true -> products with at least one variant with stock; false -> sold out."""
        with_stock = queryset.filter(variants__stock__gt=0).distinct()
        return with_stock if value else queryset.exclude(pk__in=with_stock.values('pk'))

    class Meta:
        model = Product
        fields = ['available', 'featured', 'highlighted', 'category', 'min_price', 'max_price', 'in_stock']
