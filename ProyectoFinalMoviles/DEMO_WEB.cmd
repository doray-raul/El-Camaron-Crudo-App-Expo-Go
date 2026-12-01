@echo off
rem Version web de demostracion en http://127.0.0.1:8090 (app + API en la misma direccion).
rem Requiere la API encendida en el puerto 8000 (INICIAR_APP.cmd o start_api.ps1).
chcp 65001 >nul
cd /d "%~dp0"
set EXPO_PUBLIC_API_URL=http://127.0.0.1:8090/api
echo Exportando la version web...
call npx expo export --platform web --output-dir dist > demo_web.log 2>&1
if errorlevel 1 (
  echo Fallo la exportacion, revisa demo_web.log
  pause
  exit /b 1
)
echo EXPORT OK >> demo_web.log
node scripts\web-demo.js
