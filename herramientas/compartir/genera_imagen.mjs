// Genera, con el mapa del propio atlas, las imágenes que lo presentan:
//   compartir.png (1.200 × 630 px), la imagen og:image de la página;
//   portada.webp y portada-oscura.webp, el mapa de la portada de entrada en tema claro y oscuro, con fondo transparente.
// Pone además en la portada de index.html el año, el número de secciones y los cortes: se leen de la leyenda de la página,
// no se escriben a mano. pruebas/navegador/portada.mjs falla si la portada se queda atrás respecto a los datos; entonces,
// volver a ejecutar este script.
// Uso, desde la raíz del repositorio: node herramientas/compartir/genera_imagen.mjs [carpeta del sitio]
// Necesita las dependencias de pruebas/navegador (npm ci). Sirve el sitio desde la carpeta, sin red.
// Vista: Renta, renta neta media por persona (rnp, INE ADRH tabla 30842), sección, último año del Atlas, quintiles del año.
import fs from 'fs'; import path from 'path'; import os from 'os';
import { lanza, sirve, escucha, huellaMapa } from '../../pruebas/navegador/comun.mjs';
const DIR = path.resolve(process.argv[2] || '.'), INDEX = path.join(DIR, 'index.html');
const ANIO = Math.max(...JSON.parse(fs.readFileSync(path.join(DIR, 'datos/manifiesto.json'), 'utf8')).fuentes.adrh.anios);
const VISTA = `renta-rnp-seccion-0401306021-${ANIO}`;
const b = await lanza();
const errores = [];
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'compartir-'));

// Mapa de la provincia recortado a su contorno (márgenes de 20 px a escala 2 sobre el encuadre fijo), con la leyenda de la vista
async function mapa(tema, escala, transparente) {
  const ctx = await b.newContext({ viewport: { width: 1600, height: 1100 }, deviceScaleFactor: escala, colorScheme: tema });
  await sirve(ctx, DIR, errores);
  const pg = await ctx.newPage(); escucha(pg, errores);
  await pg.goto('http://atlas.test/index.html#' + VISTA, { waitUntil: 'load' });
  await pg.waitForFunction(() => /Unidades dibujadas/.test(document.querySelector('#leg')?.innerText || ''), null, { timeout: 60000 });
  await pg.waitForTimeout(2000);
  const ley = await pg.evaluate(() => {
    const filas = [...document.querySelectorAll('#leg > li')], num = re => +(filas.find(li => re.test(li.innerText))?.innerText.replace(/\D/g, '') || 0);
    const tramos = filas.filter(li => /€/.test(li.innerText) && li.querySelector('span.sw[style*="background:rgb"]'))
      .map(li => ({ color: li.querySelector('span.sw').style.background, texto: li.innerText.replace(/\s+/g, ' ').trim() }));
    // Sin controles ni realce de la unidad elegida; encuadre de la provincia.
    map.fitBounds([[36.68, -3.16], [37.92, -1.62]], { padding: [5, 5], animate: false });
    const uds = [...document.querySelectorAll('#map path.leaflet-interactive')], trazos = uds.map(p => p.getAttribute('stroke'));
    const comun = trazos.sort((x, y) => trazos.filter(t => t === y).length - trazos.filter(t => t === x).length)[0];
    for (const p of uds) if (p.getAttribute('stroke') !== comun) { p.setAttribute('stroke', comun); p.setAttribute('stroke-width', '0.5'); }
    return { tramos, dib: num(/Unidades dibujadas/), ocultas: num(/Oculto por secreto/), nota: document.querySelector('#legm')?.innerText || '' };
  });
  if (ley.tramos.length !== 5 || ley.dib !== 469 || !/30842/.test(ley.nota)) throw new Error('leyenda inesperada: ' + JSON.stringify(ley));
  await pg.addStyleTag({ content: '.leaflet-control-container{display:none!important}' + (transparente ? 'html,body,main,#view,.box,#map{background:transparent!important}' : '') });
  await pg.waitForTimeout(3000);
  // La página puede volver a encuadrar la unidad al terminar de cargar: se encuadra otra vez y se comprueba el zoom.
  const zoom = await pg.evaluate(() => { map.fitBounds([[36.68, -3.16], [37.92, -1.62]], { padding: [5, 5], animate: false }); return map.getZoom(); });
  await pg.waitForTimeout(3000);
  if (Math.abs(zoom - 8.75) > 0.01) throw new Error('zoom inesperado ' + zoom);
  const caja = await pg.locator('#map').boundingBox();
  if (Math.round(caja.width) !== 864) throw new Error('ancho del mapa inesperado ' + caja.width);
  const png = await pg.screenshot({ fullPage: true, omitBackground: !!transparente, clip: { x: caja.x + 191, y: caja.y + 31, width: 484, height: 497 } });
  await ctx.close();
  return { png, ley };
}
const [og, claro, oscuro] = await Promise.all([mapa('light', 2), mapa('light', 3, true), mapa('dark', 3, true)]);
const { ley } = og, cortes = ley.tramos.slice(1).map(t => t.texto.match(/^([\d.]+) €/)[1]);
if (ley.ocultas !== 1) throw new Error(`la portada dice «una sección con el valor oculto» y la leyenda cuenta ${ley.ocultas}: revisar la frase en index.html`);

// ---------- compartir.png
const fmapa = path.join(tmp, 'mapa.png'); fs.writeFileSync(fmapa, og.png);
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
<div class="t"><h1>ATLAS ALMERÍA</h1><p class="s">Estadísticas interactivas por sección censal</p>
<p class="i">Renta neta media por persona en ${ANIO},<br>${ley.dib} secciones censales</p><div class="lg">${sw}</div>
<div class="lb">${cortes.map((c, i) => `<b>${c}${i === cortes.length - 1 ? ' €' : ''}</b>`).join('')}</div></div>
<div class="f">Quintiles. INE, Atlas de distribución de renta de los hogares, tabla 30842.<br><strong>Seccionado cedido por el Instituto Nacional de Estadística.</strong></div>
<img src="file://${fmapa}" alt=""></body></html>`;
const hf = path.join(tmp, 'og.html'); fs.writeFileSync(hf, html);
const p2 = await b.newPage({ viewport: { width: 1200, height: 630 }, deviceScaleFactor: 1 });
await p2.goto('file://' + hf); await p2.waitForTimeout(800); await p2.screenshot({ path: path.join(DIR, 'compartir.png') });

// ---------- mapa de la portada, en WebP (lo codifica el propio navegador)
for (const [m, f] of [[claro, 'portada.webp'], [oscuro, 'portada-oscura.webp']]) {
  if (JSON.stringify(m.ley.tramos.map(t => t.texto)) !== JSON.stringify(ley.tramos.map(t => t.texto))) throw new Error(f + ': su leyenda no es la de compartir.png');
  const u = await p2.evaluate(async src => { const i = new Image(); i.src = src; await i.decode(); const c = document.createElement('canvas'); c.width = i.naturalWidth; c.height = i.naturalHeight;
    c.getContext('2d').drawImage(i, 0, 0); return c.toDataURL('image/webp', 0.8); }, 'data:image/png;base64,' + m.png.toString('base64'));
  if (!u.startsWith('data:image/webp')) throw new Error('el navegador no escribe WebP');
  fs.writeFileSync(path.join(DIR, f), Buffer.from(u.split(',')[1], 'base64'));
}
await b.close();

// ---------- cifras de la portada en index.html (y el año del texto alternativo de og:image)
const viejo = fs.readFileSync(INDEX, 'utf8'); let ix = viejo;
const pon = (re, por, n) => { const k = (ix.match(re) || []).length; if (k !== n) throw new Error(`index.html: ${k} sitios para ${re}, se esperaban ${n}`); ix = ix.replace(re, por); };
pon(/((?:renta neta media por persona(?:<\/span>\))?|mean net income per person) (?:en|in)(?: |&nbsp;))\d{4}/gi, `$1${ANIO}`, 5);
pon(/\d+(?= (?:secciones censales|census tracts)<)/g, String(ley.dib), 2);
pon(/(id="entrar" href="#inicio-rnp-provincia-04-)\d{4}/g, `$1${ANIO}`, 1);
const lista = (c, en) => c.map((x, i) => { const n = en ? x.replace(/\./g, ',') : x, u = i === c.length - 1; return `<b>${u && en ? '€' : ''}${n}${u && !en ? ' €' : ''}</b>`; }).join(' ');
pon(/(<p class="pcor tes">.*?<\/span> ).*?(<\/p>)/g, `$1${lista(cortes)}$2`, 1);
pon(/(<p class="pcor ten" lang="en">.*?<\/span> ).*?(<\/p>)/g, `$1${lista(cortes, true)}$2`, 1);
pon(/( data-valores=")[^"]*/g, `$1${huellaMapa(DIR, ANIO)}`, 1);
if (ix !== viejo) fs.writeFileSync(INDEX, ix);
if (errores.length) { console.error('errores:', errores); process.exit(1); }
console.log(`compartir.png, portada.webp y portada-oscura.webp escritas; ${ANIO}, tramos ${cortes.join(' · ')}, unidades dibujadas ${ley.dib}; index.html ${ix === viejo ? 'ya tenía estas cifras' : 'actualizado'}`);
