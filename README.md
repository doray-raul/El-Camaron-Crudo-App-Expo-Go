# El Camarón Crudo — App móvil (Expo) + API (Django REST Framework)

Aplicación de una marisquería: menú de platillos, tienda de merch, carrito, pedidos, favoritos,
inventario y panel de administración. Son dos proyectos que trabajan juntos:

| Carpeta | Qué es | Tecnología |
| --- | --- | --- |
| `CamaronCrudo/` | API REST (backend) | Python, Django 6.1, Django REST Framework |
| `ProyectoFinalMoviles/` | App móvil (frontend) | Expo SDK 58, React Native, expo-router, TypeScript |

La app nunca toca la base de datos: todo lo pide a la API por HTTP con un token.

> Deja las dos carpetas una junto a la otra, como están en el repositorio. Los scripts de arranque
> de la app buscan la API en `..\CamaronCrudo`.

## Requisitos

- **Windows** (los scripts `.ps1` / `.bat` son para Windows; en Mac o Linux usa los comandos manuales de abajo).
- **Python 3.12 o más nuevo** (Django 6.1 lo necesita). Al instalarlo, marca "Add Python to PATH".
- **Node.js LTS** — <https://nodejs.org>
- **PostgreSQL 16 o más nuevo** — <https://www.postgresql.org/download/windows/>. Guarda la contraseña del usuario `postgres`: va en `CamaronCrudo/.env` (copia `.env.example`).
- **Git** — <https://git-scm.com>
- **Expo Go** en el celular, actualizado desde la Play Store o la App Store.
- Internet la primera vez (para instalar dependencias y descargar las fotos de los platillos).

## Instalación (una sola vez)

1. Clona el repositorio (rama `main`, la versión final):

   ```powershell
   git clone https://github.com/doray-raul/El-Camaron-Crudo-App-Expo-Go.git
   cd El-Camaron-Crudo-App-Expo-Go
   ```

2. Prepara la API. Crea el entorno virtual, instala Django, crea la base de datos y carga el menú,
   la tienda, el inventario, las fotos y los usuarios de prueba:

   ```powershell
   cd CamaronCrudo
   powershell -ExecutionPolicy Bypass -File .\setup_environment.ps1
   cd ..
   ```

3. Instala las dependencias de la app:

   ```powershell
   cd ProyectoFinalMoviles
   npm install
   cd ..
   ```

## Cómo correrla en el celular

**Opción rápida:** doble clic en `ProyectoFinalMoviles\INICIAR_EN_CELULAR.bat`.

- Abre una ventana con la API y otra con Expo, y muestra el código QR.
- Si Windows pregunta si quieres permitir cambios, dale **Sí**: abre los puertos 8000 y 8081 del firewall.
- Abre **Expo Go** en el celular y escanea el QR. El celular debe estar **en el mismo Wi-Fi que la PC**.
- No cierres las dos ventanas mientras usas la app.

**A mano**, en dos terminales:

```powershell
# Terminal 1: API (0.0.0.0 permite que el celular entre)
cd CamaronCrudo
.\.venv\Scripts\python.exe manage.py runserver 0.0.0.0:8000

# Terminal 2: app
cd ProyectoFinalMoviles
npx expo start -c
```

La app detecta sola la IP de la PC, así que no hay que configurar nada aunque cambies de red.
Para verla en el navegador, presiona `w` en la terminal de Expo.

## Usuarios de prueba

| Usuario | Contraseña | Qué puede hacer |
| --- | --- | --- |
| `admin` | `admin12345` | Todo: crear y editar platillos y productos, inventario, panel y estados de pedidos |
| `cliente` | `cliente12345` | Ver menú y tienda, favoritos, carrito y sus propios pedidos |

## Comandos útiles (desde `CamaronCrudo`, con `.\.venv\Scripts\python.exe`)

| Comando | Qué hace |
| --- | --- |
| `manage.py seed_data` | Vuelve a cargar menú, tienda, inventario y usuarios (no duplica nada) |
| `manage.py load_images` | Vuelve a poner foto a cada platillo y producto |
| `manage.py verify` | Revisa automáticamente los 10 puntos de la API y no deja datos en la base |
| `ACTUALIZAR_BASE.cmd` (doble clic) | Después de bajar cambios: migraciones + revisión + `verify` |
| `INICIAR_API.cmd` (doble clic) | Levanta solo la API en `127.0.0.1:8000` (para Postman y `/admin`) |
| `manage.py createsuperuser` | Crea otro administrador |

- Panel de Django: <http://127.0.0.1:8000/admin/>
- API navegable: <http://127.0.0.1:8000/api/>
- Colección de Postman: `ProyectoFinalMoviles/docs/ElCamaronCrudo_API.postman_collection.json`

## Mac o Linux (comandos manuales)

```bash
cd CamaronCrudo
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # pon la contraseña de PostgreSQL en DB_PASSWORD
python manage.py create_db
python manage.py migrate
python manage.py seed_data
python manage.py runserver 0.0.0.0:8000

# en otra terminal
cd ProyectoFinalMoviles
npm install
npx expo start -c
```

## Problemas comunes

| Síntoma | Solución |
| --- | --- |
| "No se pudo conectar con el servidor" | La API no está corriendo, corre sin `0.0.0.0`, o el celular está en otro Wi-Fi. Prueba `http://<IP de la PC>:8000/api/` en el navegador del celular. |
| Carga en la PC pero no en el celular | Firewall de Windows: corre `INICIAR_EN_CELULAR.bat` y dale "Sí" al permiso. |
| En la escuela el celular no ve la PC | Esas redes aíslan los dispositivos: usa el hotspot del celular. |
| Expo Go dice que el proyecto es incompatible | Actualiza Expo Go (el proyecto usa SDK 58). |
| `ModuleNotFoundError: rest_framework` | Usa el Python del entorno: `.\.venv\Scripts\python.exe`, o vuelve a correr `setup_environment.ps1`. |
| Los platillos salen sin foto | Faltó internet al instalar: corre `manage.py load_images`. |

Más detalle en `CamaronCrudo/README.md` (API) y `ProyectoFinalMoviles/README.md` (app).
