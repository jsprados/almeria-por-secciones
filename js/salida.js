// ATLAS ALMERÍA · js/salida.js
// Herramientas de salida: imprimir, copiar el enlace de la vista y descargar en CSV las tablas que ya se podían copiar.
// Script clásico: lo carga js/carga.js el último, con la página ya en marcha. No toca datos ni cálculos: la descarga
// reutiliza, sin cambiar nada, la tabla que monta «Copiar» en cada vista (cabecera, filas, notas y fuente).
// Todo va dentro de un bloque con try: sus nombres no salen de aquí y, si algo falla, la página sigue como si este
// módulo no existiera. Las tres partes (fila de herramientas, impresión y CSV) van en ese orden y no dependen de la siguiente.
try {
 const HT = document.documentElement, DOC = document;
 // dentro de un marco (el visor de artefactos de Claude), el navegador bloquea la impresión y las descargas: allí solo se
 // ofrece «Copiar»; Imprimir, Copiar enlace (la dirección del marco no es la de la página) y las descargas no se añaden
 const ENMARCO = (() => { try { return window.top !== window } catch (e) { return true } })();
 // estilos del módulo (fila de herramientas y hoja de impresión); hasta que no llegan, ni la fila ni la preparación se usan
 let hojaLista = false;
 const estilos = DOC.createElement('link'); estilos.rel = 'stylesheet'; estilos.href = 'salida.css'; // «hoja» es la función de js/datos.js que usa aCSV
 // ---------- fila de herramientas, junto al título (solo en pantallas de 900 px o más: clase solo-d de estilos.css)
 // dentro del visor, la misma vista en atlasalmeria.es (GitHub Pages, rama main, idéntica a la página publicada), donde el navegador
 // sí deja imprimir y descargar: un enlace normal, que el visor abre fuera, y «Copiar enlace» con esa dirección
 const PAGES = 'https://atlasalmeria.es/';
 const urlVista = () => ENMARCO ? PAGES + (location.hash || '') : location.href;
 const fila = DOC.createElement('p'); fila.className = ENMARCO ? 'herr' : 'herr solo-d'; fila.id = 'herr'; fila.hidden = true;
 fila.innerHTML = ENMARCO ? `<a class="ch" id="hpag" href="${PAGES}" target="_blank" rel="noopener">Imprimir o descargar (abre atlasalmeria.es)</a><button type="button" class="ch" id="hlnk">Copiar enlace</button><span class="meta" id="hmsg" aria-live="polite"></span>`
  : '<button type="button" class="ch" id="hlnk">Copiar enlace</button><button type="button" class="ch" id="himp">Imprimir</button><span class="meta" id="hmsg" aria-live="polite"></span>';
 const ponPag = () => { const a = $('hpag'); if (a) a.href = urlVista() };
 if (ENMARCO) addEventListener('hashchange', ponPag);
 estilos.onload = () => { hojaLista = true; fila.hidden = false; ponPag() };
 DOC.head.appendChild(estilos);
 DOC.querySelector('header.top h1')?.after(fila);
 let relojAviso = 0;
 const aviso = (t, ms) => { const m = $('hmsg'); if (!m) return; clearTimeout(relojAviso); m.textContent = t; if (t && ms) relojAviso = setTimeout(() => { m.textContent = '' }, ms) };
 if ($('hlnk')) $('hlnk').onclick = async () => { const u = urlVista();
  try { await navigator.clipboard.writeText(u); aviso(ENMARCO ? 'Enlace de esta vista en atlasalmeria.es copiado.' : 'Enlace de esta vista copiado.', 6000) } catch (e) { aviso('El navegador no permitió copiar. Dirección de esta vista: ' + u) } };

 // ---------- impresión
 // prep guarda lo que se ha cambiado para deshacerlo al terminar: detalles abiertos, gráficos con viewBox y tema.
 let prep = null;
 const cuadro = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
 // espera a que la vista deje de cambiar durante ms milisegundos (con un tope, por si no para)
 const quieto = (ms, tope) => new Promise(ok => { const fin = () => { o.disconnect(); clearTimeout(t); clearTimeout(lim); ok() };
  let t = setTimeout(fin, ms); const lim = setTimeout(fin, tope), o = new MutationObserver(() => { clearTimeout(t); t = setTimeout(fin, ms) });
  o.observe($('view'), {childList: true, subtree: true}) });
 const oscuro = () => HT.dataset.theme ? HT.dataset.theme === 'dark' : matchMedia('(prefers-color-scheme: dark)').matches;
 // lo que se puede hacer sin esperar: desplegar lo plegado (menos los tramos del mapa, que son un control) y dar a cada
 // gráfico un viewBox con su tamaño actual, para que en el papel se reduzca entero en vez de cortarse por la derecha.
 // Se puede repetir: si la vista se repinta con la impresión en marcha, se vuelve a aplicar a lo nuevo.
 const ajusta = () => { const p = prep || (prep = {abiertos: [], svgs: []}); p.ajustada = true; HT.classList.add('imprimiendo'); if (!p.preparada && oscuro()) HT.classList.add('oscura');
  for (const d of DOC.querySelectorAll('header.top details:not([open]), #head details:not([open]), #view details:not([open]):not(.tramos), #fuentes:not([open])')) { d.open = true; p.abiertos.push(d) }
  for (const s of DOC.querySelectorAll('#view .fig > svg')) { const w = s.clientWidth, h = s.clientHeight;
   if (w && h && !s.hasAttribute('viewBox')) { s.setAttribute('viewBox', `0 0 ${w} ${h}`); s.setAttribute('preserveAspectRatio', 'xMinYMin meet'); s.parentElement.style.aspectRatio = `${w} / ${h}`; p.svgs.push(s) } } };
 const restaura = () => { const p = prep; if (!p) return; prep = null;
  for (const s of p.svgs) { s.removeAttribute('viewBox'); s.removeAttribute('preserveAspectRatio'); if (s.parentElement) s.parentElement.style.aspectRatio = '' }
  for (const d of p.abiertos) d.open = false;
  HT.classList.remove('imprimiendo', 'oscura', 'preparada');
  if (p.cambioTema) { if (p.tema === undefined) delete HT.dataset.theme; else HT.dataset.theme = p.tema }
  dispatchEvent(new Event('resize')); aviso('') };
 // red de seguridad: lo normal es que el navegador avise del final con afterprint; si no lo hiciera, el primer gesto en la
 // página la devuelve a su estado (con el cuadro de impresión abierto la página no recibe gestos)
 const red = () => { for (const ev of ['pointerdown', 'keydown']) addEventListener(ev, restaura, {capture: true, once: true}) };
 // preparación: ancho del papel y tema claro (la página se repinta sola al cambiar el tema), espera a que el mapa y los
 // gráficos se hayan vuelto a dibujar con ese tamaño y entonces despliega y fija los gráficos
 const prepara = async () => { if (prep) return;
  prep = {abiertos: [], svgs: [], preparada: true, tema: HT.dataset.theme, cambioTema: oscuro()};
  HT.classList.add('imprimiendo', 'preparada'); if (prep.cambioTema) HT.dataset.theme = 'light';
  await cuadro(); dispatchEvent(new Event('resize'));
  await quieto(prep.cambioTema ? 700 : 350, 5000); if (!prep) return;
  dispatchEvent(new Event('resize')); await cuadro(); await quieto(200, 1500); if (!prep) return;
  ajusta(); await cuadro() };
 const imprimir = async () => { if (prep) return; if (!hojaLista) return print();
  aviso('Preparando la impresión…'); try { await prepara() } catch (e) {} if (prep && !prep.ajustada) ajusta(); aviso(''); print(); if (prep) red() };
 // impresión desde el menú del navegador: no hay tiempo de redibujar, solo lo que se puede hacer al momento
 addEventListener('beforeprint', () => { if (!prep && hojaLista) { ajusta(); red() } });
 addEventListener('afterprint', restaura);
 if ($('himp') && !ENMARCO) $('himp').onclick = imprimir;
 // Ctrl+P (⌘P en Mac) pasa por la preparación, como el botón; la portada de entrada se imprime tal cual
 const MAC = /Mac|iPhone|iPad|iPod/.test(navigator.platform || navigator.userAgent || '');
 if (!ENMARCO) addEventListener('keydown', e => { if (!enPortada() && !e.repeat && !e.altKey && !e.shiftKey && (MAC ? e.metaKey && !e.ctrlKey : e.ctrlKey && !e.metaKey) && e.key && e.key.toLowerCase() === 'p') { e.preventDefault(); imprimir() } });

 // ---------- CSV: punto y coma como separador (el mismo que ofrece el INE en sus descargas), comillas dobles donde hacen
 // falta y marca BOM, para que una hoja de cálculo en español lo abra sin asistente y con las tildes bien
 const aCSV = t => '\uFEFF' + hoja(t).split('\n').map(l => l.split('\t').map(c => /[";\r\n]/.test(c) ? '"' + c.replace(/"/g, '""') + '"' : c).join(';')).join('\r\n') + '\r\n';
 // nombre del fichero: el estado de la dirección (bloque-indicador-ámbito-unidad-periodo), sin los sufijos de ajustes
 const nombre = suf => 'atlas-almeria_' + (location.hash.slice(1).split('~')[0].replace(/[^A-Za-z0-9_-]+/g, '_') || 'vista') + suf + '.csv';
 const baja = (texto, fichero) => { const u = URL.createObjectURL(new Blob([texto], {type: 'text/csv;charset=utf-8'})), a = DOC.createElement('a');
  a.href = u; a.download = fichero; a.style.display = 'none'; DOC.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(u), 15000) };
 const NOBAJA = 'El navegador no permitió descargar el fichero; usa «Copiar».';
 // «Copiar» pasa siempre por copiar(t, msg, ok) (js/datos.js). Para descargar se pulsa ese mismo botón con la captura armada:
 // la tabla llega aquí en vez de ir al portapapeles. Si en 3 s no llega nada, la captura se desarma sola.
 // Si copiar() no existe o no se deja envolver, los botones de descarga del ranking y de Buscar no se añaden.
 const copiarBase = typeof copiar === 'function' ? copiar : null; let captura = null, envuelto = false;
 try { if (copiarBase) { copiar = async function (...a) { if (!captura) return copiarBase.apply(this, a); const c = captura; captura = null; clearTimeout(c.reloj); return c.hecho(a[0]) }; envuelto = true } } catch (e) {}
 const descargaDe = (idCopiar, idMsg, suf) => () => { const c = $(idCopiar); if (!c) return;
  captura = { hecho: t => { const m = $(idMsg), f = nombre(suf); try { baja(aCSV(t), f); if (m) m.textContent = `Descarga iniciada: ${f}` } catch (e) { if (m) m.textContent = NOBAJA } },
   reloj: setTimeout(() => { captura = null }, 3000) };
  c.click() };
 // tabla de datos del gráfico de evolución: no tenía «Copiar». Se copia y se descarga tal como está en la página
 // (título con el indicador y su unidad, cabecera y celdas con su estado), con la dirección de la vista al final.
 const celda = e => sinAy(e, true).replace(/\s+/g, ' ').trim();
 const tablaTexto = tb => [...(tb.caption ? [celda(tb.caption)] : []), ...[...tb.rows].map(tr => [...tr.cells].map(celda).join('\t')),
  `Vista: ${location.href}`, 'Fuentes, tablas y fechas de consulta: pie de la página y pestaña Método. Seccionado cedido por el Instituto Nacional de Estadística.'].join('\n');
 // tablas sin «Copiar»: la de datos del gráfico de evolución y la del resultado de Zona a medida. Se copian y se descargan
 // tal como están en la página. cont: dónde buscar la tabla; pre: prefijo de los identificadores; suf: sufijo del fichero
 const ponT = (cont, pre, suf) => { const d = DOC.querySelector(cont), tabla = () => d && (d.matches('table') ? d : d.querySelector('table')), tb0 = tabla();
  if (!tb0 || $(pre + 'd') || $(pre + 'c') || (ENMARCO && !copiarBase) || !tb0.tBodies[0]?.rows.length || tb0.querySelector('td[colspan]')) return;
  const p = DOC.createElement('p'); p.className = 'salt';
  p.innerHTML = (copiarBase ? `<button type="button" class="ch" id="${pre}c">Copiar tabla</button>` : '') + (ENMARCO ? '' : `<button type="button" class="ch" id="${pre}d">Descargar CSV</button>`) + `<span class="meta" id="${pre}m" aria-live="polite"></span>`;
  if (d.matches('details')) d.appendChild(p); else (tb0.closest('.scroll') || tb0).after(p);
  if (copiarBase) p.querySelector(`#${pre}c`).onclick = () => { const tb = tabla(); if (tb) copiarBase(tablaTexto(tb), pre + 'm', filasC(tb.tBodies[0]?.rows.length || 0)) };
  if (!ENMARCO) p.querySelector(`#${pre}d`).onclick = () => { const tb = tabla(), m = p.querySelector(`#${pre}m`), f = nombre(suf); if (!tb) return; try { baja(aCSV(tablaTexto(tb)), f); m.textContent = `Descarga iniciada: ${f}` } catch (e) { m.textContent = NOBAJA } } };
 const ponEv = () => { ponT('#evb details.mas', 'ev', '_evolucion'); ponT('#zt', 'zt', '_zona'); ponT('#inf', 'inf', '_informe'); ponT('#mtw', 'mt', '_tabla_mapa') };
 // ---------- mapa en JPG: el mapa tal como se ve (fondo, relleno, rótulos), con título, leyenda y fuente debajo. Se dibuja en un
 // lienzo con lo que ya hay en la página: las láminas de fondo (lienzos), el SVG del relleno y los rótulos; no pide nada fuera.
 const rgbDe = t => (String(t).match(/rgba?\([^)]*\)/) || ['#888'])[0];
 // parte un texto en líneas; lo que no cabe entero en una (la dirección de la vista, en pantallas estrechas) se corta y sigue en la siguiente
 const lineas = (ctx, t, w) => { const cabe = x => ctx.measureText(x).width <= w, out = []; let l = '';
  for (const x of String(t).split(/\s+/)) { if (l && !cabe(l + ' ' + x)) { out.push(l); l = '' } l = l ? l + ' ' + x : x;
   while (l.length > 1 && !cabe(l)) { let k = l.length - 1; while (k > 1 && !cabe(l.slice(0, k))) k--; out.push(l.slice(0, k)); l = l.slice(k) } }
  if (l) out.push(l); return out };
 // un SVG suelto, como imagen que se puede dibujar en el lienzo
 const imagenSvg = async k => { const u = URL.createObjectURL(new Blob([new XMLSerializer().serializeToString(k)], { type: 'image/svg+xml' }));
  try { const im = new Image(); im.src = u; await im.decode(); return im } finally { URL.revokeObjectURL(u) } };
 // la muestra de la leyenda con trama es un SVG (swP, en js/mapa.js): se dibuja igual que en la página
 const muestra = async sw => { const k = sw.cloneNode(true); k.setAttribute('xmlns', 'http://www.w3.org/2000/svg'); k.setAttribute('width', 52); k.setAttribute('height', 24); k.setAttribute('preserveAspectRatio', 'none');
  k.prepend($('pat').cloneNode(true)); return imagenSvg(k) };
 const dibujaMapa = async () => {
  const m = $('map'); if (!m) return null; const R = m.getBoundingClientRect(), W = Math.round(R.width), Hm = Math.round(R.height), sc = 2;
  const box = m.closest('.box') || DOC, tit = (sinAy(box.querySelector('h2,h3')) || DOC.title).trim();
  const fu = ($('legm')?.childNodes[0]?.textContent || '').trim(), fat = ($('fat') && !$('fat').hidden) ? $('fat').textContent.trim() : '';
  const leg = [...($('leg')?.querySelectorAll('li') || [])].map(li => { const sw = li.querySelector('.sw'), cs = sw && getComputedStyle(sw), sp = [...li.children].filter(e => e !== sw && e.tagName !== 'SMALL').map(e => sinAy(e).trim()).filter(Boolean).join(' '), n = li.querySelector('small')?.textContent.trim();
   return { sw: !!sw, svg: sw?.matches('svg') ? sw : null, sub: li.classList.contains('sub'), bg: cs ? cs.backgroundImage : 'none', col: cs ? cs.backgroundColor : '', t: sp + (n ? ` (${n})` : '') } });
  for (const x of leg) if (x.svg) x.img = await muestra(x.svg);
  const fam = getComputedStyle(DOC.body).fontFamily, c0 = DOC.createElement('canvas').getContext('2d'); c0.font = `600 17px ${fam}`;
  const tl = lineas(c0, tit, W - 24); c0.font = `13px ${fam}`;
  const pie = [fu, fat, `ATLAS ALMERÍA: Estadísticas interactivas por sección censal, ${urlVista()}`, 'Seccionado cedido por el Instituto Nacional de Estadística.'].filter(Boolean).flatMap(t => lineas(c0, t, W - 24));
  const ll = leg.flatMap(x => lineas(c0, x.t, W - 60).map((t, i) => ({ ...x, t, primera: i === 0 })));
  const H0 = 16 + tl.length * 22 + 6, H = H0 + Hm + 12 + ll.length * 19 + 10 + pie.length * 17 + 12;
  const cv = DOC.createElement('canvas'); cv.width = W * sc; cv.height = H * sc; const ctx = cv.getContext('2d'); ctx.scale(sc, sc);
  ctx.fillStyle = '#ffffff'; ctx.fillRect(0, 0, W, H); ctx.fillStyle = '#141210'; ctx.textBaseline = 'top';
  ctx.font = `600 17px ${fam}`; tl.forEach((t, i) => ctx.fillText(t, 12, 16 + i * 22));
  ctx.save(); ctx.beginPath(); ctx.rect(0, H0, W, Hm); ctx.clip(); ctx.translate(-R.left, H0 - R.top);
  for (const t of m.querySelectorAll('.leaflet-tile-pane canvas, .leaflet-tile-pane img')) { const r = t.getBoundingClientRect(); if (!r.width) continue; let o = 1; for (let e = t; e && e !== m; e = e.parentElement) o *= +getComputedStyle(e).opacity || 1; ctx.globalAlpha = o; try { ctx.drawImage(t, r.left, r.top, r.width, r.height) } catch (e) {} }
  ctx.globalAlpha = 1;
  const sv = m.querySelector('.leaflet-overlay-pane svg');
  if (sv) { const r = sv.getBoundingClientRect(), k = sv.cloneNode(true); k.setAttribute('xmlns', 'http://www.w3.org/2000/svg'); k.setAttribute('width', r.width); k.setAttribute('height', r.height); k.removeAttribute('style');
   // las tramas (cotas, ocultos y categorías) están definidas en otro SVG de la página, #pat: la imagen necesita su copia
   k.prepend($('pat').cloneNode(true));
   const im = await imagenSvg(k); ctx.drawImage(im, r.left, r.top, r.width, r.height) }
  for (const e of m.querySelectorAll('.leaflet-marker-pane .mlab')) { const r = e.getBoundingClientRect(), cs = getComputedStyle(e); if (!r.width || cs.display === 'none' || cs.visibility === 'hidden' || r.right < R.left || r.left > R.right || r.bottom < R.top || r.top > R.bottom) continue;
   ctx.font = `${cs.fontWeight} ${cs.fontSize} ${fam}`; const w = ctx.measureText(e.textContent).width, x = r.left + (r.width - w) / 2, y = r.top + (r.height - parseFloat(cs.fontSize)) / 2;
   ctx.lineWidth = 3; ctx.strokeStyle = 'rgba(255,255,255,.85)'; ctx.strokeText(e.textContent, x, y); ctx.fillStyle = '#141210'; ctx.fillText(e.textContent, x, y) }
  ctx.restore(); ctx.strokeStyle = '#d0ccc4'; ctx.lineWidth = 1; ctx.strokeRect(.5, H0 + .5, W - 1, Hm - 1);
  let y = H0 + Hm + 12; ctx.font = `13px ${fam}`;
  for (const x of ll) { if (x.primera && x.sw) { const sx = x.sub ? 26 : 12; if (x.img) ctx.drawImage(x.img, sx, y + 2, 26, 12); else { ctx.fillStyle = x.col && x.col !== 'rgba(0, 0, 0, 0)' ? x.col : rgbDe(x.bg); ctx.fillRect(sx, y + 2, 26, 12);
    if (x.bg && x.bg !== 'none') { ctx.save(); ctx.beginPath(); ctx.rect(sx, y + 2, 26, 12); ctx.clip(); const cs = x.bg.match(/rgba?\([^)]*\)/g) || []; ctx.strokeStyle = cs.find(c => c !== cs[0]) || '#141210'; ctx.lineWidth = 1.5; for (let i = -12; i < 40; i += 5) { ctx.beginPath(); ctx.moveTo(sx + i, y + 14); ctx.lineTo(sx + i + 12, y + 2); ctx.stroke() } ctx.restore() } }
    ctx.strokeStyle = '#d0ccc4'; ctx.strokeRect(sx + .5, y + 2.5, 25, 11) }
   ctx.fillStyle = '#141210'; ctx.fillText(x.t, (x.sub ? 26 : 12) + 34, y); y += 19 }
  y += 10; ctx.fillStyle = '#5c574f'; for (const t of pie) { ctx.fillText(t, 12, y); y += 17 }
  return cv };
 const exportaMapa = async () => { const cv = await dibujaMapa(), msg = $('mapm'); if (!cv) return;
  const f = nombre('_mapa').replace(/\.csv$/, '.jpg');
  try { const bl = await new Promise((ok, ko) => cv.toBlob(b => b ? ok(b) : ko(new Error('toBlob')), 'image/jpeg', 0.92)); const u = URL.createObjectURL(bl), a = DOC.createElement('a'); a.href = u; a.download = f; a.style.display = 'none'; DOC.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(u), 15000); if (msg) msg.textContent = `Descarga iniciada: ${f}` }
  catch (e) { if (msg) msg.textContent = 'El navegador no permitió crear la imagen del mapa.' } };
 // ---------- gráfico (SVG de la vista) como imagen: el SVG con sus colores ya calculados, sobre el fondo de la página, con título y fuente
 const dibujaSvg = async (sv, tit, nota) => { const R = sv.getBoundingClientRect(), W = Math.round(R.width), Hs = Math.round(R.height), sc = 2; if (!W || !Hs) return null;
  const fam = getComputedStyle(DOC.body).fontFamily, bg = (b => b && b !== 'rgba(0, 0, 0, 0)' ? b : getComputedStyle(DOC.body).backgroundColor || '#fff')(getComputedStyle(sv.closest('.box') || DOC.body).backgroundColor), ink = getComputedStyle(DOC.body).color || '#141210';
  const c0 = DOC.createElement('canvas').getContext('2d'); c0.font = `600 17px ${fam}`; const tl = lineas(c0, tit, W - 24); c0.font = `13px ${fam}`;
  const pie = [nota, `ATLAS ALMERÍA: Estadísticas interactivas por sección censal, ${urlVista()}`, 'Fuentes, tablas y fechas de consulta: pestaña Método.'].filter(Boolean).flatMap(t => lineas(c0, t, W - 24));
  const H0 = 16 + tl.length * 22 + 6, H = H0 + Hs + 12 + pie.length * 17 + 12, cv = DOC.createElement('canvas'); cv.width = W * sc; cv.height = H * sc;
  const ctx = cv.getContext('2d'); ctx.scale(sc, sc); ctx.fillStyle = bg; ctx.fillRect(0, 0, W, H); ctx.fillStyle = ink; ctx.textBaseline = 'top'; ctx.font = `600 17px ${fam}`; tl.forEach((t, i) => ctx.fillText(t, 12, 16 + i * 22));
  // el texto del SVG toma la letra de la página por CSS: se copia en línea para que la imagen la conserve
  const k = sv.cloneNode(true), orig = sv.querySelectorAll('text'), cop = k.querySelectorAll('text');
  orig.forEach((t, i) => { const cs = getComputedStyle(t); cop[i].setAttribute('font-family', cs.fontFamily); cop[i].setAttribute('font-size', cs.fontSize); cop[i].setAttribute('font-weight', cs.fontWeight); if (!cop[i].getAttribute('fill')) cop[i].setAttribute('fill', cs.fill) });
  k.setAttribute('xmlns', 'http://www.w3.org/2000/svg'); k.setAttribute('width', W); k.setAttribute('height', Hs); k.removeAttribute('style');
  const u = URL.createObjectURL(new Blob([new XMLSerializer().serializeToString(k)], { type: 'image/svg+xml' }));
  try { const im = new Image(); im.src = u; await im.decode(); ctx.drawImage(im, 0, H0, W, Hs) } finally { URL.revokeObjectURL(u) }
  ctx.fillStyle = getComputedStyle(DOC.body).getPropertyValue('--mute') || '#5c574f'; ctx.font = `13px ${fam}`; let y = H0 + Hs + 12; for (const t of pie) { ctx.fillText(t, 12, y); y += 17 }
  return cv };
 // ---------- «Ver como imagen»: la imagen aparece en la página, debajo del botón. Se guarda o se copia con el menú del navegador
 // (clic derecho o pulsación larga) o con «Copiar imagen»; así funciona también dentro del visor, que no deja descargar.
 const verImagen = async (dibuja, ancla, id) => { const m = $(id + 'm'); const vieja = $(id + 'v'); if (vieja) { vieja.remove(); $(id + 'i').textContent = 'Ver como imagen'; return }
  if (m) m.textContent = 'Preparando la imagen…'; let cv; try { cv = await dibuja() } catch (e) { cv = null } if (!cv) { if (m) m.textContent = 'El navegador no permitió crear la imagen.'; return }
  let bl; try { bl = await new Promise((ok, ko) => cv.toBlob(b => b ? ok(b) : ko(new Error('toBlob')), 'image/png')) } catch (e) { if (m) m.textContent = 'El navegador no permitió crear la imagen.'; return }
  const u = URL.createObjectURL(bl), f = DOC.createElement('figure'); f.className = 'imgv'; f.id = id + 'v';
  f.innerHTML = `<img alt="Imagen de esta vista para guardar o copiar" src="${u}"><figcaption class="meta">Para guardarla: clic derecho sobre la imagen y «Guardar imagen como…» (en el móvil, mantenla pulsada). <button type="button" class="ch" id="${id}k">Copiar imagen</button></figcaption>`;
  ancla.after(f); if (m) m.textContent = ''; $(id + 'i').textContent = 'Quitar la imagen';
  f.querySelector(`#${id}k`).onclick = async () => { try { await navigator.clipboard.write([new ClipboardItem({ 'image/png': bl })]); if (m) m.textContent = 'Imagen copiada: se puede pegar en un documento.' } catch (e) { if (m) m.textContent = 'El navegador no permitió copiar la imagen; guárdala con el menú del botón derecho.' } } };
 const ponFig = () => { DOC.querySelectorAll('#view .fig > svg').forEach((sv, i) => { const fg = sv.parentElement, id = 'gim' + i; if (fg.nextElementSibling?.classList.contains('salg')) return;
   const p = DOC.createElement('p'); p.className = 'salt salg'; p.innerHTML = `<button type="button" class="ch" id="${id}i">Ver como imagen</button><span class="meta" id="${id}m" aria-live="polite"></span>`; fg.after(p);
   const box = fg.closest('.box'), tit = (sinAy(box?.querySelector('h2,h3')) || DOC.title).trim(), nota = (box?.querySelector('.fig ~ p.meta:not(.salt)')?.textContent || '').trim();
   p.querySelector('button').onclick = () => { const g = fg.querySelector('svg'); if (g) verImagen(() => dibujaSvg(g, tit, nota), p, id) } }) };
 const ponMapa = () => { const lg = $('leg'); if (!lg || !$('map') || $('mapi')) return; const p = DOC.createElement('p'); p.className = 'salt';
  p.innerHTML = `<button type="button" class="ch" id="mapi">Ver como imagen</button>${ENMARCO ? '' : '<button type="button" class="ch" id="mapd">Descargar mapa (JPG)</button>'}<span class="meta" id="mapm" aria-live="polite"></span>`; lg.after(p);
  p.querySelector('#mapi').onclick = () => verImagen(dibujaMapa, p, 'map');
  if (!ENMARCO) p.querySelector('#mapd').onclick = () => { const m = $('mapm'); if (m) m.textContent = 'Preparando la imagen…'; exportaMapa().catch(() => { if (m) m.textContent = 'El navegador no permitió crear la imagen del mapa.' }) } };
 // ---------- tarjetas de ámbito plegadas: la unidad, los dos ámbitos que la contienen y la provincia a la vista; los demás,
 // tras un botón. Al imprimir se ven todas.
 let kpAbierto = false;
 const plegar = () => { const kp = $('kp'); if (!kp) return; const li = [...kp.children].filter(e => e.matches('li.kpi'));
  let b = $('kpb'); const extra = li.slice(3, -1);
  li.forEach(e => e.classList.toggle('plg', extra.includes(e)));
  // P13 (plan 18-12): también en pantallas anchas, para que el mapa entre en la primera pantalla (antes, solo por debajo de 700 px)
  if (extra.length < 2) { kp.classList.remove('plegado'); if (b) b.parentElement.remove(); return }
  kp.classList.toggle('plegado', !kpAbierto);
  if (!b) { const p = DOC.createElement('p'); p.className = 'salt kpt'; p.innerHTML = '<button type="button" class="ch" id="kpb" aria-controls="kp"></button>'; kp.after(p); b = $('kpb'); b.onclick = () => { kpAbierto = !kpAbierto; plegar() } }
  // solo se escribe lo que cambia: escribir el mismo texto también avisaría al observador de la vista y se repetiría sin fin
  const t = kpAbierto ? 'Ver menos ámbitos' : `Ver ${extra.length} ámbitos más`; if (b.textContent !== t) b.textContent = t; if (b.getAttribute('aria-expanded') !== String(kpAbierto)) b.setAttribute('aria-expanded', String(kpAbierto)) };
 addEventListener('resize', () => { try { plegar() } catch (e) {} });
 // los botones se reponen cada vez que la vista se repinta
 const PARES = [['rkc', 'rkd', 'rkcp', 'ch', '_ranking'], ['fc', 'fd', 'fm', 'btn sec', '_buscar']];
 const pon = () => { if (envuelto && !ENMARCO) for (const [idC, idD, idM, cls, suf] of PARES) { const c = $(idC); if (!c || $(idD)) continue;
   const b = DOC.createElement('button'); b.type = 'button'; b.id = idD; b.className = cls; b.textContent = 'Descargar CSV'; b.onclick = descargaDe(idC, idM, suf);
   c.after(b); if (idC === 'fc') c.after(' ') }
  ponEv(); ponMapa(); ponFig(); plegar() };
 // cada vez que la vista se repinta: se reponen los botones y, si hay una impresión en marcha, se le aplica el ajuste a lo nuevo
 const alRepintar = () => { try { pon() } catch (e) {} if (prep && prep.ajustada) ajusta() };
 if ($('view')) { new MutationObserver(alRepintar).observe($('view'), {childList: true, subtree: true}); alRepintar() }
} catch (e) { try { console.warn('js/salida.js: ' + e.message) } catch (x) {} }
