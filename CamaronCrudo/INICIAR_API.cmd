@echo off
title API Camaron Crudo - 127.0.0.1:8000
cd /d "%~dp0"
echo Iniciando la API en http://127.0.0.1:8000  (cierra esta ventana para apagarla)
".venv\Scripts\python.exe" manage.py runserver 127.0.0.1:8000
pause
