"""Views (endpoints) of the API. Their URLs are registered in catalog/urls.py.

- ModelViewSet: list, detail, create, update and delete in one class (GET / POST / PUT / PATCH / DELETE).
- @action: custom endpoints, e.g. /favorite/, /toggle_availability/, /adjust_stock/, /cancel/, /change_status/,
  /summary/ (what the app's order notifications ask for every few seconds).
  detail=True -> /resource/{id}/action/   detail=False -> /resource/action/
- permission_classes: who can call it (see permissions.py).
- filterset_class / filterset_fields / search_fields / ordering_fields: ?category=, ?search=, ?ordering=.
- select_related / prefetch_related: bring related tables in few queries (avoids the N+1 problem).
Pagination (?page= and ?page_size=) is global: settings.REST_FRAMEWORK + pagination.py.
"""

from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import (BooleanField, Case, Count, DecimalField, Exists, F, Min, OuterRef, Q, Sum, Value,
                              When)
from django.db.models.functions import Coalesce
from rest_framework import generics, mixins, permissions, status, viewsets
from rest_framework.authtoken.models import Token
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from .filters import DishFilter, ProductFilter, SupplyFilter
from .models import (Dish, Favorite, InventoryMovement, MenuCategory, Order, OrderItem, Photo, Presentation,
                     Product, ProductVariant, RecipeItem, Review, StoreCategory, Supplier, Supply)
from .permissions import IsAdminOrReadOnly, IsOwnerOrReadOnly, is_admin
from .serializers import (AdjustmentSerializer, DishSerializer, MenuCategorySerializer, MovementSerializer,
                          OrderSerializer, PhotoSerializer, PresentationSerializer, ProductSerializer,
                          QuantitySerializer, RecipeItemSerializer, RegisterSerializer, ReviewSerializer,
                          StockAdjustmentSerializer, StoreCategorySerializer, SupplierSerializer,
                          SupplySerializer, UserSerializer, VariantSerializer)
from .services import best_seller_ids, record_movement, restore_order

T = InventoryMovement.Type
IMAGE_PARSERS = [MultiPartParser, FormParser, JSONParser]
# How many of the newest orders /api/orders/summary/ returns (the app compares them to notify changes)
SUMMARY_RECENT = 20


def add_highlights(queryset, kind):
    """Adds two columns to each dish / product of the list query:

    best_seller = it is one of the best sellers (services.best_seller_ids, 1 extra query in total).
    highlighted = featured by the admin OR best seller -> the "Destacados" filter and the
                  "Recomendados" order (?ordering=-highlighted,name) use it.
    """
    ids = best_seller_ids(kind)
    yes, no = Value(True), Value(False)
    return queryset.annotate(
        best_seller=Case(When(pk__in=ids, then=yes), default=no, output_field=BooleanField()),
        highlighted=Case(When(Q(featured=True) | Q(pk__in=ids), then=yes), default=no,
                         output_field=BooleanField()),
    )


class RegisterView(generics.CreateAPIView):
    """POST /api/register/ -> creates a new user and returns their token.

    The token is returned right away so the app can log in directly
    after signing up, without asking for the username and password again.
    """
    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]

    def create(self, request, *args, **kwargs):
        """Validates and creates the user, then adds its token to the response."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        token, _ = Token.objects.get_or_create(user=user)
        data = dict(serializer.data, token=token.key)
        return Response(data, status=status.HTTP_201_CREATED)


class ProfileView(generics.RetrieveAPIView):
    """GET /api/profile/ -> data of the authenticated user."""
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        """The "object" of this view is always the user that owns the token."""
        return self.request.user


class LogoutView(APIView):
    """POST /api/logout/ -> deletes the token in the database, so it stops working."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        """Deletes the token of the user making the request."""
        Token.objects.filter(user=request.user).delete()
        return Response({'detail': 'Sesión cerrada: el token ya no sirve. Haz login para obtener uno nuevo.'})


class UserViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.DestroyModelMixin,
                  viewsets.GenericViewSet):
    """/api/users/ (admin only): list, detail and delete users, and manage roles.

    It has no create/update: users sign up with /api/register/.
    """
    queryset = User.objects.all().order_by('id')
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAdminUser]
    filterset_fields = ['is_staff', 'is_active']
    search_fields = ['username', 'email']

    def destroy(self, request, *args, **kwargs):
        """An admin cannot delete their own user (they would lose access)."""
        if self.get_object() == request.user:
            raise ValidationError('No puedes borrar tu propio usuario.')
        return super().destroy(request, *args, **kwargs)

    @action(detail=False, methods=['post'])
    def create_admin(self, request):
        """POST /api/users/create_admin/ -> creates a user that is already an administrator."""
        ser = RegisterSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        user = ser.save()
        user.is_staff = user.is_superuser = True
        user.save(update_fields=['is_staff', 'is_superuser'])
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)

    def _set_role(self, request, admin):
        """Shared code of make_admin / remove_admin: sets is_staff and is_superuser."""
        user = self.get_object()
        if not admin and user == request.user:
            raise ValidationError('No puedes quitarte tu propio rol de admin.')
        user.is_staff = user.is_superuser = admin
        user.save(update_fields=['is_staff', 'is_superuser'])
        return Response(UserSerializer(user).data)

    @action(detail=True, methods=['post'])
    def make_admin(self, request, pk=None):
        """POST /api/users/{id}/make_admin/ -> gives the administrator role."""
        return self._set_role(request, True)

    @action(detail=True, methods=['post'])
    def remove_admin(self, request, pk=None):
        """POST /api/users/{id}/remove_admin/ -> takes the role away (not from yourself)."""
        return self._set_role(request, False)


class ApiRoot(APIView):
    """GET /api/ -> index with every section."""
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        """Builds the full URL of each section with the host the request used."""
        b = request.build_absolute_uri
        return Response({
            'register': b('/api/register/'), 'login': b('/api/login/'), 'logout': b('/api/logout/'),
            'profile': b('/api/profile/'), 'users (admin)': b('/api/users/'),
            'menu (food)': b('/api/menu/dishes/'),
            'store (merch)': b('/api/store/products/'),
            'inventory (admin)': b('/api/inventory/supplies/'),
            'photos (gallery)': b('/api/photos/'),
            'orders': b('/api/orders/'),
            'orders summary (notifications)': b('/api/orders/summary/'),
            'stats (admin)': b('/api/stats/'),
        })


class SupplierViewSet(viewsets.ModelViewSet):
    """/api/inventory/suppliers/ -> CRUD of suppliers (admin only)."""
    queryset = Supplier.objects.all()
    serializer_class = SupplierSerializer
    permission_classes = [permissions.IsAdminUser]
    search_fields = ['name', 'notes']


class SupplyViewSet(viewsets.ModelViewSet):
    """/api/inventory/supplies/ -> CRUD of supplies (admin only) + stock actions.

    The stock is never edited directly from here: it changes through stock_in, stock_out
    and adjust, which save a movement in the history.
    """
    queryset = Supply.objects.select_related('supplier')
    serializer_class = SupplySerializer
    permission_classes = [permissions.IsAdminUser]
    filterset_class = SupplyFilter
    search_fields = ['name', 'supplier__name']
    ordering_fields = ['name', 'current_stock', 'unit_cost']

    def _move(self, request, movement_type, serializer_class):
        """Shared code of stock_in / stock_out / adjust: validates the body and records the movement."""
        supply = self.get_object()
        ser = serializer_class(data=request.data)
        ser.is_valid(raise_exception=True)
        movement = record_movement(supply.pk, movement_type, ser.validated_data['quantity'],
                                   ser.validated_data['reason'], request.user)
        return Response(MovementSerializer(movement).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def stock_in(self, request, pk=None):
        """POST /api/inventory/supplies/{id}/stock_in/  {"quantity": 5, "reason": "Compra"}"""
        return self._move(request, T.IN, QuantitySerializer)

    @action(detail=True, methods=['post'])
    def stock_out(self, request, pk=None):
        """POST /api/inventory/supplies/{id}/stock_out/  {"quantity": 1, "reason": "Merma"}"""
        return self._move(request, T.OUT, QuantitySerializer)

    @action(detail=True, methods=['post'])
    def adjust(self, request, pk=None):
        """POST /api/inventory/supplies/{id}/adjust/  {"quantity": 12} (physical count)"""
        return self._move(request, T.ADJUSTMENT, AdjustmentSerializer)

    @action(detail=True, methods=['get'])
    def history(self, request, pk=None):
        """GET /api/inventory/supplies/{id}/history/ -> last 50 movements of the supply."""
        supply = self.get_object()
        return Response(MovementSerializer(supply.movements.all()[:50], many=True).data)

    @action(detail=False, methods=['get'])
    def low_stock(self, request):
        """GET /api/inventory/supplies/low_stock/ -> what needs to be bought."""
        qs = self.get_queryset().filter(current_stock__lte=F('min_stock'), active=True)
        return Response(self.get_serializer(qs, many=True).data)


class MovementViewSet(viewsets.ReadOnlyModelViewSet):
    """/api/inventory/movements/ -> read-only inventory history (admin). Filters: ?supply= ?type="""
    queryset = InventoryMovement.objects.select_related('supply', 'user')
    serializer_class = MovementSerializer
    permission_classes = [permissions.IsAdminUser]
    filterset_fields = ['supply', 'type']
    ordering_fields = ['created']


class MenuCategoryViewSet(viewsets.ModelViewSet):
    """/api/menu/categories/ -> anyone reads; only the admin creates, edits or deletes."""
    queryset = MenuCategory.objects.all()
    serializer_class = MenuCategorySerializer
    permission_classes = [IsAdminOrReadOnly]
    search_fields = ['name', 'description']


class DishViewSet(viewsets.ModelViewSet):
    """/api/menu/dishes/ -> the menu. Anyone reads; only the admin changes it.

    Accepts multipart (image upload) and JSON. Filters in DishFilter (filters.py),
    search by name / description / category / ingredient, ordering by name, created, price.
    base_price (lowest price) is computed with annotate so the list can be ordered by price.
    The admin can also PATCH just one field with JSON, e.g. {"featured": true} or {"few_left": true}.
    """
    queryset = (Dish.objects.select_related('category')
                .prefetch_related('presentations__recipe__supply', 'reviews__user', 'photos')
                .annotate(base_price=Min('presentations__price')))
    serializer_class = DishSerializer
    permission_classes = [IsAdminOrReadOnly]
    parser_classes = IMAGE_PARSERS
    filterset_class = DishFilter
    search_fields = ['name', 'description', 'category__name', 'presentations__recipe__supply__name']
    ordering_fields = ['name', 'created', 'base_price', 'featured', 'highlighted']

    def get_queryset(self):
        """Adds to each dish whether it is a favorite of the user making the request,
        and whether it is featured / a best seller (add_highlights).

        It is solved with a subquery (Exists) inside the same list query,
        instead of asking the database once per dish.
        Default order: featured and best sellers first ("Recomendados"), then by name.
        """
        qs = add_highlights(super().get_queryset(), 'dish').order_by('-highlighted', 'name')
        # Dishes the admin hid from the menu ("Marcar como no disponible") are not shown to customers
        if not is_admin(self.request):
            qs = qs.filter(available=True)
        user = self.request.user
        if user.is_authenticated:
            favorites = Favorite.objects.filter(user=user, dish=OuterRef('pk'))
            return qs.annotate(marked_favorite=Exists(favorites))
        return qs.annotate(marked_favorite=Value(False, output_field=BooleanField()))

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAuthenticated])
    def favorite(self, request, pk=None):
        """POST /api/menu/dishes/{id}/favorite/ -> toggles the favorite."""
        dish = self.get_object()
        _, created = Favorite.objects.get_or_create(user=request.user, dish=dish)
        if not created:
            Favorite.objects.filter(user=request.user, dish=dish).delete()
        return Response({'dish': dish.id, 'is_favorite': created})

    @action(detail=False, methods=['get'], permission_classes=[permissions.IsAuthenticated])
    def my_favorites(self, request):
        """GET /api/menu/dishes/my_favorites/ -> the user's favorites, paginated like the catalog."""
        qs = self.filter_queryset(self.get_queryset().filter(favorites__user=request.user))
        page = self.paginate_queryset(qs)
        if page is not None:
            return self.get_paginated_response(self.get_serializer(page, many=True).data)
        return Response(self.get_serializer(qs, many=True).data)

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAdminUser])
    def toggle_availability(self, request, pk=None):
        """POST /api/menu/dishes/{id}/toggle_availability/ -> toggles "available"."""
        dish = self.get_object()
        dish.available = not dish.available
        dish.save(update_fields=['available'])
        return Response({'id': dish.id, 'available': dish.available})


class PresentationViewSet(viewsets.ModelViewSet):
    """/api/menu/presentations/ -> prices of each dish. Filter: ?dish="""
    queryset = Presentation.objects.select_related('dish').prefetch_related('recipe__supply')
    serializer_class = PresentationSerializer
    permission_classes = [IsAdminOrReadOnly]
    filterset_fields = ['dish']
    ordering_fields = ['price']


class RecipeItemViewSet(viewsets.ModelViewSet):
    """/api/menu/recipes/ -> recipe lines (admin only). Filters: ?presentation= ?supply="""
    queryset = RecipeItem.objects.select_related('supply', 'presentation__dish')
    serializer_class = RecipeItemSerializer
    permission_classes = [permissions.IsAdminUser]
    filterset_fields = ['presentation', 'supply']


class ReviewViewSet(viewsets.ModelViewSet):
    """/api/menu/reviews/ -> anyone reads; a logged-in user writes;
    only the author (or an admin) edits or deletes it (IsOwnerOrReadOnly).
    """
    queryset = Review.objects.select_related('user', 'dish')
    serializer_class = ReviewSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly, IsOwnerOrReadOnly]
    filterset_fields = ['dish', 'rating']
    ordering_fields = ['rating', 'created']

    def perform_create(self, serializer):
        """The author is the user of the token (it cannot be faked in the body)."""
        serializer.save(user=self.request.user)


class StoreCategoryViewSet(viewsets.ModelViewSet):
    """/api/store/categories/ -> anyone reads; only the admin changes them."""
    queryset = StoreCategory.objects.all()
    serializer_class = StoreCategorySerializer
    permission_classes = [IsAdminOrReadOnly]
    search_fields = ['name']


class ProductViewSet(viewsets.ModelViewSet):
    """/api/store/products/ -> the merch store. Anyone reads; only the admin changes it.

    Filters in ProductFilter (filters.py): ?category= ?in_stock= ?min_price= ?max_price= ?highlighted=
    The admin can also PATCH just one field with JSON, e.g. {"featured": true}.
    """
    queryset = (Product.objects.select_related('category').prefetch_related('variants', 'photos')
                .annotate(base_price=Min('variants__price')))
    serializer_class = ProductSerializer
    permission_classes = [IsAdminOrReadOnly]
    parser_classes = IMAGE_PARSERS
    filterset_class = ProductFilter
    search_fields = ['name', 'description', 'category__name', 'variants__sku']
    ordering_fields = ['name', 'created', 'base_price', 'featured', 'highlighted']

    def get_queryset(self):
        """Customers do not see the products the admin marked as not available.
        Featured / best sellers (add_highlights) go first by default.
        """
        qs = add_highlights(super().get_queryset(), 'product').order_by('-highlighted', 'name')
        # Products the admin hid from the store are not shown to customers
        return qs if is_admin(self.request) else qs.filter(available=True)

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAdminUser])
    def toggle_availability(self, request, pk=None):
        """POST /api/store/products/{id}/toggle_availability/ -> toggles "available"."""
        product = self.get_object()
        product.available = not product.available
        product.save(update_fields=['available'])
        return Response({'id': product.id, 'available': product.available})


class ProductVariantViewSet(viewsets.ModelViewSet):
    """/api/store/variants/ -> sizes / colors with SKU, price and stock (admin only).

    PATCH /api/store/variants/{id}/ {"min_stock": 5} changes from how many pieces on
    the customer sees "¡Últimas piezas!" and the dashboard shows the low-stock alert.
    """
    queryset = ProductVariant.objects.select_related('product')
    serializer_class = VariantSerializer
    # Inventory (SKU, minimum stock, low stock alerts) is admin only.
    # Customers receive the sizes/colors inside each product (/api/store/products/).
    permission_classes = [permissions.IsAdminUser]
    filterset_fields = ['product']
    search_fields = ['sku', 'product__name', 'name']
    ordering_fields = ['price', 'stock']

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAdminUser])
    def adjust_stock(self, request, pk=None):
        """POST /api/store/variants/{id}/adjust_stock/  {"quantity": 10}  or  {"quantity": -2}"""
        ser = StockAdjustmentSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        with transaction.atomic():
            v = ProductVariant.objects.select_for_update().get(pk=pk)
            new_stock = v.stock + ser.validated_data['quantity']
            if new_stock < 0:
                raise ValidationError({'quantity': f'Solo hay {v.stock} en stock.'})
            v.stock = new_stock
            v.save(update_fields=['stock'])
        return Response({'id': v.id, 'sku': v.sku, 'stock': v.stock, 'low_stock': v.low_stock})

    @action(detail=False, methods=['get'])
    def low_stock(self, request):
        """GET /api/store/variants/low_stock/ -> merch that needs restocking."""
        qs = self.get_queryset().filter(stock__lte=F('min_stock'))
        return Response(self.get_serializer(qs, many=True).data)


class PhotoViewSet(viewsets.ModelViewSet):
    """Extra real photos. Anyone can see them; only the admin uploads them (multipart)."""
    queryset = Photo.objects.select_related('dish', 'product')
    serializer_class = PhotoSerializer
    permission_classes = [IsAdminOrReadOnly]
    parser_classes = IMAGE_PARSERS
    filterset_fields = ['dish', 'product']


class OrderViewSet(mixins.CreateModelMixin, mixins.ListModelMixin,
                   mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """Each customer only sees their own orders; the admin sees all of them."""
    serializer_class = OrderSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['status']
    ordering_fields = ['created']

    def get_queryset(self):
        """The admin (is_staff) receives every order; a customer only their own."""
        qs = (Order.objects.select_related('user')
              .prefetch_related('items__presentation__dish', 'items__product_variant__product'))
        user = self.request.user
        return qs if user.is_staff else qs.filter(user=user)

    def perform_create(self, serializer):
        """The order belongs to the user of the token."""
        serializer.save(user=self.request.user)

    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        """POST /api/orders/{id}/cancel/ -> the customer cancels a PENDING order.

        restore_order() returns the stock and the status changes in the same transaction.
        """
        order = self.get_object()
        if order.status != Order.Status.PENDING:
            raise ValidationError('Solo se pueden cancelar pedidos pendientes.')
        with transaction.atomic():
            restore_order(order, request.user)
            order.status = Order.Status.CANCELLED
            order.save(update_fields=['status'])
        return Response({'id': order.id, 'status': order.status})

    @action(detail=False, methods=['get'])
    def summary(self, request):
        """GET /api/orders/summary/ -> small snapshot for the app's notifications.

        The app asks for it every few seconds to draw the badge of the Orders tab, light up the
        status chips and show an alert when something changes ("Tu pedido ya se está preparando",
        "Nuevo pedido #12"...). That is why it is very light: counts by status + the newest
        orders with only their id and status.
        The admin counts every order (and gets the inventory alerts); a customer only their own.
        """
        user = request.user
        orders = Order.objects.all() if user.is_staff else Order.objects.filter(user=user)
        counts = {s: 0 for s in Order.Status.values}
        for row in orders.values('status').annotate(total=Count('id')).order_by():
            counts[row['status']] = row['total']
        recent = orders.order_by('-created', '-id').values('id', 'status')[:SUMMARY_RECENT]
        data = {'counts': counts, 'recent': list(recent)}
        if user.is_staff:
            data['stock_alerts'] = (
                Supply.objects.filter(current_stock__lte=F('min_stock'), active=True).count()
                + ProductVariant.objects.filter(stock__lte=F('min_stock')).count())
        return Response(data)

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAdminUser])
    def change_status(self, request, pk=None):
        """POST /api/orders/{id}/change_status/  {"status": "ready"}"""
        order = self.get_object()
        new_status = request.data.get('status')
        if new_status not in Order.Status.values:
            raise ValidationError({'status': f'Opciones: {", ".join(Order.Status.values)}'})
        if order.status == Order.Status.CANCELLED:
            raise ValidationError('Un pedido cancelado no se puede reactivar.')
        with transaction.atomic():
            if new_status == Order.Status.CANCELLED:
                restore_order(order, request.user)
            order.status = new_status
            order.save(update_fields=['status'])
        return Response({'id': order.id, 'status': order.status})


class StatsView(APIView):
    """GET /api/stats/ -> business summary (admin only)."""
    permission_classes = [permissions.IsAdminUser]

    def get(self, request):
        """Counts orders by status, revenue of delivered orders, top 5 best sellers
        and how many supplies / merch variants are low on stock.
        """
        valid_items = OrderItem.objects.exclude(order__status=Order.Status.CANCELLED)
        revenue = OrderItem.objects.filter(order__status=Order.Status.DELIVERED).aggregate(
            t=Sum(F('unit_price') * F('quantity'), output_field=DecimalField()))['t'] or 0
        top = (valid_items.annotate(item_name=Coalesce('presentation__dish__name',
                                                       'product_variant__product__name'))
               .values('item_name').annotate(sold=Sum('quantity')).order_by('-sold')[:5])
        return Response({
            'orders_by_status': {s: Order.objects.filter(status=s).count() for s in Order.Status.values},
            'delivered_revenue': revenue,
            'best_sellers': [{'name': row['item_name'], 'sold': row['sold']} for row in top],
            'low_stock_supplies': Supply.objects.filter(current_stock__lte=F('min_stock'), active=True).count(),
            'low_stock_merch': ProductVariant.objects.filter(stock__lte=F('min_stock')).count(),
        })
