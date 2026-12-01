@echo off
rem Levanta todo con doble clic: la API de Django (en otra ventana) y la app de Expo.
rem Celular: abre Expo Go y escanea el QR (misma red Wi-Fi). Navegador: presiona "w".
chcp 65001 >nul
cd /d "%~dp0"

echo Iniciando la API en otra ventana...
start "API El Camaron Crudo" cmd /k "cd /d ""%~dp0..\CamaronCrudo"" && .venv\Scripts\python.exe manage.py migrate && .venv\Scripts\python.exe manage.py load_images && .venv\Scripts\python.exe manage.py runserver 0.0.0.0:8000"

echo Revisando el codigo TypeScript...
call npx tsc --noEmit > verificacion_typescript.log 2>&1
if errorlevel 1 (
  echo Hay errores de TypeScript, revisa verificacion_typescript.log
) else (
  echo TypeScript sin errores. >> verificacion_typescript.log
  echo TypeScript sin errores.
)

set BROWSER=none
call npm run web
