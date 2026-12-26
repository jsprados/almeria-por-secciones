// Direcciones por unidad (https://atlasalmeria.es/?u=<código>): lo que puede guardar un buscador, que no distingue lo que va detrás de #.
// 1. sitemap.xml trae la portada y una dirección por unidad de los niveles que se ofrecen, en los dos idiomas, cada una con sus tres
//    alternativas (es, en, x-default), y ninguna más; los códigos son los de datos/unidades.json.
// 2. Para una unidad de cada nivel, en español y en inglés: ?u= abre la Ficha de esa unidad sin portada, el título y la descripción
//    nombran la unidad, y la canónica, og:url y las alternativas de la página son las del mapa del sitio.
// 3. Al pasar a otra unidad desaparece ?u= y la canónica vuelve a la portada; con la misma unidad en otra pestaña se queda.
// 4. Un código que no existe abre la Ficha de la provincia con aviso, quita ?u= y no declara una canónica falsa.
// Uso: node unidades_u.mjs --dir ../.. [--out unidades_u.json]
import fs from 'fs';
import path from 'path';
import { lanza, sirve, escucha, estable, arg, resumen } from './comun.mjs';

const DIR = path.resolve(arg('--dir') || '../..'), OUT = arg('--out'), WEB = 'https://atlasalmeria.es/';
const NIVELES = ['provincia', 'comarca', 'municipio', 'distrito', 'seccion', 'barrio', 'eracis'];
const fallos = [], r = { niveles: {} }, mal = (c, t) => { if (!c) fallos.push(t); };
const U = JSON.parse(fs.readFileSync(path.join(DIR, 'datos/unidades.json'), 'utf8')).unidades;
const dir = (u, en) => WEB + (u ? `?u=${u}${en ? '&lang=en' : ''}` : en ? '?lang=en' : '');

// 1. el mapa del sitio, leído como texto: <loc> y sus alternativas
const xml = fs.readFileSync(path.join(DIR, 'sitemap.xml'), 'utf8').replaceAll('&amp;', '&'), mapa = new Map();
for (const m of xml.matchAll(/<url>\s*<loc>([^<]+)<\/loc>([\s\S]*?)<\/url>/g)) {
  if (mapa.has(m[1])) fallos.push(`sitemap.xml repite ${m[1]}`);
  mapa.set(m[1], [...m[2].matchAll(/hreflang="([^"]+)" href="([^"]+)"/g)].map(a => `${a[1]} ${a[2]}`).sort());
}
const esperadas = new Set(['', ...Object.keys(U).filter(c => NIVELES.includes(U[c].l))].flatMap(u => [dir(u, false), dir(u, true)]));
const sobran = [...mapa.keys()].filter(u => !esperadas.has(u)), faltan = [...esperadas].filter(u => !mapa.has(u));
mal(!sobran.length && !faltan.length, `sitemap.xml no es el de datos/unidades.json: sobran ${sobran.slice(0, 3).join(', ') || 'ninguna'}; faltan ${faltan.slice(0, 3).join(', ') || 'ninguna'} (python3 herramientas/sitemap/genera_sitemap.py)`);
for (const [loc, alt] of mapa) { const u = new URL(loc).searchParams.get('u') || '';
  mal(alt.join() === [`en ${dir(u, true)}`, `es ${dir(u, false)}`, `x-default ${dir(u, false)}`].join(), `sitemap.xml: ${loc} lleva las alternativas [${alt.join(', ')}]`); }
r.sitemap = { direcciones: mapa.size, unidades: (mapa.size - 2) / 2 };

const b = await lanza();
async function con(nombre, q, f) {
  const ctx = await b.newContext({ viewport: { width: 1280, height: 900 }, locale: 'es-ES', timezoneId: 'Europe/Madrid', reducedMotion: 'reduce' });
  const log = [], errores = []; await sirve(ctx, DIR, log);
  const p = await ctx.newPage(); p.setDefaultTimeout(20000); escucha(p, errores);
  try { await p.goto('http://atlas.test/index.html' + q); await estable(p); await f(p); } catch (e) { fallos.push(`${nombre}: ${e.message.split('\n')[0]}`); }
  for (const x of [...errores, ...log]) fallos.push(`${nombre}: ${x}`);
  await ctx.close();
}
const lee = p => p.evaluate(() => ({ url: location.search + location.hash, portada: document.documentElement.classList.contains('en-portada'), b: S.b, c: S.c,
  titulo: document.title, desc: document.querySelector('meta[name=description]').content, canon: [...document.querySelectorAll('link[rel=canonical]')].map(l => l.href).join(' '),
  og: document.querySelector('meta[property="og:url"]').content, alt: [...document.querySelectorAll('link[rel=alternate][hreflang]')].map(l => `${l.hreflang} ${l.href}`).sort(),
  aviso: $('wl').textContent.trim(), nombre: nm(S.c) }));

// 2 y 3: una unidad de cada nivel (la primera por código), en los dos idiomas
const prueba = [];
for (const nivel of NIVELES) { const u = Object.keys(U).filter(c => U[c].l === nivel).sort()[0];
  for (const en of [false, true]) prueba.push(con(`?u=${u}${en ? ' en' : ''}`, `?u=${u}${en ? '&lang=en' : ''}`, async p => {
    const a = await lee(p), d = dir(u, en), k = `${nivel}${en ? ' en' : ''}`; r.niveles[k] = a;
    mal(!a.portada && a.b === 'ficha' && a.c === u && !a.aviso, `${k}: ?u=${u} no abre su Ficha sin aviso (${a.b}, ${a.c}, «${a.aviso}», portada ${a.portada})`);
    mal(a.url.startsWith(`?u=${u}`) && new RegExp(`^#ficha-[^-]+-${nivel}-${u}-`).test(a.url.slice(a.url.indexOf('#'))), `${k}: la dirección queda ${a.url}`);
    mal(a.titulo.includes(a.nombre) && a.desc.startsWith(a.nombre + ':') && (en ? /profile/ : /ficha de ATLAS/).test(a.desc), `${k}: título «${a.titulo}» o descripción «${a.desc}» sin la unidad`);
    mal(a.canon === d && a.og === d, `${k}: canónica ${a.canon} y og:url ${a.og}, no ${d}`);
    mal(a.alt.join() === (mapa.get(d) || []).join(), `${k}: la página declara [${a.alt.join(', ')}] y el mapa del sitio [${(mapa.get(d) || []).join(', ')}]`);
    if (nivel !== 'municipio' || en) return;
    // 3. otra pestaña de la misma unidad: se queda ?u=; otra unidad: se va y la canónica vuelve a la portada
    await p.evaluate(() => { location.hash = `#renta-rnp-${S.l}-${S.c}-${UA}`; }); await estable(p); const m = await lee(p);
    mal(m.b === 'renta' && m.url.startsWith(`?u=${u}#renta-`) && m.canon === d, `misma unidad en Renta: ${m.url}, canónica ${m.canon}`);
    const otra = Object.keys(U).filter(c => U[c].l === 'municipio').sort()[1];
    await p.evaluate(o => { location.hash = `#ficha-pob-municipio-${o}-${UA}`; }, otra); await estable(p); const o = r.otra = await lee(p);
    mal(o.c === otra && !o.url.includes('u=') && o.canon === WEB && o.og === WEB && o.alt.join() === (mapa.get(WEB) || []).join() && o.desc.startsWith('Atlas estadístico'), `al pasar a ${otra}: ${o.url}, canónica ${o.canon}, og:url ${o.og}, descripción «${o.desc.slice(0, 40)}…»`);
  }));
}
// 4. código que no existe
prueba.push(con('?u=ZZ99', '?u=ZZ99', async p => {
  const a = r.inexistente = await lee(p);
  mal(!a.portada && a.b === 'ficha' && a.c === '04' && /«ZZ99»/.test(a.aviso), `?u=ZZ99: ${a.b}, ${a.c}, aviso «${a.aviso}»`);
  mal(!a.url.includes('u=') && a.canon === WEB, `?u=ZZ99 deja ${a.url} y la canónica ${a.canon}`);
}));
await Promise.all(prueba);
await b.close();
r.fallos = fallos;
if (OUT) fs.writeFileSync(OUT, JSON.stringify(r, null, 1));
const txt = `Direcciones por unidad: sitemap.xml con ${r.sitemap.direcciones} direcciones (${r.sitemap.unidades} unidades en dos idiomas); ` +
  `${Object.keys(r.niveles).length} aperturas con ?u=\n` + (fallos.length ? 'FALLOS:\n- ' + fallos.join('\n- ') : 'Sin fallos.');
console.log(txt); resumen('### Direcciones por unidad\n\n```\n' + txt + '\n```');
process.exit(fallos.length ? 1 : 0);
