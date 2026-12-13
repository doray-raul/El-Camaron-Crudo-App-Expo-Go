@echo off
rem Aplica los cambios de la base de datos (migraciones) y revisa que la API este bien.
rem Doble clic despues de bajar cambios del proyecto. El resultado queda en actualizar_base.log
chcp 65001 >nul
set PYTHONIOENCODING=utf-8
cd /d "%~dp0"
echo === create_db === > actualizar_base.log
".venv\Scripts\python.exe" manage.py create_db >> actualizar_base.log 2>&1
echo === migrate === >> actualizar_base.log
".venv\Scripts\python.exe" manage.py migrate >> actualizar_base.log 2>&1
echo === check === >> actualizar_base.log
".venv\Scripts\python.exe" manage.py check >> actualizar_base.log 2>&1
echo === makemigrations --check === >> actualizar_base.log
".venv\Scripts\python.exe" manage.py makemigrations --check --dry-run >> actualizar_base.log 2>&1
echo === verify === >> actualizar_base.log
".venv\Scripts\python.exe" manage.py verify >> actualizar_base.log 2>&1
echo TERMINADO >> actualizar_base.log
type actualizar_base.log
timeout /t 8
