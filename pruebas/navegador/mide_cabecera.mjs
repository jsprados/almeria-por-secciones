// P13 (plan de mejora 18-12): mide dónde empieza el mapa de cada bloque y si la página desborda en horizontal,
// a 1.366, 1.024, 768 y 390 px de ancho. Uso: node mide_cabecera.mjs --dir ../.. --out cabecera.json
import fs from 'fs';
import path from 'path';
import { lanza, sirve, escucha, estable } from './comun.mjs';

const arg = k => { const i = process.argv.indexOf(k); return i > 0 ? process.argv[i + 1] : null; };
const DIR = path.resolve(arg('--dir') || '../..'), OUT = arg('--out') || 'cabecera.json';
const UNIDAD = arg('--unidad') || 'seccion-0401301001';
const ANCHOS = [[1366, 900], [1024, 768], [768, 1024], [390, 844]];

const br = await lanza();
const res = [];
for (const [w, h] of ANCHOS) {
  const ctx = await br.newContext({ viewport: { width: w, height: h } });
  const log = []; await sirve(ctx, DIR, log);
  const page = await ctx.newPage(); const errores = []; escucha(page, errores);
  await page.goto(`http://atlas.test/index.html#ficha-rnp-${UNIDAD}-2024`);
  await estable(page);
  const bloques = await page.evaluate(() => BLK.map(b => b.k));
  for (const k of bloques) {
    await page.evaluate(k => { abrirB(k); scrollTo(0, 0); }, k);
    await estable(page);
    await page.evaluate(() => scrollTo(0, 0));
    const m = await page.evaluate(() => {
      const r = s => { const e = document.querySelector(s); return e ? e.getBoundingClientRect() : null; };
      const map = r('#map'), head = document.querySelector('#head');
      return {
        mapa_y: map ? Math.round(map.top + scrollY) : null,
        mapa_visible_px: map ? Math.max(0, Math.round(Math.min(innerHeight, map.bottom) - Math.max(0, map.top))) : null,
        cabecera_px: Math.round(r('header.top').height), barra_px: Math.round(r('#barra').height),
        info_px: Math.round(r('#head').height), info_scroll: head.scrollWidth, info_ancho: head.clientWidth,
        pagina_scroll: document.documentElement.scrollWidth, ventana: innerWidth
      };
    });
    res.push({ ancho: w, alto: h, bloque: k, ...m, errores: errores.splice(0) });
  }
  await ctx.close();
}
await br.close();
fs.writeFileSync(OUT, JSON.stringify(res, null, 1));
for (const r of res) console.log([r.ancho, r.bloque, r.mapa_y, r.mapa_visible_px, r.cabecera_px, r.barra_px, r.info_px, r.info_scroll + '/' + r.info_ancho, r.pagina_scroll + '/' + r.ventana, r.errores.length].join('\t'));
