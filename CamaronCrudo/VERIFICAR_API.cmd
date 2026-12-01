@echo off
rem Corre la revision automatica de la API (autenticacion, permisos, filtros, etc.)
chcp 65001 >nul
set PYTHONIOENCODING=utf-8
cd /d "%~dp0"
".venv\Scripts\python.exe" manage.py verify > verificacion_api.log 2>&1
type verificacion_api.log
timeout /t 10
