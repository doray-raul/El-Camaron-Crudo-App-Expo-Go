/**
 * FILE: src/components/Chip.tsx  |  Selectable pill used by the filters (categories, statuses, spice).
 * Optional extras: an icon, a counter bubble (count) and "highlight" (lights it up with a pulsing dot,
 * used by the Orders tab to point at the statuses that need attention).
 */
import { Ionicons } from '@expo/vector-icons';
import { useEffect, useRef } from 'react';
import { Animated, Pressable, StyleSheet, Text, View } from 'react-native';

import { colors, spacing } from '@/theme';

interface Props {
  text: string;
  active: boolean;
  onPress: () => void;
  icon?: keyof typeof Ionicons.glyphMap; // shown before the text (the checkmark replaces it when active)
  count?: number; // small number at the end, e.g. how many orders have that status (hidden when 0)
  highlight?: boolean; // "something here needs attention": orange border, pulsing dot and colored counter
}

/** Small dot that fades in and out in a loop while the chip is highlighted. */
function PulseDot({ color }: { color: string }) {
  const opacity = useRef(new Animated.Value(1)).current;

  useEffect(() => {
    const loop = Animated.loop(
      Animated.sequence([
        Animated.timing(opacity, { toValue: 0.25, duration: 700, useNativeDriver: true }),
        Animated.timing(opacity, { toValue: 1, duration: 700, useNativeDriver: true }),
      ]),
    );
    loop.start();
    return () => loop.stop();
  }, [opacity]);

  return <Animated.View style={[styles.dot, { backgroundColor: color, opacity }]} />;
}

/** Selectable "pill" option. The active one is painted teal with a checkmark. */
export function Chip({ text, active, onPress, icon, count, highlight }: Props) {
  const lit = !!highlight && !active;
  const showCount = count !== undefined && count > 0;

  return (
    <Pressable
      onPress={onPress}
      accessibilityRole="button"
      accessibilityState={{ selected: active }}
      accessibilityLabel={showCount ? `${text}: ${count}` : text}
      style={[styles.chip, lit && styles.highlight, active && styles.active]}
    >
      {highlight && <PulseDot color={active ? colors.accent : colors.primary} />}
      {active ? (
        <Ionicons name="checkmark" size={14} color={colors.white} />
      ) : icon ? (
        <Ionicons name={icon} size={14} color={lit ? colors.primary : colors.secondary} />
      ) : null}
      <Text style={[styles.text, lit && styles.textHighlight, active && styles.textActive]}>{text}</Text>
      {showCount && (
        <View style={[styles.count, lit && styles.countHighlight, active && styles.countActive]}>
          <Text style={[styles.countText, (lit || active) && styles.countTextStrong]}>{count}</Text>
        </View>
      )}
    </Pressable>
  );
}

const styles = StyleSheet.create({
  chip: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
    paddingHorizontal: spacing.m,
    paddingVertical: 8,
    borderRadius: 999,
    borderWidth: 1.5,
    borderColor: colors.border,
    backgroundColor: colors.white,
  },
  active: {
    backgroundColor: colors.secondary,
    borderColor: colors.secondary,
  },
  highlight: {
    borderColor: colors.primary,
    backgroundColor: colors.primarySoft,
  },
  text: {
    fontSize: 13,
    fontWeight: '500',
    color: colors.text,
  },
  textActive: {
    color: colors.white,
    fontWeight: '700',
  },
  textHighlight: {
    color: colors.primaryDark,
    fontWeight: '700',
  },
  dot: {
    width: 8,
    height: 8,
    borderRadius: 4,
  },
  count: {
    minWidth: 20,
    height: 20,
    paddingHorizontal: 5,
    borderRadius: 10,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: colors.background,
  },
  countHighlight: {
    backgroundColor: colors.primary,
  },
  countActive: {
    backgroundColor: 'rgba(255, 255, 255, 0.25)',
  },
  countText: {
    fontSize: 11,
    fontWeight: '800',
    color: colors.textMuted,
  },
  countTextStrong: {
    color: colors.white,
  },
});
