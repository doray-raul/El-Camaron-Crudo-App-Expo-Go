# El Camarón Crudo - App (Expo + TypeScript)

App that consumes the Django REST API (`CamaronCrudo`). It has three parts:

- **Menu**: dishes with search, filters, favorites and a detail screen with prices.
- **Store**: merch (caps, t-shirts, mugs...) with sizes/colors and stock.
- **Orders**: a cart with food and merch, placing the order and tracking its status.

The administrator can also create, edit and delete dishes and products, manage the store inventory,
move orders forward and see the dashboard with the business statistics.

> The code and comments are in English. The user interface (what the customer sees) stays in Spanish.

## How to run it

1. Start the API first (in the `CamaronCrudo` folder). This script applies the migrations, puts a photo
   on every dish/product and starts Django so phones on the same Wi-Fi can reach it:

   ```
   powershell -ExecutionPolicy Bypass -File .\start_api.ps1
   ```

   (It is the same as `python manage.py migrate`, `python manage.py load_images` and
   `python manage.py runserver 0.0.0.0:8000`.)

2. Install the app (first time only). The script installs the version of each package that is compatible with Expo:

   ```
   npm run install-deps
   ```

   After the first time, whoever clones the repository only needs `npm install`.

3. Open it:

   | Where | Command |
   |---|---|
   | Browser | `npm run web` |
   | Phone (Expo Go) | `npm start` and scan the QR with the Expo Go app (Android) or the camera (iPhone) |
   | Android emulator | `npm run android` |

   Every one of these commands first deletes the old Spanish-named screens (`scripts/remove-old-files.js`),
   because expo-router would show them as duplicated tabs. It can also be run alone with `npm run clean-old`.

Test users: `admin / admin12345` (sees the admin options and the Dashboard) and `cliente / cliente12345`.

### On a phone

- The phone and the PC must be on the **same Wi-Fi**.
- The app finds the API by itself: Expo Go downloads the app from the PC (for example `192.168.1.50:8081`),
  so it calls `http://192.168.1.50:8000/api`. The address in use is shown in **Ajustes > Servidor**.
- Django must listen on `0.0.0.0:8000` (that is what `start_api.ps1` does). With `127.0.0.1` only the PC can reach it.
- If Windows asks to allow Python through the firewall, accept it for private networks.
- The IP is detected every time, so the app keeps working when the Wi-Fi changes. A `.env` with a local IP
  (192.168.x.x) is ignored on the phone on purpose, because it is usually an old IP from another network.
- Only to point the app to an API on the internet, create a `.env` file and restart with `npx expo start -c`:

```
EXPO_PUBLIC_API_URL=https://my-api.com/api
```

### Images

The photos come from the API (`image` field of dishes and products, plus the gallery `photos`).
`python manage.py load_images` in the API folder fills all of them: real food photos from Wikimedia Commons
(free licenses, credits in `media/CREDITOS_IMAGENES.md`) and merch mockups made with the business logo.
The app icon (`assets/app-icon.png`, `assets/adaptive-icon.png`) is also made from the logo.

## Structure

```
app/                          Screens. expo-router builds the navigation from these files
  _layout.tsx                 Root: contexts + which screens are available with or without a session
  login.tsx / register.tsx    Log in and create an account
  cart.tsx                    Review the cart and place the order
  (tabs)/_layout.tsx          Bottom tabs + "Carrito" button in the header
  (tabs)/index.tsx            Menu: search, categories, ordering, spice level and pagination
  (tabs)/store.tsx            Store: search, categories, ordering and "only in stock"
  (tabs)/favorites.tsx        The user's favorite dishes
  (tabs)/orders.tsx           My orders (customer) or all orders (admin), with a status filter
  (tabs)/dashboard.tsx        Business dashboard (admin only)
  (tabs)/settings.tsx         Preferences, account data and logout
  dish/[id].tsx               Dish detail: photos, prices, add to cart, admin actions
  dish/form.tsx               Create / edit a dish (admin only)
  product/[id].tsx            Product detail: pick a size, quantity, add to cart, inventory (admin)
  product/form.tsx            Create / edit a product (admin only)
  order/[id].tsx              Order detail: progress, lines, cancel, change status (admin)

src/
  config.ts                   API URL (detected automatically for browser, phone and emulator)
  theme.ts                    Colors (taken from the logo) and measurements
  types.ts                    Types of the API responses
  api/client.ts               Central fetch: token, JSON/FormData and error handling
  api/auth.ts                 login, register, profile, logout
  api/dishes.ts               Menu endpoints
  api/store.ts                Store endpoints (products, variants, stock)
  api/orders.ts               Orders and statistics
  api/image.ts                How an image is attached when uploading it (web vs. phone)
  context/AuthContext.tsx     Session (token saved in AsyncStorage)
  context/SettingsContext.tsx Preferences saved on the device
  context/CartContext.tsx     Cart: add, change quantity, remove, total
  context/ToastContext.tsx    Short confirmation messages ("Platillo creado", "Se agregó al carrito")
  hooks/useDebounce.ts        Waits until the user stops typing before searching
  hooks/useColumns.ts         How many card columns fit on the screen
  components/KeyboardScreen.tsx  Keeps form fields visible when the phone keyboard opens
  utils/                      Price and date formatting, colors and order of the order statuses
  components/                 Reusable UI pieces (Button, DishCard, ProductCard, Counter...)

assets/                       Business logo, header icon and app icon
scripts/remove-old-files.js   Deletes the old Spanish-named files (runs before start/web/android/ios)
```

## Where each requirement is

| Requirement | Where |
|---|---|
| Authentication | `context/AuthContext.tsx`, `login.tsx`, `register.tsx`, `Stack.Protected` in `app/_layout.tsx` |
| Catalog | `(tabs)/index.tsx` (menu) and `(tabs)/store.tsx` (merch) |
| CRUD | Dishes: `dish/form.tsx` and `dish/[id].tsx`. Products: `product/form.tsx` and `product/[id].tsx` (also creates and deletes sizes) |
| Detail with images | `dish/[id].tsx` and `product/[id].tsx` (main image + gallery) |
| Search and filters | Menu: `?search=`, `?category=`, `?ordering=`, `?max_spice=`. Store: `?search=`, `?category=`, `?in_stock=`. Orders: `?status=` |
| Favorites | API custom action `favorite`, tab `(tabs)/favorites.tsx` |
| Configurable pagination | `components/Paginator.tsx` + `?page_size=` chosen in Settings (applies to menu, store, favorites and orders) |
| Settings | `(tabs)/settings.tsx` + `context/SettingsContext.tsx` |
| Error handling | `api/client.ts` (`ApiError`), `components/States.tsx`, per-field errors in forms, red toasts |
| UI/UX | Logo colors in `theme.ts`, buttons with text, confirmation toasts, loading / empty / error states |

API custom actions used by the app: `favorite`, `my_favorites`, `toggle_availability` (dishes and products),
`adjust_stock`, `low_stock`, `cancel` and `change_status` (orders).

## How an order travels

1. On the detail of a dish or product, "Agregar al carrito" saves the line in `CartContext`
   (only on the device, it does not touch the API yet).
2. In `cart.tsx`, "Hacer pedido" converts the cart with `toApiLines()` and calls `createOrder()`
   from `api/orders.ts`, which does `POST /api/orders/`.
3. Django checks every line, calculates prices and deducts inventory inside a transaction.
   If something is short, it returns an error (for example "Solo quedan 2 de Gorra - Negra"), nothing is saved
   and the app shows the message in the cart.
4. If it works, the cart is emptied and `order/[id].tsx` opens. The admin moves it forward with `change_status`
   and the customer sees the progress in "Mis pedidos".
