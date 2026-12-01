/**
 * Web demo of the app on ONE address: http://127.0.0.1:8090
 *
 * Serves the exported web version (folder dist/) and forwards /api, /media and /static
 * to the Django API (http://127.0.0.1:8000). Everything comes from the same address, so the
 * browser does not need CORS. Used to take screenshots and to show the app on a projector.
 *
 * Usage: DEMO_WEB.cmd  (exports the app and runs this file). Only Node.js is needed, no extra packages.
 */
const http = require('http');
const fs = require('fs');
const path = require('path');

const PORT = 8090;
const API = { host: '127.0.0.1', port: 8000 };
const DIST = path.join(__dirname, '..', 'dist');
const PROXY_PREFIXES = ['/api', '/media', '/static', '/admin'];

const TYPES = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.webp': 'image/webp',
  '.svg': 'image/svg+xml',
  '.ico': 'image/x-icon',
  '.ttf': 'font/ttf',
  '.woff': 'font/woff',
  '.woff2': 'font/woff2',
};

function proxy(req, res) {
  const upstream = http.request(
    { ...API, path: req.url, method: req.method, headers: req.headers },
    (apiRes) => {
      res.writeHead(apiRes.statusCode || 502, apiRes.headers);
      apiRes.pipe(res);
    },
  );
  upstream.on('error', () => {
    res.writeHead(502, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({ message: 'La API no está encendida en http://127.0.0.1:8000', fields: {}, status: 502 }));
  });
  req.pipe(upstream);
}

function serveFile(req, res) {
  const urlPath = decodeURIComponent(req.url.split('?')[0]);
  let file = path.normalize(path.join(DIST, urlPath));
  if (!file.startsWith(DIST)) {
    res.writeHead(403);
    res.end();
    return;
  }
  if (!fs.existsSync(file) || fs.statSync(file).isDirectory()) {
    // Screens of the app (/login, /product/3...) are handled by the app itself
    file = path.join(DIST, 'index.html');
  }
  res.writeHead(200, { 'Content-Type': TYPES[path.extname(file).toLowerCase()] || 'application/octet-stream' });
  fs.createReadStream(file).pipe(res);
}

http
  .createServer((req, res) => {
    if (PROXY_PREFIXES.some((p) => req.url === p || req.url.startsWith(p + '/') || req.url.startsWith(p + '?'))) {
      proxy(req, res);
    } else {
      serveFile(req, res);
    }
  })
  .listen(PORT, '0.0.0.0', () => {
    console.log(`Demo web lista: http://127.0.0.1:${PORT}  (API: http://127.0.0.1:8000)`);
  });
