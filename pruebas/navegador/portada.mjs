// Portada de entrada (js/portada.js): lo que se ve al abrir la dirección sin vista (https://atlasalmeria.es/).
// 1. La raíz enseña la portada, conserva su dirección y no deja ver ni enfocar nada del atlas; toda la lámina (título, mapa,
//    leyenda y fuente) es zona de clic del mismo enlace, salvo el selector de idioma.
// 2. Un clic en el mapa lleva a «Empieza aquí» con la provincia y el último año; Atrás devuelve la portada y Adelante, la vista.
// 3. Una dirección con vista, con o sin idioma, abre sin portada y sin pedir su imagen.
// 4. Inglés: ?lang=en, el selector ES/EN y el cambio de idioma dentro del atlas llegan a la portada, y el enlace lo conserva.
// 5. El año, el número de secciones, los cortes y las secciones con valor oculto que dice la portada, en los dos idiomas, son los
//    de la leyenda del atlas, y el mapa se hizo con los valores que hay en datos/. Si falla, los datos han cambiado y hay que
//    ejecutar node herramientas/compartir/genera_imagen.mjs
// 6. Se puede entrar antes de que terminen de cargar los datos.
// 7. En escritorio, tableta y móvil no se sale por la derecha y el botón queda en la primera pantalla (en 320 × 480, el tamaño de
//    un zoom del 400 %, solo lo primero); el mapa es el del tema.
// 8. Impresa con el tema oscuro, la escala de colores sigue siendo la del mapa que se ve.
// 9. axe-core (WCAG 2.2 AA) en los dos idiomas, los dos temas, escritorio y móvil.
// Uso: node portada.mjs --dir ../.. [--out portada.json]
import fs from 'fs';
import path from 'path';
import { createRequire } from 'module';
import { lanza, sirve, escucha, estable, huellaMapa, arg, resumen } from './comun.mjs';

const require = createRequire(import.meta.url);
const AXE = fs.readFileSync(require.resolve('axe-core/axe.min.js'), 'utf8');
const ETIQUETAS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];
const DIR = path.resolve(arg('--dir') || '../..'), OUT = arg('--out'), RAIZ = 'http://atlas.test/index.html';
const fallos = [], r = {}, b = await lanza();
const mal = (c, t) => { if (!c) fallos.push(t); };

// Cada apartado abre su propio contexto, así que van a la vez. Al cerrar, sin errores de consola ni peticiones fuera del sitio.
async function con(nombre, f, o = {}, antes) {
  const ctx = await b.newContext({ viewport: { width: 1366, height: 768 }, locale: 'es-ES', timezoneId: 'Europe/Madrid', reducedMotion: 'reduce', ...o });
  const log = [], errores = [], pedidos = []; await sirve(ctx, DIR, log); if (antes) await antes(ctx);
  const p = await ctx.newPage(); p.setDefaultTimeout(15000); escucha(p, errores); p.on('request', q => pedidos.push(new URL(q.url()).pathname.slice(1)));
  try { await f(p, pedidos); } catch (e) { fallos.push(`${nombre}: ${e.message.split('\n')[0]}`); }
  for (const x of [...errores, ...log]) fallos.push(`${nombre}: ${x}`);
  await ctx.close();
}
const lee = p => p.evaluate(() => { const v = e => !!e && getComputedStyle(e).display !== 'none' && !!e.getClientRects().length, q = s => document.querySelector(s);
  return { url: location.pathname + location.search + location.hash, portada: v(q('#portada')), atlas: ['header.top', '#barra', '#head', '#main', '#foot'].filter(s => v(q(s))),
    unidad: q('#head .big')?.textContent, pestana: q('#tabs [aria-selected=true]')?.dataset.k, foco: document.activeElement?.id || document.activeElement?.localName,
    boton: q('#entrar').innerText.trim(), enlace: q('#entrar').getAttribute('href'), texto: q('#portada').innerText, alt: q('#portada-mapa').alt, imagen: q('#portada-mapa').currentSrc.split('/').pop(),
    pulsado: q('#portada-idio [aria-pressed=true]').dataset.lang, h1: q('header.top h1').innerText }; });
const DESTINO = /^#inicio-rnp-provincia-04-(\d{4})$/, PORTADA = /^portada.*\.webp$/;
let sirveDatos; const pulsado = new Promise(ok => { sirveDatos = ok; });

await Promise.all([
  // 1, 2 y 5
  con('entrada', async p => {
    await p.goto(RAIZ); await estable(p);
    const a = r.raiz = await lee(p), ua = String(await p.evaluate(() => UA));
    mal(a.portada && !a.atlas.length, `la raíz no enseña solo la portada: ${JSON.stringify(a.atlas)}`);
    mal(a.url === '/index.html', `la portada cambia la dirección: ${a.url}`);
    mal(DESTINO.exec(a.enlace)?.[1] === ua, `el enlace no lleva al inicio de la provincia con el último año (${ua}): ${a.enlace}`);
    mal(fs.readFileSync(path.join(DIR, 'index.html'), 'utf8').includes(`id="entrar" href="${a.enlace}"`), 'el enlace escrito en index.html no es el de los datos cargados');
    r.puntos = await p.evaluate(() => { const c = document.querySelector('.lam').getBoundingClientRect(), i = document.getElementById('portada-idio').getBoundingClientRect(), o = { si: 0, no: [] };
      for (let k = 0; k < 24; k++) for (let j = 0; j < 14; j++) { const x = c.left + (k + .5) * c.width / 24, y = c.top + (j + .5) * c.height / 14;
        if (y >= innerHeight || (x >= i.left && x <= i.right && y >= i.top && y <= i.bottom)) continue;
        document.elementFromPoint(x, y)?.closest('#entrar') ? o.si++ : o.no.push([Math.round(x), Math.round(y)]); } return o; });
    mal(r.puntos.si > 300 && !r.puntos.no.length, `hay puntos de la imagen que no llevan al atlas: ${JSON.stringify(r.puntos)}`);
    await p.keyboard.press('Tab'); mal((await lee(p)).foco === 'entrar', 'la primera tabulación no llega al enlace');
    const m = await p.locator('#portada-mapa').boundingBox();
    await p.mouse.click(m.x + m.width / 2, m.y + m.height / 2); await estable(p);
    const e = r.entrar = await lee(p);
    mal(!e.portada && e.atlas.length === 5 && e.url.endsWith(a.enlace) && e.unidad === 'Provincia de Almería' && e.pestana === 'inicio', `el clic en el mapa no abre el inicio de la provincia: ${JSON.stringify([e.url, e.unidad, e.pestana, e.atlas])}`);
    mal(e.foco === 'h1', `al entrar, el foco no pasa al título del atlas: ${e.foco}`);
    // otra vista con el selector, atrás, cambio de tema en la portada y adelante: la vista vuelve, pintada con el tema nuevo
    await p.goto(`${RAIZ}#renta-rnp-seccion-0401306021-${ua}`); const claro = (await estable(p)).foto; r.leyenda = claro.leyenda;
    await p.goBack(); await p.goBack(); await p.waitForFunction(() => enPortada());
    const v = r.atras = await lee(p); mal(v.portada && !v.atlas.length && v.url === '/index.html' && v.foco === 'entrar', `Atrás no devuelve la portada: ${JSON.stringify([v.url, v.atlas, v.foco])}`);
    await p.emulateMedia({ colorScheme: 'dark' }); await p.goForward(); await p.goForward(); const oscuro = (await estable(p)).foto;
    mal(oscuro.extra.hash === claro.extra.hash && oscuro.leyenda.suma === claro.leyenda.suma && oscuro.leyenda.dibujadas === claro.leyenda.dibujadas && oscuro.leyenda.html !== claro.leyenda.html, 'Adelante no devuelve la vista pintada con el tema elegido en la portada');
    // cifras de la portada frente a la leyenda del atlas, y mapa frente a los valores de datos/
    const antes = fallos.length;
    const f = claro.leyenda.filas, n = s => +s.replace(/\D/g, ''), cortes = f.map(x => /^([\d.]+) € a /.exec(x)?.[1]).filter(Boolean), oc = f.find(x => /^Oculto/.test(x));
    r.cifras = { ua, dibujadas: claro.leyenda.dibujadas, suma: claro.leyenda.suma, cortes, ocultas: oc ? n(oc.split('\n').pop()) : 0 };
    const t = a.texto.replace(/\s+/g, ' ');
    mal(t.includes(`en ${ua}, ${claro.leyenda.dibujadas} secciones censales`), `la portada no dice «en ${ua}, ${claro.leyenda.dibujadas} secciones censales»`);
    mal(cortes.length === 4 && t.includes(cortes.join(' ') + ' €'), `los cortes de la portada no son los de la leyenda (${cortes.join(' · ')})`);
    mal(r.cifras.ocultas === 1 && /una sección con el valor oculto/.test(t), `la leyenda cuenta ${r.cifras.ocultas} ocultas y la portada dice «una sección»`);
    mal(a.alt.includes(` en ${ua},`), `el texto alternativo no es de ${ua}: ${a.alt}`);
    mal(/tabla 30842/.test(t) && /Seccionado cedido por el Instituto Nacional de Estadística/.test(t), 'falta la tabla o la mención del INE');
    const [en, altEn] = await p.evaluate(() => [[...document.querySelectorAll('#portada .ten')].map(x => x.textContent).join(' ').replace(/\s+/g, ' '), document.getElementById('portada-mapa').dataset.en]);
    const cen = cortes.map(c => c.replace(/\./g, ',')); cen[3] = '€' + cen[3];
    mal(en.includes(`in ${ua}, ${claro.leyenda.dibujadas} census tracts`) && en.includes(cen.join(' ')) && altEn.includes(` in ${ua},`), 'las cifras de la portada inglesa no son las de la leyenda');
    r.cifras.valores = huellaMapa(DIR, ua); mal(await p.getAttribute('#portada-mapa', 'data-valores') === r.cifras.valores, 'el mapa de la portada no se hizo con los valores que hay ahora en datos/rnp.json');
    if (fallos.length > antes) fallos.push('la portada se rehace con: node herramientas/compartir/genera_imagen.mjs');
  }),
  // 3
  con('enlaces directos', async (p, pedidos) => {
    r.directos = [];
    for (const h of ['#renta-rnp-seccion-0401306021-2024', '#desig-gini-municipio-04902-2024~lang=en', '?lang=en#ficha-rnp-municipio-04013-2024', '#ficha-rnp-seccion-0499999999-2024']) {
      await p.goto('about:blank'); pedidos.length = 0; await p.goto(RAIZ + h); await estable(p);
      const e = await lee(p), im = pedidos.filter(x => PORTADA.test(x)); r.directos.push([h, e.url, e.unidad, im.length]);
      mal(!e.portada && e.atlas.length === 5, `${h} pasa por la portada`); mal(!im.length, `${h} pide la imagen de la portada`);
      if (!/99999/.test(h)) mal(e.url.includes(h.replace('?lang=en', '')), `${h} no conserva su vista: ${e.url}`);
    }
  }),
  // 4
  con('inglés', async p => {
    await p.goto(RAIZ + '?lang=en'); await estable(p); const a = r.en = await lee(p);
    mal(a.portada && a.boton === 'Enter the atlas' && a.pulsado === 'en' && /~lang=en$/.test(a.enlace) && /^Map of/.test(a.alt), `?lang=en no abre la portada en inglés: ${JSON.stringify([a.boton, a.pulsado, a.enlace, a.alt])}`);
    mal(!/Estadísticas|Entrar/.test(a.texto) && /Seccionado cedido por el Instituto Nacional de Estadística/.test(a.texto), 'la portada inglesa mezcla idiomas o pierde la mención del INE');
    await p.click('#entrar'); await estable(p); const e = await lee(p);
    mal(/#inicio-rnp-provincia-04-\d{4}~lang=en$/.test(e.url) && /Interactive statistics/.test(e.h1), `desde la portada inglesa no se entra en inglés: ${e.url}`);
    await p.click('#idio [data-lang=es]'); await estable(p); await p.goBack(); await p.waitForFunction(() => enPortada()); const v = await lee(p);
    mal(v.boton === 'Entrar en el atlas' && v.pulsado === 'es' && DESTINO.test(v.enlace) && !/lang/.test(v.url), `el español elegido dentro no llega a la portada: ${JSON.stringify([v.boton, v.pulsado, v.enlace, v.url])}`);
    await p.click('#portada-idio [data-lang=en]'); const s = await lee(p);
    mal(s.portada && s.boton === 'Enter the atlas' && /\?lang=en$/.test(s.url), `el selector de la portada no cambia el idioma: ${JSON.stringify([s.boton, s.url])}`);
    await p.reload(); await estable(p); mal((await lee(p)).boton === 'Enter the atlas', 'al recargar se pierde el idioma elegido en la portada');
  }),
  // 6: los datos no se sirven hasta que se ha pulsado. Con una espera fija de dos segundos, el resultado dependía de la carga de la
  // máquina: con las 19 páginas de esta prueba abiertas a la vez, el clic podía llegar después que los datos
  con('entrada temprana', async p => {
    await p.goto(RAIZ, { waitUntil: 'commit' }); await p.waitForFunction(() => typeof PORTADA !== 'undefined');
    await p.click('#entrar'); await p.waitForFunction(() => !enPortada()); const a = await p.evaluate(() => [!!M, document.getElementById('status').innerText]);
    mal(!a[0] && /^Cargando/.test(a[1]), `antes de cargar, el clic no enseña el atlas cargando: ${JSON.stringify(a)}`); sirveDatos();
    await p.waitForFunction(() => document.querySelector('#head .big'), null, { timeout: 30000 }); await estable(p); const e = r.temprana = await lee(p);
    mal(DESTINO.test(e.url.replace('/index.html', '')) && e.unidad === 'Provincia de Almería' && e.pestana === 'inicio', `tras cargar no queda el inicio de la provincia: ${JSON.stringify([e.url, e.unidad, e.pestana])}`);
  }, {}, async ctx => ctx.route('**/datos/unidades.json', async q => { await pulsado; await q.fallback(); })),
  // 7: ventanas habituales; los altos son los que deja libres el navegador
  ...[[1920, 950], [1366, 650], [1280, 900], [1024, 700], [960, 900], [768, 950], [720, 800], [844, 340], [667, 331], [414, 720], [390, 664], [375, 553], [320, 480]].map(([width, height], k) => con(`${width} × ${height}`, async p => {
    for (const q of ['', '?lang=en']) {
      await p.goto(RAIZ + q); await p.waitForFunction(() => document.getElementById('portada-mapa').complete && document.fonts.status === 'loaded');
      const m = await p.evaluate(() => { const c = s => document.querySelector(s).getBoundingClientRect(), i = document.getElementById('portada-mapa'), t = [...document.querySelectorAll('#portada :is(h1,p,b,a,button,strong)')].filter(e => e.getClientRects().length && !e.closest('.sr'));
        return { sale: document.documentElement.scrollWidth - document.documentElement.clientWidth, boton: Math.round(c('#entrar').bottom), alto: innerHeight, mapa: Math.round(Math.min(c('#portada-mapa').width, c('#portada-mapa').height)), natural: i.naturalWidth, src: i.currentSrc.split('/').pop(), letra: Math.min(...t.map(e => parseFloat(getComputedStyle(e).fontSize))),
          corta: t.filter(e => e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).display !== 'inline').map(e => e.className || e.localName) }; });
      (r.ventanas ||= {})[`${width}x${height}${q}`] = m; const n = `${width} × ${height}${q}`;
      mal(m.sale <= 0, `${n}: la portada se sale ${m.sale} px por la derecha`); mal(m.boton <= m.alto || width === 320, `${n}: el botón acaba en ${m.boton} px y la ventana mide ${m.alto}`);
      mal(m.natural > 0 && m.src === (k % 2 ? 'portada-oscura.webp' : 'portada.webp'), `${n}: mapa ${m.src}, ${m.natural} px`); mal(m.mapa >= 190, `${n}: el mapa mide ${m.mapa} px`);
      mal(m.letra >= 14, `${n}: hay letra de ${m.letra} px`); mal(!m.corta.length, `${n}: texto cortado en ${m.corta.join(', ')}`);
    }
  }, { viewport: { width, height }, colorScheme: k % 2 ? 'dark' : 'light' })),
  // 7: el tema que fija el visor de Claude (data-theme) manda sobre el del sistema
  con('data-theme', async p => {
    await p.goto(RAIZ); const im = async t => { await p.evaluate(t => { if (t) document.documentElement.dataset.theme = t; else delete document.documentElement.dataset.theme; }, t); await p.waitForTimeout(300); return p.evaluate(() => [document.getElementById('portada-mapa').currentSrc.split('/').pop(), getComputedStyle(document.body).backgroundColor]); };
    r.tema = [await im('dark'), await im('light'), await im(null)];
    mal(r.tema[0][0] === 'portada-oscura.webp' && r.tema[1][0] === 'portada.webp' && r.tema[2][0] === 'portada.webp' && r.tema[0][1] !== r.tema[1][1], `data-theme no cambia el mapa y el fondo a la vez: ${JSON.stringify(r.tema)}`);
  }),
  // 8: al imprimir, el navegador pasa los colores al tema claro (aquí, color-scheme), pero no cambia el mapa ya cargado
  con('impresa', async p => {
    await p.goto(RAIZ); await p.waitForFunction(() => document.getElementById('portada-mapa').complete);
    const escala = () => p.evaluate(() => [...document.querySelectorAll('#portada .pesc i')].map(e => getComputedStyle(e).backgroundColor).join(' ')), pantalla = await escala();
    await p.emulateMedia({ media: 'print' }); const papel = await p.evaluate(() => { document.documentElement.style.colorScheme = 'light'; return document.getElementById('portada-mapa').currentSrc.split('/').pop(); });
    r.impresa = [papel, await escala()]; mal(papel === 'portada-oscura.webp' && r.impresa[1] === pantalla, `impresa con el tema oscuro, la escala no es la del mapa: ${JSON.stringify([...r.impresa, pantalla])}`);
  }, { colorScheme: 'dark' }),
  // 9
  ...['', '?lang=en'].flatMap(q => ['light', 'dark'].flatMap(colorScheme => [{ width: 1366, height: 768 }, { width: 390, height: 664 }].map(viewport => con(`axe ${colorScheme} ${viewport.width}${q}`, async p => {
    await p.goto(RAIZ + q); await p.waitForFunction(() => document.getElementById('portada-mapa').complete); await p.evaluate(AXE);
    const v = await p.evaluate(async t => (await axe.run(document, { runOnly: { type: 'tag', values: t } })).violations.map(v => `${v.id}: ${v.help}; ${v.nodes.slice(0, 3).map(n => n.target.join(' ')).join(' | ')}`), ETIQUETAS);
    r.axe = (r.axe || 0) + 1; for (const x of v) fallos.push(`axe, ${colorScheme}, ${viewport.width} px${q}: ${x}`);
  }, { viewport, colorScheme })))),
]);
await b.close();
r.fallos = fallos;
if (OUT) fs.writeFileSync(OUT, JSON.stringify(r, null, 1));
const txt = `Portada: ${r.puntos?.si ?? 0} puntos de la imagen llevan al inicio de la provincia (${r.puntos?.no.length ?? '?'} no); enlaces directos sin portada: ${r.directos?.length ?? 0}; ventanas: ${Object.keys(r.ventanas || {}).length}; ` +
  `cifras: ${r.cifras ? `${r.cifras.ua}, ${r.cifras.dibujadas} secciones, cortes ${r.cifras.cortes.join(' · ')}, ${r.cifras.ocultas} oculta` : 'sin leer'}; pasadas de axe: ${r.axe || 0}\n` + (fallos.length ? 'FALLOS:\n- ' + fallos.join('\n- ') : 'Sin fallos');
console.log(txt); resumen('### Portada de entrada\n\n```\n' + txt + '\n```');
process.exit(fallos.length ? 1 : 0);
