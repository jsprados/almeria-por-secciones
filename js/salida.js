// Almería por secciones · js/salida.js
// Herramientas de salida: imprimir, copiar el enlace de la vista y descargar en CSV las tablas que ya se podían copiar.
// Script clásico: lo carga js/carga.js el último, con la página ya en marcha. No toca datos ni cálculos: la descarga
// reutiliza, sin cambiar nada, la tabla que monta «Copiar» en cada vista (cabecera, filas, notas y fuente).
// Todo va dentro de un bloque con try: sus nombres no salen de aquí y, si algo falla, la página sigue como si este
// módulo no existiera. Las tres partes (fila de herramientas, impresión y CSV) van en ese orden y no dependen de la siguiente.
try {
 const HT = document.documentElement, DOC = document;
 // estilos del módulo (fila de herramientas y hoja de impresión); hasta que no llegan, ni la fila ni la preparación se usan
 let hojaLista = false;
 const hoja = DOC.createElement('link'); hoja.rel = 'stylesheet'; hoja.href = 'salida.css';
 // ---------- fila de herramientas, junto al título (solo en pantallas de 900 px o más: clase solo-d de estilos.css)
 const fila = DOC.createElement('p'); fila.className = 'herr solo-d'; fila.id = 'herr'; fila.hidden = true;
 fila.innerHTML = '<button type="button" class="ch" id="hlnk">Copiar enlace</button><button type="button" class="ch" id="himp">Imprimir</button><span class="meta" id="hmsg" aria-live="polite"></span>';
 hoja.onload = () => { hojaLista = true; fila.hidden = false };
 DOC.head.appendChild(hoja);
 DOC.querySelector('header.top h1')?.after(fila);
 let relojAviso = 0;
 const aviso = (t, ms) => { const m = $('hmsg'); if (!m) return; clearTimeout(relojAviso); m.textContent = t; if (t && ms) relojAviso = setTimeout(() => { m.textContent = '' }, ms) };
 if ($('hlnk')) $('hlnk').onclick = async () => { const u = location.href;
  try { await navigator.clipboard.writeText(u); aviso('Enlace de esta vista copiado.', 6000) } catch (e) { aviso('El navegador no permitió copiar. Dirección de esta vista: ' + u) } };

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
  for (const d of DOC.querySelectorAll('#head details:not([open]), #view details:not([open]):not(.tramos)')) { d.open = true; p.abiertos.push(d) }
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
 if ($('himp')) $('himp').onclick = imprimir;
 // Ctrl+P (⌘P en Mac) pasa por la preparación, como el botón
 const MAC = /Mac|iPhone|iPad|iPod/.test(navigator.platform || navigator.userAgent || '');
 addEventListener('keydown', e => { if (!e.repeat && !e.altKey && !e.shiftKey && (MAC ? e.metaKey && !e.ctrlKey : e.ctrlKey && !e.metaKey) && e.key && e.key.toLowerCase() === 'p') { e.preventDefault(); imprimir() } });

 // ---------- CSV: punto y coma como separador (el mismo que ofrece el INE en sus descargas), comillas dobles donde hacen
 // falta y marca BOM, para que una hoja de cálculo en español lo abra sin asistente y con las tildes bien
 const aCSV = t => '\uFEFF' + t.split('\n').map(l => l.split('\t').map(c => /[";\r\n]/.test(c) ? '"' + c.replace(/"/g, '""') + '"' : c).join(';')).join('\r\n') + '\r\n';
 // nombre del fichero: el estado de la dirección (bloque-indicador-ámbito-unidad-periodo), sin los sufijos de ajustes
 const nombre = suf => 'almeria-por-secciones_' + (location.hash.slice(1).split('~')[0].replace(/[^A-Za-z0-9_-]+/g, '_') || 'vista') + suf + '.csv';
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
 const celda = e => (e.innerText ?? e.textContent ?? '').replace(/\s+/g, ' ').trim();
 const tablaTexto = tb => [...(tb.caption ? [celda(tb.caption)] : []), ...[...tb.rows].map(tr => [...tr.cells].map(celda).join('\t')),
  `Vista: ${location.href}`, 'Fuentes, tablas y fechas de consulta: pie de la página y pestaña Método. Seccionado cedido por el Instituto Nacional de Estadística.'].join('\n');
 // tablas sin «Copiar»: la de datos del gráfico de evolución y la del resultado de Zona a medida. Se copian y se descargan
 // tal como están en la página. cont: dónde buscar la tabla; pre: prefijo de los identificadores; suf: sufijo del fichero
 const ponT = (cont, pre, suf) => { const d = DOC.querySelector(cont), tabla = () => d && (d.matches('table') ? d : d.querySelector('table')), tb0 = tabla();
  if (!tb0 || $(pre + 'd') || !tb0.tBodies[0]?.rows.length || tb0.querySelector('td[colspan]')) return;
  const p = DOC.createElement('p'); p.className = 'salt';
  p.innerHTML = (copiarBase ? `<button type="button" class="ch" id="${pre}c">Copiar tabla</button>` : '') + `<button type="button" class="ch" id="${pre}d">Descargar CSV</button><span class="meta" id="${pre}m" aria-live="polite"></span>`;
  if (d.matches('details')) d.appendChild(p); else (tb0.closest('.scroll') || tb0).after(p);
  if (copiarBase) p.querySelector(`#${pre}c`).onclick = () => { const tb = tabla(); if (tb) copiarBase(tablaTexto(tb), pre + 'm', `${tb.tBodies[0]?.rows.length || 0} filas copiadas, listas para pegar en una hoja de cálculo.`) };
  p.querySelector(`#${pre}d`).onclick = () => { const tb = tabla(), m = p.querySelector(`#${pre}m`), f = nombre(suf); if (!tb) return; try { baja(aCSV(tablaTexto(tb)), f); m.textContent = `Descarga iniciada: ${f}` } catch (e) { m.textContent = NOBAJA } } };
 const ponEv = () => { ponT('#evb details.mas', 'ev', '_evolucion'); ponT('#zt', 'zt', '_zona') };
 // los botones se reponen cada vez que la vista se repinta
 const PARES = [['rkc', 'rkd', 'rkcp', 'ch', '_ranking'], ['fc', 'fd', 'fm', 'btn sec', '_buscar']];
 const pon = () => { if (envuelto) for (const [idC, idD, idM, cls, suf] of PARES) { const c = $(idC); if (!c || $(idD)) continue;
   const b = DOC.createElement('button'); b.type = 'button'; b.id = idD; b.className = cls; b.textContent = 'Descargar CSV'; b.onclick = descargaDe(idC, idM, suf);
   c.after(b); if (idC === 'fc') c.after(' ') }
  ponEv() };
 // cada vez que la vista se repinta: se reponen los botones y, si hay una impresión en marcha, se le aplica el ajuste a lo nuevo
 const alRepintar = () => { try { pon() } catch (e) {} if (prep && prep.ajustada) ajusta() };
 if ($('view')) { new MutationObserver(alRepintar).observe($('view'), {childList: true, subtree: true}); alRepintar() }
} catch (e) { try { console.warn('js/salida.js: ' + e.message) } catch (x) {} }
