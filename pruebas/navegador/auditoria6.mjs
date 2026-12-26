// Pruebas de los arreglos de la Auditoría 6 (25-12-2026). Cada una lleva el identificador del hallazgo que vigila, falla con la
// versión 1.5.1 y pasa con el arreglo.
// Uso: node auditoria6.mjs --dir ../.. [--solo H02,H03] [--out auditoria6.json]
import fs from 'fs';
import path from 'path';
import { lanza, sirve, escucha, estable, arg, resumen } from './comun.mjs';

const DIR = path.resolve(arg('--dir') || '../..'), OUT = arg('--out'), SOLO = (arg('--solo') || '').split(',').filter(Boolean);
const RAIZ = 'http://atlas.test/index.html', PRUEBAS = {}, br = await lanza();
// Abre una vista en su propio contexto, deja que se estabilice y entrega la página; los errores de consola cuentan como fallo.
// antes: se ejecuta con el contexto antes de abrir; sin: no espera a que se estabilice.
async function con(vista, f, { ancho = 1280, alto = 900, antes, sin, ...o } = {}) {
  const ctx = await br.newContext({ viewport: { width: ancho, height: alto }, locale: 'es-ES', timezoneId: 'Europe/Madrid', reducedMotion: 'reduce', ...o });
  const log = [], errores = []; await sirve(ctx, DIR, log); if (antes) await antes(ctx);
  const p = await ctx.newPage(); p.setDefaultTimeout(20000); escucha(p, errores);
  try { await p.goto(RAIZ + vista); if (!sin) await estable(p); const r = await f(p); if (errores.length || log.length) throw new Error([...errores, ...log].join('; ')); return r; } finally { await ctx.close(); }
}
const debe = (c, t) => { if (!c) throw new Error(t); };

// ---------- H02: la imagen del mapa lleva las tramas (categorías, cotas y ocultos) y su leyenda, los mismos colores
PRUEBAS.H02 = { t: 'La imagen del mapa pinta los polígonos y las muestras con trama', f: async () => {
  const r = {};
  for (const v of ['#elec-efue-seccion-0401301001-g20230723', '#trayect-ittipo-seccion-0401301001-2024']) {
    r[v] = await con(v, async p => {
      await p.evaluate(() => { window.__svg = []; const c0 = URL.createObjectURL.bind(URL); URL.createObjectURL = b => { if (b.type === 'image/svg+xml') window.__svg.push(b.text()); return c0(b); };
        const t0 = HTMLCanvasElement.prototype.toBlob; HTMLCanvasElement.prototype.toBlob = function (...a) { window.__cv = this; return t0.apply(this, a); }; });
      await p.click('#mapi'); await p.waitForSelector('#mapv img');
      return p.evaluate(async () => {
        const svgs = await Promise.all(window.__svg), mapa = svgs.sort((a, b) => b.length - a.length)[0], D = new DOMParser().parseFromString(mapa, 'image/svg+xml');
        const usa = [...D.querySelectorAll('path')].map(x => /url\("?#([^")]+)"?\)/.exec(x.getAttribute('fill') || '')?.[1]).filter(Boolean), hay = new Set([...D.querySelectorAll('pattern')].map(x => x.id));
        // la leyenda se dibuja debajo del mapa: el gris #888 es el color de relleno de una muestra que no se supo pintar
        const cv = window.__cv, d = cv.getContext('2d').getImageData(0, 0, cv.width, cv.height).data; let gris = 0;
        for (let i = 0; i < d.length; i += 4) if (d[i] === 136 && d[i + 1] === 136 && d[i + 2] === 136) gris++;
        return { con_trama: usa.length, sin_definir: usa.filter(x => !hay.has(x)).length, pixeles_gris: gris };
      });
    });
    debe(r[v].con_trama > 0, `${v}: no hay polígonos con trama que comprobar`);
    debe(!r[v].sin_definir, `${v}: ${r[v].sin_definir} de ${r[v].con_trama} polígonos con trama salen sin relleno`);
    debe(r[v].pixeles_gris < 200, `${v}: la leyenda de la imagen tiene ${r[v].pixeles_gris} píxeles del gris de muestra sin pintar`);
  }
  return r;
} };

// ---------- ejecución: de dos en dos, para no cargar la máquina
const lista = Object.entries(PRUEBAS).filter(([k]) => !SOLO.length || SOLO.includes(k)), res = {}; let i = 0;
await Promise.all([0, 1].map(async () => { while (i < lista.length) { const [k, x] = lista[i++], t0 = Date.now();
  try { res[k] = { titulo: x.t, bien: true, medida: await x.f() }; } catch (e) { res[k] = { titulo: x.t, bien: false, fallo: e.message.split('\n')[0] }; } res[k].s = Math.round((Date.now() - t0) / 100) / 10; } }));
await br.close();
const ks = Object.keys(res).sort(), mal = ks.filter(k => !res[k].bien);
const texto = ks.map(k => `${res[k].bien ? 'bien ' : 'FALLO'} ${k} (${res[k].s} s) ${res[k].titulo}${res[k].bien ? '' : ': ' + res[k].fallo}`).join('\n') + `\n${ks.length - mal.length} de ${ks.length} pruebas bien.`;
console.log(texto); resumen('### Auditoría 6\n\n```\n' + texto + '\n```');
if (OUT) fs.writeFileSync(OUT, JSON.stringify(res, null, 1));
process.exit(mal.length ? 1 : 0);
