/**
 * FILE: app/(tabs)/_layout.tsx  |  Bottom tab bar: Menú, Tienda, Favoritos, Pedidos, Panel (admin), Ajustes.
 * Each <Tabs.Screen name="x"> is the file app/(tabs)/x.tsx.
 * Badges (red bubbles) come from OrderAlertsContext: "Pedidos" = pending orders (admin) or orders
 * in progress (customer); "Panel" = inventory alerts (admin).
 * To add a tab: create app/(tabs)/<name>.tsx and add a <Tabs.Screen name="<name>"> here.
 */
import { Ionicons } from '@expo/vector-icons';
import { Tabs } from 'expo-router';
import { StyleSheet, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { HeaderCartButton } from '@/components/CartButton';
import { ShrimpIcon } from '@/components/Logo';
import { useAuth } from '@/context/AuthContext';
import { useOrderAlerts } from '@/context/OrderAlertsContext';
import { colors } from '@/theme';

/** Header title: business icon + section name. */
function HeaderTitle({ text }: { text: string }) {
  return (
    <View style={styles.title}>
      <ShrimpIcon size={32} />
      <Text style={styles.titleText} numberOfLines={1}>
        {text}
      </Text>
    </View>
  );
}

type IconName = keyof typeof Ionicons.glyphMap;

/** Tab icon: filled when selected, outlined when not. */
function icon(filled: IconName, outline: IconName) {
  // The tab bar sends its color as a ColorValue; the tabs always use plain text colors
  return ({ color, size, focused }: { color: unknown; size: number; focused: boolean }) => (
    <Ionicons name={focused ? filled : outline} color={typeof color === 'string' ? color : undefined} size={size} />
  );
}

/**
 * Main tabs. The "Carrito" (cart) button is in the header of all of them.
 * The "Panel" tab only exists for the admin (href: null hides it from customers).
 */
export default function TabsLayout() {
  const { isAdmin } = useAuth();
  const { badge, stockAlerts } = useOrderAlerts();
  // Space of the Android navigation bar / iPhone home indicator, so the tabs are never covered
  const insets = useSafeAreaInsets();

  return (
    <Tabs
      screenOptions={{
        headerStyle: { backgroundColor: colors.dark },
        headerTintColor: colors.white,
        headerRight: () => <HeaderCartButton />,
        tabBarActiveTintColor: colors.primary,
        tabBarInactiveTintColor: colors.textMuted,
        tabBarLabelStyle: { fontSize: 12, fontWeight: '700' },
        tabBarBadgeStyle: styles.badge,
        tabBarStyle: {
          backgroundColor: colors.white,
          borderTopColor: colors.border,
          height: 64 + insets.bottom,
          paddingTop: 4,
          paddingBottom: 8 + insets.bottom,
        },
      }}
    >
      <Tabs.Screen
        name="index"
        options={{
          title: 'Menú',
          headerTitle: () => <HeaderTitle text="El Camarón Crudo" />,
          tabBarIcon: icon('restaurant', 'restaurant-outline'),
        }}
      />
      <Tabs.Screen
        name="store"
        options={{
          title: 'Tienda',
          headerTitle: () => <HeaderTitle text="Tienda" />,
          tabBarIcon: icon('bag-handle', 'bag-handle-outline'),
        }}
      />
      <Tabs.Screen
        name="favorites"
        options={{
          title: 'Favoritos',
          headerTitle: () => <HeaderTitle text="Mis favoritos" />,
          tabBarIcon: icon('heart', 'heart-outline'),
        }}
      />
      <Tabs.Screen
        name="orders"
        options={{
          title: 'Pedidos',
          headerTitle: () => <HeaderTitle text={isAdmin ? 'Pedidos' : 'Mis pedidos'} />,
          tabBarIcon: icon('receipt', 'receipt-outline'),
          // Admin: orders waiting to be attended. Customer: their orders that are not finished
          tabBarBadge: badge > 0 ? badge : undefined,
        }}
      />
      <Tabs.Screen
        name="dashboard"
        options={{
          title: 'Panel',
          href: isAdmin ? undefined : null,
          headerTitle: () => <HeaderTitle text="Panel del negocio" />,
          tabBarIcon: icon('stats-chart', 'stats-chart-outline'),
          // Supplies and store sizes at their minimum stock
          tabBarBadge: isAdmin && stockAlerts > 0 ? stockAlerts : undefined,
        }}
      />
      <Tabs.Screen
        name="settings"
        options={{
          title: 'Ajustes',
          headerTitle: () => <HeaderTitle text="Ajustes" />,
          tabBarIcon: icon('settings', 'settings-outline'),
        }}
      />
    </Tabs>
  );
}

const styles = StyleSheet.create({
  title: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
    flexShrink: 1,
  },
  titleText: {
    flexShrink: 1,
    color: colors.white,
    fontSize: 18,
    fontWeight: '800',
  },
  badge: {
    backgroundColor: colors.primary,
    color: colors.white,
    fontSize: 11,
    fontWeight: '800',
  },
});
