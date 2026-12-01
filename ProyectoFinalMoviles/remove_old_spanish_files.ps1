# Deletes the old Spanish-named files that were replaced by the English versions.
# Run it once, after copying the translated code.
# Usage (from this folder):
#   powershell -ExecutionPolicy Bypass -File .\remove_old_spanish_files.ps1

Set-Location $PSScriptRoot

$oldPaths = @(
    'app\carrito.tsx',
    'app\registro.tsx',
    'app\(tabs)\ajustes.tsx',
    'app\(tabs)\favoritos.tsx',
    'app\(tabs)\panel.tsx',
    'app\(tabs)\pedidos.tsx',
    'app\(tabs)\tienda.tsx',
    'app\pedido\[id].tsx',
    'app\platillo\[id].tsx',
    'app\platillo\formulario.tsx',
    'app\producto\[id].tsx',
    'app\producto\formulario.tsx',
    'src\api\cliente.ts',
    'src\api\imagen.ts',
    'src\api\pedidos.ts',
    'src\api\platillos.ts',
    'src\api\tienda.ts',
    'src\components\Boton.tsx',
    'src\components\BotonCarrito.tsx',
    'src\components\CampoTexto.tsx',
    'src\components\ConfirmarModal.tsx',
    'src\components\Contador.tsx',
    'src\components\Estados.tsx',
    'src\components\InsigniaEstado.tsx',
    'src\components\Paginador.tsx',
    'src\components\Paso.tsx',
    'src\components\Picante.tsx',
    'src\components\SelectorImagen.tsx',
    'src\components\TarjetaPlatillo.tsx',
    'src\components\TarjetaProducto.tsx',
    'src\context\AjustesContext.tsx',
    'src\context\AvisoContext.tsx',
    'src\context\CarritoContext.tsx',
    'src\hooks\useColumnas.ts',
    'src\hooks\useRetraso.ts',
    'src\utils\formato.ts',
    'src\utils\pedidos.ts',
    'assets\icono.png',
    'app\pedido',
    'app\platillo',
    'app\producto'
)

foreach ($path in $oldPaths) {
    # -LiteralPath is needed because some names contain brackets, like [id].tsx
    if (Test-Path -LiteralPath $path) {
        Remove-Item -LiteralPath $path -Recurse -Force
        Write-Host "Borrado: $path"
    }
}

Write-Host 'Listo.'
