// Pasada de axe-core (WCAG 2.0, 2.1 y 2.2, niveles A y AA) por todas las pestañas de la página, en escritorio,
// con las mismas comprobaciones del banco: sin errores de consola y leyenda que suma las unidades dibujadas.
// La pestaña Zona a medida se pasa dos veces: vacía y con tres municipios elegidos; la Ficha, también con el comparador abierto (P15).
// Uso: node accesibilidad.mjs --dir <carpeta del sitio> [--out informe.json] [--unidad municipio-04013-2024]
// Sale con código 1 si axe encuentra algún fallo o si falla otra comprobación.
import fs from 'fs'; import path from 'path'; import { createRequire } from 'module';
import { VISTAS, lanza, sirve, escucha, estable, fallos, arg, resumen } from './comun.mjs';

const require = createRequire(import.meta.url);
const AXE = fs.readFileSync(require.resolve('axe-core/axe.min.js'), 'utf8');
const AXE_V = require('axe-core/package.json').version;
const ETIQUETAS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];
const DIR = path.resolve(arg('--dir') || '.'), OUT = arg('--out');
const UNIDAD = arg('--unidad') || 'municipio-04013-2024';

const browser = await lanza();
const ctx = await browser.newContext({ viewport: VISTAS.d, locale: 'es-ES', timezoneId: 'Europe/Madrid', reducedMotion: 'reduce' });
const red = []; await sirve(ctx, DIR, red);
const page = await ctx.newPage(); const errores = []; escucha(page, errores);
await page.goto(`http://atlas.test/index.html#ficha-rnp-${UNIDAD}`, { waitUntil: 'load' });
await estable(page);
// Las pestañas se leen de la página: si se añade una, entra sola en la pasada.
// P12: con el menú de dos niveles, la fila de pestañas solo muestra las del grupo elegido; se recorren todos los grupos
// (#grupos) para reunir las pestañas, y cada pasada pulsa antes el botón de su grupo.
const pestanas = [];
for (const g of await page.evaluate(() => [...document.querySelectorAll('#grupos button[data-g]')].map(b => b.id))) {
  await page.click('#' + g); await estable(page);
  for (const t of await page.evaluate(() => [...document.querySelectorAll('#tabs [role=tab]')].map(t => ({ id: t.id, nombre: t.textContent.trim() }))))
    if (!pestanas.some(p => p.id === t.id)) pestanas.push({ ...t, grupo: g });
}
if (!pestanas.length) pestanas.push(...await page.evaluate(() => [...document.querySelectorAll('#tabs [role=tab]')].map(t => ({ id: t.id, nombre: t.textContent.trim() }))));
// Zona a medida se repite con tres municipios elegidos, para que la pasada vea también la lista de unidades de la zona.
const ZONA = { l: 'municipio', c: ['04013', '04079', '04902'] };
{ const z = pestanas.find(p => p.id === 'tab-zona'); if (z) pestanas.push({ id: 'tab-zona', grupo: z.grupo, nombre: 'Zona a medida con tres municipios', zona: ZONA }); }
// P15: la Ficha se repite con el comparador de dos unidades abierto (una sección con cotas frente a su municipio)
{ const f = pestanas.find(p => p.id === 'tab-ficha'); if (f) pestanas.push({ id: 'tab-ficha', grupo: f.grupo, nombre: 'Ficha con el comparador de dos unidades', hash: 'ficha-rnp-seccion-0401303003-2024~v=04013' }); }
const res = [];
for (const p of pestanas) {
  errores.length = 0;
  if (p.zona) {
    await page.evaluate(z => localStorage.setItem('almeria-por-secciones.zona.v1', JSON.stringify(z)), p.zona);
    await page.reload({ waitUntil: 'load' }); await estable(page); errores.length = 0;
  }
  if (p.hash) { await page.goto('http://atlas.test/index.html#' + p.hash, { waitUntil: 'load' }); await page.reload({ waitUntil: 'load' }); await estable(page); errores.length = 0; }
  if (p.grupo && !(await page.isVisible('#' + p.id))) { await page.click('#' + p.grupo); await estable(page); }
  if ((await page.getAttribute('#' + p.id, 'aria-selected')) !== 'true') await page.click('#' + p.id);
  const { foto, estable: ok } = await estable(page);
  await page.evaluate(AXE);
  const ax = await page.evaluate(async t => { const r = await axe.run(document, { runOnly: { type: 'tag', values: t }, resultTypes: ['violations', 'incomplete'] });
    return { violaciones: r.violations.map(v => ({ id: v.id, impacto: v.impact, ayuda: v.help, nodos: v.nodes.length, ejemplo: v.nodes.slice(0, 3).map(n => n.target.join(' ')) })), incompletas: r.incomplete.map(v => v.id) }; }, ETIQUETAS);
  const r = { pestana: p.nombre, id: p.id, hash: foto.extra.hash, estable: ok, leyenda: foto.leyenda, errores: [...errores], ...ax };
  r.fallos = [...fallos(r), ...ax.violaciones.map(v => `axe ${v.id} (${v.impacto}, ${v.nodos} elementos): ${v.ayuda}; ${v.ejemplo.join(' | ')}`)];
  res.push(r);
  process.stderr.write(`${p.nombre}: ${r.fallos.length ? r.fallos.length + ' fallos' : 'bien'}\n`);
}
await browser.close();
if (OUT) fs.writeFileSync(OUT, JSON.stringify({ axe: AXE_V, etiquetas: ETIQUETAS, fecha: new Date().toISOString(), red, pestanas: res }, null, 1));
const mal = res.filter(r => r.fallos.length);
const txt = `axe-core ${AXE_V}, ${ETIQUETAS.join(', ')}: ${res.length} pasadas por ${new Set(res.map(r => r.id)).size} pestañas; con fallos: ${mal.length}; peticiones fuera del sitio o ausentes: ${red.length}` +
  mal.map(r => `\n- ${r.pestana} (${r.hash}):\n  ` + r.fallos.join('\n  ')).join('');
console.error('\n' + txt);
resumen('### Accesibilidad\n\n```\n' + txt + '\n```');
process.exit(mal.length || !res.length ? 1 : 0);
