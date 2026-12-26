// Piezas comunes del banco de regresión y de la pasada de accesibilidad: sirve el sitio desde una carpeta,
// sin red, y lee de la página lo que se compara y lo que se comprueba.
import { chromium } from 'playwright';
import fs from 'fs';
import path from 'path';
import crypto from 'crypto';

export const VISTAS = { d: { width: 1280, height: 900 }, t: { width: 960, height: 900 }, m: { width: 390, height: 844 } };
const TIPOS = { '.html': 'text/html', '.json': 'application/json', '.js': 'text/javascript', '.css': 'text/css',
  '.png': 'image/png', '.webp': 'image/webp', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.txt': 'text/plain' };

// CHROMIUM permite usar un Chromium ya instalado (por ejemplo /opt/pw-browsers/...); sin ella, el que instala Playwright.
export const lanza = () => chromium.launch(process.env.CHROMIUM ? { executablePath: process.env.CHROMIUM } : {});

// Todas las peticiones a http://atlas.test/ salen de la carpeta DIR. Cualquier otra se bloquea y se anota:
// la página solo puede pedir sus propios ficheros (Leaflet y la tipografía están en vendor/).
export async function sirve(ctx, DIR, log, cambia) {
  await ctx.route('**/*', async route => {
    const u = new URL(route.request().url());
    if (u.hostname !== 'atlas.test') { log.push('bloqueada ' + u.href); return route.abort(); }
    const p = path.join(DIR, decodeURIComponent(u.pathname));
    if (!p.startsWith(DIR) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { log.push('404 ' + u.pathname); return route.fulfill({ status: 404, body: '' }); }
    let body = fs.readFileSync(p);
    if (cambia) body = cambia(u.pathname, body);
    return route.fulfill({ status: 200, contentType: TIPOS[path.extname(p)] || 'application/octet-stream', body });
  });
}

// Escucha errores de consola y excepciones no capturadas.
export function escucha(page, errores, avisos) {
  page.on('console', m => { if (m.type() === 'error') errores.push('consola: ' + m.text()); else if (m.type() === 'warning' && avisos) avisos.push(m.text()); });
  page.on('pageerror', e => errores.push('excepción: ' + e.message));
}

// Lo que se compara entre versiones (cabecera, frase, KPI, leyenda, ranking) y lo que se comprueba (suma de la leyenda).
export const foto = () => {
  const q = s => document.querySelector(s), t = e => (e ? e.innerText.trim() : null);
  const fills = [...document.querySelectorAll('#map path.leaflet-interactive')].map(p => (p.getAttribute('fill') || '') + '|' + (p.getAttribute('stroke') || ''));
  const cuenta = {}; for (const f of fills) cuenta[f] = (cuenta[f] || 0) + 1;
  // Leyenda: cada fila con recuento suma unidades; la última, «Unidades dibujadas», da el total.
  const filas = [...document.querySelectorAll('#leg > li')];
  let suma = null, dibujadas = null;
  if (filas.length) {
    const ult = filas[filas.length - 1];
    if (/Unidades dibujadas/.test(ult.innerText)) {
      dibujadas = Number((ult.querySelector('small')?.innerText || '').replace(/\D/g, ''));
      suma = filas.slice(0, -1).reduce((a, li) => { const s = (li.querySelector('small')?.innerText || '').replace(/\./g, '').trim(); return a + (/^\d+$/.test(s) ? Number(s) : 0); }, 0);
    }
  }
  // el ranking se compara como se ve: sin lo que solo oye un lector de pantalla
  const sr = document.createElement('style'); sr.textContent = '.rk .sr{display:none}'; document.head.append(sr);
  const ranking = [...document.querySelectorAll('#rk > li')].slice(0, 20).map(li => li.innerText.trim()); sr.remove();
  return {
    cabecera: t(q('#head')), aviso: t(q('#wl')), frase: t(q('#fr')),
    kpi: [...document.querySelectorAll('#kp > li')].map(li => li.innerText.trim()),
    leyenda: { filas: filas.map(li => li.innerText.trim()), nota: t(q('#legm')), html: q('#leg') ? q('#leg').innerHTML : null, suma, dibujadas },
    ranking,
    ranking_filas: document.querySelectorAll('#rk > li').length,
    // P15: filas del comparador de dos unidades de la Ficha (indicador, unidad A, unidad B, comparación)
    comparador: [...document.querySelectorAll('#cmpt tbody tr')].map(tr => [tr.querySelector('th'), ...tr.querySelectorAll('td')].map(e => e.innerText.replace(/\?$/, '').replace(/\s+/g, ' ').trim())),
    // tablas con texto (Ficha, comparador, informes y zonas ERACIS): ancho que ocupan y ancho de su hueco
    tablas: [...document.querySelectorAll('.ftab,#inf,#ertab')].filter(t => t.offsetParent && t.closest('.scroll')).map(t => [t.id || 'ficha', t.closest('.scroll').scrollWidth, t.closest('.scroll').clientWidth]),
    // píxeles que la página se sale por la derecha
    desborde: document.documentElement.scrollWidth - document.documentElement.clientWidth,
    // pirámide del bloque Población: año del título, barras dibujadas y texto (la fuente, o el motivo si la unidad no la tiene)
    piramide: q('#pyb h2') ? { titulo: t(q('#pyb h2')), barras: document.querySelectorAll('#pyb .pyr i').length, texto: t(q('#pyc > .meta')) } : null,
    extra: { estado: t(q('#status')), mapa_estado: t(q('#mapst')), vista: t(q('#view')), mapa: cuenta, hash: location.hash, tema: getComputedStyle(document.body).backgroundColor }
  };
};

// Espera a que la página deje de cambiar: cuatro lecturas iguales seguidas, sin peticiones en vuelo y sin «Cargando».
export async function estable(page, max = 45000) {
  let vuelo = 0;
  const mas = () => vuelo++, menos = () => vuelo--;
  page.on('request', mas); page.on('requestfinished', menos); page.on('requestfailed', menos);
  let prev = null, igual = 0, s; const t0 = Date.now();
  while (Date.now() - t0 < max) {
    await page.waitForTimeout(300);
    s = await page.evaluate(foto); const k = JSON.stringify(s);
    if (k === prev && vuelo <= 0 && !/^Cargando/.test(s.extra.estado || '') && !/Cargando|Recibidos/.test(s.extra.mapa_estado || '')) igual++; else igual = 0;
    prev = k; if (igual >= 4) break;
  }
  page.off('request', mas); page.off('requestfinished', menos); page.off('requestfailed', menos);
  return { foto: s, estable: igual >= 4 };
}

// Abre la dirección sin vista (consulta: por ejemplo «?lang=en») y entra en el atlas por la portada, como un visitante.
export async function entra(page, consulta = '') { await page.goto('http://atlas.test/index.html' + consulta); await page.click('#entrar'); return estable(page); }

// Huella de los valores que pinta el mapa de la portada: la renta por persona de cada sección en ese año. La escribe
// herramientas/compartir/genera_imagen.mjs en index.html (data-valores) y portada.mjs la compara, para que una revisión de los
// datos que no mueva los cortes tampoco deje el mapa atrasado.
export function huellaMapa(dir, anio) {
  const d = JSON.parse(fs.readFileSync(path.join(dir, 'datos/rnp.json'), 'utf8')), i = d.anios.indexOf(+anio);
  if (i < 0) throw new Error(`datos/rnp.json no tiene el año ${anio}`);
  return crypto.createHash('sha256').update(Object.entries(d.valores.seccion).map(([c, v]) => [c, ...(v[i] || [])].join()).sort().join('\n')).digest('hex').slice(0, 16);
}

// Fallos que hacen fallar la CI en un caso: errores de consola, leyenda que no suma, página que no se estabiliza.
export function fallos(r) {
  const f = [...r.errores];
  const l = r.leyenda;
  if (l && l.dibujadas !== null && l.suma !== l.dibujadas) f.push(`leyenda: las filas suman ${l.suma} y «Unidades dibujadas» dice ${l.dibujadas}`);
  if (!r.estable) f.push('la página no se estabilizó en 45 s');
  // la pirámide es la del año de la dirección, con su fuente (Padrón hasta 2020, Censo desde 2021), o dice por qué no la hay
  const anio = /-(20\d\d)(?:~|$)/.exec(r.extra?.hash || '')?.[1], pir = r.piramide;
  if (pir && anio && pir.barras && (!pir.titulo.endsWith(anio) || !pir.texto.startsWith(anio < '2021' ? 'Padrón continuo' : 'Censo Anual')))
    f.push(`pirámide: la dirección es de ${anio} y dice «${pir.titulo}. ${pir.texto.slice(0, 40)}…»`);
  if (pir && !pir.barras && !/^(Sin pirámide|Sin dato)/.test(pir.texto || '')) f.push('pirámide: ni barras ni motivo');
  // en escritorio esas tablas caben enteras: una celda larga sin bajar de línea esconde las columnas de la derecha
  if (r.ancho >= VISTAS.d.width) for (const [id, ancho, hueco] of r.tablas || []) if (ancho > hueco + 1) f.push(`tabla ${id}: ocupa ${ancho} px y su hueco mide ${hueco}`);
  // nada se sale de la página: a media pantalla (960 px) se escondía así la columna del valor del ranking
  if (r.desborde > 1) f.push(`la página se sale ${r.desborde} px por la derecha`);
  // P15: el comparador solo resta valores publicados y, en los recuentos, da el peso y no la diferencia
  for (const x of r.comparador || []) {
    if (x.length < 6) continue;
    const [ind, a, b, cmp] = x;
    if (/≤|≥|oculto|sin dato|no procede|no calculable/.test(a + ' ' + b) && !/^(No se compara|Categorías)/.test(cmp)) f.push(`comparador: ${ind} resta una cota o un valor no publicado («${cmp}»)`);
    if (ind === 'Población' && /^[+−]|^Iguales/.test(cmp)) f.push(`comparador: ${ind} es un recuento y da una diferencia («${cmp}»)`);
  }
  return f;
}

export const arg = k => { const i = process.argv.indexOf(k); return i > 0 ? process.argv[i + 1] : null; };

// En GitHub Actions, el resumen también va a la página del trabajo.
export function resumen(texto) {
  if (process.env.GITHUB_STEP_SUMMARY) fs.appendFileSync(process.env.GITHUB_STEP_SUMMARY, texto + '\n');
}
