// Prueba de la fase P14: ayuda «?» y glosario único (datos/glosario.json).
// 1. Cobertura: cada indicador de la página (IND) y cada grupo de fuente de sus sellos tiene término en el glosario,
//    y cada término tiene definición corta. 2. Teclado y lector de pantalla: el «?» del título del mapa se abre con Intro,
//    el diálogo recibe el foco y se nombra con su título, Escape lo cierra y devuelve el foco al botón, el tabulador al
//    salir lo cierra, y «Más en Método» abre el Glosario con el término enfocado. 3. Sin errores de consola.
// Uso: node ayuda.mjs --dir ../.. [--out ayuda.json]
import fs from 'fs';
import path from 'path';
import { lanza, sirve, escucha, estable } from './comun.mjs';

const arg = (n, d) => { const i = process.argv.indexOf('--' + n); return i > 0 ? process.argv[i + 1] : d; };
const DIR = path.resolve(arg('dir', '../..')), OUT = arg('out', null);
const b = await lanza(); const ctx = await b.newContext({ viewport: { width: 1366, height: 900 } });
const errores = [], log = []; await sirve(ctx, DIR, log); const p = await ctx.newPage(); escucha(p, errores);
const fallos = [];
await p.goto('http://atlas.test/index.html#renta-rnp-seccion-0401301001-2024'); await estable(p);

const cob = await p.evaluate(async () => {
  await cargaG(); const sinT = [], sinF = new Set(), largos = [];
  for (const k of Object.keys(IND)) { const g = gInd(k); if (!g.length || !GLO.por[g[0]]) sinT.push(k); for (const s of IND[k].src || []) if (!GLO.sellos[selloF(s)]) sinF.add(selloF(s)) }
  for (const t of GLO.terminos.filter(t => !t.niveles)) { const x = gTerm(t.id); if (!x || !x.t || !x.c) largos.push(t.id + ': sin texto'); else if (x.c.length > 260) largos.push(`${t.id}: ${x.c.length} caracteres`) }
  return { indicadores: Object.keys(IND).length, sinT, sinF: [...sinF], terminos: GLO.terminos.length, largos };
});
if (cob.sinT.length) fallos.push(`indicadores sin término: ${cob.sinT.join(', ')}`);
if (cob.sinF.length) fallos.push(`grupos de fuente sin término: ${cob.sinF.join(', ')}`);
if (cob.largos.length) fallos.push(`definiciones cortas que faltan o pasan de 260 caracteres: ${cob.largos.join('; ')}`);

const t = {};
t.botones = await p.evaluate(() => document.querySelectorAll('button.ayu').length);
await p.focus('#mapt button.ayu'); await p.keyboard.press('Enter'); await p.waitForSelector('#ayupop');
t.abre = await p.evaluate(() => { const d = $('ayupop'); return { foco: document.activeElement === d, rol: d.getAttribute('role'), nombre: $(d.getAttribute('aria-labelledby'))?.textContent, exp: document.querySelector('#mapt button.ayu').getAttribute('aria-expanded'), texto: d.innerText } });
if (!t.abre.foco || t.abre.rol !== 'dialog' || !t.abre.nombre || t.abre.exp !== 'true') fallos.push('el diálogo no recibe el foco, no tiene rol o nombre, o el botón no dice que está abierto');
await p.keyboard.press('Escape');
t.escape = await p.evaluate(() => ({ abierto: !!$('ayupop'), foco: document.activeElement.matches('#mapt button.ayu'), exp: document.querySelector('#mapt button.ayu').getAttribute('aria-expanded') }));
if (t.escape.abierto || !t.escape.foco || t.escape.exp !== 'false') fallos.push('Escape no cierra el diálogo o no devuelve el foco al botón');
await p.keyboard.press('Enter'); await p.waitForSelector('#ayupop');
for (let i = 0; i < 4; i++) await p.keyboard.press('Tab');
t.tab = await p.evaluate(() => ({ abierto: !!$('ayupop') }));
if (t.tab.abierto) fallos.push('el tabulador no cierra el diálogo al salir de él');
await p.click('#mapt button.ayu'); await p.waitForSelector('#ayupop button[data-gm]'); await p.click('#ayupop button[data-gm]');
await p.waitForFunction(() => document.activeElement && document.activeElement.id.startsWith('g-'), null, { timeout: 30000 }).catch(() => {});
t.metodo = await p.evaluate(() => ({ foco: document.activeElement.id, dt: document.querySelectorAll('#m-glosario dt').length, visible: !$('m-glosario-c')?.hidden }));
if (!t.metodo.foco.startsWith('g-') || !t.metodo.visible) fallos.push('«Más en Método» no lleva al término del Glosario');
if (errores.length) fallos.push(...errores);
if (log.length) fallos.push(...log);

const r = { cobertura: cob, teclado: t, fallos };
if (OUT) fs.writeFileSync(OUT, JSON.stringify(r, null, 1));
console.log(`Glosario: ${cob.terminos} términos; indicadores con término: ${cob.indicadores - cob.sinT.length} de ${cob.indicadores}; botones «?» en la vista de prueba: ${t.botones}; dt en Método: ${t.metodo.dt}`);
console.log(fallos.length ? 'FALLOS:\n- ' + fallos.join('\n- ') : 'Sin fallos');
await b.close();
process.exit(fallos.length ? 1 : 0);
