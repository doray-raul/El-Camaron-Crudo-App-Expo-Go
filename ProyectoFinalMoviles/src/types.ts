/**
 * FILE: src/types.ts  |  TypeScript types of the API responses.
 * If a field is added to a Django serializer, add it to its interface here too.
 */
// Types that describe the API responses.
// They match the Django serializers (catalog/serializers.py).
// Note: Django DecimalField values arrive as text ("85.00").

export interface User {
  id: number;
  username: string;
  email: string;
  is_staff: boolean;
  is_superuser: boolean;
  is_active: boolean;
  date_joined: string;
}

export interface MenuCategory {
  id: number;
  name: string;
  description: string;
  total_dishes: number;
}

export interface RecipeIngredient {
  id: number;
  supply_name: string;
  quantity: string;
  unit: string;
}

export interface Presentation {
  id: number;
  dish: number;
  name: string;
  price: string;
  available_now: boolean;
  low_stock: boolean; // "¡Últimas porciones!": the inventory only covers a few
  possible_servings?: number | null; // admin only (kitchen data)
  recipe?: RecipeIngredient[]; // admin only (kitchen data)
}

export interface Photo {
  id: number;
  image: string;
  description: string;
}

export interface Review {
  id: number;
  user: string;
  rating: number;
  comment: string;
  created: string;
}

export interface Dish {
  id: number;
  name: string;
  description: string;
  image: string | null;
  photos: Photo[];
  spice: number;
  featured: boolean; // featured by the admin
  is_best_seller: boolean; // featured automatically: one of the best sellers ("Más vendido")
  available: boolean;
  available_now: boolean;
  few_left: boolean; // the admin turned on "Quedan pocos"
  low_stock: boolean; // show "¡Quedan pocos!" (few_left OR the inventory covers few servings)
  created: string;
  category: MenuCategory;
  price_from: number | string | null;
  presentations: Presentation[];
  average_rating: number | null;
  is_favorite: boolean;
  reviews: Review[];
}

// Shape of any Django REST Framework paginated list
export interface Page<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

// ---------- Store (merch) ----------

export interface StoreCategory {
  id: number;
  name: string;
  description: string;
  total_products: number;
}

/** Size / color of a product. Each variant has its own price, SKU and stock. */
export interface Variant {
  id: number;
  name: string;
  sku: string;
  price: string;
  stock: number;
  low_stock: boolean; // stock at its minimum or below ("¡Últimas piezas!" when stock > 0)
  min_stock?: number; // admin only: from how many pieces on it counts as low stock
}

/** Variant as returned by /store/variants/ (includes which product it belongs to). */
export interface FullVariant extends Variant {
  product: number;
  min_stock: number;
}

export interface Product {
  id: number;
  name: string;
  description: string;
  image: string | null;
  photos: Photo[];
  featured: boolean; // featured by the admin
  is_best_seller: boolean; // featured automatically: one of the best sellers ("Más vendido")
  available: boolean;
  low_stock: boolean; // "¡Últimas piezas!": every size with stock is at its minimum or below
  created: string;
  category: StoreCategory;
  price_from: number | string | null;
  total_stock: number;
  variants: Variant[];
}

// ---------- Orders ----------

export type OrderStatus = 'pending' | 'preparing' | 'ready' | 'delivered' | 'cancelled';

export interface OrderItem {
  id: number;
  presentation: number | null; // food
  product_variant: number | null; // merch
  name: string;
  type: 'food' | 'merch';
  quantity: number;
  unit_price: string;
  subtotal: string;
}

export interface Order {
  id: number;
  user: string;
  status: OrderStatus;
  note: string;
  items: OrderItem[];
  total: string;
  created: string;
}

// ---------- Admin dashboard ----------

/** /orders/summary/: what the order notifications watch (badge, chips, alerts). */
export interface OrdersSummary {
  counts: Record<OrderStatus, number>;
  recent: { id: number; status: OrderStatus }[]; // newest orders (id and status only), newest first
  stock_alerts?: number; // admin only: supplies + store sizes at their minimum or below
}

export interface Stats {
  orders_by_status: Record<OrderStatus, number>;
  delivered_revenue: number | string;
  best_sellers: { name: string; sold: number }[];
  low_stock_supplies: number;
  low_stock_merch: number;
}
