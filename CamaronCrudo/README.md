# El Camarón Crudo - REST API (Django + Django REST Framework)

> The code and comments are in English. Texts shown to users (error messages, admin labels) stay in Spanish.

## Database: PostgreSQL

The API uses **PostgreSQL** (not SQLite). Before the first run:
1. Install PostgreSQL on the PC (the Windows installer from postgresql.org; remember the password of the `postgres` user).
2. Copy `.env.example` as `.env` and put that password in `DB_PASSWORD`.
3. `python manage.py create_db` creates the `camaron_crudo` database, `python manage.py migrate` creates the tables and `python manage.py seed_data` loads the data. (`setup_environment.ps1` does all of this.)

The connection is configured in `camaron/settings.py` -> `DATABASES` (engine `django.db.backends.postgresql`, driver `psycopg`).
You can look at the tables with pgAdmin (installed with PostgreSQL) or `psql -U postgres -d camaron_crudo`.

## How to run it

| What | How |
|---|---|
| API + app on the phone | `INICIAR_EN_CELULAR.bat` in the `ProyectoFinalMoviles` folder (starts this API too) |
| Only the API (Postman, /admin) | `powershell -ExecutionPolicy Bypass -File .\start_api.ps1` |
| After changing `models.py` or pulling changes | Double click `ACTUALIZAR_BASE.cmd`: migrate + check + automatic test of the 10 points (`actualizar_base.log`) |
| First time on a new PC | `powershell -ExecutionPolicy Bypass -File .\setup_environment.ps1` (creates `.venv`, installs, migrates and loads the data) |

By hand (PowerShell, with the virtual environment active):

    python manage.py migrate
    python manage.py seed_data      # menu, store, inventory and test users (it does not duplicate)
    python manage.py load_images    # a photo for every dish and product
    python manage.py runserver 0.0.0.0:8000
    python manage.py verify         # automatic check of the 10 points (leaves no data)

API: http://127.0.0.1:8000/api/   |   Admin: http://127.0.0.1:8000/admin/

## Test users (created by `seed_data`)
| Role | Username | Password |
|---|---|---|
| Admin (superuser) | admin | admin12345 |
| Customer | cliente | cliente12345 |

## Structure

```
camaron/                 Django project
  settings.py            Configuration: apps, DRF (token, pagination, filters, errors), CORS, media, language,
                         business rules (BEST_SELLERS_COUNT, LOW_STOCK_SERVINGS)
  urls.py                /admin/, /api/ (includes catalog/urls.py) and the media files
catalog/                 The only app: menu, store, inventory and orders
  models.py              Tables and relations
  serializers.py         JSON in / out and validations (validate_*)
  views.py               Endpoints: ViewSets, custom actions (@action), register, profile, stats
  urls.py                Router: which URL goes to which view
  filters.py             ?category= ?min_price= ?highlighted= ... (django-filter)
  permissions.py         Who can do what (IsAdminOrReadOnly...)
  pagination.py          ?page= and ?page_size= (10 by default, 50 max)
  services.py            Business logic: deduct / restore stock, best sellers
  exceptions.py          Every error with the same shape {message, fields, status}
  admin.py               How everything looks in /admin
  migrations/            History of the database changes (do not edit by hand)
  management/commands/   seed_data, load_images, verify (python manage.py <name>)
  seed_images/           Merch photos used by load_images
media/                   Uploaded photos (dishes, store, gallery)
```

## If you are asked to change something

| Request | File |
|---|---|
| A new field in a table | `catalog/models.py`, then `python manage.py makemigrations` and `ACTUALIZAR_BASE.cmd` |
| That the API returns or validates a field | `catalog/serializers.py` |
| A new endpoint or custom action (`@action`) | `catalog/views.py` (its URL: `catalog/urls.py`) |
| A new filter | `catalog/filters.py` |
| Who can use an endpoint | `catalog/permissions.py` / `permission_classes` in `views.py` |
| Default / max page size | `catalog/pagination.py` |
| How it looks in /admin | `catalog/admin.py` |
| General configuration (token, language, CORS) | `camaron/settings.py` |

## One app (`catalog`), 4 modules
| Module | What it is | Endpoints |
|---|---|---|
| Menu | Food: dishes, presentations, recipes, favorites, reviews | /api/menu/... |
| Store | T-shirts, caps, aprons, mugs, logos, shrimp for sale | /api/store/... |
| Inventory | Materials: ingredients, packaging, merch material, suppliers | /api/inventory/... (admin) |
| Orders | Food + merch sales; deducts stock and supplies | /api/orders/, /api/orders/summary/, /api/stats/ |
| Gallery | Extra real photos of dishes and products | /api/photos/ |

## Professor's requirements -> where they are
| # | Requirement | File |
|---|-----------|---------|
| 1 | Authentication (Token) | views.py (RegisterView, ProfileView), urls.py (login/), settings.py |
| 2 | Models and relations | models.py |
| 3 | Admin panel | admin.py (separate sections, inlines, filters, actions) |
| 4 | Nested serializers | serializers.py (DishSerializer, ProductSerializer, SupplySerializer, OrderSerializer) |
| 5 | Search and filters | filters.py + search_fields / ordering_fields in views.py |
| 6 | Views | views.py (ViewSets, generic views, APIView) |
| 7 | Validations | serializers.py (validate_*), services.py (stock) |
| 8 | File uploads (images) | Dish.image, Product.image, Photo.image (multipart, 2 MB, JPG/PNG/WEBP) |
| 9 | Custom Action | views.py: favorite, toggle_availability, stock_in, stock_out, adjust, adjust_stock, cancel, change_status, summary |
| 10 | Settings | camaron/settings.py |

Authentication: header `Authorization: Token <token>` (not Bearer).

## Business rules
- **Destacados**: a dish / product is highlighted when the admin features it (`featured`) or when it is one of the
  `BEST_SELLERS_COUNT` best sellers (`services.best_seller_ids`, cancelled orders do not count). `?highlighted=true`
  filters them and `?ordering=-highlighted,name` puts them first.
- **"¡Quedan pocos!"** (dishes): `few_left` turned on by the admin, or the inventory covers `LOW_STOCK_SERVINGS`
  servings or fewer (`Dish.low_stock` in models.py).
- **"¡Últimas piezas!"** (store): every size with stock is at its `min_stock` or below (`Product.low_stock`).

## Images of dishes and products
`python manage.py load_images` puts a photo on every dish and store product (it also runs at the end of `seed_data`):

- Food: real photos from Wikimedia Commons with free licenses. They are downloaded once, cropped to 4:3 and saved in
  `media/dishes/` and `media/store/`. Credits: `media/CREDITOS_IMAGENES.md`.
- Merch: mockups made with the business logo, stored in `catalog/seed_images/store/` so they work without internet.
- It only fills what has no photo. `--force` replaces all of them; `--offline` does not download anything.

## Notes for the mobile app (Expo)
- For a phone, run the server with `runserver 0.0.0.0:8000`. The image URLs the API returns use the same address the
  phone called, so photos load on the phone too.
- CORS is open while `DEBUG = True`, so the app in the browser (localhost:8081) can call the API.
- `POST /api/register/` also returns the `token`, so the app logs in right after signing up.
- Every error has the same shape (see `catalog/exceptions.py`):

```json
{ "message": "La calificación debe estar entre 1 y 5.", "fields": { "rating": ["..."] }, "status": 400 }
```
