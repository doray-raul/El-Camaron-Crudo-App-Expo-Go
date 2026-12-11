/**
 * FILE: src/context/OrderAlertsContext.tsx  |  Order notifications inside the app (no extra packages).
 * - Every POLL_MS it asks GET /api/orders/summary/ (only with a session and while the app is open).
 * - Badge of the "Pedidos" tab: admin = pending orders; customer = their orders in progress.
 * - Badge of the "Panel" tab (admin): inventory alerts (supplies and sizes at their minimum).
 * - When something changes it shows a banner at the top (tap it to open the order) and vibrates:
 *     admin    -> "¡Nuevo pedido!", "Pedido cancelado por el cliente"
 *     customer -> "¡Ya estamos preparando tu pedido!", "¡Tu pedido está listo!", "Pedido entregado"...
 * - "revision" goes up every time the summary changes, so the order screens reload by themselves.
 * Any screen: const { badge, summary, refresh } = useOrderAlerts();
 * To change how often it asks: POLL_MS. To change a text: CUSTOMER_NOTICES / buildNotice().
 */
import { Ionicons } from '@expo/vector-icons';
import { router } from 'expo-router';
import { createContext, ReactNode, useCallback, useContext, useEffect, useRef, useState } from 'react';
import { Animated, AppState, Platform, Pressable, StyleSheet, Text, Vibration, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { getOrdersSummary } from '@/api/orders';
import { useAuth } from './AuthContext';
import { colors, radius, spacing } from '@/theme';
import { OrderStatus, OrdersSummary } from '@/types';

const POLL_MS = 15000; // how often the summary is requested while the app is open (15 s)
const BANNER_MS = 6000; // how long a notification stays on screen

type IconName = keyof typeof Ionicons.glyphMap;

interface Notice {
  title: string;
  message: string;
  icon: IconName;
  color: string;
  orderId: number | null; // tapping opens this order (null = the Orders tab)
}

interface OrderAlertsValue {
  summary: OrdersSummary | null;
  badge: number; // number on the "Pedidos" tab (0 = no badge)
  stockAlerts: number; // admin: number on the "Panel" tab
  revision: number; // goes up when the orders changed: the order screens reload with it
  refresh: () => void; // asks right now, without a banner (after the user's own action)
}

const Context = createContext<OrderAlertsValue | null>(null);

/** What the customer is told when one of their orders reaches each status. */
const CUSTOMER_NOTICES: Partial<Record<OrderStatus, { title: string; text: string; icon: IconName; color: string }>> = {
  preparing: {
    title: '¡Ya estamos preparando tu pedido!',
    text: 'ya está en la cocina.',
    icon: 'flame-outline',
    color: colors.secondary,
  },
  ready: {
    title: '¡Tu pedido está listo!',
    text: 'ya te espera en el local. Pasa por él.',
    icon: 'bag-check-outline',
    color: colors.primary,
  },
  delivered: {
    title: 'Pedido entregado',
    text: 'se entregó. ¡Buen provecho!',
    icon: 'checkmark-circle-outline',
    color: colors.success,
  },
  cancelled: {
    title: 'Pedido cancelado',
    text: 'se canceló. Si tienes dudas, pregunta en el local.',
    icon: 'close-circle-outline',
    color: colors.error,
  },
};

/** Banner for the customer about one of their orders. */
function customerNotice(orderId: number, status: OrderStatus): Notice | null {
  const info = CUSTOMER_NOTICES[status];
  if (!info) return null;
  return { title: info.title, message: `El pedido #${orderId} ${info.text}`, icon: info.icon, color: info.color, orderId };
}

/**
 * Decides what to tell the user by comparing the statuses already known with the new summary.
 * previous = null means it is the first summary of the session (only a reminder is shown).
 */
function buildNotice(previous: Map<number, OrderStatus> | null, data: OrdersSummary, admin: boolean): Notice | null {
  if (previous === null) {
    // First summary after opening the app / logging in: remind only what needs attention
    if (admin && data.counts.pending > 0) {
      const n = data.counts.pending;
      return {
        title: n === 1 ? 'Tienes 1 pedido pendiente' : `Tienes ${n} pedidos pendientes`,
        message: 'Toca aquí para atenderlos.',
        icon: 'notifications-outline',
        color: colors.primary,
        orderId: null,
      };
    }
    const ready = data.recent.find((o) => o.status === 'ready');
    return !admin && ready ? customerNotice(ready.id, 'ready') : null;
  }

  if (admin) {
    // New orders = ids that were not there before and are still pending
    const fresh = data.recent.filter((o) => o.status === 'pending' && !previous.has(o.id));
    if (fresh.length === 1) {
      return {
        title: '¡Nuevo pedido!',
        message: `El pedido #${fresh[0].id} está esperando que lo atiendas.`,
        icon: 'receipt-outline',
        color: colors.primary,
        orderId: fresh[0].id,
      };
    }
    if (fresh.length > 1) {
      return {
        title: `¡${fresh.length} pedidos nuevos!`,
        message: 'Están esperando en "Pendiente".',
        icon: 'receipt-outline',
        color: colors.primary,
        orderId: null,
      };
    }
    const cancelled = data.recent.find((o) => o.status === 'cancelled' && previous.get(o.id) === 'pending');
    if (cancelled) {
      return {
        title: 'Un cliente canceló su pedido',
        message: `El pedido #${cancelled.id} se canceló y el inventario se regresó.`,
        icon: 'close-circle-outline',
        color: colors.textMuted,
        orderId: cancelled.id,
      };
    }
    return null;
  }

  // Customer: the newest of their orders whose status changed
  for (const o of data.recent) {
    const before = previous.get(o.id);
    if (before && before !== o.status) return customerNotice(o.id, o.status);
  }
  return null;
}

/** Card that slides down from the top. Tapping it opens the order; the X closes it. */
function NoticeBanner({ notice, onClose }: { notice: Notice; onClose: () => void }) {
  const insets = useSafeAreaInsets();
  const slide = useRef(new Animated.Value(-160)).current;

  useEffect(() => {
    slide.setValue(-160);
    Animated.spring(slide, { toValue: 0, friction: 8, useNativeDriver: Platform.OS !== 'web' }).start();
    const timer = setTimeout(onClose, BANNER_MS);
    return () => clearTimeout(timer);
  }, [notice, slide, onClose]);

  /** Opens the order of the notification (or the Orders tab when there are several). */
  function open() {
    onClose();
    if (notice.orderId) router.push(`/order/${notice.orderId}`);
    else router.navigate('/orders');
  }

  return (
    <Animated.View
      pointerEvents="box-none"
      style={[styles.container, { top: insets.top + spacing.s, transform: [{ translateY: slide }] }]}
    >
      <View style={[styles.banner, { borderLeftColor: notice.color }]}>
        {/* Two separate Pressables (not one inside the other): in the browser a button cannot contain another */}
        <Pressable onPress={open} accessibilityRole="button" style={styles.content}>
          <View style={[styles.icon, { backgroundColor: notice.color }]}>
            <Ionicons name={notice.icon} size={20} color={colors.white} />
          </View>
          <View style={styles.texts}>
            <Text style={styles.title}>{notice.title}</Text>
            <Text style={styles.message}>{notice.message}</Text>
            <Text style={[styles.action, { color: notice.color }]}>
              {notice.orderId ? 'Toca para ver el pedido' : 'Toca para ver los pedidos'}
            </Text>
          </View>
        </Pressable>
        <Pressable onPress={onClose} hitSlop={10} accessibilityLabel="Cerrar aviso" style={styles.close}>
          <Ionicons name="close" size={18} color={colors.textMuted} />
        </Pressable>
      </View>
    </Animated.View>
  );
}

/**
 * Watches the orders of the session. Mounted in app/_layout.tsx, inside AuthProvider,
 * so it knows who is logged in and whether they are an admin.
 */
export function OrderAlertsProvider({ children }: { children: ReactNode }) {
  const { token, user, isAdmin } = useAuth();
  const [summary, setSummary] = useState<OrdersSummary | null>(null);
  const [revision, setRevision] = useState(0);
  const [notice, setNotice] = useState<Notice | null>(null);

  // Statuses already seen (order id -> status). null = nothing seen yet in this session
  const known = useRef<Map<number, OrderStatus> | null>(null);
  const lastJson = useRef('');
  const lastRequest = useRef(0);
  const adminRef = useRef(isAdmin);
  const sessionId = token && user ? user.id : null;

  useEffect(() => {
    adminRef.current = isAdmin;
  }, [isAdmin]);

  const closeNotice = useCallback(() => setNotice(null), []);

  /**
   * Asks for the summary and compares it with the previous one.
   * silent = true only updates the numbers (used after the user's own actions, which already
   * show a toast), so nobody is notified about what they just did.
   */
  const check = useCallback(async (silent = false) => {
    const requestNumber = ++lastRequest.current;
    try {
      const data = await getOrdersSummary();
      // If a newer request was started meanwhile, this answer is old: it is ignored
      if (requestNumber !== lastRequest.current) return;

      const found = silent ? null : buildNotice(known.current, data, adminRef.current);
      known.current = new Map(data.recent.map((o) => [o.id, o.status]));
      if (found) {
        setNotice(found);
        if (Platform.OS !== 'web') Vibration.vibrate(250);
      }

      // Only re-render (and make the order screens reload) when something really changed
      const json = JSON.stringify(data);
      if (json !== lastJson.current) {
        lastJson.current = json;
        setSummary(data);
        setRevision((r) => r + 1);
      }
    } catch {
      // No connection for a moment: nothing is shown, the next round tries again
    }
  }, []);

  // Starts / stops the polling with the session and with the app going to the background
  useEffect(() => {
    // New session (or logout): forget everything; answers still on the way are ignored
    lastRequest.current += 1;
    known.current = null;
    lastJson.current = '';
    setSummary(null);
    setNotice(null);
    if (sessionId === null) return;

    check();
    let timer = setInterval(() => check(), POLL_MS);
    const subscription = AppState.addEventListener('change', (state) => {
      clearInterval(timer);
      if (state === 'active') {
        // Back to the app: ask right away and start counting again
        check();
        timer = setInterval(() => check(), POLL_MS);
      }
    });
    return () => {
      clearInterval(timer);
      subscription.remove();
    };
  }, [sessionId, check]);

  const refresh = useCallback(() => {
    if (sessionId !== null) check(true);
  }, [sessionId, check]);

  const counts = summary?.counts;
  // Admin: orders waiting to be attended. Customer: their orders that are not finished yet
  const badge = !counts ? 0 : isAdmin ? counts.pending : counts.pending + counts.preparing + counts.ready;
  const stockAlerts = isAdmin ? (summary?.stock_alerts ?? 0) : 0;

  return (
    <Context.Provider value={{ summary, badge, stockAlerts, revision, refresh }}>
      {children}
      {notice && <NoticeBanner notice={notice} onClose={closeNotice} />}
    </Context.Provider>
  );
}

/** Hook to read the order notifications from any screen. */
export function useOrderAlerts() {
  const context = useContext(Context);
  if (!context) throw new Error('useOrderAlerts must be used inside OrderAlertsProvider');
  return context;
}

/**
 * Runs "callback" every time the orders change (a new order, a status change...).
 * Used by the order list, the order detail and the dashboard so they update by themselves.
 */
export function useOrdersChanged(callback: () => void) {
  const { revision } = useOrderAlerts();
  const seen = useRef(revision);
  const latest = useRef(callback);

  useEffect(() => {
    latest.current = callback;
  }, [callback]);

  useEffect(() => {
    if (revision === seen.current) return;
    seen.current = revision;
    latest.current();
  }, [revision]);
}

const styles = StyleSheet.create({
  container: {
    position: 'absolute',
    left: spacing.m,
    right: spacing.m,
    alignItems: 'center',
    zIndex: 1000,
    elevation: 12,
  },
  banner: {
    width: '100%',
    maxWidth: 520,
    flexDirection: 'row',
    alignItems: 'flex-start',
    backgroundColor: colors.white,
    borderRadius: radius.l,
    borderLeftWidth: 5,
    shadowColor: '#000',
    shadowOpacity: 0.25,
    shadowRadius: 12,
    shadowOffset: { width: 0, height: 4 },
    elevation: 12,
  },
  content: {
    flex: 1,
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.m,
    padding: spacing.m,
  },
  icon: {
    width: 40,
    height: 40,
    borderRadius: 20,
    alignItems: 'center',
    justifyContent: 'center',
  },
  texts: {
    flex: 1,
    gap: 2,
  },
  title: {
    fontSize: 15,
    fontWeight: '800',
    color: colors.text,
  },
  message: {
    fontSize: 13,
    color: colors.text,
  },
  action: {
    fontSize: 12,
    fontWeight: '700',
    marginTop: 2,
  },
  close: {
    padding: spacing.m,
  },
});
