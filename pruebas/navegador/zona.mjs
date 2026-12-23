// Zona a medida frente a los agregados propios publicados. Cada comarca, área de servicios sociales, partido judicial, distrito y zona
// básica de salud, barrio, zona de la capital y zona ERACIS se forma como lo haría un visitante, con sus municipios o sus secciones de
// hoy, y la pestaña tiene que dar las cifras publicadas de esa unidad, con su «≤» o «≥», en todos los indicadores y años que ofrece. Quedan fuera los
// ámbitos que no se pueden formar así: los que mezclan municipios y secciones y los que reparten secciones entre dos unidades.
// Uso: node zona.mjs --dir ../.. [--out zona.json]
import fs from 'fs';
import path from 'path';
import { lanza, sirve, escucha, estable, arg, resumen } from './comun.mjs';

const DIR = path.resolve(arg('--dir') || '../..'), OUT = arg('--out');
const b = await lanza(), ctx = await b.newContext({ viewport: { width: 1366, height: 900 } });
const errores = [], log = []; await sirve(ctx, DIR, log);
const p = await ctx.newPage(); escucha(p, errores);
await p.goto('http://atlas.test/index.html#zona-rnp-provincia-04-2024'); await estable(p);

const r = await p.evaluate(async () => {
  await Promise.all(ZCEN.map(([f]) => loadF(f)));
  const NIVELES = { municipio: ['comarca', 'areass', 'pjud', 'dsalud', 'zbs'], [BASEN]: ['barrio', 'zonacap', 'eracis'] };
  const out = { unidades: 0, comparadas: 0, con_valor: 0, cotas: 0, distintas: [] };
  const signo = r => r && r[0] != null ? pre(r[1]) : '';
  const compara = (nv, c, y, f, x) => {
    const D = cache['d:' + f], celda = D.valores[nv]?.[c]?.[D.ids.indexOf(y)];
    if (!celda) return;
    out.comparadas++;
    if (celda[0] != null) out.con_valor++;
    if (signo(celda)) out.cotas++;
    const v = x.r ? x.r[0] : null;
    if (v !== celda[0] || signo(x.r) !== signo(celda)) out.distintas.push(`${nm(c)} (${c}), ${f} ${y}: la zona da ${signo(x.r)}${v} y está publicado ${signo(celda)}${celda[0]} (${celda[1]}). ${x.m}`);
  };
  for (const [l, niveles] of Object.entries(NIVELES)) for (const nv of niveles) for (const c of kids(nv)) {
    out.unidades++;
    Z = { l, c: kids(l).filter(m => U[m][LV[nv].clave] === c) };
    for (ZYA of zAnios('pob')) for (const k of ZADRH) if (zAnios(zF(k)).includes(ZYA)) compara(nv, c, ZYA, zF(k), zFila(k));
    for (ZYC of MF('cpob').anios.map(String)) for (const x of ZCEN) compara(nv, c, ZYC, x[0], zFilaC(x));
  }
  return out;
});
const fallos = [...r.distintas, ...errores, ...log], n = x => x.toLocaleString('es-ES');
const texto = `Zona a medida: ${r.unidades} ámbitos formados como zonas, ${n(r.comparadas)} cifras comparadas (${n(r.con_valor)} con valor, ${n(r.cotas)} de ellas con «≤» o «≥»), `
  + `${n(r.distintas.length)} distintas`;
if (OUT) fs.writeFileSync(OUT, JSON.stringify({ ...r, fallos }, null, 1));
console.log(texto); resumen(texto);
console.log(fallos.length ? `FALLOS (${fallos.length}):\n- ` + fallos.slice(0, 40).join('\n- ') : 'Sin fallos');
await b.close();
process.exit(fallos.length ? 1 : 0);
