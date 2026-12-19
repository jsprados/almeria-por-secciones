// Genera compartir.png (1.200 × 630 px), la imagen og:image de la página, con el mapa del propio atlas.
// Uso, desde la raíz del repositorio: node herramientas/compartir/genera_imagen.mjs
// Necesita Playwright con Chromium. Sirve el sitio desde la carpeta, sin red, como pruebas/navegador/comun.mjs.
// Vista: Renta, renta neta media por persona (rnp, INE ADRH tabla 30842), sección, 2024, quintiles del año.
// Los cortes de la leyenda se leen de la leyenda de la página, no se escriben a mano.
import { chromium } from 'playwright';
import fs from 'fs'; import path from 'path'; import os from 'os';
const DIR = path.resolve(process.argv[2] || '.');
const OUT = path.join(DIR, 'compartir.png');
const VISTA = 'renta-rnp-seccion-0401306021-2024';
const T = { '.html': 'text/html', '.json': 'application/json', '.js': 'text/javascript', '.css': 'text/css', '.png': 'image/png', '.svg': 'image/svg+xml', '.woff2': 'font/woff2' };
const b = await chromium.launch(process.env.CHROMIUM ? { executablePath: process.env.CHROMIUM } : {});
const ctx = await b.newContext({ viewport: { width: 1600, height: 1100 }, deviceScaleFactor: 2 });
const errores = [];
await ctx.route('**/*', async r => {
  const u = new URL(r.request().url());
  if (u.hostname !== 'atlas.test') { errores.push('bloqueada ' + u.href); return r.abort(); }
  const p = path.join(DIR, decodeURIComponent(u.pathname));
  if (!p.startsWith(DIR) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) return r.fulfill({ status: 404, body: '' });
  r.fulfill({ status: 200, contentType: T[path.extname(p)] || 'application/octet-stream', body: fs.readFileSync(p) });
});
const pg = await ctx.newPage();
pg.on('console', m => { if (m.type() === 'error') errores.push(m.text()); }); pg.on('pageerror', e => errores.push(e.message));
await pg.goto('http://atlas.test/index.html#' + VISTA, { waitUntil: 'load' });
await pg.waitForFunction(() => /Unidades dibujadas/.test(document.querySelector('#leg')?.innerText || ''), null, { timeout: 60000 });
await pg.waitForTimeout(2000);
const ley = await pg.evaluate(() => {
  const filas = [...document.querySelectorAll('#leg > li')];
  const tramos = filas.filter(li => /€/.test(li.innerText) && li.querySelector('span.sw[style*="background:rgb"]'))
    .map(li => ({ color: li.querySelector('span.sw').style.background, texto: li.innerText.replace(/\s+/g, ' ').trim() }));
  const dib = filas.find(li => /Unidades dibujadas/.test(li.innerText))?.innerText.replace(/\D/g, '');
  // Sin controles ni realce de la unidad elegida; encuadre de la provincia.
  map.fitBounds([[36.68, -3.16], [37.92, -1.62]], { padding: [5, 5], animate: false });
  document.querySelectorAll('#map path.leaflet-interactive').forEach(p => { if (p.getAttribute('stroke') === 'rgb(200, 55, 30)') { p.setAttribute('stroke', 'rgba(20, 18, 16,.5)'); p.setAttribute('stroke-width', '0.5'); } });
  return { tramos, dib, nota: document.querySelector('#legm')?.innerText || '' };
});
if (ley.tramos.length !== 5 || ley.dib !== '469' || !/30842/.test(ley.nota)) throw new Error('leyenda inesperada: ' + JSON.stringify(ley));
await pg.addStyleTag({ content: '.leaflet-control-container{display:none!important}' });
await pg.waitForTimeout(3000);
// La página puede volver a encuadrar la unidad al terminar de cargar: se encuadra otra vez y se comprueba el zoom.
const zoom = await pg.evaluate(() => { map.fitBounds([[36.68, -3.16], [37.92, -1.62]], { padding: [5, 5], animate: false }); return map.getZoom(); });
await pg.waitForTimeout(3000);
if (Math.abs(zoom - 8.75) > 0.01) throw new Error('zoom inesperado ' + zoom);
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'compartir-'));
const mapa = path.join(tmp, 'mapa.png');
const caja = await pg.locator('#map').boundingBox();
if (Math.round(caja.width) !== 864) throw new Error('ancho del mapa inesperado ' + caja.width);
// Recorte al contorno de la provincia (márgenes de 20 px a escala 2 sobre el encuadre fijo)
await pg.screenshot({ path: mapa, fullPage: true, clip: { x: caja.x + 191, y: caja.y + 31, width: 484, height: 497 } });
const cortes = ley.tramos.slice(1).map(t => t.texto.match(/^([\d.]+) €/)[1]);
const sw = ley.tramos.map(t => `<span style="background:${t.color}"></span>`).join('');
const fuente = f => 'file://' + path.join(DIR, 'vendor/schibsted-grotesk', f);
const html = `<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><style>
@font-face{font-family:SG;font-weight:400 700;src:url(${fuente('schibsted-grotesk-latin.woff2')}) format('woff2');unicode-range:U+0000-00FF,U+20AC,U+2000-206F}
@font-face{font-family:SG;font-weight:400 700;src:url(${fuente('schibsted-grotesk-latin-ext.woff2')}) format('woff2');unicode-range:U+0100-02BA}
html,body{margin:0}body{width:1200px;height:630px;background:#f4f2ee;font-family:SG,sans-serif;color:#141210;position:relative;overflow:hidden}
.t{position:absolute;left:60px;top:58px;width:520px}h1{font-size:64px;line-height:1.02;margin:0 0 18px;font-weight:700;letter-spacing:-.5px}
.s{font-size:25px;line-height:1.25;margin:0 0 34px;color:#3a3631}.i{font-size:20px;line-height:1.35;margin:0 0 14px;font-weight:600}
.lg{display:flex;margin:0 0 8px}.lg span{display:block;width:72px;height:18px}.lb{display:flex;font-size:16px;color:#3a3631;margin-left:52px}.lb b{display:block;width:72px;font-weight:400}
.f{position:absolute;left:60px;bottom:46px;font-size:17px;line-height:1.4;color:#3a3631;width:520px}.f strong{color:#141210;font-weight:600}
img{position:absolute;right:28px;top:25px;width:565px;height:580px}</style></head><body>
<div class="t"><h1>Almería por secciones</h1><p class="s">Atlas estadístico de la provincia de Almería por sección censal</p>
<p class="i">Renta neta media por persona en 2024,<br>${ley.dib} secciones censales</p><div class="lg">${sw}</div>
<div class="lb">${cortes.map((c, i) => `<b>${c}${i === cortes.length - 1 ? ' €' : ''}</b>`).join('')}</div></div>
<div class="f">Quintiles. INE, Atlas de distribución de renta de los hogares, tabla 30842.<br><strong>Seccionado cedido por el Instituto Nacional de Estadística.</strong></div>
<img src="file://${mapa}" alt=""></body></html>`;
const hf = path.join(tmp, 'og.html'); fs.writeFileSync(hf, html);
const p2 = await b.newPage({ viewport: { width: 1200, height: 630 }, deviceScaleFactor: 1 });
await p2.goto('file://' + hf); await p2.waitForTimeout(800); await p2.screenshot({ path: OUT });
await b.close();
if (errores.length) { console.error('errores:', errores); process.exit(1); }
console.log('compartir.png escrita; tramos', cortes.join(' · '), '; unidades dibujadas', ley.dib);
