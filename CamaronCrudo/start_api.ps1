# Starts the API so the app can use it from the browser AND from a phone on the same Wi-Fi.
#
# Usage (from the CamaronCrudo folder):
#   powershell -ExecutionPolicy Bypass -File .\start_api.ps1
#
# What it does:
#   1. Applies the migrations (creates any missing table).
#   2. Puts a photo on every dish and product that does not have one (python manage.py load_images).
#   3. Starts Django on 0.0.0.0:8000. With 127.0.0.1 only this PC could reach it; with 0.0.0.0
#      the phone can reach it through the IP of this PC.
#
# If Windows asks to allow Python in the firewall, accept it for "Private networks".

$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

$python = '.\.venv\Scripts\python.exe'
if (-not (Test-Path $python)) {
    Write-Host 'No existe el entorno virtual. Corre primero: .\setup_environment.ps1' -ForegroundColor Yellow
    exit 1
}

& $python manage.py create_db
& $python manage.py migrate
& $python manage.py load_images

# IP of this PC on the local network (skips loopback, VirtualBox, WSL and Hyper-V adapters)
$ip = Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue |
    Where-Object {
        $_.IPAddress -notmatch '^(127\.|169\.254\.)' -and
        $_.InterfaceAlias -notmatch 'Loopback|VirtualBox|vEthernet|WSL|VMware|Hyper-V|Bluetooth'
    } |
    Select-Object -First 1 -ExpandProperty IPAddress

Write-Host ''
Write-Host '================================================================' -ForegroundColor Cyan
Write-Host ' API en este equipo:  http://127.0.0.1:8000/api/'
if ($ip) {
    Write-Host " API para el celular: http://${ip}:8000/api/" -ForegroundColor Green
    Write-Host ' (la app la detecta sola al abrirla con Expo Go en la misma red Wi-Fi)'
}
Write-Host '================================================================' -ForegroundColor Cyan
Write-Host ''

& $python manage.py runserver 0.0.0.0:8000
