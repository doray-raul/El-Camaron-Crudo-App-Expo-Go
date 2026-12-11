/**
 * FILE: src/components/Badges.tsx  |  Labels drawn over the photo of the dish / product cards.
 * - CardTags:         "Destacado" (chosen by the admin) and "Más vendido" (automatic, top sellers).
 * - CardNotice:       bar at the bottom of the photo: "¡Quedan pocos!", "Agotado", "Oculto"...
 * - VisibilityButton: admin only, quick "Ocultar" / "Mostrar" button in the corner of the card.
 * The data comes from the API: featured, is_best_seller, low_stock, available (see src/types.ts).
 */
import { Ionicons } from '@expo/vector-icons';
import { ActivityIndicator, Pressable, StyleSheet, Text, View } from 'react-native';

import { colors, spacing } from '@/theme';

type IconName = keyof typeof Ionicons.glyphMap;

/** Top-left labels of a card. Nothing is drawn when the item is neither featured nor a best seller. */
export function CardTags({ featured, bestSeller }: { featured: boolean; bestSeller: boolean }) {
  if (!featured && !bestSeller) return null;
  return (
    <View style={styles.tags} pointerEvents="none">
      {featured && (
        <View style={[styles.tag, styles.featured]}>
          <Ionicons name="star" size={12} color={colors.textOnAccent} />
          <Text style={[styles.tagText, styles.featuredText]}>Destacado</Text>
        </View>
      )}
      {bestSeller && (
        <View style={[styles.tag, styles.bestSeller]}>
          <Ionicons name="flame" size={12} color={colors.white} />
          <Text style={[styles.tagText, styles.bestSellerText]}>Más vendido</Text>
        </View>
      )}
    </View>
  );
}

/**
 * Bar at the bottom of the photo.
 * tone "dark" = information (not available, hidden); "warning" = urgency (few left).
 */
export function CardNotice({ text, icon, tone = 'dark' }: { text: string; icon?: IconName; tone?: 'dark' | 'warning' }) {
  return (
    <View style={[styles.notice, tone === 'warning' && styles.noticeWarning]} pointerEvents="none">
      {icon && <Ionicons name={icon} size={14} color={colors.white} />}
      <Text style={styles.noticeText}>{text}</Text>
    </View>
  );
}

/**
 * Admin shortcut to hide / show an item without opening it.
 * It must be rendered as a SIBLING of the card's Pressable (never inside it): in the browser
 * a button inside another button is not allowed.
 */
export function VisibilityButton({
  visible,
  loading,
  onPress,
}: {
  visible: boolean;
  loading?: boolean;
  onPress: () => void;
}) {
  return (
    <Pressable
      onPress={onPress}
      disabled={loading}
      hitSlop={6}
      accessibilityRole="button"
      accessibilityLabel={visible ? 'Ocultar a los clientes' : 'Mostrar a los clientes'}
      style={({ pressed }) => [styles.visibility, !visible && styles.visibilityHidden, pressed && styles.pressed]}
    >
      {loading ? (
        <ActivityIndicator size="small" color={colors.white} />
      ) : (
        <Ionicons name={visible ? 'eye-off-outline' : 'eye-outline'} size={15} color={colors.white} />
      )}
      <Text style={styles.visibilityText}>{visible ? 'Ocultar' : 'Mostrar'}</Text>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  tags: {
    position: 'absolute',
    top: spacing.s,
    left: spacing.s,
    alignItems: 'flex-start',
    gap: 4,
  },
  tag: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
    borderRadius: 999,
    paddingHorizontal: spacing.s,
    paddingVertical: 4,
  },
  tagText: {
    fontSize: 11,
    fontWeight: '800',
  },
  featured: {
    backgroundColor: colors.accent,
  },
  featuredText: {
    color: colors.textOnAccent,
  },
  bestSeller: {
    backgroundColor: colors.primary,
  },
  bestSellerText: {
    color: colors.white,
  },
  notice: {
    position: 'absolute',
    left: 0,
    right: 0,
    bottom: 0,
    flexDirection: 'row',
    justifyContent: 'center',
    alignItems: 'center',
    gap: 5,
    backgroundColor: 'rgba(28, 29, 33, 0.75)',
    paddingVertical: 6,
  },
  noticeWarning: {
    backgroundColor: 'rgba(180, 83, 9, 0.92)',
  },
  noticeText: {
    color: colors.white,
    fontSize: 12,
    fontWeight: '700',
  },
  visibility: {
    position: 'absolute',
    top: spacing.s,
    right: spacing.s,
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
    paddingHorizontal: spacing.s,
    paddingVertical: 5,
    borderRadius: 999,
    backgroundColor: 'rgba(28, 29, 33, 0.78)',
  },
  visibilityHidden: {
    backgroundColor: colors.success,
  },
  visibilityText: {
    color: colors.white,
    fontSize: 12,
    fontWeight: '700',
  },
  pressed: {
    opacity: 0.8,
  },
});
