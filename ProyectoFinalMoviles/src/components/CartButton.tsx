/**
 * FILE: src/components/CartButton.tsx  |  Cart button of the header and bottom cart bar.
 * Both are shown in the tabs (Menú, Tienda...) and in the dish / product detail screens,
 * so the cart is always one tap away.
 */
import { Ionicons } from '@expo/vector-icons';
import { router } from 'expo-router';
import { Pressable, StyleSheet, Text, View, useWindowDimensions } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { useCart } from '@/context/CartContext';
import { colors, spacing } from '@/theme';
import { formatPrice } from '@/utils/format';

/** Header button: "Carrito" with the number of pieces. It is on every tab and on the detail screens. */
export function HeaderCartButton() {
  const { totalPieces } = useCart();
  // On narrow phones only the icon is shown, so the title of the header still fits
  const { width } = useWindowDimensions();
  const showText = width >= 380;

  return (
    <Pressable
      onPress={() => router.push('/cart')}
      hitSlop={8}
      accessibilityRole="button"
      accessibilityLabel={`Ver carrito, ${totalPieces} piezas`}
      style={styles.header}
    >
      <Ionicons name="cart-outline" size={20} color={colors.white} />
      {showText && <Text style={styles.headerText}>Carrito</Text>}
      {totalPieces > 0 && (
        <View style={styles.badge}>
          <Text style={styles.badgeText}>{totalPieces}</Text>
        </View>
      )}
    </Pressable>
  );
}

/**
 * Bar shown at the bottom of the Menu, the Store and the dish / product detail screens when the cart
 * has something, so the next step ("Ver carrito") is always visible.
 * safeBottom: true on screens without the tab bar (the detail screens). It adds the space of the
 * Android navigation bar / iPhone home indicator, so the bar is never hidden behind them.
 */
export function CartBar({ safeBottom = false }: { safeBottom?: boolean }) {
  const { totalPieces, totalPrice } = useCart();
  const insets = useSafeAreaInsets();
  if (totalPieces === 0) return null;

  return (
    <View style={[styles.barContainer, safeBottom && { paddingBottom: spacing.s + insets.bottom }]}>
      <Pressable onPress={() => router.push('/cart')} accessibilityRole="button" style={styles.bar}>
        <View style={styles.barIcon}>
          <Ionicons name="cart" size={20} color={colors.primary} />
          <View style={styles.badge}>
            <Text style={styles.badgeText}>{totalPieces}</Text>
          </View>
        </View>
        <Text style={styles.barText} numberOfLines={1}>
          Ver carrito y hacer pedido
        </Text>
        <Text style={styles.barTotal}>{formatPrice(totalPrice)}</Text>
      </Pressable>
    </View>
  );
}

const styles = StyleSheet.create({
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    marginRight: spacing.l,
    paddingHorizontal: spacing.m,
    paddingVertical: 6,
    borderRadius: 999,
    backgroundColor: colors.darkLight,
  },
  headerText: {
    color: colors.white,
    fontSize: 14,
    fontWeight: '700',
  },
  badge: {
    minWidth: 20,
    height: 20,
    paddingHorizontal: 5,
    borderRadius: 10,
    backgroundColor: colors.accent,
    alignItems: 'center',
    justifyContent: 'center',
  },
  badgeText: {
    fontSize: 11,
    fontWeight: '800',
    color: colors.textOnAccent,
  },
  barContainer: {
    paddingHorizontal: spacing.l,
    paddingVertical: spacing.s,
    backgroundColor: colors.background,
  },
  bar: {
    width: '100%',
    maxWidth: 640,
    alignSelf: 'center',
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.m,
    paddingVertical: spacing.m,
    paddingHorizontal: spacing.l,
    borderRadius: 999,
    backgroundColor: colors.primary,
  },
  barIcon: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
    paddingHorizontal: spacing.s,
    paddingVertical: 4,
    borderRadius: 999,
    backgroundColor: colors.white,
  },
  barText: {
    flex: 1,
    color: colors.white,
    fontSize: 15,
    fontWeight: '800',
  },
  barTotal: {
    color: colors.white,
    fontSize: 16,
    fontWeight: '800',
  },
});
