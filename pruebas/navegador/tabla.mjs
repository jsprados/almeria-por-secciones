// P16 (plan de mejora 18-12): «Ver como tabla» y Buscar con condiciones.
// 1. En cada pestaña con mapa, a nivel de sección, de municipio y de zona ERACIS (agregados propios, algunos con cota), abre la
//    tabla y comprueba que tiene una fila por unidad dibujada, que las unidades con valor y las ocultas o sin dato suman lo
//    mismo que la leyenda, y que al ordenar por valor los valores publicados van en orden y las cotas fuera de tramos, los
//    ocultos y los que no tienen dato van al final.
// 2. En Buscar, aplica tres combinaciones de condiciones y compara los recuentos con los que se calculan aquí, desde los
//    ficheros, con la misma lógica de tres valores (solo cuentan los valores publicados).
// Uso: node tabla.mjs --dir ../.. --out tabla.json
import fs from 'fs';
import path from 'path';
import { lanza, sirve, escucha, estable, arg, resumen } from './comun.mjs';

const DIR = path.resolve(arg('--dir') || '../..'), OUT = arg('--out') || 'tabla.json';
const br = await lanza();
const res = [], fallos = [];
const ctx = await br.newContext({ viewport: { width: 1280, height: 900 } });
const log = []; await sirve(ctx, DIR, log);
const page = await ctx.newPage(); const errores = []; escucha(page, errores);

for (const unidad of ['seccion-0401303003', 'municipio-04013', 'eracis-ZD040134']) {
  await page.goto(`http://atlas.test/index.html#renta-rnp-${unidad}-2024`);
  await estable(page);
  const bloques = await page.evaluate(() => BLK.filter(b => b.ind).map(b => b.k));
  for (const k of bloques) {
    await page.evaluate(k => abrirB(k), k); await estable(page);
    if (!(await page.$('#mtb'))) { res.push({ unidad, bloque: k, tabla: false }); continue; }
    if ((await page.getAttribute('#mtb', 'aria-expanded')) !== 'true') { await page.click('#mtb'); await estable(page); }
    const r = await page.evaluate(() => {
      const num = t => Number(String(t).replace(/\./g, '').replace(/\D+$/, '').replace(/[^\d,-]/g, '').replace(',', '.'));
      const filas = [...document.querySelectorAll('#mtt tbody tr')].map(tr => [...tr.cells].map(c => c.innerText.trim()));
      const leg = [...document.querySelectorAll('#leg > li')].map(li => [li.innerText.replace(/\s+/g, ' ').trim(), (li.querySelector('small')?.innerText || '').replace(/\./g, '')]);
      const dib = Number((leg.find(([t]) => /^Unidades dibujadas/.test(t)) || [0, 'NaN'])[1]);
      const legN = re => leg.filter(([t]) => re.test(t)).reduce((a, [, n]) => a + (Number(n) || 0), 0);
      const conValor = Number(((document.querySelector('#legm')?.innerText || '').match(/Con valor: ([\d.]+)/) || [0, 'NaN'])[1].replace(/\./g, ''));
      const cat = !!document.querySelector('#leg svg.sw[aria-hidden] rect[fill^="url(#pk"]');
      return { titulo: document.querySelector('#mtcap')?.textContent, n: filas.length, dib, conValor, cat,
        oculto: [filas.filter(f => f[3] === 'Oculto por secreto estadístico').length, legN(/^Oculto por secreto/)],
        sinDato: [filas.filter(f => f[3] === 'Sin dato en el fichero').length, legN(/^Sin dato en el fichero/)],
        enTramo: filas.filter(f => f[4] !== 'Fuera de tramos').length,
        orden: (() => { // por valor, de mayor a menor: ≥ en el extremo, publicados en orden, ≤ en el extremo, el resto al final
          const g = f => f[4] === 'Fuera de tramos' ? 3 : /^≥/.test(f[2]) ? 0 : /^≤/.test(f[2]) ? 2 : 1; let p = 0, v = Infinity;
          for (const f of filas) { const x = g(f); if (x < p) return 'grupo fuera de orden: ' + f.join(' | '); p = x; if (x === 1 && !cat) { const y = num(f[2]); if (y > v + 1e-9) return 'valor fuera de orden: ' + f.join(' | '); v = y; } }
          return 'ok'; })() };
    });
    const f = [];
    if (r.n !== r.dib) f.push(`filas ${r.n} y unidades dibujadas ${r.dib}`);
    if (r.enTramo !== r.conValor) f.push(`filas en tramo ${r.enTramo} y «Con valor» ${r.conValor}`);
    if (r.oculto[0] !== r.oculto[1]) f.push(`ocultos: tabla ${r.oculto[0]}, leyenda ${r.oculto[1]}`);
    if (r.sinDato[0] !== r.sinDato[1]) f.push(`sin dato: tabla ${r.sinDato[0]}, leyenda ${r.sinDato[1]}`);
    if (r.orden !== 'ok') f.push(r.orden);
    if (f.length) fallos.push(`${unidad} ${k}: ${f.join('; ')}`);
    res.push({ unidad, bloque: k, tabla: true, ...r, fallos: f });
  }
}

// Buscar: recuentos esperados desde los ficheros
const J = f => JSON.parse(fs.readFileSync(path.join(DIR, 'datos', f + '.json'), 'utf8'));
const UN = J('unidades').unidades, cs = Object.keys(UN).filter(c => UN[c].l === 'seccion');
const col = (f, y) => { const D = J(f), i = D.anios.map(String).indexOf(String(y)), V = D.valores.seccion; return c => V[c] ? V[c][i] : null; };
const st = r => !r || r[1] === 'sin_dato' ? 'nd' : r[1] === 'no_calculable' ? 'nc' : r[1] === 'no_procede' ? 'np' : r[1] === 'oculto' || r[0] == null ? 'oc' : r[1] === 'cota_inferior' ? 'ci' : r[1] === 'cota_superior' ? 'cs' : 'ok';
const yR = await page.evaluate(() => String(MF('rnp').ultimo)), yE = await page.evaluate(() => String(MF('ext').ultimo));
const yG = await page.evaluate(() => { FS.l = 'seccion'; const o = FXK('gini'); return o ? o.y : null; });
const R = col('rnp', yR), E = col('ext', yE), G = yG ? col('gini', yG) : null;
const espera = (conds, Y) => { let si = 0, ne = 0; for (const c of cs) { const v = conds.map(([g, t]) => { const r = g(c); return st(r) === 'ok' ? t(r[0]) : null; });
  const x = Y ? (v.includes(false) ? false : v.includes(null) ? null : true) : (v.includes(true) ? true : v.includes(null) ? null : false); if (x === true) si++; if (x === null) ne++; } return [si, ne]; };
const C2 = [[R, v => v >= 15000], [E, v => v >= 20]];
const casos = [['y', C2, true], ['o', C2, false]]; if (G) casos.push(['y3', [...C2, [G, v => v >= 30 && v <= 35]], true]);
await page.goto('http://atlas.test/index.html#buscar-rnp-seccion-0401303003-2024'); await estable(page);
await page.selectOption('#fqk0', 'rnp'); await estable(page); await page.fill('#fqa0', '15000');
await page.click('#fqn'); await estable(page); await page.selectOption('#fqk1', 'ext'); await estable(page); await page.fill('#fqa1', '20');
const buscar = [];
for (const [id, conds, Y] of casos) {
  if (id === 'y3') { await page.click('#fqn'); await estable(page); await page.selectOption('#fqk2', 'x:gini'); await estable(page); await page.selectOption('#fqo2', 'bt'); await estable(page); await page.fill('#fqa2', '30'); await page.fill('#fqb2', '35'); }
  await page.selectOption('#fy', Y ? 'y' : 'o'); await page.click('#ff button[type=submit]'); await estable(page);
  const t = await page.textContent('#fm'), filas = await page.$$eval('#ft tbody tr', x => x.length);
  const got = [Number((t.match(/^(\d+) de/) || [])[1]), Number((t.match(/; (\d+) no se pueden? evaluar/) || [0, 0])[1])], exp = espera(conds, Y);
  const ok = got[0] === exp[0] && got[1] === exp[1] && filas === exp[0];
  if (!ok) fallos.push(`Buscar ${id}: página ${got.join('/')} (${filas} filas), esperado ${exp.join('/')}`);
  buscar.push({ id, pagina: got, filas, esperado: exp, texto: t, ok });
}
if (errores.length) fallos.push(...errores);
await br.close();
fs.writeFileSync(OUT, JSON.stringify({ tablas: res, buscar, fallos }, null, 1));
const n = res.filter(r => r.tabla).length;
const txt = `P16: ${n} tablas de mapa comprobadas (${res.length - n} pestañas sin mapa); Buscar ${buscar.filter(b => b.ok).length}/${buscar.length} recuentos iguales a los calculados; fallos: ${fallos.length}`;
console.log(txt); for (const f of fallos) console.log('  ' + f);
resumen('### ' + txt + (fallos.length ? '\n' + fallos.map(f => '- ' + f).join('\n') : ''));
process.exit(fallos.length ? 1 : 0);
