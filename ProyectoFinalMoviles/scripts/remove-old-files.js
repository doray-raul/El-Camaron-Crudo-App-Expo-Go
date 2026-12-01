/**
 * Deletes the old Spanish-named screens and modules that were replaced by the English versions.
 *
 * Why: expo-router turns EVERY file inside app/ into a screen. If the old files are still there
 * (app/(tabs)/tienda.tsx, app/carrito.tsx...), the app shows duplicated tabs and screens.
 *
 * It runs by itself before "npm start", "npm run android", "npm run ios" and "npm run web"
 * (see the "pre..." scripts in package.json). It only deletes the paths listed here.
 */
const fs = require('fs');
const path = require('path');

const ROOT = path.join(__dirname, '..');

const OLD_PATHS = [
  'app/carrito.tsx',
  'app/registro.tsx',
  'app/(tabs)/ajustes.tsx',
  'app/(tabs)/favoritos.tsx',
  'app/(tabs)/panel.tsx',
  'app/(tabs)/pedidos.tsx',
  'app/(tabs)/tienda.tsx',
  'app/pedido',
  'app/platillo',
  'app/producto',
  'src/api/cliente.ts',
  'src/api/imagen.ts',
  'src/api/pedidos.ts',
  'src/api/platillos.ts',
  'src/api/tienda.ts',
  'src/components/Boton.tsx',
  'src/components/BotonCarrito.tsx',
  'src/components/CampoTexto.tsx',
  'src/components/ConfirmarModal.tsx',
  'src/components/Contador.tsx',
  'src/components/Estados.tsx',
  'src/components/InsigniaEstado.tsx',
  'src/components/Paginador.tsx',
  'src/components/Paso.tsx',
  'src/components/Picante.tsx',
  'src/components/SelectorImagen.tsx',
  'src/components/TarjetaPlatillo.tsx',
  'src/components/TarjetaProducto.tsx',
  'src/context/AjustesContext.tsx',
  'src/context/AvisoContext.tsx',
  'src/context/CarritoContext.tsx',
  'src/hooks/useColumnas.ts',
  'src/hooks/useRetraso.ts',
  'src/utils/formato.ts',
  'src/utils/pedidos.ts',
  'assets/icono.png',
];

let removed = 0;
for (const relative of OLD_PATHS) {
  const full = path.join(ROOT, relative);
  if (fs.existsSync(full)) {
    fs.rmSync(full, { recursive: true, force: true });
    console.log(`Borrado archivo viejo: ${relative}`);
    removed += 1;
  }
}
if (removed > 0) console.log(`Listo: se borraron ${removed} archivos viejos en español.`);
