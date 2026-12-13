# Configura y arranca todo para ver la app en el celular con Expo Go.
# Uso: doble clic en INICIAR_EN_CELULAR.bat (en esta misma carpeta).

$ErrorActionPreference = 'Continue'
$app = $PSScriptRoot
$api = Join-Path (Split-Path $app -Parent) 'CamaronCrudo'

Write-Host ''
Write-Host '=== El Camaron Crudo - modo celular ===' -ForegroundColor Cyan

# 1. IP de esta PC en la red (la del adaptador que tiene salida a internet)
$ip = (Get-NetIPConfiguration |
       Where-Object { $_.IPv4DefaultGateway -ne $null -and $_.NetAdapter.Status -eq 'Up' } |
       Select-Object -First 1).IPv4Address.IPAddress
if (-not $ip) {
    Write-Host 'No encontre la IP. Conectate a una red Wi-Fi y vuelve a correrlo.' -ForegroundColor Red
    Read-Host 'Enter para salir'
    exit 1
}
Write-Host "IP de tu PC: $ip" -ForegroundColor Green

# 2. El QR (y con el, la app) usan esta IP. No se guarda en ningun archivo: se detecta cada vez
$env:REACT_NATIVE_PACKAGER_HOSTNAME = $ip
Write-Host "La app va a usar la API en http://${ip}:8000/api"

# 4. Abrir los puertos 8000 (API) y 8081 (Expo) en el firewall. Pide permiso de administrador.
$needRules = -not (Get-NetFirewallRule -DisplayName 'Camaron API 8000' -ErrorAction SilentlyContinue) -or
             -not (Get-NetFirewallRule -DisplayName 'Camaron Expo 8081' -ErrorAction SilentlyContinue)
if ($needRules) {
    Write-Host 'Abriendo puertos en el firewall (dale SI a la ventana de Windows)...' -ForegroundColor Yellow
    $fw = "New-NetFirewallRule -DisplayName 'Camaron API 8000' -Direction Inbound -Protocol TCP -LocalPort 8000 -Action Allow -Profile Any; " +
          "New-NetFirewallRule -DisplayName 'Camaron Expo 8081' -Direction Inbound -Protocol TCP -LocalPort 8081 -Action Allow -Profile Any"
    try {
        Start-Process powershell -Verb RunAs -Wait -WindowStyle Hidden -ArgumentList '-NoProfile', '-Command', $fw
        Write-Host 'Puertos abiertos.' -ForegroundColor Green
    } catch {
        Write-Host 'No se abrieron los puertos (dijiste que no). Si el celular no conecta, vuelve a correrlo y dale SI.' -ForegroundColor Red
    }
} else {
    Write-Host 'Puertos del firewall ya estaban abiertos.'
}

# 5. Revisar el entorno de Python de la API; si esta roto, se rehace
$py = Join-Path $api '.venv\Scripts\python.exe'
$ok = $false
if (Test-Path $py) {
    & $py -c "import django, rest_framework, corsheaders, django_filters, PIL" 2>$null
    $ok = ($LASTEXITCODE -eq 0)
}
if (-not $ok) {
    Write-Host 'El entorno de Python no sirve, lo vuelvo a crear (tarda unos minutos)...' -ForegroundColor Yellow
    & (Join-Path $api 'setup_environment.ps1')
    Set-Location $app
}

# 6. Levantar la API en otra ventana, escuchando en toda la red
Write-Host 'Levantando la API en otra ventana...'
$apiCmd = "Set-Location '$api'; `$host.UI.RawUI.WindowTitle = 'API Django (no cerrar)'; .\.venv\Scripts\python.exe manage.py create_db; .\.venv\Scripts\python.exe manage.py migrate; .\.venv\Scripts\python.exe manage.py runserver 0.0.0.0:8000"
Start-Process powershell -ArgumentList '-NoExit', '-ExecutionPolicy', 'Bypass', '-Command', $apiCmd

# 7. Dependencias de la app (solo si faltan)
Set-Location $app
if (-not (Get-Command npx -ErrorAction SilentlyContinue)) {
    Write-Host 'No tienes Node.js instalado. Instalalo de https://nodejs.org (version LTS) y vuelve a correr esto.' -ForegroundColor Red
    Read-Host 'Enter para salir'
    exit 1
}
if (-not (Test-Path (Join-Path $app 'node_modules\expo'))) {
    Write-Host 'Instalando dependencias de la app...'
    npm install
}

# 8. Arrancar Expo (borra la cache para que tome los cambios)
Write-Host ''
Write-Host '==========================================================' -ForegroundColor Cyan
Write-Host ' AHORA: abre Expo Go en tu celular y escanea el QR de abajo' -ForegroundColor Cyan
Write-Host ' El celular tiene que estar en el MISMO Wi-Fi que la PC.'   -ForegroundColor Cyan
Write-Host " Prueba rapida en el navegador del celular: http://${ip}:8000/api/" -ForegroundColor Cyan
Write-Host ' Usuario: admin / admin12345' -ForegroundColor Cyan
Write-Host '==========================================================' -ForegroundColor Cyan
Write-Host ''
$host.UI.RawUI.WindowTitle = 'Expo (no cerrar)'
npx expo start -c --lan
