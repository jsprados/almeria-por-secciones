// Banco de regresión (fase P05): abre cada dirección de direcciones.json en Chromium sin cabeza, sin red,
// y guarda cabecera, frase, KPI, leyenda y las 20 primeras filas del ranking. Comprueba en cada caso
// que no hay errores de consola y que la leyenda suma las unidades dibujadas.
// Uso: node banco.mjs --dir <carpeta del sitio> --out <resultado.json> [--casos direcciones.json] [--solo 01,02]
// Sale con código 1 si algún caso falla una comprobación.
import fs from 'fs'; import path from 'path'; import crypto from 'crypto';
import { VISTAS, lanza, sirve, escucha, estable, fallos, arg, resumen } from './comun.mjs';

const DIR = path.resolve(arg('--dir') || '.'), OUT = arg('--out');
const CASOS = arg('--casos') || path.join(path.dirname(new URL(import.meta.url).pathname), 'direcciones.json');
const solo = arg('--solo') ? arg('--solo').split(',') : null;
const def = JSON.parse(fs.readFileSync(CASOS, 'utf8'));
let casos = [...def.casos, ...(def.fixtures || [])];
if (solo) casos = casos.filter(c => solo.includes(c.id));

// Un caso con «fixture» sustituye un valor por no_procede al servir el fichero: ningún fichero publicado tiene ese estado.
const conFixture = fx => (p, body) => {
  if (!fx || p !== `/datos/${fx.f}.json`) return body;
  const d = JSON.parse(body); const i = d.anios.indexOf(fx.y);
  d.valores[fx.l][fx.c][i] = [null, 'no_procede', fx.motivo];
  return Buffer.from(JSON.stringify(d));
};

async function uno(browser, caso) {
  const red = [], errores = [], avisos = [];
  const ctx = await browser.newContext({ viewport: VISTAS[caso.v], colorScheme: caso.t === 'oscuro' ? 'dark' : 'light', locale: 'es-ES', timezoneId: 'Europe/Madrid', reducedMotion: 'reduce' });
  await sirve(ctx, DIR, red, conFixture(caso.fixture));
  const page = await ctx.newPage();
  escucha(page, errores, avisos);
  await page.goto('http://atlas.test/index.html#' + caso.h, { waitUntil: 'load' });
  const { foto: s, estable: ok } = await estable(page);
  await ctx.close();
  const r = { id: caso.id, direccion: caso.h, ancho: VISTAS[caso.v].width, tema: caso.t, cubre: caso.cubre, fixture: !!caso.fixture, estable: ok, ...s, errores, avisos, red };
  r.fallos = fallos(r);
  return r;
}

const browser = await lanza();
const res = []; const cola = [...casos];
const HILOS = Number(process.env.HILOS || 4);
await Promise.all(Array.from({ length: HILOS }, async () => { while (cola.length) { const c = cola.shift(); res.push(await uno(browser, c)); process.stderr.write(c.id + ' '); } }));
await browser.close();
res.sort((a, b) => a.id.localeCompare(b.id));
const sha = b => crypto.createHash('sha256').update(b).digest('hex');
if (OUT) fs.writeFileSync(OUT, JSON.stringify({ sitio: DIR, index_sha256: sha(fs.readFileSync(path.join(DIR, 'index.html'))), fecha: new Date().toISOString(), casos: res }, null, 1));
const mal = res.filter(r => r.fallos.length);
const leyendas = res.filter(r => r.leyenda.dibujadas !== null).length;
const txt = `${res.length} casos; leyendas comprobadas: ${leyendas}; con fallos: ${mal.length}` +
  mal.map(r => `\n- ${r.id} ${r.direccion}:\n  ` + r.fallos.join('\n  ')).join('');
console.error('\n' + txt);
resumen('### Banco de regresión\n\n```\n' + txt + '\n```');
process.exit(mal.length ? 1 : 0);
