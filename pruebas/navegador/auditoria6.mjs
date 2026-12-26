// Pruebas de los arreglos de la Auditoría 6 (25-12-2026). Cada una lleva el identificador del hallazgo que vigila, falla con la
// versión 1.5.1 y pasa con el arreglo. H11-DIR pasa también con la 1.5.1: vigila que un arreglo no estropee lo que ya iba bien.
// Uso: node auditoria6.mjs --dir ../.. [--solo H02,H03] [--out auditoria6.json]
import fs from 'fs';
import path from 'path';
import { createRequire } from 'module';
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

// ---------- H03: el tabulador sale del mapa y el contenido se alcanza sin recorrer la cabecera
PRUEBAS.H03 = { t: 'El tabulador sale del mapa y hay un enlace para saltar al contenido', f: async () => {
  const r = {}, TOPE = 40;
  for (const v of ['#renta-rnp-seccion-0401301001-2024', '#vulner-r60-municipio-04013-2024']) {
    r[v] = await con(v, async p => {
      await p.waitForFunction(() => document.querySelectorAll('#map path.leaflet-interactive').length > 50);
      await p.locator('#map').scrollIntoViewIfNeeded(); const q = await p.locator('#map').boundingBox(); await p.mouse.move(q.x + q.width / 2, q.y + q.height / 2, { steps: 4 });
      await p.waitForSelector('#map .leaflet-tooltip', { timeout: 5000 }).catch(() => { throw new Error(`${v}: el rótulo ya no sale al pasar el ratón`); }); // el arreglo no quita el rótulo
      await p.focus('#map'); let n = 0; do { await p.keyboard.press('Tab'); n++; } while (n < TOPE && await p.evaluate(() => !!document.activeElement.closest('#map')));
      return n;
    });
    debe(r[v] < 10, `${v}: tras ${r[v]} pulsaciones el tabulador sigue dentro del mapa`);
  }
  for (const [v, texto] of [['#renta-rnp-seccion-0401301001-2024', 'Saltar al contenido'], ['#renta-rnp-seccion-0401301001-2024~lang=en', 'Skip to content']]) {
    r['saltar' + (v.endsWith('en') ? ' (en)' : '')] = await con(v, async p => {
      const h0 = await p.evaluate(() => location.hash); await p.evaluate(() => { document.activeElement.blur(); scrollTo(0, 0); }); await p.keyboard.press('Tab');
      const a = await p.evaluate(() => { const e = document.activeElement, q = e.getBoundingClientRect(); return { t: e.innerText.trim(), ancho: q.width, alto: q.height, x: q.left, y: q.top }; });
      debe(a.t === texto, `la primera parada del tabulador es «${a.t.slice(0, 40)}», no «${texto}»`);
      debe(a.ancho > 100 && a.alto >= 24 && a.x >= 0 && a.y >= 0, `el enlace no se ve con el foco: ${JSON.stringify(a)}`);
      await p.keyboard.press('Enter');
      const b = await p.evaluate(() => { const B = document.getElementById('barra'); return { foco: document.activeElement.id, hash: location.hash, y: Math.round(document.getElementById('main').getBoundingClientRect().top), barra: getComputedStyle(B).position === 'sticky' ? Math.round(B.getBoundingClientRect().bottom) : 0 }; });
      debe(b.foco === 'main' && b.hash === h0, `el foco va a «${b.foco}» y la dirección pasa de ${h0} a ${b.hash}`);
      debe(b.y >= b.barra - 1 && b.y < 500, `el contenido queda en ${b.y} px, con la barra hasta ${b.barra} px`);
      await p.keyboard.press('Tab'); debe(await p.evaluate(() => !!document.activeElement.closest('main')), 'la siguiente parada no está en el contenido');
      return b;
    });
  }
  return r;
} };

// ---------- H08: cada vista tiene su título de pestaña, y la portada conserva el suyo
PRUEBAS.H08 = { t: 'El título de la pestaña dice el indicador, el periodo y la unidad de la vista', f: async () => {
  const base = 'ATLAS ALMERÍA: Estadísticas interactivas por sección censal', r = {}, tit = p => p.evaluate(() => document.title);
  const casos = { '': base, '?lang=en': 'ATLAS ALMERÍA: Interactive statistics by census tract', '#renta-rnp-seccion-0401301001-2024': 'Renta neta media por persona, 2024 · Almería 01-001 · ATLAS ALMERÍA',
    '#elec-efue-municipio-04013-g20230723': 'Fuerza más votada, Generales 2023 · Almería · ATLAS ALMERÍA', '#ficha-rnp-municipio-04902-2024': 'Ficha · El Ejido · ATLAS ALMERÍA', '#metodo-rnp-provincia-04-2024': 'Método · ATLAS ALMERÍA', '#metodo-rnp-provincia-04-2024~lang=en': 'Method · ATLAS ALMERÍA' };
  await Promise.all(Object.entries(casos).map(async ([v, t]) => { r[v || '(portada)'] = await con(v, tit); debe(r[v || '(portada)'] === t, `«${v || 'portada'}» se titula «${r[v || '(portada)']}», no «${t}»`); }));
  // el título sigue a la vista: de la portada al atlas, cambio de unidad, y de vuelta a la portada
  r.recorrido = await con('', async p => { const o = [await tit(p)]; await p.click('#entrar'); await p.waitForFunction(b => document.title !== b, base); o.push(await tit(p));
    await p.evaluate(() => { location.hash = '#renta-rnp-municipio-04079-2024'; }); await p.waitForFunction(() => document.title.includes('Roquetas')); o.push(await tit(p));
    debe(await p.evaluate(() => document.querySelector('meta[property="og:title"]').content === document.title), 'og:title no sigue al título');
    await p.evaluate(() => { location.hash = ''; }); await p.waitForFunction(b => document.title === b, base); o.push(await tit(p)); return o; });
  return r;
} };

// ---------- H11: un enlace que pide algo que no existe lo dice, en vez de abrir otra vista en silencio
PRUEBAS.H11 = { t: 'Un enlace a una unidad, un indicador o un bloque que no existe da un aviso', f: async () => {
  const wl = p => p.evaluate(() => document.getElementById('wl').textContent), r = {};
  const malos = { '#renta-rnp-seccion-0401302003-2024': 'la unidad «0401302003»', '#renta-noexiste-municipio-04013-2024': 'el indicador «noexiste»', '#vivtur-vtp-municipio-04013-2024': 'el bloque «vivtur»', '#hola': '«#hola»' };
  const buenos = ['#renta-rnp-seccion-0401301001-2024', '#fuentes-rnp-provincia-04-2024']; // la segunda lleva el nombre antiguo de un bloque, que sigue valiendo
  await Promise.all([...Object.entries(malos).map(async ([v, t]) => { r[v] = await con(v, wl); debe(r[v].includes(t) && r[v].includes('Se muestra la Ficha de la provincia'), `${v}: el aviso es «${r[v]}»`); }),
    ...buenos.map(async v => { r[v] = await con(v, wl); debe(r[v] === '', `${v}: sale un aviso que no toca, «${r[v]}»`); })]);
  r.dentro = await con(buenos[0], async p => { await p.evaluate(() => { location.hash = '#renta-rnp-municipio-99999-2024'; }); await p.waitForFunction(() => document.getElementById('wl').textContent); return [await wl(p), await p.evaluate(() => location.hash)]; });
  debe(r.dentro[0].includes('la unidad «99999»') && r.dentro[0].includes('última vista') && r.dentro[1] === buenos[0], `dentro del atlas: ${r.dentro.join(' | ')}`);
  return r;
} };

// ---------- H11, dirección: tras tocar un control que la cambia, la dirección sigue a la vista, y una dirección abierta después manda.
// La 1.5.1 cumplía; la primera versión del arreglo H11 dejaba de escribirla al cambiar los tramos o la comparación y ninguna prueba lo vio.
PRUEBAS['H11-DIR'] = { t: 'La dirección sigue a la vista tras cambiar los tramos, la comparación, el ranking o el idioma, y otra dirección los quita', f: async () => {
  const V = '#renta-rnp-seccion-0401301001-2024', r = {}, CORTES = '12000; 15000,5; 19000';
  const CAMBIOS = [
    ['método de los tramos', '~t=n5', p => p.selectOption('#trm', 'n')], ['número de clases', '~t=n4', async p => { await p.selectOption('#trm', 'n'); await p.waitForSelector('#trk'); await p.selectOption('#trk', '4'); }],
    ['cortes a mano', '~t=m:12000,15000.5,19000', async p => { await p.selectOption('#trm', 'm'); await p.fill('#trc', CORTES); await p.click('#tra'); }], ['comparación', '~v=04902', async p => { await p.fill('#cmpq', '04902'); await p.click('#cmpa'); }],
    ['ámbito del ranking', '~r=municipio.0', p => p.click('#amb button[data-k="municipio"]')], ['mínimo del ranking', '~r=provincia.1000', p => p.selectOption('#rkf', '1000')], ['idioma', '~lang=en', p => p.click('#idio button[data-lang="en"]')]];
  const lee = p => p.evaluate(() => [location.hash, '#' + H(), document.title]), es = (p, f, a) => p.waitForFunction(f, a, { timeout: 4000 }).catch(() => {});
  const caso = async ([n, suf, hace]) => { r[n] = await con(V, async p => {
    await p.evaluate(() => { for (const d of document.querySelectorAll('#view details')) d.open = true; }); await hace(p); await es(p, x => decodeURIComponent(location.hash).endsWith(x), suf); const [a] = await lee(p);
    debe(decodeURIComponent(a) === V + suf, `${n}: la dirección es «${a}» y falta «${suf}»`);
    await estable(p); await p.evaluate(() => [...document.querySelectorAll('#rk li button')].find(b => b.textContent && !b.closest('li.yo,li.sel') && !/0401301001/.test(b.outerHTML)).click()); await es(p, () => S.c !== '0401301001' && location.hash === '#' + H()); const [b, vista] = await lee(p);
    debe(b === vista && !b.includes('0401301001'), `${n} y luego otra unidad: la dirección es «${b}» y la vista, «${vista}»`);
    await p.evaluate(v => { location.hash = v; }, V); await es(p, () => S.c === '0401301001'); await estable(p); const [c, d] = await lee(p), quiere = V + (suf.startsWith('~lang') ? suf : ''); // el idioma es de la página, no de la vista
    debe(c === quiere && d === quiere, `${n} y luego la dirección de antes: la dirección es «${c}» y la vista, «${d}»`); return b; }); };
  for (let i = 0; i < CAMBIOS.length; i += 3) await Promise.all(CAMBIOS.slice(i, i + 3).map(caso));
  return r;
} };

// ---------- H07: al abrir una vista, lo que ya se ve no se mueve
// Suma de saltos (CLS) con la definición de web.dev: la peor ventana de hasta 5 s con menos de 1 s entre saltos; hasta 0,1 es «bueno».
// Los módulos llegan de uno en uno, con 30 ms de espera, para que se pinten todos los pasos intermedios.
PRUEBAS.H07 = { t: 'La página no salta al abrir una vista (CLS de 0,1 como mucho)', f: async () => {
  const r = {}, V = ['#ficha-rnp-provincia-04-2024', '#renta-rnp-seccion-0401301001-2024', '#desig-gini-municipio-04902-2024', '#metodo-rnp-provincia-04-2024'], casos = [1280, 768, 360].flatMap(w => V.map(v => [w, v])); let i = 0;
  const antes = async ctx => { await ctx.route('**/js/*.js', async x => { await new Promise(s => setTimeout(s, 30)); await x.fallback(); });
    await ctx.addInitScript(() => { window.__saltos = []; new PerformanceObserver(l => { for (const e of l.getEntries()) if (!e.hadRecentInput) window.__saltos.push([e.startTime, e.value, (e.sources || []).map(s => s.node?.id || s.node?.className || s.node?.nodeName).join(' ')]); }).observe({ type: 'layout-shift', buffered: true }); }); };
  await Promise.all([0, 1, 2].map(async () => { while (i < casos.length) { const [w, v] = casos[i++];
    const L = await con(v, async p => { await p.waitForTimeout(400); return p.evaluate(() => window.__saltos); }, { ancho: w, alto: w < 700 ? 780 : 800, antes, ...(w < 700 ? { isMobile: true, hasTouch: true } : {}) });
    let peor = 0, suma = 0, ini = 0, ult = -1e9; for (const [t, x] of L) { if (t - ult < 1000 && t - ini < 5000) suma += x; else { suma = x; ini = t; } ult = t; peor = Math.max(peor, suma); }
    r[`${w} ${v}`] = { cls: Math.round(peor * 1e4) / 1e4, mayor: L.sort((a, b) => b[1] - a[1])[0]?.[2] || '' }; } }));
  const mal = Object.entries(r).filter(([, x]) => x.cls > .1); debe(!mal.length, `${mal.length} de ${casos.length} vistas saltan; la peor, ${mal.sort((a, b) => b[1].cls - a[1].cls).slice(0, 1).map(([k, x]) => `${k}, con ${String(x.cls).replace('.', ',')} (${x.mayor})`)}`);
  return r;
} };

// ---------- H12: un recuento de origen con más votantes que electores se dice en la vista
PRUEBAS.H12 = { t: 'La vista avisa si la fuente da más votantes que electores', f: async () => {
  const av = p => p.evaluate(() => document.getElementById('av1').textContent), r = {}, cifras = ['679', '678', 'Almería 04-006'];
  const con_ = ['#elec-epar-seccion-0401304006-s20160626', '#elec-eabs-seccion-0401301001-s20160626', '#elec-ecen-seccion-0401304006-s20160626'];
  const sin_ = ['#elec-epar-seccion-0401304006-g20160626', '#elec-epar-municipio-04013-s20160626', '#elec-eblc-seccion-0401304006-s20160626'];
  await Promise.all([...con_, ...sin_].map(async v => { r[v] = await con(v, av); }));
  for (const v of con_) debe(cifras.every(x => r[v].includes(x)), `${v}: el aviso es «${r[v]}»`);
  for (const v of sin_) debe(!r[v].includes('más votantes'), `${v}: sale un aviso que no toca, «${r[v]}»`);
  return r;
} };

// ---------- H10: el nombre accesible de cada control contiene lo que se lee en él (WCAG 2.5.3)
PRUEBAS.H10 = { t: 'El nombre accesible de los botones contiene su texto visible', f: async () => {
  const AXE = fs.readFileSync(createRequire(import.meta.url).resolve('axe-core/axe.min.js'), 'utf8'), r = {}, movil = { ancho: 360, alto: 780, isMobile: true, hasTouch: true };
  // la regla de axe es experimental: solo corre si se pide por su nombre
  const axe = async p => { await p.evaluate(AXE); return p.evaluate(async () => (await window.axe.run(document, { runOnly: { type: 'rule', values: ['label-content-name-mismatch'] } })).violations.flatMap(v => v.nodes.map(n => n.target[0]))); };
  // y la misma pregunta, sin axe, en todas las pestañas: controles con aria-label y texto a la vista
  const nombres = p => p.evaluate(() => { const n = s => s.toLowerCase().replace(/[^\p{L}\p{N}%€]+/gu, ' ').trim();
    return [...document.querySelectorAll('button[aria-label],a[aria-label],[role=button][aria-label]')].filter(e => e.offsetParent && n(e.innerText) && !n(e.getAttribute('aria-label')).includes(n(e.innerText))).map(e => `«${e.innerText.trim()}» se llama «${e.getAttribute('aria-label')}»`); });
  for (const [v, o] of [['#ficha-rnp-municipio-04013-2024', movil], ['#renta-rnp-seccion-0401301001-2024', {}]]) { r[`axe ${v}`] = await con(v, axe, o); debe(!r[`axe ${v}`].length, `${v}: axe señala ${r[`axe ${v}`].length} controles (${r[`axe ${v}`].slice(0, 3).join(', ')})`); }
  r.pestanas = await con('#ficha-rnp-municipio-04013-2024', async p => { const o = {};
    for (const k of await p.evaluate(() => BLK.map(b => b.k))) { await p.evaluate(b => abrirB(b), k); await p.waitForFunction(b => S.b === b && document.querySelector('#view')?.children.length, k); await p.waitForTimeout(200); const m = await nombres(p); if (m.length) o[k] = m; }
    return o; });
  const mal = Object.values(r.pestanas).flat(); debe(!mal.length, `${mal.length} botones en ${Object.keys(r.pestanas).length} pestañas; por ejemplo, ${mal[0]}`);
  // la fila del ranking dice todo lo que decía su etiqueta: puesto, unidad, habitantes y valor
  r.fila = await con('#renta-rnp-seccion-0401301001-2024', p => p.evaluate(() => document.querySelector('#rk button[data-c]').textContent));
  debe(/^Puesto 1, .+, [\d.]+ habitantes(, base pequeña)?, [\d.]+ €$/.test(r.fila.replace(/\u00a0/g, ' ').replace('*', '')), `la fila del ranking se lee «${r.fila}»`);
  return r;
} };

// ---------- H17: escribir en «Unidad» con la página desplazada no mueve la página
PRUEBAS.H17 = { t: 'Escribir en la barra fija no desplaza la página', f: async () => con('#renta-rnp-seccion-0401301001-2024', async p => {
  const y = () => p.evaluate(() => Math.round(scrollY)), r = [];
  await p.evaluate(() => document.querySelector('#mapt').scrollIntoView({ block: 'start' })); await p.waitForTimeout(150); r.push(['antes', await y()]);
  debe(r[0][1] > 300, `la página no se ha desplazado (${r[0][1]} px)`);
  // con las coordenadas: p.click() desplazaría la página por su cuenta
  const q = await p.evaluate(() => { const b = document.querySelector('#q').getBoundingClientRect(); return [b.x + b.width / 2, b.y + b.height / 2]; }); await p.mouse.click(...q); r.push(['clic', await y()]);
  for (const k of 'nijar') { await p.keyboard.type(k); await p.waitForTimeout(80); r.push([k, await y()]); }
  await p.keyboard.press('Escape'); await p.keyboard.press('Tab'); await p.waitForTimeout(80); r.push(['Tab', await y()]);
  debe(r.every(x => x[1] === r[0][1]), `la página se mueve: ${r.map(x => x.join(' ')).join(', ')}`);
  // y lo que queda debajo de la barra sigue sin taparse al llegar con el foco
  r.push(['tapado', await p.evaluate(async () => { scrollTo(0, document.documentElement.scrollHeight); const t = document.querySelector('#ii button'); t.focus(); await new Promise(s => setTimeout(s, 80)); return Math.round(t.getBoundingClientRect().top - document.getElementById('barra').getBoundingClientRect().bottom); })]);
  debe(r.at(-1)[1] >= 0, `la barra tapa ${-r.at(-1)[1]} px del control enfocado`);
  return r;
}) };

// ---------- H20: los enlaces de «Empieza aquí» abren la vista por su principio y con el foco
PRUEBAS.H20 = { t: 'Un enlace de «Empieza aquí» abre la vista por el principio y lleva el foco', f: async () => {
  const r = {}, casos = [['pregunta', '#ini-cur ~ ul li:first-child a'], ['paso de un recorrido', '.recg details:first-of-type li:nth-child(3) a'], ['bloque del índice', '.grpl button[data-b=alquiler]']];
  await Promise.all([1280, 360].map(async w => { for (const [n, s] of casos) {
    r[`${w} ${n}`] = await con('#inicio-rnp-provincia-04-2024', async p => {
      await p.evaluate(s => { const e = document.querySelector(s); e.scrollIntoView({ block: 'center' }); e.focus({ preventScroll: true }); }, s); await p.keyboard.press('Enter');
      await p.waitForFunction(() => S.b !== 'inicio'); await estable(p);
      return p.evaluate(() => { const b = document.getElementById('barra'), fija = getComputedStyle(b).position === 'sticky' ? b.getBoundingClientRect().bottom : 0; return { sobre: Math.round(document.getElementById('wl').getBoundingClientRect().top - fija), foco: document.activeElement.id || document.activeElement.tagName, pestana: document.querySelector('#tabs [aria-selected=true]').id, vista: location.hash }; });
    }, { ancho: w, alto: w < 700 ? 780 : 900, ...(w < 700 ? { isMobile: true, hasTouch: true } : {}) });
  } }));
  for (const [k, x] of Object.entries(r)) { debe(x.sobre >= -2, `${k}: la vista empieza ${-x.sobre} px por encima de lo que se ve`); debe(x.foco === x.pestana, `${k}: el foco queda en ${x.foco}, no en la pestaña de la vista`); }
  return r;
} };

// ---------- H18: las tarjetas con una categoría en palabras no ensanchan la página
PRUEBAS.H18 = { t: 'Las vistas de categorías caben en la pantalla', f: async () => {
  const r = {}, V = ['#trayect-ittipo-seccion-0401301001-2024', '#trayect-ittipo-municipio-04013-2024', '#urban-ideg2-seccion-0401301001-2024', '#elec-efue-seccion-0401301001-g20230723'];
  await Promise.all([[320, 640], [360, 768]].map(async W => { for (const w of W) await con(V[0], async p => { for (const v of V) {
    await p.evaluate(h => { location.hash = h; }, v); await p.waitForFunction(h => location.hash === h && S.i === h.split('-')[1], v); await estable(p);
    r[`${w} ${v}`] = await p.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth); } }, { ancho: w, alto: 800 }); }));
  const mal = Object.entries(r).filter(([, x]) => x > 0); debe(!mal.length, `${mal.length} vistas se salen de la pantalla: ${mal.map(([k, x]) => `${k}, ${x} px`).join('; ')}`);
  return r;
} };

// ---------- H25: los nombres del ranking se leen enteros en escritorio
PRUEBAS.H25 = { t: 'Los nombres del ranking no se cortan en ningún ancho', f: async () => {
  const r = {};
  const casos = await con('#renta-rnp-provincia-04-2024', p => p.evaluate(() => NIV.map(n => n.id).filter(l => !levOff(IND.rnp, l)).map(l => { const c = Object.keys(U).find(k => U[k].l === l); return c && `#renta-rnp-${l}-${c}-${yearsFor(IND.rnp, l).at(-1)}`; }).filter(Boolean)));
  await Promise.all([1100, 1280, 1440].map(async w => { r[w] = await con(casos[0], async p => { let filas = 0; const mal = [];
    for (const v of casos) { await p.evaluate(h => { location.hash = h; }, v); await p.waitForFunction(h => location.hash === h && S.l === h.split('-')[2], v); await estable(p);
      const x = await p.evaluate(() => { const n = [...document.querySelectorAll('#rk button .n')]; return [n.length, n.filter(e => e.scrollWidth > e.clientWidth + 1).map(e => e.textContent)]; }); filas += x[0]; mal.push(...x[1]); }
    return { filas, cortados: mal.length, ejemplo: mal[0] }; }, { ancho: w }); }));
  for (const [w, x] of Object.entries(r)) debe(x.filas > 100 && !x.cortados, `a ${w} px se cortan ${x.cortados} de ${x.filas} nombres, como «${x.ejemplo}»`);
  return r;
} };

// ---------- H21: el informe no cuenta como «fuera» las secciones que ya no existen
PRUEBAS.H21 = { t: 'El informe de una sección cuenta fuera de la ordenación solo secciones que existen', f: async () => {
  const r = await con('#ficha-rnp-seccion-0401301001-2024', async p => { await p.waitForSelector('#inf tbody tr');
    return p.evaluate(async () => { const o = {}; for (const [i, y] of [['pob', '2024'], ['edad', '2024'], ['rnp', '2024']]) { await loadInd(i); const s = srcFor(IND[i], 'seccion', y), f = c => recF(s.f, 'seccion', c, y); // las del ranking: secciones de hoy, con cota, oculto o sin dato
        const cs = kids('seccion'), O = ordenar(f, cs, extremos(s.f, 'seccion', y), s, 'seccion'); const fila = [...document.querySelectorAll('#inf tbody tr')].find(t => t.cells[0].textContent.startsWith(IND[i].t));
        o[i] = { ranking: cs.length - O.ok.length, informe: Number((/\((\d+) fuera/.exec(fila.textContent) || [0, 0])[1]), fila: fila.textContent.replace(/\s+/g, ' ').slice(0, 160) }; } return o; }); });
  for (const [k, x] of Object.entries(r)) debe(x.informe === x.ranking, `${k}: el informe deja fuera ${x.informe} secciones y el ranking, ${x.ranking} («${x.fila}»)`);
  return r;
} };

// ---------- H22: los umbrales por sexo dicen sobre quién se calcula el porcentaje
PRUEBAS.H22 = { t: 'Los umbrales de renta por sexo llevan la base que les corresponde', f: async () => con('#umbrales-u5H-municipio-04013-2024', async p => {
  const r = { calculo: await p.evaluate(() => document.querySelector('#calc-i p').textContent), base: await p.evaluate(async () => { const o = {}; // con los datos: el total queda entre hombres y mujeres, así que cada uno se calcula sobre los de su sexo
    for (const u of ['u5', 'u75', 'u10']) { const v = []; for (const k of [u, u + 'H', u + 'M']) { await loadInd(k); v.push(recF(srcFor(IND[k], 'provincia', '2024').f, 'provincia', '04', '2024')[0]); } o[u] = v; } return o; }),
    rotulos: await p.evaluate(() => Object.fromEntries(['u5H', 'u5M', 'u75H', 'u75M', 'u10H', 'u10M'].map(k => [k, IND[k].u]))) };
  for (const [u, [t, h, m]] of Object.entries(r.base)) debe(t >= Math.min(h, m) && t <= Math.max(h, m), `${u}: el total (${t}) no queda entre hombres (${h}) y mujeres (${m})`);
  for (const [k, u] of Object.entries(r.rotulos)) debe(u === (k.endsWith('H') ? '% de los hombres' : '% de las mujeres'), `${k} se rotula «${u}»`);
  debe(r.calculo.includes('(% de los hombres)'), `«Cómo se calcula» dice «${r.calculo}»`); return r;
}) };

// ---------- H26: el resumen en inglés de Método dice lo mismo que el español sobre cotas y agregados
PRUEBAS.H26 = { t: 'El resumen en inglés dice cuándo entra una cota en un agregado', f: async () => {
  const t = (v, s) => con(v, p => p.evaluate(s => document.querySelector(s).textContent, s)), es = await t('#metodo-rnp-provincia-04-2024', '#m-secreto'), en = await t('#metodo-rnp-provincia-04-2024~lang=en', '#m-en');
  debe(/en un agregado solo cuando el resultado es también una cota/.test(es), 'el texto en español ha cambiado: hay que revisar el inglés y esta prueba');
  debe(/enter an aggregate only when the result is also a bound/.test(en) && !/means, aggregates or filters/.test(en), 'el texto en inglés dice otra cosa que el español');
  return { es: true, en: true };
} };

// ---------- H13: README, página y datos/ cuentan lo mismo
PRUEBAS.H13 = { t: 'Los recuentos de indicadores y de series de README son los de la página', f: async () => {
  const r = await con('#ficha-rnp-provincia-04-2024', p => p.evaluate(() => { const K = [...new Set(BLK.flatMap(b => b.ind || []))], S_ = k => [...new Set(IND[k].src.map(s => s.f))], elec = K.filter(k => IND[k].elec), F = Object.keys(M.ficheros).filter(f => !M.ficheros[f].virtual && !['perfil', 'perfil_padron'].includes(f)), usados = new Set(K.flatMap(S_));
    return { indicadores: K.length, elecciones: elec.length, con_fichero: K.length - elec.length, varias_fuentes: K.filter(k => S_(k).length > 1).length, series_de_mas: K.reduce((a, k) => a + S_(k).length - 1, 0), series: F.length, sin_ensenar: F.filter(f => !usados.has(f)) }; }));
  const t = fs.readFileSync(path.join(DIR, 'README.md'), 'utf8'), frase = `cuenta ${r.series} series y la página ofrece ${r.indicadores} indicadores. Las dos cifras cuadran: ${r.con_fichero} indicadores tienen fichero propio, ${r.varias_fuentes} de ellos con dos o tres fuentes (${r.series_de_mas} series más), y \`${r.sin_ensenar}\` es`;
  debe(t.includes(frase), `README no dice «${frase}»`); debe(r.con_fichero + r.series_de_mas + r.sin_ensenar.length === r.series, 'las series no cuadran con los indicadores');
  return r;
} };

// ---------- H15: cada mapa avisa de que un área no es cada persona que vive en ella y de que otro nivel da otro mapa
PRUEBAS.H15 = { t: 'Cada mapa temático lleva el aviso de lectura, con sus dos términos en el glosario', f: async () => con('#renta-rnp-seccion-0401301001-2024', async p => {
  const r = { con_aviso: 0, sin_aviso: [] };
  for (const k of await p.evaluate(() => BLK.map(b => b.k))) {
    await p.evaluate(b => abrirB(b), k); await p.waitForFunction(b => S.b === b && document.querySelector('#view')?.children.length && !document.querySelector('#view.espera'), k);
    const x = await p.evaluate(() => { const m = document.querySelector('#view #map'), a = $('maplec'); if (!m || !$('mapt')) return null;
      return !!a && a.offsetHeight > 0 && a.closest('.box') === m.closest('.box') && /no a cada persona que vive en ella/.test(a.textContent) && ['g:falacia_ecologica', 'g:unidad_espacial'].every(q => a.querySelector(`button.ayu[data-ayu="${q}"]`)); });
    if (x === null) continue; if (x) r.con_aviso++; else r.sin_aviso.push(k);
  }
  debe(!r.sin_aviso.length, `sin aviso junto al mapa en ${r.sin_aviso.length} bloques: ${r.sin_aviso.join(', ')}`); debe(r.con_aviso >= 15, `solo ${r.con_aviso} bloques con mapa temático`);
  await p.evaluate(() => abrirB('renta')); await p.waitForSelector('#maplec button.ayu'); r.ayuda = [];
  for (const q of ['g:falacia_ecologica', 'g:unidad_espacial']) { await p.click(`#maplec button[data-ayu="${q}"]`); await p.waitForSelector('#ayupop'); r.ayuda.push(await p.evaluate(() => $('ayupt').textContent.trim())); await p.keyboard.press('Escape'); }
  debe(r.ayuda.join('; ') === 'Falacia ecológica; Efecto de la unidad espacial', `la ayuda se titula «${r.ayuda.join('; ')}»`);
  await p.evaluate(() => abrirB('metodo')); await p.waitForSelector('#m-lectura');
  r.metodo = await p.evaluate(() => ({ lectura: /Falacia ecológica.*Efecto de la unidad espacial/s.test($('m-lectura').textContent), glosario: ['g-falacia_ecologica', 'g-unidad_espacial'].filter(i => $(i)).length }));
  debe(r.metodo.lectura && r.metodo.glosario === 2, 'faltan en «Lectura» de Método o en el Glosario'); return r;
}) };

// ---------- H16: las frases que escribe la página: números, singulares, género y signos
PRUEBAS.H16 = { t: 'Las frases generadas no traen erratas de número, género ni signo', f: async () => con('#activ-eserv-distrito-0400801-2024', async p => {
  const r = {}, MAL = [/NaN|undefined/, /barrio Barrio/, /(?<![\d\p{L}–-])-\d/u, /(?<![\d.,–-])1 (?:personas|inmuebles|electores|habitantes|unidades|filas|códigos|valores|secciones|municipios|barrios|distritos|zonas|áreas|comarcas|arciprestazgos)\b/, /[−+-]0(?:,0+)? [%€p]/, /\blas [\d.]+ (?:municipios|distritos|barrios|partidos|arciprestazgos)\b/, /Clasificación\. [a-z]/, /^En [^,]+, la [^:;]* está oculto/];
  const abre = async v => { await p.evaluate(h => { location.hash = h; }, v); await p.waitForFunction(h => location.hash.split('~')[0] === h && (S.b === 'ficha' ? document.querySelector('#view table') : $('fr')?.textContent && $('kp')?.children.length && !document.querySelector('#view.espera')), v); };
  // cada vista, con lo que tiene que decir
  for (const [v, sel, dice] of [
    ['#activ-eserv-distrito-0400801-2024', '#kp', 'sin peso que calcular, porque el total es 0'],
    ['#activ-est-barrio-BA15-2024', '#fr', 'es 8, menos del 0,1 % de la provincia'],
    ['#activ-eagr-barrio-BA13-2024', '#fr', 'del Barrio Alto es 2'],
    ['#nacion-nd125-barrio-BA30-2021', '#fr', 'no procede: 1 persona del grupo'],
    ['#nacion-nd343-barrio-BA06-2021', '#fr', 'es el único barrio de la capital con valor'],
    ['#estudios-octem-areass-SA2-2021', '#rkm', 'es la única área de servicios sociales con valor'],
    ['#estudios-octem-areass-SA2-2021', '#calc-m', 'una sola clase, con el único valor publicado en 2021 en este ámbito'],
    ['#alquiler-alqc_m2-municipio-04057-2011', '#kp', 'Base pequeña: 1 inmueble (menos de 25)'],
    ['#alquiler-ipvav-provincia-04-2015', '#fr', 'es −0,6 %'],
    ['#poblacion-pob-municipio-04026-2019', '#fr', 'la población de Benitagla está oculta por secreto estadístico']]) {
    await abre(v); const t = await p.evaluate(s => $('view') && document.querySelector(s).textContent, sel), todo = await p.evaluate(() => ['fr', 'kp', 'rkm', 'calc-m', 'legm'].map(i => $(i)?.textContent || '').join('\n'));
    debe(t.replace(/\u00a0/g, ' ').includes(dice), `${v}: ${sel} no dice «${dice}» sino «${t.slice(0, 220)}»`);
    const m = MAL.map(x => x.exec(todo)).find(Boolean); debe(!m, `${v}: «${m && todo.slice(Math.max(0, m.index - 40), m.index + 60).replace(/\n/g, ' ')}»`); r[v] = dice;
  }
  // la frase no separa la cifra de su unidad
  await abre('#renta-rnp-municipio-04013-2024'); r.junto = await p.evaluate(() => $('fr').textContent); debe(!/\d [%€]/.test(r.junto), `cifra y unidad pueden partirse: «${r.junto}»`);
  // la tabla del mapa
  await p.waitForSelector('#mtb'); await p.click('#mtb'); await p.waitForSelector('#mtcap'); r.tabla = await p.evaluate(() => $('mtcap').textContent + ' | ' + $('mtw').textContent.match(/Clasificación\.[^.]*/)[0]);
  debe(/los 103 municipios dibujados en el mapa/.test(r.tabla) && /Clasificación\. [A-Z]/.test(r.tabla), `la tabla del mapa dice «${r.tabla}»`);
  // a la hoja de cálculo va el guion, que es lo que lee como número; una fila, en singular
  await abre('#alquiler-ipvav-provincia-04-2015'); r.copia = await p.evaluate(async () => { await $('rkc').onclick(); const t = document.querySelector('textarea.cpx').value; return [t.split('\n').filter(l => /[-−]\d/.test(l)).slice(0, 2), /−\d/.test(t), filasC(1), nf(-0.04, 1), nf(-1234.5, 1)]; });
  debe(r.copia[0].length && !r.copia[1], `la copia lleva «−» en vez de «-»: ${r.copia[0]}`); debe(r.copia[2].startsWith('1 fila copiada, lista') && r.copia[3] === '0,0' && r.copia[4] === '−1.234,5', `números: ${r.copia.slice(2).join(' | ')}`);
  // Buscar: una sola unidad «cumple», y la condición repite el número con su signo
  r.buscar = await p.evaluate(async () => { S = { ...S, b: 'buscar' }; await go(); FS.l = 'arciprestazgo'; FS.y = 'y'; FS.xo = ['bps']; FS.q = [{ k: 'x:bps', op: 'eq', a: -0.9, b: null }]; await buscar(); return $('fm').textContent; });
  debe(/^1 de 8 arciprestazgos cumple las condiciones;/.test(r.buscar) && / igual a −0,90\.$/.test(r.buscar), `Buscar dice «${r.buscar}»`);
  return r;
}) };

// ---------- H16, descargas: los seis botones «Descargar CSV» entregan su fichero, entero y con el guion que una hoja de cálculo lee
// como signo. La 1.5.1 descargaba, con «−» en el informe; la primera versión del arreglo H16 no descargaba nada y ninguna prueba lo vio.
PRUEBAS['H16-CSV'] = { t: 'Las seis tablas que se descargan en CSV llegan enteras y con números que una hoja de cálculo lee', f: async () => {
  const r = {}, baja = async (p, id, filas) => {
    await p.waitForSelector('#' + id, { state: 'attached' }); const n = await p.evaluate(filas);
    const [d] = await Promise.all([p.waitForEvent('download', { timeout: 8000 }).catch(() => null), p.evaluate(i => document.getElementById(i).click(), id)]); await p.waitForTimeout(100);
    debe(d, `#${id} no descarga nada; la página dice «${await p.evaluate(() => ['rkcp', 'mtm', 'evm', 'infm', 'ztm', 'fm'].map(i => document.getElementById(i)?.textContent).find(t => /navegador/.test(t || '')) || '')}»`);
    const t = fs.readFileSync(await d.path(), 'utf8'), L = t.split('\r\n').filter(l => l.includes(';'));
    debe(t.startsWith('\ufeff') && /^atlas-almeria_[\w-]+\.csv$/.test(d.suggestedFilename()), `#${id}: sin la marca que pide una hoja de cálculo, o con el nombre «${d.suggestedFilename()}»`);
    debe(n > 0 && L.length >= n, `#${id}: el fichero trae ${L.length} filas y la página, ${n}`); debe(!/\u2212\d/.test(t), `#${id}: el signo menos no es el que lee una hoja de cálculo: ${/.{20}\u2212\d.{10}/.exec(t)?.[0]}`);
    r[id] = { fichero: d.suggestedFilename(), filas: L.length, negativos: (t.match(/(?:^|;)-\d/gm) || []).length };
  };
  await con('#estudios-cedbg-seccion-0401302005-2021', async p => {
    await p.evaluate(() => { for (const d of document.querySelectorAll('#evb details')) d.open = true; }); await p.click('#mtb'); await p.waitForSelector('#mtcap');
    await baja(p, 'rkd', () => 300); await baja(p, 'mtd', () => document.querySelector('#mtw table').tBodies[0].rows.length); await baja(p, 'evd', () => document.querySelector('#evb details.mas table').tBodies[0].rows.length);
  });
  await con('#ficha-rnp-eracis-ZD049021-2024', p => baja(p, 'infd', () => document.querySelector('#inf').tBodies[0].rows.length));
  await con('#zona-rnp-municipio-04013-2024', p => baja(p, 'ztd', () => document.querySelector('#zt table,table#zt').tBodies[0].rows.length), { antes: ctx => ctx.addInitScript(() => localStorage.setItem('almeria-por-secciones.zona.v1', JSON.stringify({ l: 'municipio', c: ['04013', '04902'] }))) });
  await con('#renta-rnp-municipio-04013-2024', async p => { await p.evaluate(async () => { S = { ...S, b: 'buscar' }; await go(); FS.l = 'arciprestazgo'; FS.y = 'y'; FS.xo = ['bps']; FS.q = [{ k: 'x:bps', op: 'le', a: 0, b: null }]; await buscar(); }); await baja(p, 'fd', () => 2); });
  debe(r.rkd.negativos > 0 && r.mtd.negativos > 0 && r.fd.negativos > 0, `ningún número negativo en los ficheros: ${JSON.stringify(r)}`);
  return r;
} };

// ---------- H27: un índice no es un porcentaje, y una brecha en puntos se compara en puntos
PRUEBAS.H27 = { t: 'El eje del índice de precios no dice «%» y las brechas en puntos se comparan en puntos', f: async () => con('#alquiler-ipva-municipio-04013-2024', async p => {
  const r = {}, ve = async v => { await p.evaluate(h => { location.hash = h; }, v); await p.waitForFunction(h => location.hash.split('~')[0] === h && $('fr')?.textContent && $('kp')?.children.length && !document.querySelector('#view.espera'), v); };
  r.eje = await p.evaluate(() => [...document.querySelectorAll('#evb svg text')].map(t => t.textContent.trim()).filter(t => /^\d{2,3}([.,]\d+)?( ?%)?$/.test(t)));
  debe(r.eje.length > 2 && !r.eje.some(t => t.includes('%')), `el eje de un índice (2015 = 100) dice ${r.eje.join(', ')}`);
  await ve('#umbrales-bps-eracis-ZD049021-2024'); r.bps = await p.evaluate(() => [...$('kp').children].find(l => /^Municipio/.test(l.textContent.trim())).querySelector('.dif').textContent);
  debe(/: \+2,7 puntos respecto a este valor$/.test(r.bps), `1,9 puntos frente a −0,8 en El Ejido, y la página dice «${r.bps}»`);
  await ve('#estudios-cedbg-municipio-04023-2021'); r.cedbg = await p.evaluate(() => $('fr').textContent); debe(/5,4 puntos por debajo de la de la provincia/.test(r.cedbg), `la frase dice «${r.cedbg}»`);
  // todas las comparaciones de los indicadores que pueden ser negativos: el signo escrito es el de la resta
  r.todas = await p.evaluate(async () => {
    const o = {};
    for (const k of ['bpn', 'bps', 'cedbg', 'itdif', 'ipvav']) { await loadInd(k); const I = IND[k]; let n = 0, mal = 0;
      for (const lv of ALL) if (okLev(I, lv) && lv !== RAIZ) for (const y of yearsFor(I, lv)) { const s = srcFor(I, lv, y); if (!s) continue; await loadF(s.f);
        for (const c of Object.keys(U)) { if (U[c].l !== lv) continue; const me = recF(s.f, lv, c, y); if (st(me) !== 'ok' || typeof me[0] !== 'number') continue;
          for (const l of ALL) { const cc = l === RAIZ ? RC : l !== lv && (LV[lv].contenido_en || []).includes(l) ? U[c][LV[l].clave] : null; if (!cc || !okLev(I, l) || srcFor(I, l, y)?.f !== s.f) continue;
            const q = recF(s.f, l, cc, y); if (st(q) !== 'ok' || typeof q[0] !== 'number') continue; const d = difer(k, me, q), v = me[0] - q[0]; n++; if (!d.cero && (d.t[0] === '+' ? 1 : -1) !== Math.sign(v)) mal++; } } }
      o[k] = [n, mal]; }
    return o; });
  const mal = Object.entries(r.todas).filter(([, x]) => x[1]); debe(r.todas.bps[0] > 3000 && r.todas.cedbg[0] > 20000 && !mal.length, `comparaciones con el signo al revés: ${mal.map(([k, x]) => `${k}, ${x[1]} de ${x[0]}`).join('; ')}`);
  return r;
}) };

// ---------- H37: la diferencia entre dos trayectorias lleva un solo signo
PRUEBAS.H37 = { t: 'La diferencia entre dos trayectorias se escribe con un solo signo', f: async () => con('#trayect-itdif-municipio-04902-2024', async p => {
  const r = { tarjetas: await p.evaluate(() => [...document.querySelectorAll('#kp .dif')].map(e => e.textContent).filter(t => /respecto a este valor$/.test(t))) }; debe(r.tarjetas.length, 'ninguna tarjeta con diferencia que comprobar');
  const mal = r.tarjetas.filter(t => !/: [+−]\d[\d.]*,\d puntos respecto a este valor$/.test(t)); debe(!mal.length, `la página dice «${mal[0]}»`);
  r.todas = await p.evaluate(async () => { const I = IND.itdif; await loadInd('itdif'); let n = 0; const mal = [];
    for (const lv of ALL) if (okLev(I, lv)) for (const y of yearsFor(I, lv)) for (const c of kids(lv)) { const me = rec('itdif', lv, c, y); if (st(me) !== 'ok') continue;
      for (const q of parents(c)) { const l = U[q].l, z = okLev(I, l) ? rec('itdif', l, q, y) : null; if (st(z) !== 'ok') continue; const d = difer('itdif', me, z); n++; if (!d.cero && (!/^[+−]\d[\d.]*,\d puntos$/.test(d.t) || (d.t[0] === '+') !== (me[0] > z[0]))) mal.push(d.t); } }
    return [n, mal.length, mal[0]]; });
  debe(r.todas[0] > 5000 && !r.todas[1], `${r.todas[1]} de ${r.todas[0]} comparaciones mal escritas, como «${r.todas[2]}»`); return r;
}) };

// ---------- H38: la barra de cada fila del ranking mide su valor desde el cero, a la izquierda si es negativo
PRUEBAS.H38 = { t: 'Las barras del ranking salen del cero y miden su valor, también con valores negativos', f: async () => {
  const r = {};
  for (const [v, negativos] of [['#umbrales-bps-eracis-ZD049021-2024', true], ['#trayect-itdif-municipio-04902-2024', true], ['#renta-rnp-municipio-04013-2024', false]]) r[v] = await con(v, async p => {
    const F = await p.evaluate(() => [...document.querySelectorAll('#rk li button')].map(b => { const t = b.querySelector('.t'), i = t.querySelector('i'), T = t.getBoundingClientRect(), I = i.getBoundingClientRect(), n = +b.querySelector('.v').textContent.replace(/[^\d,−-]/g, '').replace('−', '-').replace(',', '.'); return { n, ini: (I.left - T.left) / T.width, fin: (I.right - T.left) / T.width }; }));
    const mx = Math.max(0, ...F.map(f => f.n)), mn = Math.min(0, ...F.map(f => f.n)), an = mx - mn, cero = -mn / an; // la lista enseña los extremos, así que el máximo y el mínimo están en ella
    debe(F.length > 5 && F.some(f => f.n < 0) === negativos, `${v}: ${F.length} filas, no hay lo que había que comprobar`);
    const mal = F.filter(f => Math.abs(f.ini - (cero + Math.min(f.n, 0) / an)) > .03 || Math.abs(f.fin - (cero + Math.max(f.n, 0) / an)) > .03);
    debe(!mal.length, `${v}: ${mal.length} de ${F.length} barras no miden su valor; la de ${mal[0]?.n} va del ${Math.round(100 * mal[0]?.ini)} al ${Math.round(100 * mal[0]?.fin)} % del hueco`); return F.length;
  });
  return r;
} };

// ---------- H39: todo porcentaje se compara en puntos, que es lo que la página dice que hace
PRUEBAS.H39 = { t: 'Todos los indicadores en porcentaje se comparan en puntos', f: async () => con('#nacion-np228-municipio-04902-2025', async p => {
  const r = await p.evaluate(() => ({ frase: $('fr').textContent.replace(/\u00a0/g, ' '), tarjetas: [...document.querySelectorAll('#kp .dif')].map(e => e.textContent).filter(t => /respecto a este valor$/.test(t)), eje: [...document.querySelectorAll('#evb svg text')].map(t => t.textContent.trim()).filter(t => /^\d+([.,]\d+)?( ?%)?$/.test(t) && !/^20\d\d$/.test(t)) }));
  debe(/ 20,07 %, 11,39 puntos por encima del de la provincia/.test(r.frase), `la frase dice «${r.frase}»`); debe(r.tarjetas.length && r.tarjetas.every(t => /: [+−][\d,]+ puntos respecto a este valor$/.test(t)), `las tarjetas dicen «${r.tarjetas.join('; ')}»`); debe(r.eje.length > 2 && r.eje.every(t => t.endsWith('%')), `el eje dice ${r.eje.join(', ')}`);
  r.todos = await p.evaluate(() => { const L = Object.keys(IND).filter(k => /^%/.test(IND[k].u || '') && !IND[k].parte && !IND[k].elec); return [L.length, L.filter(k => !/ puntos$/.test(difer(k, [10, 0], [5, 0]).t))]; });
  debe(r.todos[0] > 250 && !r.todos[1].length, `${r.todos[1].length} de ${r.todos[0]} indicadores en porcentaje se comparan de otra forma: ${r.todos[1].slice(0, 6).join(', ')}…`); return r;
}) };

// ---------- H40: en Elecciones la cifra que acompaña al dato son electores, no habitantes: Almería, 144.881 en las generales de 2023
PRUEBAS.H40 = { t: 'El rótulo del mapa, la tarjeta y el ranking llaman electores a los electores', f: async () => {
  const r = {}, V = [['#elec-epar-municipio-04077-g20230723', 'electores', /habitante|inmueble/], ['#renta-rnp-municipio-04077-2024', 'habitantes', /elector|inmueble/], ['#alquiler-alqc_m2-municipio-04001-2021', 'inmuebles?', /habitante|elector/]];
  await Promise.all(V.map(async ([v, base, no]) => { r[v] = await con(v, async p => {
    await p.waitForFunction(() => document.querySelectorAll('#map path.leaflet-interactive').length > 100); const x = await p.evaluate(() => { const T = []; map.eachLayer(l => { const t = l.feature && l.getTooltip?.()?._content; if (t) T.push(typeof t === 'function' ? t(l) : t); });
      return { rotulos: T, tarjeta: [...document.querySelectorAll('#kp small')].map(e => e.textContent).filter(t => t.startsWith('Base pequeña')), filas: [...document.querySelectorAll('#rk li button')].map(e => e.getAttribute('aria-label') || e.textContent) }; });
    await p.locator('#map').scrollIntoViewIfNeeded(); const q = await p.locator('#map').boundingBox(); await p.mouse.move(q.x + q.width / 2, q.y + q.height / 2, { steps: 4 }); const visto = await p.waitForSelector('#map .leaflet-tooltip').then(e => e.textContent());
    const todo = [visto, ...x.rotulos, ...x.tarjeta, ...x.filas], mal = todo.filter(t => no.test(t)); debe(x.rotulos.length > 100 && x.filas.length > 10 && x.tarjeta.length, `${v}: ${x.rotulos.length} rótulos, ${x.filas.length} filas y ${x.tarjeta.length} tarjetas de base pequeña`);
    debe(!mal.length, `${v}: ${mal.length} de ${todo.length} textos nombran mal la base: «${mal[0]}»`); const sin = todo.filter(t => !new RegExp(base).test(t) && !/sin dato/.test(t)); debe(!sin.length, `${v}: ${sin.length} textos no nombran la base: «${sin[0]}»`); return { visto, tarjeta: x.tarjeta[0], fila: x.filas[0] }; }); }));
  return r;
} };

// ---------- H09: buscadores y direcciones que no existen
PRUEBAS.H09 = { t: 'robots.txt, sitemap.xml, hreflang y página 404 propia, coherentes entre sí', f: async () => {
  const r = {}, lee = f => { debe(fs.existsSync(path.join(DIR, f)), `falta ${f}`); return fs.readFileSync(path.join(DIR, f), 'utf8'); }, rob = lee('robots.txt'), map = lee('sitemap.xml'), nf = lee('404.html');
  debe(/^Sitemap: https:\/\/atlasalmeria\.es\/sitemap\.xml$/m.test(rob) && !/^Disallow: *\S/mi.test(rob), 'robots.txt no lleva al mapa del sitio o cierra el paso');
  // el mapa del sitio y la página declaran lo mismo: cada idioma, su dirección canónica y todas las alternativas, incluida la suya
  for (const [q, url] of [['', 'https://atlasalmeria.es/'], ['?lang=en', 'https://atlasalmeria.es/?lang=en']]) {
    const [pag, sit] = await con(q, p => p.evaluate(([x, u]) => {
      const D = new DOMParser().parseFromString(x, 'text/xml'); if (D.querySelector('parsererror')) throw new Error('sitemap.xml no se puede leer');
      const alt = L => [...L].map(l => l.getAttribute('hreflang') + ' ' + l.getAttribute('href')).sort(), U = [...D.getElementsByTagName('url')].find(e => e.querySelector('loc').textContent === u);
      return [{ canonica: [...document.querySelectorAll('link[rel=canonical]')].map(l => l.href), alt: alt(document.querySelectorAll('link[rel=alternate][hreflang]')) }, U && alt(U.getElementsByTagNameNS('http://www.w3.org/1999/xhtml', 'link'))]; }, [map, url]));
    debe(pag.canonica.join() === url, `«/${q}» declara como canónica ${pag.canonica.join(' y ') || 'ninguna'}, no ${url}`);
    debe(sit && pag.alt.join() === sit.join() && pag.alt.length === 3 && pag.alt.some(a => a.endsWith(' ' + url)), `«/${q}»: la página declara [${pag.alt.join(', ')}] y el mapa del sitio [${(sit || []).join(', ')}]`); r['/' + q] = pag;
  }
  // GitHub Pages sirve 404.html en la dirección pedida, a cualquier profundidad: los enlaces no pueden depender de ella
  r['404'] = await con('', async p => {
    await p.goto('http://atlas.test/almeria-por-secciones/no/existe.html#renta-rnp-municipio-04013-2024');
    const x = await p.evaluate(() => ({ titulo: document.title, h1: document.querySelector('main h1').textContent, sobra: document.documentElement.scrollWidth - document.documentElement.clientWidth, enlaces: [...document.links].map(a => a.href) }));
    debe(/ATLAS ALMERÍA/.test(x.titulo) && x.h1 && x.sobra <= 0, `la página 404 no se entiende: ${JSON.stringify(x)}`); debe(x.enlaces[0] === 'http://atlas.test/#renta-rnp-municipio-04013-2024', `el botón pierde la vista pedida: ${x.enlaces[0]}`);
    debe(x.enlaces.every(a => /^http:\/\/atlas\.test\/(\?lang=en)?(#|$)|^https:\/\/github\.com\//.test(a)), `enlaces que dependen de dónde se pidió: ${x.enlaces.join(', ')}`);
    for (const a of x.enlaces.filter(a => a.includes('/#'))) { await p.goto('about:blank'); await p.goto(a.replace('/#', '/index.html#')); await estable(p); const e = await p.evaluate(() => [H(), $('wl').textContent.trim()]); debe('#' + e[0] === new URL(a).hash && !e[1], `${a} abre #${e[0]} con el aviso «${e[1]}»`); }
    return x; }, { ancho: 360, alto: 740, antes: ctx => ctx.route('**/no/existe.html*', q => q.fulfill({ status: 200, contentType: 'text/html; charset=utf-8', body: nf })) });
  return r;
} };

// ---------- H19: teclado, regiones y contraste en lo que axe señalaba fuera de los fallos A y AA de color, nombre y rol
PRUEBAS.H19 = { t: 'Las tablas que no caben se desplazan con el teclado, cada pantalla tiene su región principal y la fila activa del buscador se lee', f: async () => {
  const r = {}, cajas = () => [...document.querySelectorAll('#view .scroll')].filter(d => d.checkVisibility()).map(d => ({ sobra: d.scrollWidth - d.clientWidth, foco: d.tabIndex === 0, nombre: d.getAttribute('aria-label') || document.getElementById(d.getAttribute('aria-labelledby'))?.textContent, rol: d.getAttribute('role') }));
  for (const [v, ancho, abre] of [['#metodo-rnp-provincia-04-2024', 360, '#mtodo'], ['#metodo-rnp-provincia-04-2024', 1280, '#mtodo'], ['#renta-rnp-municipio-04013-2024', 360, '#evb details.mas>summary']]) {
    r[`${v} a ${ancho}`] = await con(v, async p => {
      await p.waitForSelector(abre); await p.evaluate(s => document.querySelector(s).click(), abre); await p.evaluate(() => { for (const d of document.querySelectorAll('#view details')) d.open = true; }); await p.waitForTimeout(400);
      const c = await p.evaluate(cajas), sin = c.filter(x => x.sobra > 0 && !(x.foco && x.rol === 'region' && x.nombre)), demas = c.filter(x => x.sobra <= 0 && x.foco && /^Tabla desplazable: /.test(x.nombre || ''));
      debe(c.some(x => x.sobra > 0), `${v} a ${ancho}: ninguna tabla desborda, no hay nada que comprobar`); debe(!sin.length, `${v} a ${ancho}: ${sin.length} de ${c.filter(x => x.sobra > 0).length} tablas que no caben no admiten el foco`); debe(!demas.length, `${v} a ${ancho}: ${demas.length} tablas que caben son una parada del tabulador`);
      const x = await p.evaluate(async () => { const d = [...document.querySelectorAll('#view .scroll')].find(d => d.checkVisibility() && d.scrollWidth > d.clientWidth); d.scrollIntoView({ block: 'center' }); d.focus(); return document.activeElement === d; }); await p.keyboard.press('ArrowRight'); await p.waitForTimeout(250);
      const y = await p.evaluate(() => document.activeElement.scrollLeft); debe(x && y > 0, `${v} a ${ancho}: la flecha no desplaza la tabla`); return { tablas: c.length, desbordan: c.filter(x => x.sobra > 0).length };
    }, { ancho, alto: 800 });
  }
  for (const v of ['', '#renta-rnp-municipio-04013-2024']) { const n = await con(v, p => p.evaluate(() => [...document.querySelectorAll('main,[role=main]')].filter(e => e.checkVisibility()).map(e => e.id))); debe(n.length === 1, `«${v || 'la portada'}» tiene ${n.length} regiones principales a la vista`); r['principal ' + v] = n[0]; }
  for (const colorScheme of ['light', 'dark']) r['contraste ' + colorScheme] = await con('#renta-rnp-municipio-04013-2024', async p => {
    await p.click('#q'); await p.fill('#q', 'nijar'); await p.waitForSelector('#qlist li.todos'); await p.keyboard.press('End'); for (let i = 0; i < 30 && !await p.$('#qlist li.todos.act'); i++) await p.keyboard.press('ArrowDown');
    const k = await p.evaluate(() => { const li = document.querySelector('#qlist li.todos.act'); if (!li) return null; const cv = document.createElement('canvas').getContext('2d', { willReadFrequently: true }), L = c => { cv.fillStyle = c; cv.fillRect(0, 0, 1, 1); return [...cv.getImageData(0, 0, 1, 1).data].slice(0, 3).map(v => v / 255).map(v => v <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4).reduce((a, v, i) => a + v * [.2126, .7152, .0722][i], 0); };
      return [...li.children].map(e => { const [a, b] = [L(getComputedStyle(e).color), L(getComputedStyle(li).backgroundColor)].sort((x, y) => y - x); return +((a + .05) / (b + .05)).toFixed(2); }); });
    debe(k && k.every(x => x >= 4.5), `la fila activa «Buscar en todos los ámbitos» tiene un contraste de ${k} (${colorScheme})`); return k; }, { colorScheme });
  return r;
} };

// ---------- H24: los módulos llegan a la vez que los datos
PRUEBAS.H24 = { t: 'Los módulos se piden a la vez que los datos, una vez cada uno, y en la portada después de su imagen', f: async () => {
  const r = {};
  for (const [v, esperas] of [['#renta-rnp-municipio-04013-2024', { '/datos/unidades.json': 1500 }], ['', { '/portada.webp': 800, '/datos/unidades.json': 2500 }]]) {
    const pedido = {}, llego = {};
    await con(v, async p => { await p.waitForFunction(() => typeof S !== 'undefined' && document.querySelectorAll('#tabs button').length > 0); await p.waitForTimeout(300); }, { sin: !v, colorScheme: 'light', antes: async ctx => {
      ctx.on('request', q => { const m = /\/js\/(\w+)\.js$/.exec(new URL(q.url()).pathname); if (m && !['portada', 'carga'].includes(m[1])) (pedido[m[1]] ??= []).push(Object.keys(llego)); });
      for (const [f, ms] of Object.entries(esperas)) await ctx.route('**' + f, async q => { await new Promise(ok => setTimeout(ok, ms)); llego[f] = 1; await q.fallback(); }); } });
    const L = Object.entries(pedido), n = `${v || 'la portada'}: `, tarde = L.filter(([, x]) => x[0].includes('/datos/unidades.json')).map(([k]) => k), pronto = v ? [] : L.filter(([, x]) => !x[0].includes('/portada.webp')), dos = L.filter(([, x]) => x.length > 1).map(([k]) => k);
    debe(L.length > 18, `${n}solo se han pedido ${L.length} módulos`); debe(!tarde.length, `${n}${tarde.length} de ${L.length} módulos no se piden hasta que llegan los datos: ${tarde.join(', ')}`);
    debe(!pronto.length, `${n}${pronto.length} módulos compiten con la imagen de la portada`); debe(!dos.length, `${n}módulos pedidos dos veces: ${dos.join(', ')}`); r[v || 'portada'] = L.length;
  }
  return r;
} };

// ---------- ejecución: de dos en dos, para no cargar la máquina
const otras = SOLO.filter(k => !PRUEBAS[k]); if (otras.length) { console.error(`No hay ninguna prueba ${otras.join(', ')}.`); process.exit(2); }
const lista = Object.entries(PRUEBAS).filter(([k]) => !SOLO.length || SOLO.includes(k)), res = {}; let i = 0;
await Promise.all([0, 1].map(async () => { while (i < lista.length) { const [k, x] = lista[i++], t0 = Date.now();
  try { res[k] = { titulo: x.t, bien: true, medida: await x.f() }; } catch (e) { res[k] = { titulo: x.t, bien: false, fallo: e.message.split('\n')[0] }; } res[k].s = Math.round((Date.now() - t0) / 100) / 10; } }));
await br.close();
const ks = Object.keys(res).sort(), mal = ks.filter(k => !res[k].bien);
const texto = ks.map(k => `${res[k].bien ? 'bien ' : 'FALLO'} ${k} (${res[k].s} s) ${res[k].titulo}${res[k].bien ? '' : ': ' + res[k].fallo}`).join('\n') + `\n${ks.length - mal.length} de ${ks.length} pruebas bien.`;
console.log(texto); resumen('### Auditoría 6\n\n```\n' + texto + '\n```');
if (OUT) fs.writeFileSync(OUT, JSON.stringify(res, null, 1));
process.exit(mal.length ? 1 : 0);
