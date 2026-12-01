# Deletes the old Spanish-named files that were replaced by the English versions.
# Run it once, after copying the translated code. The database keeps the old tables as a backup.
# Usage (from this folder):
#   powershell -ExecutionPolicy Bypass -File .\remove_old_spanish_files.ps1

Set-Location $PSScriptRoot

$oldPaths = @(
    'catalogo',
    'preparar_entorno.ps1'
)

foreach ($path in $oldPaths) {
    # -LiteralPath is needed because some names contain brackets, like [id].tsx
    if (Test-Path -LiteralPath $path) {
        Remove-Item -LiteralPath $path -Recurse -Force
        Write-Host "Borrado: $path"
    }
}

Write-Host 'Listo.'
