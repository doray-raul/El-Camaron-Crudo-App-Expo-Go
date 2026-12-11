@echo off
rem Revisa que el codigo TypeScript no tenga errores. Resultado en verificacion_typescript.log
cd /d "%~dp0"
call "node_modules\.bin\tsc.cmd" --noEmit > verificacion_typescript.log 2>&1
if errorlevel 1 (echo HAY ERRORES >> verificacion_typescript.log) else (echo TypeScript sin errores. >> verificacion_typescript.log)
type verificacion_typescript.log
timeout /t 8
