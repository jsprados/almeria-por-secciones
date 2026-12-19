// P16 (plan de mejora 18-12): mide el alto de la página en Buscar y si los filtros y el resultado se ven a la vez,
// a 1.366, 1.280 y 390 px, con el ámbito de la barra en la provincia (municipios), en una sección (todas las secciones) y con
// un ejemplo de condición aplicada. Uso: node mide_buscar.mjs --dir ../.. --out buscar.json
import fs from 'fs';
import path from 'path';
import { lanza, sirve, escucha, estable, arg } from './comun.mjs';

const DIR = path.resolve(arg('--dir') || '../..'), OUT = arg('--out') || 'buscar.json';
const ANCHOS = [[1366, 900], [1280, 900], [390, 844]];
const CASOS = [['provincia', 'buscar-rnp-provincia-04-2024'], ['seccion', 'buscar-rnp-seccion-0401303003-2024']];

const br = await lanza();
const res = [];
for (const [w, h] of ANCHOS) for (const [caso, hash] of CASOS) {
  const ctx = await br.newContext({ viewport: { width: w, height: h } });
  const log = []; await sirve(ctx, DIR, log);
  const page = await ctx.newPage(); const errores = []; escucha(page, errores);
  await page.goto(`http://atlas.test/index.html#${hash}`);
  await estable(page);
  const m = await page.evaluate(() => {
    const r = s => { const e = document.querySelector(s); return e ? e.getBoundingClientRect() : null; };
    const ff = r('#ff'), ft = r('#ft'), fm = r('#fm');
    // a la vez: el formulario y el principio del resultado caben en la primera pantalla
    const vis = e => e && e.top < innerHeight && e.bottom > 0;
    return {
      alto_pagina: document.documentElement.scrollHeight, ventana_alto: innerHeight,
      filas: document.querySelectorAll('#ft tbody tr').length, recuento: (document.querySelector('#fm') || {}).textContent || '',
      form_alto: ff ? Math.round(ff.height) : null, tabla_y: ft ? Math.round(ft.top + scrollY) : null,
      a_la_vez: !!(vis(ff) && vis(ft) && vis(fm)),
      pagina_scroll: document.documentElement.scrollWidth, ventana: innerWidth
    };
  });
  res.push({ ancho: w, caso, ...m, errores: errores.splice(0), bloqueadas: log.length });
  await ctx.close();
}
await br.close();
fs.writeFileSync(OUT, JSON.stringify(res, null, 1));
for (const r of res) console.log([r.ancho, r.caso, r.alto_pagina, r.filas, r.form_alto, r.tabla_y, r.a_la_vez, r.pagina_scroll + '/' + r.ventana, r.errores.length, r.recuento].join('\t'));
