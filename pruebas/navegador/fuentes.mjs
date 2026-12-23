// Prueba del pie «Fuentes (clic para saber más)» (js/fuentes.js, datos/enlaces.json).
// 1. Empieza plegado, con ese rótulo y con la mención del INE a la vista; se abre y se cierra con el ratón y con el teclado.
// 2. Un guion por cada fuente que describen el manifiesto, datos/unidades.json y datos/enlaces.json, con su texto entero.
// 3. Están todos los enlaces del registro, cada uno sobre su fragmento, y toda tabla del INE lleva a la suya; todos con https.
// 4. Los textos que repite el registro (callejero y barrios vulnerables) son los de sus ficheros de datos.
// 5. «Método» abre el apartado de fuentes; al imprimir, el pie sale desplegado y después vuelve a como estaba.
// 6. Si datos/enlaces.json no se puede leer, el texto sigue, se dice que faltan los enlaces y la página carga igual.
// 7. axe-core (WCAG 2.2 AA) con el pie abierto, en escritorio y en móvil, con tema claro y oscuro, sin que la página se salga.
// No abre los enlaces: eso lo hace herramientas/comprueba_enlaces.py.
// Uso: node fuentes.mjs --dir ../.. [--out fuentes.json]
import fs from 'fs';
import path from 'path';
import { createRequire } from 'module';
import { VISTAS, lanza, sirve, escucha, estable } from './comun.mjs';

const require = createRequire(import.meta.url);
const AXE = fs.readFileSync(require.resolve('axe-core/axe.min.js'), 'utf8');
const ETIQUETAS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];
const arg = (n, d) => { const i = process.argv.indexOf('--' + n); return i > 0 ? process.argv[i + 1] : d; };
const DIR = path.resolve(arg('dir', '../..')), OUT = arg('out', null);
const lee = f => JSON.parse(fs.readFileSync(path.join(DIR, f), 'utf8'));
const M = lee('datos/manifiesto.json'), E = lee('datos/enlaces.json'), CAL = lee('datos/callejero.json').procedencia, BV = lee('geo/bbvv_2011.json').procedencia;
const ROTULO = 'Fuentes (clic para saber más)', MENCION = 'Seccionado cedido por el Instituto Nacional de Estadística.';
const fallos = [], r = {}, mal = (c, t) => { if (c) fallos.push(t); };
const b = await lanza();

const abre = async (opciones, cambia) => {
  const ctx = await b.newContext({ locale: 'es-ES', timezoneId: 'Europe/Madrid', reducedMotion: 'reduce', viewport: VISTAS.d, ...opciones });
  const errores = [], log = []; await sirve(ctx, DIR, log, cambia); const p = await ctx.newPage(); escucha(p, errores);
  await p.goto('http://atlas.test/index.html#renta-rnp-provincia-04-2024'); await estable(p);
  return { p, cierra: async donde => { mal(errores.length, `${donde}: ${errores.join(' | ')}`); mal(log.length, `${donde}: ${log.join(' | ')}`); await ctx.close(); } };
};
const abierto = p => p.evaluate(() => document.getElementById('fuentes').open);
const lista = p => p.evaluate(() => ({
  sueltos: document.getElementById('fuentes').dataset.sueltos, nota: document.querySelector('#fuel > p')?.innerText || '', cuerpo: getComputedStyle(document.getElementById('fuel')).fontSize,
  guiones: [...document.querySelectorAll('#fuel li')].map(li => { const sin = li.cloneNode(true); sin.querySelectorAll('a').forEach(a => a.remove());
    return { id: li.dataset.f, marca: getComputedStyle(li).listStyleType, texto: li.textContent, sinEnlaces: sin.textContent, enlaces: [...li.querySelectorAll('a')].map(a => ({ texto: a.textContent, url: a.getAttribute('href'), titulo: a.title, fuera: a.target === '_blank' && a.rel === 'noopener' })) }; }) }));

const contenido = async () => {
  const { p, cierra } = await abre({});
  const s = p.locator('#fuentes > summary');
  if (await abierto(p)) { mal(true, 'el pie no empieza plegado'); await s.click(); }
  mal((await s.innerText()) !== ROTULO, `rótulo: «${await s.innerText()}»`);
  mal((await p.locator('#pie').innerText()) !== MENCION || !await p.isVisible('#pie'), 'la mención del INE no está a la vista');
  mal(await p.isVisible('#fuel li'), 'las fuentes se ven con el pie plegado');
  await s.click(); mal(!await abierto(p) || !await p.isVisible('#fuel li'), 'el clic no despliega las fuentes');
  await s.press('Enter'); mal(await abierto(p), 'Intro no pliega las fuentes');
  await s.press('Space'); mal(!await abierto(p), 'la barra espaciadora no despliega las fuentes');

  const L = await lista(p), G = new Map(L.guiones.map(g => [g.id, g])), junto = L.guiones.map(g => g.texto).join('\n').replaceAll(' (PDF)', '');
  // textos que tienen que estar: los del manifiesto, los de los ámbitos (calculados por la página) y los del registro
  const textos = { ...Object.fromEntries(Object.entries(M.fuentes).filter(([, f]) => f.pie).map(([k, f]) => [k, f.pie])), ...Object.fromEntries(Object.entries(E.fuentes).filter(([, f]) => f.pie).map(([k, f]) => [k, f.pie])),
    ...await p.evaluate(() => Object.fromEntries(NIV.filter(n => n.fuente.pie).map(n => [n.id, `${may(n.plural_corto)}: ${fuenteT(n.id, n.fuente.pie)}`]))) };
  for (const [k, t] of Object.entries(textos)) mal(!G.has(k) || !junto.includes(t + '.'), `${k}: falta su guion o su texto no está entero`);
  for (const k of ['adrh', 'censo']) for (const t of M.fuentes[k].tablas) mal(!G.get(k)?.enlaces.some(a => a.texto === t.tabla), `${k}: falta la tabla ${t.tabla}`);
  mal(L.guiones.length !== Object.keys(textos).length + 2, `${L.guiones.length} guiones para ${Object.keys(textos).length + 2} fuentes`);
  for (const k of Object.keys(E.fuentes)) mal(!G.has(k), `el registro describe ${k}, que no está en el pie`);
  // enlaces
  mal(L.sueltos !== '0', `enlaces que no encuentran su fragmento en el texto: ${L.sueltos}`);
  let n = 0;
  for (const [k, f] of Object.entries(E.fuentes)) for (const x of [...f.enlaces, ...(f.mas || []).flatMap(m => m.enlaces)]) { n++;
    mal(!G.get(k)?.enlaces.some(a => a.url === x.url && a.texto === x.texto), `${k}: falta el enlace «${x.texto}»`); }
  for (const g of L.guiones) {
    mal(g.marca !== '"- "', `${g.id}: no lleva guion (${g.marca})`);
    mal(!g.enlaces.length, `${g.id}: sin ningún enlace`);
    mal(/\b\d{5}\b/.test(g.sinEnlaces), `${g.id}: tabla sin enlace (${g.sinEnlaces.match(/\b\d{5}\b/)?.[0]})`);
    for (const a of g.enlaces) { mal(!a.url.startsWith('https://') || !a.fuera, `${g.id}: enlace sin https o sin pestaña nueva: ${a.url}`);
      if (/\/jaxiT3\/Tabla/.test(a.url)) { n++; mal(a.url !== E.tablas_ine.url.replace('{tabla}', a.texto) || a.titulo !== `Tabla ${a.texto}: ${E.tablas_ine.titulos[a.texto]}`, `${g.id}: la tabla ${a.texto} no lleva a la suya`); } }
  }
  mal(n !== L.guiones.reduce((t, g) => t + g.enlaces.length, 0), 'hay enlaces que no salen del registro');
  // los textos que repite el registro
  const f = await p.evaluate(([a, c]) => [fechas([a]), fechas([c])], [CAL.consulta, BV.consulta]);
  mal(E.fuentes.callejero.pie !== `Buscar por calle: INE, ${CAL.producto}, consulta del ${f[0]}`, 'el texto del callejero no es el de datos/callejero.json');
  mal(E.fuentes.bbvv.pie !== `Barrios vulnerables, 2011: ${BV.fuente}, consulta del ${f[1]}`, 'el texto de los barrios vulnerables no es el de geo/bbvv_2011.json');
  mal(!/pestaña nueva; comprobados el \d/.test(L.nota) || !/Versión del \d/.test(L.nota), `nota final: ${L.nota}`);
  Object.assign(r, { guiones: L.guiones.length, enlaces: n, letra: L.cuerpo });
  // Método e impresión
  await p.click('#fuel button.lnk'); await estable(p);
  mal(!await p.evaluate(() => /^#metodo-/.test(location.hash) && document.getElementById('m-fuentes-c')?.hidden === false && !!document.activeElement.closest('#m-fuentes')), '«Método» no abre el apartado de fuentes');
  await s.click(); await p.evaluate(() => dispatchEvent(new Event('beforeprint'))); mal(!await abierto(p), 'las fuentes no salen al imprimir');
  await p.evaluate(() => dispatchEvent(new Event('afterprint'))); mal(await abierto(p), 'tras imprimir, el pie no vuelve a plegarse');
  await cierra('contenido');
};

const sinRegistro = async () => {
  const { p, cierra } = await abre({}, (u, c) => (u === '/datos/enlaces.json' ? Buffer.from('{') : c));
  await p.click('#fuentes > summary'); const L = await lista(p);
  mal(!/No se pudieron cargar los enlaces/.test(L.nota), 'sin el registro no se avisa de que faltan los enlaces');
  mal(L.guiones.length !== r.guiones - Object.values(E.fuentes).filter(f => f.pie).length && r.guiones, `sin el registro quedan ${L.guiones.length} guiones`);
  mal(!await p.isVisible('#map path.leaflet-interactive'), 'sin el registro la página no carga el mapa');
  await cierra('sin registro');
};

const aspecto = async (nombre, opciones) => {
  const { p, cierra } = await abre(opciones);
  await p.click('#fuentes > summary'); await p.evaluate(AXE);
  const v = await p.evaluate(async t => (await axe.run('#foot', { runOnly: { type: 'tag', values: t } })).violations.map(x => `${x.id}: ${x.nodes.slice(0, 3).map(n => n.target.join(' ')).join(' | ')}`), ETIQUETAS);
  for (const x of v) fallos.push(`axe, ${nombre}: ${x}`);
  const d = await p.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth); mal(d > 0, `${nombre}: la página se sale ${d} píxeles`);
  await cierra(nombre);
};

await contenido();
await Promise.all([sinRegistro(), aspecto('escritorio claro', { colorScheme: 'light' }), aspecto('escritorio oscuro', { colorScheme: 'dark' }),
  aspecto('móvil claro', { viewport: VISTAS.m, hasTouch: true, colorScheme: 'light' }), aspecto('móvil estrecho oscuro', { viewport: { width: 320, height: 700 }, hasTouch: true, colorScheme: 'dark' })]);
await b.close();
r.fallos = fallos;
if (OUT) fs.writeFileSync(OUT, JSON.stringify(r, null, 1));
console.log(`Fuentes: ${r.guiones} guiones y ${r.enlaces} enlaces, letra de ${r.letra}. Fallos: ${fallos.length}.`);
for (const f of fallos) console.log('  ' + f);
process.exit(fallos.length ? 1 : 0);
