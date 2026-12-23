// Prueba de la fase P17: versión mínima en inglés (js/idioma.js).
// Aquí «portada» es la pestaña «Empieza aquí»; la portada de entrada la prueba portada.mjs, y por ella se entra en cada caso.
// 1. ?lang=en abre la portada en inglés: grupos y pestañas con su título inglés y lang="en", portada con lang="en",
//    aviso de versión mínima, cita en inglés con el DOI de la página, y la dirección lleva ~lang=en.
// 2. Cada pestaña de la barra tiene título inglés (ninguna queda en español sin traducir).
// 3. Las preguntas y actividades de la portada en inglés abren las mismas vistas que las españolas, y cada pregunta
//    lleva entre paréntesis el nombre oficial del indicador tal como lo declara su fichero de datos (procedencia.indicador).
// 4. Método en inglés: el resumen #m-en está abierto, sus enlaces llevan a apartados españoles que existen.
// 5. El selector ES/EN: EN→ES quita el sufijo y devuelve los textos españoles, el rótulo de las fuentes del pie incluido; un enlace de la
//    portada en inglés conserva el idioma.
// 6. axe-core (WCAG 2.2 AA) en la portada y en Método en inglés, y sin errores de consola ni peticiones fuera del sitio.
// Uso: node idioma.mjs --dir ../.. [--out idioma.json]
import fs from 'fs';
import path from 'path';
import { createRequire } from 'module';
import { lanza, sirve, escucha, estable, entra } from './comun.mjs';

const require = createRequire(import.meta.url);
const AXE = fs.readFileSync(require.resolve('axe-core/axe.min.js'), 'utf8');
const ETIQUETAS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];
const arg = (n, d) => { const i = process.argv.indexOf('--' + n); return i > 0 ? process.argv[i + 1] : d; };
const DIR = path.resolve(arg('dir', '../..')), OUT = arg('out', null);
const b = await lanza(); const ctx = await b.newContext({ viewport: { width: 1280, height: 900 }, locale: 'es-ES', timezoneId: 'Europe/Madrid', reducedMotion: 'reduce' });
const errores = [], log = []; await sirve(ctx, DIR, log); const p = await ctx.newPage(); escucha(p, errores);
const fallos = [], r = {};
const axe = async nombre => { await p.evaluate(AXE); const v = await p.evaluate(async t => (await axe.run(document, { runOnly: { type: 'tag', values: t } })).violations.map(v => `${v.id}: ${v.help}; ${v.nodes.slice(0, 3).map(n => n.target.join(' ')).join(' | ')}`), ETIQUETAS);
  r['axe_' + nombre] = v.length; for (const x of v) fallos.push(`axe en ${nombre}: ${x}`); };

// portada en español: vistas de referencia
await entra(p);
const vistasES = await p.evaluate(() => [...document.querySelectorAll('#view .rec a[href^="#"]')].map(a => a.getAttribute('href')));
const pestanasES = await p.evaluate(() => [...document.querySelectorAll('#grupos button')].map(x => x.textContent));

// 1. ?lang=en
await entra(p, '?lang=en');
r.portada = await p.evaluate(() => ({
  hash: location.hash, lang: document.querySelector('#view .inicio')?.getAttribute('lang'), h2: document.querySelector('#view h2')?.textContent,
  grupos: [...document.querySelectorAll('#grupos button')].map(x => [x.textContent, x.getAttribute('lang')]),
  tabs: [...document.querySelectorAll('#tabs [role=tab]')].map(x => [x.textContent, x.getAttribute('lang')]),
  aviso: document.getElementById('enav')?.textContent || '', pie: document.getElementById('pie-en')?.textContent || '', fuentes: document.querySelector('#fuentes > summary[lang=en]')?.textContent || '',
  cita: document.querySelector('#view .cita')?.textContent || '', doi: JSON.parse(document.querySelector('script[type="application/ld+json"]').textContent).identifier,
  pulsado: document.querySelector('#idio button[aria-pressed=true]')?.dataset.lang, htmlLang: document.documentElement.lang,
  vistas: [...document.querySelectorAll('#view .rec a[href^="#"]')].map(a => a.getAttribute('href')),
  preguntas: [...document.querySelectorAll('#ini-cur + p + ul a')].map(a => [a.textContent, a.getAttribute('href')])
}));
const P = r.portada;
if (!/~lang=en$/.test(P.hash)) fallos.push(`la dirección no lleva ~lang=en: ${P.hash}`);
if (P.lang !== 'en' || P.h2 !== 'Start here') fallos.push('la portada no sale en inglés o sin lang="en"');
if (P.grupos.some(([, l]) => l !== 'en')) fallos.push('hay grupos sin título inglés');
if (P.grupos.length !== pestanasES.length) fallos.push('no salen los mismos grupos en los dos idiomas');
if (!/Minimal English version/.test(P.aviso)) fallos.push('falta el aviso de versión mínima');
if (!/Seccionado cedido por el Instituto Nacional de Estadística/.test(P.pie)) fallos.push('el pie inglés no conserva la mención del INE');
if (P.fuentes !== 'Sources (click to learn more)') fallos.push('las fuentes del pie no llevan su rótulo inglés');
if (!P.cita.includes(P.doi) || !/\[Data set and web application\]/.test(P.cita)) fallos.push(`cita inglesa incompleta: ${P.cita}`);
if (P.pulsado !== 'en' || P.htmlLang !== 'es') fallos.push('el selector no marca EN o el documento cambió su lang');
if (JSON.stringify(P.vistas) !== JSON.stringify(vistasES)) fallos.push('las vistas de la portada inglesa no son las de la española');
await axe('portada');

// 2. todas las pestañas
r.pestanas = [];
for (const g of await p.evaluate(() => [...document.querySelectorAll('#grupos button')].map(x => x.id))) {
  await p.click('#' + g); await estable(p);
  r.pestanas.push(...await p.evaluate(() => [...document.querySelectorAll('#tabs [role=tab]')].map(x => [x.dataset.k, x.textContent, x.getAttribute('lang')])));
  if (!/~lang=en/.test(await p.evaluate(() => location.hash))) fallos.push(`al cambiar de grupo (${g}) se pierde ~lang=en`);
}
const sinT = r.pestanas.filter(([, , l]) => l !== 'en'); if (sinT.length) fallos.push(`pestañas sin título inglés: ${sinT.map(x => x[0]).join(', ')}`);

// 3. nombres oficiales entre paréntesis
await entra(p, '?lang=en');
r.oficiales = await p.evaluate(async () => { const out = []; for (const a of document.querySelectorAll('#ini-cur + p + ul a')) { const i = a.getAttribute('href').slice(1).split('-')[1]; const f = await get(`datos/${i}.json`).catch(() => null); const n = f?.procedencia?.indicador; out.push([i, n, !!n && a.textContent.includes('(' + n)]) } return out });
for (const [i, n, ok] of r.oficiales) if (!ok) fallos.push(`la pregunta de ${i} no lleva entre paréntesis el nombre oficial «${n}»`);

// 4. Método
await p.click('#view button[data-m="m-en"]'); await estable(p);
r.metodo = await p.evaluate(() => { const s = document.getElementById('m-en'); return { existe: !!s, lang: s?.getAttribute('lang'), abierto: !!s && !document.getElementById('m-en-c')?.hidden, foco: document.activeElement?.closest('#m-en') ? 'm-en' : document.activeElement?.id,
  enlaces: [...(s?.querySelectorAll('a[href^="#m-"]') || [])].map(a => [a.getAttribute('href'), !!document.getElementById(a.getAttribute('href').slice(1))]), nav: !!document.querySelector('.mnav a[href="#m-en"]') } });
if (!r.metodo.existe || r.metodo.lang !== 'en' || !r.metodo.abierto || !r.metodo.nav) fallos.push('el resumen de Método en inglés falta, está plegado o no está en el índice');
for (const [h, ok] of r.metodo.enlaces) if (!ok) fallos.push(`el resumen enlaza ${h}, que no existe`);
await axe('metodo');
// un enlace del resumen abre su apartado español
await p.click('#m-en a[href="#m-secreto"]'); await p.waitForTimeout(300);
r.metodo.salto = await p.evaluate(() => ({ abierto: !document.getElementById('m-secreto-c')?.hidden, hash: location.hash }));
if (!r.metodo.salto.abierto || !/^#metodo-/.test(r.metodo.salto.hash)) fallos.push('el enlace a Secreto estadístico no abre el apartado o cambia la vista');

// 5. selector y enlaces
await entra(p, '?lang=en');
await p.click(`#view .rec a[href="${P.vistas[0]}"]`); await estable(p);
r.enlace = await p.evaluate(() => ({ hash: location.hash, tab: document.querySelector('#tabs [aria-selected=true]')?.textContent }));
if (!/~lang=en/.test(r.enlace.hash)) fallos.push('un enlace de la portada inglesa pierde el idioma');
await p.click('#idio button[data-lang="es"]'); await estable(p);
r.es = await p.evaluate(() => ({ hash: location.hash, search: location.search, tab: document.querySelector('#tabs [aria-selected=true]')?.textContent, lang: document.querySelector('#tabs [aria-selected=true]')?.getAttribute('lang'), aviso: !!document.getElementById('enav'), pie: !!document.getElementById('pie-en'), fuentes: document.querySelector('#fuentes > summary:not([lang])')?.textContent, sum: document.querySelector('#subd summary').textContent }));
if (/lang=en/.test(r.es.hash + r.es.search) || r.es.lang || r.es.aviso || r.es.pie || r.es.fuentes !== 'Fuentes (clic para saber más)' || r.es.sum !== 'Qué contiene y de qué fuentes') fallos.push(`ES no devuelve la página en español: ${JSON.stringify(r.es)}`);
await p.click('#idio button[data-lang="en"]'); await estable(p);
r.en = await p.evaluate(() => ({ hash: location.hash, sum: document.querySelector('#subd summary').textContent }));
if (!/~lang=en$/.test(r.en.hash) || r.en.sum !== 'What it contains and its sources') fallos.push('EN desde el selector no cambia la página');
// la vista enlazada con ~lang=en abre en inglés sin ?lang
await p.goto('http://atlas.test/index.html#' + r.en.hash.slice(1)); await estable(p);
r.solo_sufijo = await p.evaluate(() => document.querySelector('#subd summary').textContent);
if (r.solo_sufijo !== 'What it contains and its sources') fallos.push('el sufijo ~lang=en sin ?lang no abre en inglés');

if (errores.length) fallos.push(...errores);
if (log.length) fallos.push(...log);
r.fallos = fallos;
if (OUT) fs.writeFileSync(OUT, JSON.stringify(r, null, 1));
console.log(`Idioma: ${r.pestanas.length} pestañas con título inglés: ${r.pestanas.length - sinT.length}; preguntas con nombre oficial: ${r.oficiales.filter(x => x[2]).length} de ${r.oficiales.length}; enlaces del resumen de Método: ${r.metodo.enlaces.filter(x => x[1]).length} de ${r.metodo.enlaces.length}; axe portada ${r.axe_portada}, Método ${r.axe_metodo}`);
console.log(fallos.length ? 'FALLOS:\n- ' + fallos.join('\n- ') : 'Sin fallos');
await b.close();
process.exit(fallos.length ? 1 : 0);
