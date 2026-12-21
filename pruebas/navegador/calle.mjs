// Prueba de «Buscar la sección de una calle» (js/calle.js, datos/callejero.json).
// 1. Muestra: 120 tramos con numeración elegidos con semilla fija; para un número de cada tramo (inferior, superior o
//    intermedio, con su paridad), la búsqueda por municipio, nombre de vía y número debe ofrecer la sección del tramo.
// 2. Sin número, una vía que cruza varias secciones las ofrece todas; con «s/n», un tramo sin numeración da su sección.
// 3. Cada sección del callejero existe en datos/unidades.json; el botón de resultado abre la sección en la página.
// 4. Teclado: Escape cierra y devuelve el foco al botón. axe-core (WCAG 2.x A y AA) con el panel abierto y con resultados.
// 5. Sin errores de consola ni peticiones fuera del sitio.
// Uso: node calle.mjs --dir ../.. [--out calle.json]
import fs from 'fs';
import path from 'path';
import { createRequire } from 'module';
import { lanza, sirve, escucha, estable } from './comun.mjs';

const arg = (n, d) => { const i = process.argv.indexOf('--' + n); return i > 0 ? process.argv[i + 1] : d; };
const DIR = path.resolve(arg('dir', '../..')), OUT = arg('out', null);
const CJ = JSON.parse(fs.readFileSync(path.join(DIR, 'datos/callejero.json'), 'utf8'));
const UJ = JSON.parse(fs.readFileSync(path.join(DIR, 'datos/unidades.json'), 'utf8'));
const fallos = [];

// 3a. secciones del callejero frente a unidades
const secs = new Set();
for (const [m, vs] of Object.entries(CJ.m)) for (const v of vs) for (const t of v[3]) secs.add(m + t[0]);
const noU = [...secs].filter(c => UJ.unidades[c]?.l !== 'seccion');
const nSecU = Object.values(UJ.unidades).filter(u => u.l === 'seccion').length;
if (noU.length) fallos.push(`secciones del callejero que no están en unidades: ${noU.join(', ')}`);
if (secs.size !== nSecU) fallos.push(`el callejero tiene ${secs.size} secciones y unidades.json ${nSecU}`);

// 1. muestra con semilla fija (generador congruencial)
let semilla = 20261221; const azar = n => { semilla = (semilla * 1103515245 + 12345) % 2147483648; return semilla % n; };
const todos = [];
for (const [m, vs] of Object.entries(CJ.m)) vs.forEach((v, i) => v[3].forEach(t => { if (t[1] !== 0) todos.push({ m, i, t }); }));
const casos = [];
for (let k = 0; k < 120; k++) {
  const { m, i, t } = todos[azar(todos.length)];
  const sup = t[4] === 9999 ? t[2] + 40 : t[4];
  const pasos = Math.floor((sup - t[2]) / 2), n = t[2] + 2 * (pasos ? azar(pasos + 1) : 0);
  casos.push({ m, via: CJ.m[m][i][2], cvia: CJ.m[m][i][0], n, esperada: m + t[0] });
}

const b = await lanza(); const ctx = await b.newContext({ viewport: { width: 1366, height: 900 } });
const errores = [], log = []; await sirve(ctx, DIR, log); const p = await ctx.newPage(); escucha(p, errores);
await p.goto('http://atlas.test/index.html#ficha-rnp-municipio-04013-2024'); await estable(p);
await p.click('#calb'); await p.waitForSelector('#calf');
const busca = async (m, via, n) => {
  await p.selectOption('#calm', m); await p.fill('#calt', via); await p.fill('#caln', n == null ? '' : String(n));
  await p.click('#calf button[type=submit]');
  await p.waitForFunction(() => $('calr').textContent.trim().length > 0);
  return p.evaluate(() => [...document.querySelectorAll('#calr li')].map(li => ({ t: li.innerText, c: [...li.querySelectorAll('button[data-c]')].map(b => b.dataset.c) })));
};
let ok = 0; const malos = [];
for (const c of casos) {
  // el nombre se escribe tal como lo daría una persona: sin el artículo entre paréntesis y en minúsculas
  const r = await busca(c.m, c.via.replace(/\s*\([^)]*\)\s*$/, '').toLowerCase(), c.n);
  if (r.some(x => x.c.includes(c.esperada))) ok++; else malos.push(`${c.m} ${c.via} ${c.n}: esperaba ${c.esperada}, obtuvo ${JSON.stringify(r.map(x => x.c))}`);
}
if (malos.length) fallos.push(`muestra: ${malos.length} de ${casos.length} sin la sección esperada: ${malos.slice(0, 5).join(' | ')}`);

// 2. vía que cruza varias secciones, sin número
let multi = null;
for (const [m, vs] of Object.entries(CJ.m)) { for (const v of vs) { const s = new Set(v[3].map(t => t[0])); if (s.size >= 3 && !vs.some(w => w !== v && w[2] === v[2])) { multi = { m, v, s: [...s].map(x => m + x) }; break; } } if (multi) break; }
const rm = await busca(multi.m, multi.v[2], null);
const fm = rm.find(x => multi.s.every(s => x.c.includes(s)));
if (!fm) fallos.push(`sin número, ${multi.v[2]} (${multi.m}) no ofrece sus ${multi.s.length} secciones`);
let sn = null;
for (const [m, vs] of Object.entries(CJ.m)) { for (const v of vs) { const t0 = v[3].find(t => t[1] === 0); if (t0 && !vs.some(w => w !== v && w[2] === v[2])) { sn = { m, v, c: m + t0[0] }; break; } } if (sn) break; }
const rs = await busca(sn.m, sn.v[2], 's/n');
if (!rs.some(x => x.c.includes(sn.c))) fallos.push(`s/n: ${sn.v[2]} (${sn.m}) no ofrece ${sn.c}`);

// 4. accesibilidad con resultados y teclado
const require = createRequire(import.meta.url);
await p.addScriptTag({ content: fs.readFileSync(require.resolve('axe-core/axe.min.js'), 'utf8') });
const axe = await p.evaluate(async () => (await axe.run(document.querySelector('#calp'), { runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'] } })).violations.map(v => `${v.id} (${v.nodes.length})`));
if (axe.length) fallos.push('axe en el panel: ' + axe.join(', '));
await p.focus('#calt'); await p.keyboard.press('Escape');
const esc = await p.evaluate(() => ({ oculto: $('calp').hidden, foco: document.activeElement.id, exp: $('calb').getAttribute('aria-expanded') }));
if (!esc.oculto || esc.foco !== 'calb' || esc.exp !== 'false') fallos.push('Escape no cierra el panel o no devuelve el foco al botón');

// 3b. el botón de resultado abre la sección
await p.click('#calb'); const r1 = await busca(casos[0].m, casos[0].via, casos[0].n);
await p.click(`#calr button[data-c="${casos[0].esperada}"]`); await estable(p);
const abierta = await p.evaluate(() => ({ c: S.c, l: S.l, oculto: $('calp').hidden }));
if (abierta.c !== casos[0].esperada || abierta.l !== 'seccion' || !abierta.oculto) fallos.push(`el botón no abre la sección ${casos[0].esperada}: ${JSON.stringify(abierta)}`);

if (errores.length) fallos.push('errores de consola: ' + errores.slice(0, 5).join(' | '));
const fuera = log.filter(x => x.startsWith('bloqueada'));
if (fuera.length) fallos.push('peticiones fuera del sitio: ' + fuera.slice(0, 5).join(' | '));
await b.close();
const res = { secciones_callejero: secs.size, secciones_unidades: nSecU, muestra: casos.length, aciertos: ok, multi: { via: multi.v[2], m: multi.m, secciones: multi.s.length }, sn: { via: sn.v[2], m: sn.m }, axe, fallos };
if (OUT) fs.writeFileSync(OUT, JSON.stringify(res, null, 1));
console.log(`calle: ${ok}/${casos.length} de la muestra; secciones ${secs.size}/${nSecU}; ${fallos.length ? 'FALLOS:\n- ' + fallos.join('\n- ') : 'sin fallos'}`);
process.exit(fallos.length ? 1 : 0);
