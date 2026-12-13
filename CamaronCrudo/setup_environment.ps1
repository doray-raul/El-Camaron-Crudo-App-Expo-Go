# Sets up the API virtual environment on this computer.
#
# Why it exists: the .venv folder cannot be copied from one PC to another, because it stores
# the path of the Python of whoever created it. If it is copied, it stops working and the terminal
# ends up using the global Python (without Django REST Framework installed).
#
# Usage (from the CamaronCrudo folder):
#   powershell -ExecutionPolicy Bypass -File .\setup_environment.ps1

$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

# 1. Delete the old environment if it exists
if (Test-Path '.venv') {
    Write-Host 'Borrando el entorno virtual anterior...'
    Remove-Item '.venv' -Recurse -Force
}

# 2. Create a new one with the Python of this PC.
#    The Windows "py" launcher is preferred; if it is not there, "python" is used.
Write-Host 'Creando el entorno virtual...'
if (Get-Command py -ErrorAction SilentlyContinue) {
    py -m venv .venv
} else {
    python -m venv .venv
}

# 3. Install the dependencies using the pip of the new environment (not the global one)
$python = '.\.venv\Scripts\python.exe'
Write-Host 'Instalando dependencias...'
& $python -m pip install --upgrade pip
& $python -m pip install -r requirements.txt

# 4. PostgreSQL: the .env file holds the connection data (user, password). Create it from the example.
if (-not (Test-Path '.env')) {
    Copy-Item '.env.example' '.env'
    Write-Host 'Se creo el archivo .env. Abrelo, pon la contrasena de PostgreSQL en DB_PASSWORD y vuelve a correr este script.' -ForegroundColor Yellow
    exit 1
}

# 5. Create the PostgreSQL database (if it does not exist) and apply the migrations (creates the tables)
& $python manage.py create_db
& $python manage.py migrate

# 6. Put a photo on every dish and product (downloads the food photos the first time)
# seed_data loads the menu, store, inventory and the test users (admin / cliente),
# and runs load_images at the end. It can be run again: it does not duplicate anything.
& $python manage.py seed_data

Write-Host ''
Write-Host 'Listo. Para levantar la API (navegador y celular):'
Write-Host '  powershell -ExecutionPolicy Bypass -File .\start_api.ps1'
