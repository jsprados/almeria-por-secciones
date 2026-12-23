// ATLAS ALMERÍA · js/fuentes.js
// Pie de la página: «Fuentes (clic para saber más)», plegado, con un guion por fuente y sus enlaces.
// El texto sale de datos/manifiesto.json y de datos/unidades.json, como el resto de la página; los enlaces, de datos/enlaces.json,
// que solo lleva direcciones abiertas y comprobadas (las vuelve a comprobar herramientas/comprueba_enlaces.py).
// Un enlace se pone sobre un fragmento literal del texto de su fuente. Si el texto cambia y el fragmento ya no está, el enlace
// pasa al final del guion y se cuenta en data-sueltos, que pruebas/navegador/fuentes.mjs exige a 0.
// Script clásico: lo carga js/carga.js después de datos.js; usa lista, rango, fechas, may, fuenteT, NIV y FECHA_V de ese módulo.
{
 // orden de los guiones de datos; una fuente del manifiesto con «pie» que no esté aquí sale al final, no se pierde
 const ORDEN = ['adrh', 'censo', 'padron', 'vt', 'cpv21', 'epabra', 'alq', 'ipva', 'sima', 'simap', 'est', 'degurba', 'degurbam', 'indice', 'elec', 'bbvv', 'callejero'];
 const TERRITORIO = ['seccionado'];
 const esPdf = u => /\.pdf$/i.test(u);
 const ancla = (texto, url, titulo) => `<a href="${esc(url)}" target="_blank" rel="noopener"${titulo ? ` title="${esc(titulo)}"` : ''}>${esc(texto)}</a>`;

 // texto de cada fuente: el Atlas de renta y el Censo Anual, con sus tablas una a una; las demás, su «pie»
 const textos = E => {
  const a = M.fuentes.adrh, c = M.fuentes.censo, tb = f => lista(f.tablas.map(t => t.tabla)), datos = {
   adrh: `Renta y desigualdad: INE, Atlas de distribución de renta de los hogares (ADRH), tablas ${tb(a)}, ${rango(a.anios)}, consulta del ${fechas(a.consulta)}`,
   censo: `Población, estudios y ocupación: INE, Censo Anual de Población, tablas ${tb(c)}, ${rango(c.anios)}, consulta del ${fechas(c.consulta)}${(c.aportado || []).length ? `, ficheros aportados el ${fechas(c.aportado)}` : ''}`};
  for (const [k, f] of Object.entries(M.fuentes)) if (f.pie) datos[k] = f.pie;
  const terr = {};
  for (const [k, f] of Object.entries(E.fuentes)) if (f.pie) (TERRITORIO.includes(k) ? terr : datos)[k] ??= f.pie;
  for (const n of NIV) if (n.fuente.pie) terr[n.id] = `${may(n.plural_corto)}: ${fuenteT(n.id, n.fuente.pie)}`;
  const puesto = k => (ORDEN.indexOf(k) + 1) || ORDEN.length + 1;
  return {datos: Object.entries(datos).sort((x, y) => puesto(x[0]) - puesto(y[0])), terr: Object.entries(terr)};
 };

 // un guion: rótulo en negrita, texto con sus enlaces y las tablas del INE enlazadas por su número
 const guion = (E, id, t, sueltos) => {
  const f = E.fuentes[id] || {}, T = E.tablas_ine, corte = t.indexOf(': ') + 1, R = [], fuera = [];
  const libre = (a, b) => R.every(r => b <= r.a || a >= r.b);
  for (const x of f.enlaces || []) {
   let i = t.indexOf(x.texto, corte);
   while (i >= 0 && !libre(i, i + x.texto.length)) i = t.indexOf(x.texto, i + 1);
   if (i < 0) fuera.push(x); else R.push({a: i, b: i + x.texto.length, h: ancla(x.texto, x.url) + (esPdf(x.url) ? ' (PDF)' : '')});
  }
  for (const m of t.matchAll(/\b\d{5}\b/g)) if (T.titulos[m[0]] && libre(m.index, m.index + 5))
   R.push({a: m.index, b: m.index + 5, h: ancla(m[0], T.url.replace('{tabla}', m[0]), `Tabla ${m[0]}: ${T.titulos[m[0]]}`)});
  sueltos.push(...fuera);
  let h = corte ? `<b>${esc(t.slice(0, corte))}</b>` : '', i = corte;
  for (const r of R.sort((p, q) => p.a - q.a)) { h += esc(t.slice(i, r.a)) + r.h; i = r.b }
  h += esc(t.slice(i)) + '.';
  const mas = [...(f.mas || []), ...(fuera.length ? [{rotulo: 'Enlaces', enlaces: fuera}] : [])];
  for (const m of mas) h += `<div>${esc(m.rotulo)}${m.enlaces.every(x => esPdf(x.url)) ? ' (PDF)' : ''}: ${m.enlaces.map(x => ancla(x.texto, x.url) + (x.nota ? ` (${esc(x.nota)})` : '')).join(', ')}${m.nota ? `; ${esc(m.nota)}` : ''}.</div>`;
  return `<li data-f="${esc(id)}">${h}</li>`;
 };

 const pinta = (E, aviso) => {
  const el = $('fuel'), d = $('fuentes'), sueltos = [], T = textos(E), ul = L => `<ul>${L.map(([k, t]) => guion(E, k, t, sueltos)).join('')}</ul>`;
  el.innerHTML = `<section aria-labelledby="fue-d"><h2 id="fue-d">Datos</h2>${ul(T.datos)}</section><section aria-labelledby="fue-t"><h2 id="fue-t">Ámbitos territoriales</h2>${ul(T.terr)}</section>
   <p>${aviso ? esc(aviso) : `Los enlaces se abren en una pestaña nueva; comprobados el ${esc(fechas([E.comprobado]))}.`} Versión del ${esc(fechas([FECHA_V]))}; la pestaña <button type="button" class="lnk">Método</button> recoge fuentes, comprobaciones y cautelas.</p>`;
  d.dataset.sueltos = sueltos.length;
  el.querySelector('button.lnk').onclick = async () => { S.b = 'metodo'; await go(); const t = $('m-fuentes'); if (!t) return;
   abrirM(t, true); t.scrollIntoView({block: 'start'}); (t.querySelector('h3 button.mpl') || t.querySelector('h3'))?.focus({preventScroll: true}) };
 };

 // el texto está desde el principio; los enlaces y las tres fuentes que solo describe datos/enlaces.json llegan con ese fichero
 const SIN = {fuentes: {}, tablas_ine: {url: '', titulos: {}}};
 if ($('fuentes')) {
  pinta(SIN, 'Cargando los enlaces.');
  fetch('datos/enlaces.json').then(r => { if (!r.ok) throw new Error('datos/enlaces.json ' + r.status); return r.json() })
   .then(E => pinta(E), e => pinta(SIN, `No se pudieron cargar los enlaces (${e.message}): falta también la mención de las fuentes que solo describe ese fichero.`));
 }
}
