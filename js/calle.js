// Almería por secciones · js/calle.js
// «Buscar por calle»: de una dirección (municipio, vía y número) a su sección censal, con el Callejero del Censo
// Electoral del INE de enero de 2026 (datos/callejero.json, que genera scripts/atlas-callejero/genera_callejero.py).
// El fichero se carga solo al abrir la herramienta. No se geocodifica ni se envía la dirección a ningún sitio: la
// búsqueda se hace en el navegador sobre los tramos de numeración que publica el INE.
{
 let CJ = null, CJP = null, CIX = null;
 const sinA = s => String(s).normalize('NFD').replace(/[\u0300-\u036f]/g, '').toUpperCase().replace(/[^A-Z0-9Ñ ]+/g, ' ').replace(/\s+/g, ' ').trim();
 // «REAL (LA)» del INE se busca también como «LA REAL»
 const conArt = n => { const m = /^(.*) \(([^)]+)\)$/.exec(n); return m ? m[2] + ' ' + m[1] : n; };
 const tipoN = t => (CJ.tipos[t] || t || '').toLowerCase();
 const nomVia = v => { const n = conArt(v[2]); return (v[1] ? tipoN(v[1]) + ' ' : '') + n; };
 const munN = m => (typeof nmINE === 'function' && U[m]) ? nmINE(m) : (U[m] ? U[m].n : m);
 const carga = () => CJP || (CJP = fetch('datos/callejero.json').then(r => { if (!r.ok) throw new Error('datos/callejero.json ' + r.status); return r.json(); }).then(j => {
  CJ = j; CIX = [];
  for (const [m, vs] of Object.entries(j.m)) vs.forEach((v, i) => CIX.push({ m, i, w: sinA(v[2] + ' ' + (j.tipos[v[1]] || v[1])).split(' ') }));
  return j;
 }));
 const estilo = document.createElement('style');
 estilo.textContent = `.calb{font:inherit;font-size:13px;color:var(--ink);background:none;border:0;padding:2px 0;margin-top:3px;text-decoration:underline;text-underline-offset:3px;cursor:pointer;min-height:24px}
.calp{background:var(--pan);border-bottom:1px solid var(--line);padding-top:10px;padding-bottom:12px}
.calp h2{font-size:17px;margin:0 0 4px}.calp form{display:grid;grid-template-columns:minmax(10em,15em) minmax(12em,1fr) 7em auto;gap:8px 12px;align-items:end;max-width:1100px}
.calp form button,.calp .calr button{font:inherit;font-size:15px;min-height:44px;padding:4px 12px;border:1px solid var(--ink);border-radius:6px;background:var(--ink);color:var(--pan);cursor:pointer}
.calp .calr button{background:transparent;color:var(--ink);border-color:var(--line);min-height:36px;font-size:14px}
.calp .calr{margin-top:10px;max-width:1100px}.calp .calr ul{list-style:none;padding:0;margin:6px 0}.calp .calr li{padding:6px 0;border-top:1px solid var(--line);display:flex;flex-wrap:wrap;gap:4px 14px;align-items:center}
.calp .calr li b{font-weight:600}.calp .calx{float:right;min-width:44px;min-height:44px;border:1px solid var(--line);border-radius:6px;background:var(--pan);color:var(--ink);font-size:22px;cursor:pointer}
@media (max-width:700px){.calp form{grid-template-columns:1fr 1fr}.calp form .calv{grid-column:1/-1}}`;
 document.head.appendChild(estilo);
 const srch = document.querySelector('.srch');
 const bt = document.createElement('button'); bt.type = 'button'; bt.id = 'calb'; bt.className = 'calb'; bt.textContent = 'Buscar la sección de una calle';
 bt.setAttribute('aria-expanded', 'false'); bt.setAttribute('aria-controls', 'calp');
 srch.appendChild(bt);
 const P = document.createElement('section'); P.id = 'calp'; P.className = 'calp band'; P.hidden = true; P.setAttribute('aria-labelledby', 'calh');
 document.querySelector('#barra .bar').after(P);
 const opM = () => Object.keys(U).filter(c => U[c].l === 'municipio').sort((a, b) => QCOL.compare(munN(a), munN(b))).map(c => `<option value="${c}">${esc(munN(c))}</option>`).join('');
 const pinta = () => {
  P.innerHTML = `<button type="button" class="calx" id="calx" aria-label="Cerrar la búsqueda por calle">×</button><h2 id="calh">Buscar la sección de una calle</h2>
<p class="meta">Escribe la vía y, si quieres, el número del portal. La sección sale del Callejero del Censo Electoral del INE (enero de 2026), que asigna cada tramo de numeración de una vía a una sección del seccionado de 2026, el que dibuja el mapa. La búsqueda se hace en esta página: la dirección no se envía a ningún sitio.</p>
<form id="calf" autocomplete="off"><div><label class="lbl" for="calm">Municipio</label><select id="calm"><option value="">Todos</option>${opM()}</select></div>
<div class="calv"><label class="lbl" for="calt">Vía (sin el tipo: «Real», «Mar», «Federico García Lorca»)</label><input id="calt" type="text" spellcheck="false"></div>
<div><label class="lbl" for="caln">Número</label><input id="caln" type="text" inputmode="numeric" placeholder="s/n"></div><div><button type="submit">Buscar</button></div></form>
<div class="calr" id="calr" aria-live="polite"></div>`;
  $('calx').onclick = cierra;
  $('calf').onsubmit = ev => { ev.preventDefault(); busca(); };
  if (S.c && U[S.c]) { const m = U[S.c].l === 'municipio' ? S.c : U[S.c].m; if (m && U[m]?.l === 'municipio') $('calm').value = m; }
 };
 const abre = () => { if (!P.innerHTML) pinta(); P.hidden = false; bt.setAttribute('aria-expanded', 'true'); $('calt').focus(); carga().catch(e => { $('calr').textContent = 'No se pudo cargar el callejero (' + e.message + ').'; }); };
 const cierra = () => { P.hidden = true; bt.setAttribute('aria-expanded', 'false'); bt.focus(); };
 bt.onclick = () => (P.hidden ? abre() : cierra());
 P.addEventListener('keydown', ev => { if (ev.key === 'Escape') cierra(); });
 const secTxt = c => { const u = U[c]; return u ? esc(u.n) : esc(c); };
 // tramos de la vía que contienen el número: misma paridad y número entre el inferior y el superior
 const casa = (t, n) => t[1] !== 0 && n % 2 === t[1] % 2 && t[2] <= n && n <= t[4];
 const busca = async () => {
  const R = $('calr');
  try { await carga(); } catch (e) { R.textContent = 'No se pudo cargar el callejero (' + e.message + ').'; return; }
  const m = $('calm').value, q = sinA($('calt').value), nt = $('caln').value.trim(), sn = /^s\s*\/?\s*n$/i.test(nt);
  const n = sn || nt === '' ? null : parseInt(nt, 10);
  if (!q) { R.textContent = 'Escribe el nombre de la vía.'; return; }
  if (nt && !sn && !(n > 0)) { R.textContent = 'El número debe ser un número de portal (por ejemplo, 15) o «s/n».'; return; }
  const ws = q.split(' ');
  // primero las vías cuyo nombre es exactamente el buscado (con o sin artículo), después las que empiezan por él
  const pesa = x => { const v = CJ.m[x.m][x.i], a = sinA(v[2]), b = sinA(conArt(v[2])), c = sinA(v[2].replace(/\s*\([^)]*\)$/, '')); return a === q || b === q || c === q ? 0 : a.startsWith(q) || b.startsWith(q) ? 1 : 2; };
  const xs = CIX.filter(x => (!m || x.m === m) && ws.every(w => x.w.some(p => p.startsWith(w)))).map(x => [pesa(x), x]).sort((a, b) => a[0] - b[0] || QCOL.compare(CJ.m[a[1].m][a[1].i][2], CJ.m[b[1].m][b[1].i][2])).map(a => a[1]);
  if (!xs.length) { R.innerHTML = `<p>Ninguna vía del callejero coincide con «${esc($('calt').value)}»${m ? ' en ' + esc(munN(m)) : ''}. Prueba con una palabra del nombre o sin el tipo de vía.</p>`; return; }
  const MAX = 40, filas = [];
  let nSin = 0;
  for (const x of xs.slice(0, MAX)) {
   const v = CJ.m[x.m][x.i], lug = CJ.lugares[x.m];
   let ts = v[3];
   let aviso = '';
   if (n != null) { ts = v[3].filter(t => casa(t, n)); if (!ts.length) { const s0 = v[3].filter(t => t[1] === 0); if (s0.length) { ts = s0; aviso = 'Esta vía solo tiene tramos sin numeración en el callejero.'; } } }
   else if (sn) { const s0 = v[3].filter(t => t[1] === 0); if (s0.length) ts = s0; }
   if (!ts.length) { nSin++; continue; }
   const porS = new Map();
   for (const t of ts) { const c = x.m + t[0]; if (!porS.has(c)) porS.set(c, []); porS.get(c).push(t); }
   const tramo = t => t[1] === 0 ? 'sin numeración' : `${t[1] === 1 ? 'impares' : 'pares'} del ${t[2]}${t[3]}${t[4] === 9999 ? ' en adelante' : ' al ' + t[4] + t[5]}`;
   const lugares = [...new Set(ts.map(t => lug[t[6]]))];
   const cps = [...new Set(ts.map(t => t[7]).filter(c => c !== '00000'))];
   const letra = ts.some(t => t[3] || t[5]) && porS.size > 1;
   filas.push(`<li><span><b>${esc(nomVia(v))}</b>${n != null ? ', ' + n : sn ? ', s/n' : ''} · ${esc(munN(x.m))} (${esc(lugares.join('; '))})${cps.length ? ' · CP ' + cps.join(', ') : ''}</span>
<span>${[...porS].map(([c, tt]) => `<button type="button" data-c="${c}">Sección ${secTxt(c)}</button> <small class="meta">${esc(tt.map(tramo).join('; '))}</small>`).join(' ')}</span>
${porS.size > 1 ? `<small class="meta">${n != null ? (letra ? 'El número cae en tramos de secciones distintas que el INE separa por la letra del portal (por ejemplo, 12 A y 12 B): elige la que corresponda.' : 'El número cae en más de una sección: el callejero repite el tramo en varias.') : `La vía cruza ${porS.size} secciones; escribe el número para saber cuál.`}</small>` : ''}${aviso ? `<small class="meta">${aviso}</small>` : ''}</li>`);
  }
  R.innerHTML = `<p class="meta">${nf(xs.length)} ${xs.length === 1 ? 'vía coincide' : 'vías coinciden'}${xs.length > MAX ? `; se muestran las ${MAX} primeras, afina el nombre o elige municipio` : ''}${nSin ? `; ${nf(nSin)} de ellas no ${nSin === 1 ? 'tiene' : 'tienen'} tramo con el número ${n}` : ''}.</p><ul>${filas.join('')}</ul>
<p class="meta">Fuente: INE, Callejero del Censo Electoral, enero de 2026 (referencia 31-12-2025), consulta del ${esc(CJ.procedencia.consulta.split('-').reverse().join('-'))}. El callejero asigna tramos de numeración a secciones; un portal concreto puede no existir aunque su número caiga en un tramo. Seccionado cedido por el Instituto Nacional de Estadística.</p>`;
  R.querySelectorAll('button[data-c]').forEach(b => b.onclick = () => { const c = b.dataset.c; if (!U[c]) return; P.hidden = true; bt.setAttribute('aria-expanded', 'false'); S.c = c; S.l = U[c].l; go(); });
 };
}
