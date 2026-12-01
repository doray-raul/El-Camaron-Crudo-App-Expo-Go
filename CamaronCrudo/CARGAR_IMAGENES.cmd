@echo off
rem Descarga y acomoda todas las imagenes de platillos y productos.
rem Doble clic sobre este archivo (o ejecutalo desde la carpeta CamaronCrudo).
chcp 65001 >nul
set PYTHONIOENCODING=utf-8
cd /d "%~dp0"

echo ============================================ > cargar_imagenes.log
echo  Migraciones >> cargar_imagenes.log
echo ============================================ >> cargar_imagenes.log
".venv\Scripts\python.exe" manage.py migrate >> cargar_imagenes.log 2>&1

echo ============================================ >> cargar_imagenes.log
echo  Imagenes >> cargar_imagenes.log
echo ============================================ >> cargar_imagenes.log
".venv\Scripts\python.exe" manage.py load_images >> cargar_imagenes.log 2>&1

echo ============================================ >> cargar_imagenes.log
echo  Limpieza de pantallas viejas de la app >> cargar_imagenes.log
echo ============================================ >> cargar_imagenes.log
if exist "..\ProyectoFinalMoviles\scripts\remove-old-files.js" (
  node "..\ProyectoFinalMoviles\scripts\remove-old-files.js" >> cargar_imagenes.log 2>&1
)

echo TERMINADO >> cargar_imagenes.log
type cargar_imagenes.log
echo.
echo Listo. Puedes cerrar esta ventana.
timeout /t 15
