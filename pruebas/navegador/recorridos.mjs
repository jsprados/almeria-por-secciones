// P19 (plan de mejora 18-12): recorridos guiados de la portada (la pestaña «Empieza aquí»; la portada de entrada, en portada.mjs).
// Abre la portada en español y en inglés y comprueba que los tres recorridos tienen todos sus pasos (ninguno se cae por
// una vista que ya no existe) y el mismo número de pasos y enlaces en los dos idiomas. Después abre cada paso y comprueba
// que la página conserva la dirección, no da aviso ni error de consola, la leyenda suma las unidades dibujadas y cada cifra
// de la frase sale en la vista: cabecera, frase, comparación, leyenda, ranking, tabla del mapa («Ver como tabla») o tabla
// de datos de la evolución. Las cifras que no se muestran tal cual (razones, recuentos y cifras calculadas) se recalculan
// aquí desde los ficheros de datos/ (DERIVADAS). Si un dato cambia, el control falla en vez de dejar una frase desfasada.
// Uso: node recorridos.mjs --dir ../.. --out recorridos.json
import fs from 'fs';
import path from 'path';
import { lanza, sirve, escucha, estable, entra, foto, arg, resumen } from './comun.mjs';

const DIR = path.resolve(arg('--dir') || '../..'), OUT = arg('--out') || 'recorridos.json';
const J = f => JSON.parse(fs.readFileSync(path.join(DIR, 'datos', f + '.json'), 'utf8'));
const UN = J('unidades').unidades, MAN = J('manifiesto').ficheros;
// documento de un indicador: suelto o dentro del paquete que declara el manifiesto
const doc = f => (MAN[f]?.paquete ? J(MAN[f].paquete).indicadores[f] : J(f));
// valores publicados («dato») de un indicador, nivel y año (o periodo), con filtro opcional de unidades del seccionado vigente
const pub = (f, lv, y, filt = () => true) => { const D = doc(f), ys = (D.anios && D.anios.length ? D.anios : D.periodos.map(p => p.id)).map(String), i = ys.indexOf(String(y)), o = {};
  for (const [c, v] of Object.entries(D.valores[lv] || {})) if ((lv === 'provincia' || UN[c]) && filt(c) && v[i] && v[i][1] === 'dato' && v[i][0] != null) o[c] = v[i][0]; return o; };
const deCom = k => c => UN[c]?.k === k, deMun = m => c => UN[c]?.m === m, INTERIOR = ['C02', 'C03', 'C05', 'C07'];
const fmt = (x, d) => x.toLocaleString('es-ES', { minimumFractionDigits: d, maximumFractionDigits: d });
// Cifras de las frases que la vista no muestra tal cual, con su cálculo (índice del recorrido y del paso, de 0)
const DERIVADAS = {
  '0.2': { '2,7': () => { const v = pub('rnp', 'seccion', 2024, deCom('C06')); return fmt(Math.max(...Object.values(v)) / Math.min(...Object.values(v)), 1); },
           '150': () => String(Object.keys(pub('rnp', 'seccion', 2024, deCom('C06'))).length) },
  '0.5': { '4,4': () => { const v = Object.values(pub('rnp', 'seccion', 2024, deMun('04013'))); return fmt(Math.max(...v) / Math.min(...v), 1); },
           '135': () => String(Object.keys(UN).filter(c => UN[c].l === 'seccion' && UN[c].m === '04013').length) },
  '0.6': { '116': () => { const v = Object.values(pub('gini', 'seccion', 2024, deMun('04013'))), m = pub('gini', 'municipio', 2024)['04013']; return String(v.filter(x => x < m).length); },
           '135': () => String(Object.keys(pub('gini', 'seccion', 2024, deMun('04013'))).length) },
  '1.2': { '39': () => String(Object.values(pub('cm65', 'municipio', 2026)).filter(x => x >= 30).length),
           '35': () => String(Object.entries(pub('cm65', 'municipio', 2026)).filter(([c, x]) => x >= 30 && INTERIOR.includes(UN[c].k)).length),
           '4': () => String(Object.entries(pub('cm65', 'municipio', 2026)).filter(([c, x]) => x >= 30 && UN[c].k === 'C04').length),
           '30': () => '30' },
  // cm65.json es el Censo (69109) y m65a.json el Atlas (30850); la vista de 2024 muestra el Atlas
  '1.5': { '200': () => String(Math.round(pub('pob', 'municipio', 2024)['04019'] / 100) * 100),
           '43,5': () => fmt(pub('cm65', 'municipio', 2024)['04019'], 1),
           '35,5': () => fmt(pub('m65a', 'municipio', 2015)['04019'], 1), '39,8': () => fmt(pub('cm65', 'municipio', 2021)['04019'], 1) },
};
const br = await lanza(), res = [], fallos = [];
const ctx = await br.newContext({ viewport: { width: 1280, height: 900 }, locale: 'es-ES' });
const log = []; await sirve(ctx, DIR, log);
const page = await ctx.newPage(); const errores = []; escucha(page, errores);
// 1. portada en los dos idiomas
const lee = () => { document.querySelectorAll('.recg details').forEach(d => d.open = true); return [...document.querySelectorAll('.recg details')].map(d => ({ t: d.querySelector('summary').innerText.trim(), p: [...d.querySelectorAll('ol > li')].map(li => ({ h: li.querySelector('a').getAttribute('href'), f: li.innerText.replace(/\s+/g, ' ').trim() })) })); };
await entra(page);
const es = await page.evaluate(lee), total = await page.evaluate(() => INI_REC.map(r => r.p.length));
// en otro contexto, para que el idioma elegido no pase a las vistas de los pasos
const ctxE = await br.newContext({ viewport: { width: 1280, height: 900 } }); await sirve(ctxE, DIR, log);
const pE = await ctxE.newPage(); escucha(pE, errores);
await pE.goto('http://atlas.test/index.html#inicio-rnp-municipio-04013-2024~lang=en'); await estable(pE);
const en = await pE.evaluate(lee), enLang = await pE.evaluate(() => document.querySelector('.recg')?.closest('[lang]')?.getAttribute('lang'));
if (enLang !== 'en') fallos.push(`portada en inglés: la caja de recorridos no está marcada lang="en"`);
await ctxE.close();
if (es.length !== 3) fallos.push(`portada: ${es.length} recorridos, se esperaban 3`);
es.forEach((r, k) => { if (r.p.length !== total[k]) fallos.push(`portada: el recorrido ${k + 1} muestra ${r.p.length} de ${total[k]} pasos`);
  if (!en[k] || en[k].p.map(x => x.h).join() !== r.p.map(x => x.h).join()) fallos.push(`portada: el recorrido ${k + 1} no tiene los mismos enlaces en inglés`); });
// 2. cada paso
const NUM = /\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:,\d+)?/g;
for (const [k, r] of es.entries()) for (const [j, p] of r.p.entries()) {
  const h = p.h.slice(1), id = `${k}.${j}`, e0 = errores.length;
  await page.goto('http://atlas.test/index.html#' + h); await page.reload(); await estable(page);
  if (await page.$('#mtb')) { if ((await page.getAttribute('#mtb', 'aria-expanded')) !== 'true') { await page.click('#mtb'); await estable(page); } }
  await page.evaluate(() => document.querySelectorAll('#view details').forEach(d => d.open = true));
  const v = { f: await page.evaluate(foto), txt: await page.evaluate(() => [document.querySelector('#head')?.innerText, document.querySelector('#view')?.innerText].join('\n')) };
  const frase = p.f.replace(/^[^.]+\.\s*/, ''), cifras = [...new Set(frase.replace(/\b(19|20)\d{2}\b/g, ' ').replace(/\b0[1-9]-0\d{2}\b|\b\d{2}-\d{3}\b/g, ' ').replace(/tabla \d+|consulta \d+|distrito \d+/g, ' ').match(NUM) || [])];
  const txt = v.txt.replace(/\s+/g, ' '), falta = [], der = DERIVADAS[id] || {};
  for (const c of cifras) {
    if (der[c]) { const x = der[c](); if (x !== c) falta.push(`${c} (recalculada: ${x})`); continue; }
    if (!new RegExp(`(^|[^\\d.,])${c.replace(/[.,]/g, m => '\\' + m)}([^\\d]|$)`).test(txt)) falta.push(c);
  }
  const ff = [];
  if (v.f.extra.hash.slice(1) !== h) ff.push(`dirección cambiada a ${v.f.extra.hash}`);
  if (v.f.aviso) ff.push(`aviso: ${v.f.aviso}`);
  if (errores.length > e0) ff.push(...errores.slice(e0));
  if (v.f.leyenda.dibujadas != null && v.f.leyenda.suma !== v.f.leyenda.dibujadas) ff.push(`leyenda ${v.f.leyenda.suma} de ${v.f.leyenda.dibujadas}`);
  if (falta.length) ff.push(`cifras que no salen en la vista: ${falta.join(', ')}`);
  if (ff.length) fallos.push(`recorrido ${k + 1}, paso ${j + 1} (${h}): ${ff.join('; ')}`);
  res.push({ recorrido: k + 1, paso: j + 1, h, cifras: cifras.length, lista: cifras, fallos: ff });
}
await br.close();
fs.writeFileSync(OUT, JSON.stringify({ portada: { es: es.map(r => [r.t, r.p.length]), en: en.map(r => [r.t, r.p.length]) }, pasos: res, fallos, bloqueadas: log }, null, 1));
const txt = `Recorridos guiados: ${res.length} pasos, ${res.reduce((a, x) => a + x.cifras, 0)} cifras comprobadas, ${fallos.length} fallos`;
console.log(txt); fallos.forEach(f => console.log('  ' + f)); resumen(txt + (fallos.length ? '\n' + fallos.map(f => '- ' + f).join('\n') : ''));
process.exit(fallos.length ? 1 : 0);
