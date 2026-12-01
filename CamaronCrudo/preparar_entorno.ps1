# Prepara el entorno virtual de la API en esta computadora.
#
# Por qué existe: la carpeta .venv no se puede copiar de una PC a otra, porque guarda
# la ruta del Python de quien la creó. Si se copia, deja de funcionar y la terminal
# termina usando el Python global (sin Django REST Framework instalado).
#
# Uso (desde la carpeta CamaronCrudo):
#   powershell -ExecutionPolicy Bypass -File .\preparar_entorno.ps1

$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

# 1. Borrar el entorno viejo si existe
if (Test-Path '.venv') {
    Write-Host 'Borrando el entorno virtual anterior...'
    Remove-Item '.venv' -Recurse -Force
}

# 2. Crear uno nuevo con el Python de esta PC.
#    Se prefiere el lanzador "py" de Windows; si no está, se usa "python".
Write-Host 'Creando el entorno virtual...'
if (Get-Command py -ErrorAction SilentlyContinue) {
    py -m venv .venv
} else {
    python -m venv .venv
}

# 3. Instalar dependencias usando el pip del entorno nuevo (no el global)
$python = '.\.venv\Scripts\python.exe'
Write-Host 'Instalando dependencias...'
& $python -m pip install --upgrade pip
& $python -m pip install -r requirements.txt

# 4. Aplicar migraciones por si falta alguna tabla
& $python manage.py migrate

Write-Host ''
Write-Host 'Listo. Para levantar la API:'
Write-Host '  .\.venv\Scripts\Activate.ps1'
Write-Host '  python manage.py runserver'
