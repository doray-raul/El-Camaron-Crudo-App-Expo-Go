"""Serializers: they turn models into JSON (responses) and validate the JSON that arrives (requests).

- Nested serializers put related objects inside the parent: a dish includes its presentations,
  photos and reviews; a product includes its variants; an order includes its lines (items).
- Relations are WRITTEN with an "*_id" field (category_id) and READ as a full object (category).
- validate_<field>() checks one field; validate() checks several fields together.
- Fields with read_only=True are only sent by the API, never accepted from the app.
Every ValidationError raised here reaches the app as {message, fields, status} (see exceptions.py).
"""

from decimal import Decimal

from django.conf import settings
from django.contrib.auth.models import User
from django.db import transaction
from rest_framework import serializers

from .models import (Dish, InventoryMovement, MenuCategory, Order, OrderItem, Photo, Presentation, Product,
                     ProductVariant, RecipeItem, Review, StoreCategory, Supplier, Supply)
from .services import best_seller_ids, deduct_item
from .permissions import is_admin


def check_image(image):
    """Max 2 MB and only JPG / PNG / WEBP (used for dishes, products and the gallery)."""
    if image:
        if image.size > settings.MAX_UPLOAD_SIZE:
            raise serializers.ValidationError('La imagen no debe pesar más de 2 MB.')
        content_type = getattr(image, 'content_type', '')
        if content_type and content_type not in ('image/jpeg', 'image/png', 'image/webp'):
            raise serializers.ValidationError('Solo se permiten imágenes JPG, PNG o WEBP.')
    return image


def best_seller_flag(obj, kind):
    """True when the dish / product is one of the best sellers (featured automatically).

    The list query already brings it as "best_seller" (annotate in views.py), so there is no
    extra query per row. A just-created object does not have it, so it is computed directly.
    """
    if hasattr(obj, 'best_seller'):
        return obj.best_seller
    return obj.pk in best_seller_ids(kind)


class RegisterSerializer(serializers.ModelSerializer):
    """Sign-up data (POST /api/register/). The password is write_only: it is never returned."""
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'password']

    def validate_email(self, value):
        """The e-mail is optional, but it cannot belong to another user."""
        if value and User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError('Ya existe un usuario con ese correo.')
        return value

    def create(self, validated_data):
        """create_user() saves the password hashed (never as plain text)."""
        return User.objects.create_user(**validated_data)


class UserSerializer(serializers.ModelSerializer):
    """Public data of a user. is_staff tells the app whether the user is an administrator."""
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'is_staff', 'is_superuser', 'is_active', 'date_joined']


class SupplierSerializer(serializers.ModelSerializer):
    """Supplier with how many supplies it provides."""
    total_supplies = serializers.IntegerField(source='supplies.count', read_only=True)

    class Meta:
        model = Supplier
        fields = ['id', 'name', 'phone', 'notes', 'total_supplies']


class SupplySerializer(serializers.ModelSerializer):
    """Inventory supply. Reads the supplier as a nested object; writes it with supplier_id."""
    supplier = SupplierSerializer(read_only=True)
    supplier_id = serializers.PrimaryKeyRelatedField(
        queryset=Supplier.objects.all(), source='supplier',
        write_only=True, required=False, allow_null=True)
    low_stock = serializers.BooleanField(read_only=True)

    class Meta:
        model = Supply
        fields = ['id', 'name', 'type', 'unit', 'current_stock', 'min_stock',
                  'unit_cost', 'low_stock', 'supplier', 'supplier_id', 'active']

    def validate_name(self, value):
        """At least 2 characters, without spaces at the ends."""
        if len(value.strip()) < 2:
            raise serializers.ValidationError('El nombre es muy corto.')
        return value.strip()

    def _not_negative(self, value, field_label):
        """Shared rule: stock, minimum stock and cost cannot be negative."""
        if value < 0:
            raise serializers.ValidationError(f'{field_label} no puede ser negativo.')
        return value

    def validate_current_stock(self, value):
        """The stock cannot be negative."""
        return self._not_negative(value, 'El stock')

    def validate_min_stock(self, value):
        """The minimum stock cannot be negative."""
        return self._not_negative(value, 'El stock mínimo')

    def validate_unit_cost(self, value):
        """The cost cannot be negative."""
        return self._not_negative(value, 'El costo')


class MovementSerializer(serializers.ModelSerializer):
    """Read-only row of the inventory history (supply and user shown as text)."""
    supply = serializers.StringRelatedField()
    user = serializers.StringRelatedField()

    class Meta:
        model = InventoryMovement
        fields = ['id', 'supply', 'type', 'quantity', 'resulting_stock', 'reason', 'user', 'created']


class QuantitySerializer(serializers.Serializer):
    """Body for stock in / stock out."""
    quantity = serializers.DecimalField(max_digits=12, decimal_places=3, min_value=Decimal('0.001'))
    reason = serializers.CharField(max_length=150, required=False, allow_blank=True, default='')


class AdjustmentSerializer(serializers.Serializer):
    """Body for an adjustment (physical count): sets the stock to that quantity."""
    quantity = serializers.DecimalField(max_digits=12, decimal_places=3, min_value=Decimal('0'))
    reason = serializers.CharField(max_length=150, required=False, allow_blank=True, default='Conteo físico')


class PhotoSerializer(serializers.ModelSerializer):
    """Gallery photo (upload with multipart/form-data)."""
    class Meta:
        model = Photo
        fields = ['id', 'dish', 'product', 'image', 'description', 'created']

    def validate_image(self, image):
        """Same size and format rules as every image (check_image)."""
        return check_image(image)

    def validate(self, data):
        """A photo belongs to a dish OR to a product, never to both or to none."""
        # In a partial PATCH, the fields that are not sent are taken from the existing photo
        dish = data.get('dish', getattr(self.instance, 'dish', None))
        product = data.get('product', getattr(self.instance, 'product', None))
        if bool(dish) == bool(product):
            raise serializers.ValidationError('La foto debe ser de un "platillo" O de un "producto" (solo uno).')
        return data


class NestedPhotoSerializer(serializers.ModelSerializer):
    """Short version of a photo, used inside a dish or a product."""
    class Meta:
        model = Photo
        fields = ['id', 'image', 'description']


class MenuCategorySerializer(serializers.ModelSerializer):
    """Menu category with how many dishes it has."""
    total_dishes = serializers.IntegerField(source='dishes.count', read_only=True)

    class Meta:
        model = MenuCategory
        fields = ['id', 'name', 'description', 'total_dishes']


class RecipeItemSerializer(serializers.ModelSerializer):
    """Recipe line: how much of a supply ONE unit of a presentation uses (admin only)."""
    supply_name = serializers.CharField(source='supply.name', read_only=True)
    unit = serializers.CharField(source='supply.unit', read_only=True)

    class Meta:
        model = RecipeItem
        fields = ['id', 'presentation', 'supply', 'supply_name', 'unit', 'quantity']

    def validate_quantity(self, value):
        """The quantity must be greater than 0."""
        if value <= 0:
            raise serializers.ValidationError('La cantidad debe ser mayor a 0.')
        return value

    def validate_supply(self, supply):
        """A merch material (e.g. t-shirt fabric) cannot be used in food."""
        if supply.type == Supply.Type.MATERIAL:
            raise serializers.ValidationError('Un material de merch no puede usarse en una receta de comida.')
        return supply


class NestedRecipeSerializer(serializers.ModelSerializer):
    """Recipe line shown inside a presentation."""
    supply_name = serializers.CharField(source='supply.name', read_only=True)
    unit = serializers.CharField(source='supply.unit', read_only=True)

    class Meta:
        model = RecipeItem
        fields = ['id', 'supply_name', 'quantity', 'unit']


class PresentationSerializer(serializers.ModelSerializer):
    """Presentation of a dish (Orden, Tostada, 1/2 L...) with its price.

    possible_servings = how many can be made with the current inventory.
    """
    recipe = NestedRecipeSerializer(many=True, read_only=True)
    possible_servings = serializers.IntegerField(read_only=True)
    available_now = serializers.BooleanField(read_only=True)
    # "¡Últimas porciones!": the inventory only covers a few (customers see the label, not the number)
    low_stock = serializers.BooleanField(read_only=True)

    class Meta:
        model = Presentation
        fields = ['id', 'dish', 'name', 'price', 'available_now', 'low_stock', 'possible_servings', 'recipe']

    # Internal data of the kitchen: only the administrator sees it
    ADMIN_ONLY_FIELDS = ('recipe', 'possible_servings')

    def to_representation(self, instance):
        """Removes the kitchen data (recipe, servings) when the user is not an admin."""
        data = super().to_representation(instance)
        if not is_admin(self.context.get('request')):
            for field in self.ADMIN_ONLY_FIELDS:
                data.pop(field, None)
        return data

    def validate_price(self, value):
        """The price must be greater than 0."""
        if value <= 0:
            raise serializers.ValidationError('El precio debe ser mayor a 0.')
        return value


class ReviewSerializer(serializers.ModelSerializer):
    """Review of a dish. The user is taken from the token, not from the request body."""
    user = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = Review
        fields = ['id', 'dish', 'user', 'rating', 'comment', 'created']

    def validate_rating(self, value):
        """The rating goes from 1 to 5."""
        if not 1 <= value <= 5:
            raise serializers.ValidationError('La calificación debe estar entre 1 y 5.')
        return value

    def validate(self, data):
        """When creating: a user can review each dish only once."""
        request = self.context.get('request')
        if request and request.method == 'POST':
            if Review.objects.filter(dish=data['dish'], user=request.user).exists():
                raise serializers.ValidationError('Ya reseñaste este platillo.')
        return data


class NestedReviewSerializer(serializers.ModelSerializer):
    """Short version of a review, used inside a dish."""
    user = serializers.StringRelatedField()

    class Meta:
        model = Review
        fields = ['id', 'user', 'rating', 'comment', 'created']


class DishSerializer(serializers.ModelSerializer):
    """Dish with everything the app shows: category, presentations, photos, reviews,
    lowest price, average rating and whether it is a favorite of the user.

    SerializerMethodField = computed value: get_<name>() returns it.
    """
    category = MenuCategorySerializer(read_only=True)
    presentations = PresentationSerializer(many=True, read_only=True)
    photos = NestedPhotoSerializer(many=True, read_only=True)
    reviews = NestedReviewSerializer(many=True, read_only=True)
    category_id = serializers.PrimaryKeyRelatedField(
        queryset=MenuCategory.objects.all(), source='category', write_only=True)

    price_from = serializers.SerializerMethodField()
    available_now = serializers.SerializerMethodField()
    average_rating = serializers.SerializerMethodField()
    is_favorite = serializers.SerializerMethodField()
    # "Más vendido": one of the BEST_SELLERS_COUNT dishes that sell the most (featured automatically)
    is_best_seller = serializers.SerializerMethodField()
    # "¡Quedan pocos!": few_left (the admin turns it on) or the inventory covers few servings
    low_stock = serializers.BooleanField(read_only=True)

    class Meta:
        model = Dish
        fields = ['id', 'name', 'description', 'image', 'photos', 'spice', 'featured', 'is_best_seller',
                  'available', 'available_now', 'few_left', 'low_stock', 'created', 'category', 'category_id',
                  'price_from', 'presentations', 'average_rating', 'is_favorite', 'reviews']

    def get_price_from(self, obj):
        """Lowest price among its presentations (the "desde $..." of the card)."""
        prices = [p.price for p in obj.presentations.all()]
        return min(prices) if prices else None

    def get_available_now(self, obj):
        """True when at least one presentation can be sold right now."""
        return any(p.available_now for p in obj.presentations.all())

    def get_average_rating(self, obj):
        # Reviews are already prefetched (prefetch_related in the view), so the average is computed in memory
        ratings = [r.rating for r in obj.reviews.all()]
        if not ratings:
            return None
        return round(sum(ratings) / len(ratings), 2)

    def get_is_favorite(self, obj):
        # The view adds "marked_favorite" with a subquery, so there is no extra query per dish.
        # If the object does not come from that query (for example, just created) it is checked directly.
        if hasattr(obj, 'marked_favorite'):
            return obj.marked_favorite
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.favorites.filter(user=request.user).exists()
        return False

    def get_is_best_seller(self, obj):
        """Featured automatically because it is one of the best sellers (see best_seller_flag)."""
        return best_seller_flag(obj, 'dish')

    def validate_name(self, value):
        """At least 3 characters, without spaces at the ends."""
        if len(value.strip()) < 3:
            raise serializers.ValidationError('El nombre debe tener al menos 3 caracteres.')
        return value.strip()

    def validate_spice(self, value):
        """The spice level goes from 0 (no spice) to 3 (very spicy)."""
        if not 0 <= value <= 3:
            raise serializers.ValidationError('El nivel de picante va de 0 a 3.')
        return value

    def validate_image(self, image):
        """Max 2 MB and JPG / PNG / WEBP only (check_image)."""
        return check_image(image)


class StoreCategorySerializer(serializers.ModelSerializer):
    """Store category with how many products it has."""
    total_products = serializers.IntegerField(source='products.count', read_only=True)

    class Meta:
        model = StoreCategory
        fields = ['id', 'name', 'description', 'total_products']


class VariantSerializer(serializers.ModelSerializer):
    """Full variant (admin): includes the minimum stock and the low-stock alert."""
    low_stock = serializers.BooleanField(read_only=True)

    class Meta:
        model = ProductVariant
        fields = ['id', 'product', 'name', 'sku', 'price', 'stock', 'min_stock', 'low_stock']

    def validate_price(self, value):
        """The price must be greater than 0."""
        if value <= 0:
            raise serializers.ValidationError('El precio debe ser mayor a 0.')
        return value

    def validate_sku(self, value):
        """The SKU is saved in uppercase and without spaces at the ends."""
        return value.strip().upper()


class NestedVariantSerializer(serializers.ModelSerializer):
    """Short variant shown inside a product (what the customer needs to buy).

    low_stock = "¡Últimas piezas!" (stock at its minimum or below). min_stock is only for the admin.
    """
    low_stock = serializers.BooleanField(read_only=True)

    class Meta:
        model = ProductVariant
        fields = ['id', 'name', 'sku', 'price', 'stock', 'min_stock', 'low_stock']

    # Inventory setting: only the administrator sees it
    ADMIN_ONLY_FIELDS = ('min_stock',)

    def to_representation(self, instance):
        """Removes the minimum stock when the user is not an admin."""
        data = super().to_representation(instance)
        if not is_admin(self.context.get('request')):
            for field in self.ADMIN_ONLY_FIELDS:
                data.pop(field, None)
        return data


class StockAdjustmentSerializer(serializers.Serializer):
    """Body of adjust_stock: positive quantity = pieces in, negative = pieces out."""
    quantity = serializers.IntegerField(help_text='Positivo = entra stock, negativo = sale')

    def validate_quantity(self, value):
        """Moving 0 pieces makes no sense, so it is rejected."""
        if value == 0:
            raise serializers.ValidationError('La cantidad no puede ser 0.')
        return value


class ProductSerializer(serializers.ModelSerializer):
    """Store product with category, variants, photos, lowest price and total stock."""
    category = StoreCategorySerializer(read_only=True)
    variants = NestedVariantSerializer(many=True, read_only=True)
    photos = NestedPhotoSerializer(many=True, read_only=True)
    category_id = serializers.PrimaryKeyRelatedField(
        queryset=StoreCategory.objects.all(), source='category', write_only=True)
    price_from = serializers.SerializerMethodField()
    total_stock = serializers.SerializerMethodField()
    # "Más vendido": one of the BEST_SELLERS_COUNT products that sell the most (featured automatically)
    is_best_seller = serializers.SerializerMethodField()
    # "¡Últimas piezas!": every size / color with stock is at its minimum or below
    low_stock = serializers.BooleanField(read_only=True)

    class Meta:
        model = Product
        fields = ['id', 'name', 'description', 'image', 'photos', 'featured', 'is_best_seller', 'available',
                  'low_stock', 'created', 'category', 'category_id', 'price_from', 'total_stock', 'variants']

    def get_price_from(self, obj):
        """Lowest price among its variants."""
        prices = [v.price for v in obj.variants.all()]
        return min(prices) if prices else None

    def get_total_stock(self, obj):
        """Pieces left adding up every size / color."""
        return sum(v.stock for v in obj.variants.all())

    def get_is_best_seller(self, obj):
        """Featured automatically because it is one of the best sellers (see best_seller_flag)."""
        return best_seller_flag(obj, 'product')

    def validate_name(self, value):
        """At least 3 characters, without spaces at the ends."""
        if len(value.strip()) < 3:
            raise serializers.ValidationError('El nombre debe tener al menos 3 caracteres.')
        return value.strip()

    def validate_image(self, image):
        """Max 2 MB and JPG / PNG / WEBP only (check_image)."""
        return check_image(image)


class OrderItemSerializer(serializers.ModelSerializer):
    """One order line. unit_price is read-only: the API takes it from the database, never from the app."""
    name = serializers.CharField(read_only=True)
    type = serializers.CharField(read_only=True)
    subtotal = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)

    class Meta:
        model = OrderItem
        fields = ['id', 'presentation', 'product_variant', 'name', 'type',
                  'quantity', 'unit_price', 'subtotal']
        read_only_fields = ['unit_price']

    def validate_quantity(self, value):
        """Between 1 and 20 pieces per line."""
        if not 1 <= value <= 20:
            raise serializers.ValidationError('La cantidad debe estar entre 1 y 20.')
        return value

    def validate(self, data):
        """The line must be food OR merch, and it must be available right now."""
        presentation, variant = data.get('presentation'), data.get('product_variant')
        if bool(presentation) == bool(variant):
            raise serializers.ValidationError(
                'Cada renglón debe llevar "presentation" (comida) O "product_variant" (merch), solo uno.')
        if presentation and not presentation.available_now:
            raise serializers.ValidationError(f'"{presentation}" no está disponible por ahora.')
        if variant and not variant.product.available:
            raise serializers.ValidationError(f'"{variant.product}" no está disponible por ahora.')
        return data


class OrderSerializer(serializers.ModelSerializer):
    """Order with its lines (writable nested serializer).

    status is read-only here: it only changes through the cancel / change_status actions.
    """
    items = OrderItemSerializer(many=True)
    user = serializers.StringRelatedField(read_only=True)
    total = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)

    class Meta:
        model = Order
        fields = ['id', 'user', 'status', 'note', 'items', 'total', 'created']
        read_only_fields = ['status']

    def validate_items(self, items):
        """An order needs at least one line."""
        if not items:
            raise serializers.ValidationError('El pedido debe tener al menos un producto.')
        return items

    @transaction.atomic
    def create(self, validated_data):
        """Creates the order and its lines inside ONE transaction.

        For each line deduct_item() takes the stock and returns the price. If any line fails
        (not enough stock), the transaction is rolled back and nothing is saved.
        """
        items = validated_data.pop('items')
        order = Order.objects.create(**validated_data)
        for item in items:
            price = deduct_item(order, item, order.user)
            OrderItem.objects.create(
                order=order, presentation=item.get('presentation'),
                product_variant=item.get('product_variant'),
                quantity=item['quantity'], unit_price=price)
        return order
