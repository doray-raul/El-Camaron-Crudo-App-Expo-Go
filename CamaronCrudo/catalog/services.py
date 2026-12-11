"""Business logic of the inventory, kept apart from the views so it can be reused.

- record_movement(): the ONLY place where the stock of a supply changes (it always saves a history row).
- deduct_item():     takes from inventory what one order line uses and returns its price.
- restore_order():   returns the stock of a cancelled order.
- best_seller_ids(): the dishes / products that sell the most (they are featured automatically).
They run inside database transactions with select_for_update() (row lock): if anything fails,
nothing is saved, and two orders at the same time cannot sell the same last piece.
"""

from decimal import Decimal

from django.conf import settings
from django.db import transaction
from django.db.models import F, Sum
from rest_framework.exceptions import ValidationError

from .models import InventoryMovement, Order, OrderItem, ProductVariant, Supply

T = InventoryMovement.Type


@transaction.atomic
def record_movement(supply_id, movement_type, quantity, reason='', user=None):
    """The only way to change the stock of a supply (it keeps a history)."""
    supply = Supply.objects.select_for_update().get(pk=supply_id)
    quantity = Decimal(quantity)
    if movement_type == T.IN:
        new_stock = supply.current_stock + quantity
    elif movement_type == T.OUT:
        if quantity > supply.current_stock:
            raise ValidationError({'stock': (
                f'Stock insuficiente de "{supply.name}": hay {supply.current_stock:g} '
                f'{supply.get_unit_display().lower()} y se necesitan {quantity:g}.')})
        new_stock = supply.current_stock - quantity
    else:
        new_stock = quantity
    supply.current_stock = new_stock
    supply.save(update_fields=['current_stock'])
    return InventoryMovement.objects.create(
        supply=supply, type=movement_type, quantity=quantity, resulting_stock=new_stock, reason=reason, user=user)


def deduct_item(order, item, user):
    """Deducts the inventory of an order line and returns the unit price.
    Food: uses the supplies of the recipe. Merch: lowers the stock of the variant."""
    quantity = item['quantity']
    if item.get('presentation'):
        presentation = item['presentation']
        for r in presentation.recipe.select_related('supply'):
            record_movement(r.supply_id, T.OUT, r.quantity * quantity,
                            f'Pedido #{order.pk}: {quantity} x {presentation}', user)
        return presentation.price
    variant = ProductVariant.objects.select_for_update().get(pk=item['product_variant'].pk)
    if quantity > variant.stock:
        raise ValidationError({'items': f'Solo quedan {variant.stock} de "{variant}".'})
    variant.stock -= quantity
    variant.save(update_fields=['stock'])
    return variant.price


def restore_order(order, user):
    """Gives back all the stock of an order (cancellation)."""
    for item in order.items.select_related('presentation', 'product_variant'):
        if item.presentation_id:
            for r in item.presentation.recipe.select_related('supply'):
                record_movement(r.supply_id, T.IN, r.quantity * item.quantity,
                                f'Cancelación pedido #{order.pk}', user)
        else:
            ProductVariant.objects.filter(pk=item.product_variant_id).update(
                stock=F('stock') + item.quantity)


# Field of OrderItem that points to each kind of item
BEST_SELLER_FIELDS = {'dish': 'presentation__dish', 'product': 'product_variant__product'}


def best_seller_ids(kind):
    """Ids of the dishes (kind='dish') or store products (kind='product') that sell the most.

    It adds up the pieces of every order that was not cancelled and returns the
    BEST_SELLERS_COUNT best (settings.py), the best first. They are featured automatically.
    """
    field = BEST_SELLER_FIELDS[kind]
    rows = (OrderItem.objects.exclude(order__status=Order.Status.CANCELLED)
            .filter(**{f'{field}__isnull': False})
            .values(field)
            .annotate(units=Sum('quantity'))
            .order_by('-units', field)[:getattr(settings, 'BEST_SELLERS_COUNT', 5)])
    return [row[field] for row in rows]
