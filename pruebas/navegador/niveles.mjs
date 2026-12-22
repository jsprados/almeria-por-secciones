// Prueba de coherencia entre la página y sus ficheros: cada indicador ofrece todos los ámbitos que su fichero trae con
// valor, y ninguno que el fichero no traiga. Sin ella, un ámbito añadido a datos/ puede quedar calculado y sin enseñar.
// Uso: node niveles.mjs --dir ../.. [--out niveles.json]
import fs from 'fs';
import path from 'path';
import { lanza, sirve, escucha, estable } from './comun.mjs';

const arg = (n, d) => { const i = process.argv.indexOf('--' + n); return i > 0 ? process.argv[i + 1] : d; };
const DIR = path.resolve(arg('dir', '../..')), OUT = arg('out', null);
const b = await lanza(); const ctx = await b.newContext({ viewport: { width: 1366, height: 900 } });
const errores = [], log = []; await sirve(ctx, DIR, log); const p = await ctx.newPage(); escucha(p, errores);
await p.goto('http://atlas.test/index.html#renta-rnp-seccion-0401301001-2024'); await estable(p);

const r = await p.evaluate(async () => {
  const faltan = [], sobran = []; let pares = 0;
  for (const [k, I] of Object.entries(IND)) for (const s of I.src || []) {
    if (I.elec) continue; // las elecciones se calculan al vuelo desde los recuentos de cada convocatoria
    const V = (await loadF(s.f)).valores; pares++;
    const conValor = Object.keys(V).filter(l => Object.values(V[l]).some(f => f.some(c => c && c[0] != null)));
    for (const l of conValor) if (!s.niv.includes(l)) faltan.push(`${k} (${s.f}): ${l}`);
    for (const l of s.niv) if (!V[l]) sobran.push(`${k} (${s.f}): ${l}`);
  }
  return { indicadores: Object.keys(IND).length, pares, faltan, sobran };
});
const fallos = [...r.faltan.map(x => `con valor en el fichero y sin ofrecer en la página: ${x}`), ...r.sobran.map(x => `ofrecido en la página y ausente del fichero: ${x}`), ...errores, ...log];
if (OUT) fs.writeFileSync(OUT, JSON.stringify({ ...r, fallos }, null, 1));
console.log(`Ámbitos de ${r.pares} pares de indicador y fichero (${r.indicadores} indicadores)`);
console.log(fallos.length ? 'FALLOS:\n- ' + fallos.join('\n- ') : 'Sin fallos');
await b.close();
process.exit(fallos.length ? 1 : 0);
