# El Camarón Crudo - App (Expo + TypeScript)

App that consumes the Django REST API (folder `CamaronCrudo`, next to this one). It has three parts:

- **Menu**: dishes with search, filters, "Destacados", favorites and a detail screen with prices.
- **Store**: merch (caps, t-shirts, mugs...) with sizes/colors and stock.
- **Orders**: a cart with food and merch, placing the order and tracking its status (with notifications).

The administrator can also create, edit, hide and delete dishes and products, manage the store inventory,
move orders forward and see the dashboard with the business statistics.

> The code and comments are in English. The user interface (what the customer sees) stays in Spanish.

## How to run it

| What | How |
|---|---|
| Everything on the phone (API + app) | Double click `INICIAR_EN_CELULAR.bat` and scan the QR with Expo Go (same Wi-Fi as the PC) |
| Browser | Same as above and press `w` in the Expo window |
| Check that the TypeScript code has no errors | Double click `VERIFICAR_CODIGO.cmd` (result in `verificacion_typescript.log`) |
| First time on a new PC | `npm install` |

`INICIAR_EN_CELULAR.bat` runs `iniciar_celular.ps1`: it detects the PC's IP, opens ports 8000 and 8081 in the
firewall, starts Django on `0.0.0.0:8000` in another window and starts Expo.

Test users: `admin / admin12345` (admin options and Dashboard) and `cliente / cliente12345`.

Code changes do not need a restart: shake the phone and tap **Reload** (or press `r` in the Expo window).
Restart Expo only after installing a package or changing `app.json`.

## Structure

The rule of thumb: **`app/` = what you see, `src/api/` = how it talks to Django, `src/context/` = what the whole app remembers.**

```
app/                          Screens. expo-router turns every file into a route
  _layout.tsx                 Root: providers (session, settings, cart, toasts, order alerts) and which
                              screens exist with / without a session (Stack.Protected)
  login.tsx / register.tsx    Log in and create an account
  cart.tsx                    Review the cart and place the order
  (tabs)/_layout.tsx          Bottom tabs, their badges and the "Carrito" button in the header
  (tabs)/index.tsx            Menu: search, categories, ordering, spice, "Destacados", pagination
  (tabs)/store.tsx            Store: search, categories, ordering, "only in stock", "Destacados"
  (tabs)/favorites.tsx        The user's favorite dishes
  (tabs)/orders.tsx           My orders (customer) or all orders (admin), status chips with counters
  (tabs)/dashboard.tsx        Business dashboard (admin only)
  (tabs)/settings.tsx         Ajustes: preferences, server address, account and logout
  dish/[id].tsx               Dish detail: photos, prices, add to cart, admin options
  dish/form.tsx               Create / edit a dish (admin only)
  product/[id].tsx            Product detail: size, quantity, add to cart, inventory (admin)
  product/form.tsx            Create / edit a product (admin only)
  order/[id].tsx              Order detail: progress, lines, cancel, change status (admin)

src/
  config.ts                   API URL (detected automatically for browser, phone and emulator)
  theme.ts                    Colors (taken from the logo) and measurements
  types.ts                    Types of the API responses (Dish, Product, Order...)
  api/client.ts               Central fetch: token, JSON / FormData, timeouts and error handling
  api/auth.ts                 login, register, profile, logout
  api/dishes.ts               Menu endpoints
  api/store.ts                Store endpoints (products, variants, stock)
  api/orders.ts               Orders, order summary (notifications) and statistics
  api/image.ts                How an image is attached when uploading it (web vs. phone)
  context/AuthContext.tsx     Session (token saved in AsyncStorage) and isAdmin
  context/SettingsContext.tsx Preferences of "Ajustes" (page size, default order...) saved ON THE DEVICE
  context/CartContext.tsx     Cart: add, change quantity, remove, total (saved on the device)
  context/ToastContext.tsx    Short messages at the bottom ("Se agregó al carrito")
  context/OrderAlertsContext.tsx  Order notifications: tab badges and banners like "¡Nuevo pedido!"
  hooks/                      useDebounce (search), useColumns (grid), usePullToRefresh
  utils/format.ts             Price and date formatting
  utils/orders.ts             Texts, colors and order of the order statuses
  components/                 Reusable UI pieces:
    Button, TextField, Chip, Counter, Paginator, ConfirmModal, States (loading / empty / error),
    DishCard, ProductCard, Badges (labels on the cards), StatusBadge, SpiceLevel, CartButton,
    ImageSelector, FormStep, KeyboardScreen, Logo

assets/                       Business logo and app icons
docs/                         Postman collection of the API
```

## If you are asked to change something

| Request | File |
|---|---|
| A screen (texts, layout) | the file of that screen in `app/` |
| The tabs at the bottom | `app/(tabs)/_layout.tsx` |
| Preferences of Ajustes (page size options, defaults) | `src/context/SettingsContext.tsx` (screen: `app/(tabs)/settings.tsx`) |
| How a request is sent to the API | the file of that topic in `src/api/` (base: `src/api/client.ts`) |
| The API address | `src/config.ts` |
| A data type coming from the API | `src/types.ts` |
| Colors | `src/theme.ts` |
| How often the order notifications ask the API | `POLL_MS` in `src/context/OrderAlertsContext.tsx` |

## Where each requirement is

| Requirement | Where |
|---|---|
| Authentication | `context/AuthContext.tsx`, `login.tsx`, `register.tsx`, `Stack.Protected` in `app/_layout.tsx` |
| Catalog | `(tabs)/index.tsx` (menu) and `(tabs)/store.tsx` (merch) |
| CRUD | Dishes: `dish/form.tsx` and `dish/[id].tsx`. Products: `product/form.tsx` and `product/[id].tsx` (also sizes) |
| Detail with images | `dish/[id].tsx` and `product/[id].tsx` (main image + gallery) |
| Search and filters | Menu: `?search=`, `?category=`, `?ordering=`, `?max_spice=`, `?highlighted=`. Store: `?search=`, `?category=`, `?in_stock=`, `?highlighted=`. Orders: `?status=` |
| Favorites | API custom action `favorite`, tab `(tabs)/favorites.tsx` |
| Configurable pagination | `components/Paginator.tsx` + `?page_size=` chosen in Ajustes (menu, store, favorites and orders) |
| Settings | `(tabs)/settings.tsx` + `context/SettingsContext.tsx` |
| Error handling | `api/client.ts` (`ApiError`), `components/States.tsx`, per-field errors in forms, red toasts |
| UI/UX | Logo colors in `theme.ts`, confirmations before deleting, labels, notifications, loading / empty / error states |

API custom actions used by the app: `favorite`, `my_favorites`, `toggle_availability` (dishes and products),
`adjust_stock`, `low_stock`, `cancel`, `change_status` and `summary` (orders).

## How an order travels

1. On the detail of a dish or product, "Agregar al carrito" saves the line in `CartContext`
   (only on the device, it does not touch the API yet).
2. In `cart.tsx`, "Hacer pedido" converts the cart with `toApiLines()` and calls `createOrder()`
   from `api/orders.ts`, which does `POST /api/orders/`.
3. Django checks every line, calculates prices and deducts inventory inside a transaction.
   If something is short, it returns an error (for example "Solo quedan 2 de Gorra - Negra"), nothing is saved
   and the app shows the message in the cart.
4. If it works, the cart is emptied and the order is created. The admin gets a "¡Nuevo pedido!" banner,
   moves it forward with `change_status`, and the customer gets "¡Ya estamos preparando tu pedido!" /
   "¡Tu pedido está listo!" (`OrderAlertsContext` asks `GET /api/orders/summary/` every 15 seconds).
