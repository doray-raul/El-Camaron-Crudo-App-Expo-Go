/**
 * FILE: src/components/ProductCard.tsx  |  Product card of the store list.
 * Labels: "Destacado" / "Más vendido" (top-left) and one notice at the bottom of the photo:
 * hidden by the admin > sold out > "¡Últimas piezas!".
 */
import { Ionicons } from '@expo/vector-icons';
import { Image, Pressable, StyleSheet, Text, View } from 'react-native';

import { CardNotice, CardTags, VisibilityButton } from './Badges';
import { colors, spacing, radius } from '@/theme';
import { Product } from '@/types';
import { formatPrice } from '@/utils/format';

interface Props {
  product: Product;
  onPress: () => void;
  // Admin only: quick "Ocultar / Mostrar" button (not passed = not shown)
  onToggleVisibility?: () => void;
  togglingVisibility?: boolean;
}

/**
 * Store card: photo, name, price, available sizes and how many pieces are left.
 * The whole card is one Pressable; the admin "Ocultar" button goes NEXT to it (inside a View),
 * because in the browser a button cannot be inside another button.
 */
export function ProductCard({ product, onPress, onToggleVisibility, togglingVisibility }: Props) {
  const options = product.variants.map((v) => v.name).join(' / ');

  return (
    <View style={styles.wrapper}>
      <Pressable
        onPress={onPress}
        accessibilityRole="button"
        accessibilityLabel={`Ver detalle de ${product.name}`}
        style={({ pressed }) => [styles.card, pressed && styles.pressed]}
      >
        <View>
          {product.image ? (
            <Image source={{ uri: product.image }} style={styles.image} resizeMode="cover" />
          ) : (
            <View style={[styles.image, styles.noImage]}>
              <Ionicons name="shirt-outline" size={34} color={colors.textMuted} />
              <Text style={styles.noImageText}>Sin foto</Text>
            </View>
          )}

          <CardTags featured={product.featured} bestSeller={product.is_best_seller} />

          {/* Only one notice at a time, the most important first */}
          {!product.available ? (
            <CardNotice text="Oculto: los clientes no lo ven" icon="eye-off-outline" />
          ) : product.total_stock === 0 ? (
            <CardNotice text="Agotado" />
          ) : product.low_stock ? (
            <CardNotice text="¡Últimas piezas!" icon="hourglass-outline" tone="warning" />
          ) : null}
        </View>

        <View style={styles.body}>
          <Text style={styles.category}>{product.category.name}</Text>
          <Text style={styles.name} numberOfLines={2}>
            {product.name}
          </Text>
          {options ? (
            <Text style={styles.options} numberOfLines={1}>
              {options}
            </Text>
          ) : null}

          <View style={styles.footer}>
            <Text style={styles.price}>
              {product.price_from !== null && <Text style={styles.fromLabel}>desde </Text>}
              {formatPrice(product.price_from)}
            </Text>
            <View style={styles.viewDetail}>
              <Text style={styles.viewDetailText}>Ver y comprar</Text>
              <Ionicons name="chevron-forward" size={16} color={colors.secondary} />
            </View>
          </View>
        </View>
      </Pressable>

      {onToggleVisibility && (
        <VisibilityButton visible={product.available} loading={togglingVisibility} onPress={onToggleVisibility} />
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  wrapper: {
    flex: 1,
  },
  card: {
    flex: 1,
    backgroundColor: colors.card,
    borderRadius: radius.l,
    borderWidth: 1,
    borderColor: colors.border,
    overflow: 'hidden',
  },
  pressed: {
    opacity: 0.92,
  },
  image: {
    width: '100%',
    aspectRatio: 4 / 3,
    backgroundColor: '#EFEAE3',
  },
  noImage: {
    alignItems: 'center',
    justifyContent: 'center',
    gap: 4,
  },
  noImageText: {
    fontSize: 12,
    color: colors.textMuted,
  },
  body: {
    padding: spacing.m,
    gap: spacing.xs,
  },
  category: {
    fontSize: 11,
    fontWeight: '800',
    color: colors.secondary,
    textTransform: 'uppercase',
    letterSpacing: 0.6,
  },
  name: {
    fontSize: 17,
    fontWeight: '800',
    color: colors.text,
  },
  options: {
    fontSize: 13,
    color: colors.textMuted,
  },
  footer: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginTop: spacing.s,
    paddingTop: spacing.s,
    borderTopWidth: 1,
    borderTopColor: colors.border,
  },
  price: {
    fontSize: 16,
    fontWeight: '800',
    color: colors.primary,
  },
  fromLabel: {
    fontSize: 12,
    fontWeight: '400',
    color: colors.textMuted,
  },
  viewDetail: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 2,
  },
  viewDetailText: {
    fontSize: 13,
    fontWeight: '700',
    color: colors.secondary,
  },
});
