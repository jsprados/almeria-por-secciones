// ATLAS ALMERÍA · js/informe.js
// Informe de barrio, de zona ERACIS y de sección: en la Ficha de un barrio de la capital o de una zona ERACIS, una caja más con su posición
// entre los demás, su cambio desde el primer año con dato y el tipo de trayectoria de sus secciones; en la de una sección, sus valores
// frente al distrito, el municipio y la provincia. Solo lee datos ya publicados en la página; no calcula agregados. Lo carga js/carga.js antes de js/salida.js; si algo falla, la Ficha sigue como estaba.
try {
 const INFI = ['pob', 'ext', 'edad', 'cm65', 'rnp', 'rnh', 'r60', 'u10', 'capar', 'cedsup'];
 // ámbitos propios con informe y las palabras que cambian entre ellos
 const INFN = {
  barrio: { tit: 'Informe del barrio', col: 'Barrio', puesto: 'Puesto entre los barrios', todos: n => `los ${n} barrios de la capital`, otros: 'los demás barrios', del: 'del barrio' },
  eracis: { tit: 'Informe de la zona ERACIS', col: 'Zona', puesto: 'Puesto entre las zonas', todos: n => `las ${n} zonas ERACIS de la provincia`, otros: 'las demás zonas', del: 'de la zona' } };
 let infGen = -1;
 // valor con dato de una unidad en un año, con la fuente de ese año
 const infV = (k, lv, c, y) => { const s = srcFor(IND[k], lv, y), r = s ? recF(s.f, lv, c, y) : null; return { s, r, ok: st(r) === 'ok' && typeof r[0] === 'number' } };
 // puesto de una unidad entre codes, con el mismo orden que el ranking: las cotas entran en su extremo cuando es seguro (D2).
 // H21 (Auditoría 6): los códigos de otros años que ya no son unidades y ese año no tienen dato no se cuentan como «fuera»
 const puestoEn = (f, lv, y, codes, c) => { const R = x => recF(f, lv, x, y), cs = codes.filter(x => R(x) && (U[x] || st(R(x)) !== 'nd')), O = ordenar(R, cs, extremos(f, lv, y));
  if (!O.pt.has(c)) return null; const e = O.emp(c), p = O.pt.get(c); return { t: `${O.rg(c)} de ${O.ok.length}`, p, q: p + e - 1, n: O.ok.length, fuera: cs.length - O.ok.length } };
 // primer año con dato de la unidad en la fuente s, aunque ese año la página enseñe otra: el cambio recorre la serie entera
 const primero = (s, lv, c) => { const v = y => { const r = recF(s.f, lv, c, y); return st(r) === 'ok' && typeof r[0] === 'number' ? r[0] : null }, y = srcYears(s, lv).find(y => v(y) != null); return y == null ? null : { y, v: v(y) } };
 // cambio entre dos años: en puntos para porcentajes, en la unidad para años y edades, en porcentaje para el resto
 const cs = x => (Math.abs(x) < 0.05 ? '' : x > 0 ? '+' : '−') + nf(Math.abs(x), 1);
 const cambioT = (I, a, b) => { const d = a - b; if (/%/.test(I.u)) return `${cs(d)} puntos`; if (/años/.test(I.u)) return `${cs(d)} años`; if (!b) return ''; return `${cs(100 * d / b)} %` };
 async function informe() {
  const v = $('view'), c = S.c, lv = U[c]?.l, N = INFN[lv]; if (S.b !== 'ficha' || !N || !v || $('infb')) return;
  const g = GEN; if (infGen === g) return; infGen = g;
  const ks = INFI.filter(k => IND[k] && okLev(IND[k], lv));
  await Promise.all([...ks.map(loadInd), loadInd('ittipo')]); if (g !== GEN || S.b !== 'ficha' || S.c !== c || $('infb')) return;
  const mun = parents(c).find(x => U[x]?.l === 'municipio'), filas = [], extremos = [], sinValor = [];
  const cl = LV[lv].clave, secs = kids('seccion').filter(x => U[x][cl] === c);
  // indicador sin valor en su último año: se dice por qué, con la cota de la unidad, si la tiene, y lo que publica la fuente para cada sección
  for (const k of ks) { const I = IND[k], ys = yearsFor(I, lv), yL = ys[ys.length - 1]; if (!yL) continue;
   const uL = infV(k, lv, c, yL), cotaU = ['ci', 'cs'].includes(st(uL.r)) ? `${fmt(I, uL.r)}; ` : ''; if (uL.ok) continue;
   const sS = srcFor(I, 'seccion', yL); if (!sS) continue;
   const rs = secs.map(x => recF(sS.f, 'seccion', x, yL)), n = { ok: 0, ci: 0, cs: 0, oc: 0, nd: 0 }; rs.forEach(x => { const e = st(x); n[e in n ? e : 'nd']++ });
   const cotas = rs.filter(x => ['ci', 'cs'].includes(st(x))).map(x => fmt(I, x)), sola = secs.length === 1, cu = q => sola ? '' : `${q} `;
   if (!n.ci && !n.cs && !n.oc) continue;
   sinValor.push(`${I.t}, ${perC(yL)}: ${cotaU}${sola ? 'su única sección, ' : `de sus ${secs.length} secciones, `}${[n.ok ? cu(n.ok) + 'con valor publicado' : '', n.ci + n.cs ? `${cu(n.ci + n.cs)}solo con cota del INE (${cotas.join('; ')})` : '', n.oc ? `${cu(n.oc)}oculta${n.oc === 1 ? '' : 's'} por secreto estadístico` : '', n.nd ? cu(n.nd) + 'sin dato' : ''].filter(Boolean).join(', ')}`) }
  for (const k of ks) { const I = IND[k], ys = yearsFor(I, lv); const yU = [...ys].reverse().find(y => infV(k, lv, c, y).ok); if (!yU) continue;
   const u = infV(k, lv, c, yU), p0 = primero(u.s, lv, c);
   const m = mun ? infV(k, 'municipio', mun, yU) : null, pr = infV(k, RAIZ, RC, yU), ps = puestoEn(u.s.f, lv, yU, kids(lv), c);
   const cambio = p0 && p0.y !== yU ? cambioT(I, u.r[0], p0.v) : '';
   filas.push([I.t, fmt(I, u.r), m && m.ok ? fmt(I, m.r) : 'sin dato', pr.ok ? fmt(I, pr.r) : 'sin dato', ps ? ps.t : '', cambio ? `${cambio} (desde ${perC(p0.y)})` : '', perC(yU)]);
   if (ps && ps.n > 4) extremos.push([Math.min(ps.p - 1, ps.n - ps.q), I.t, ps]) }
  // tipo de trayectoria de sus secciones (índice propio; solo secciones comparables)
  const T = {};
  for (const x of secs) { const r = recF('ittipo', 'seccion', x, '2024'); const t = st(r) === 'ok' ? catN(r[0]) : 'no calculable o sin dato'; T[t] = (T[t] || 0) + 1 }
  extremos.sort((a, b) => a[0] - b[0]);
  const dest = extremos.slice(0, 3).map(([, t, ps]) => `${t}: puesto ${ps.p === ps.q ? ps.p : ps.p + '–' + ps.q} de ${ps.n}`);
  const html = `<div class="box" id="infb"><h2 class="mt">${N.tit}: ${esc(nm(c))}</h2>
 <p class="meta">Posición entre ${N.todos(kids(lv).length)} (1 es el valor más alto; no es un juicio: en unos indicadores más es mejor y en otros, peor), comparación con ${mun ? esc(nm(mun)) : 'el municipio'} y la provincia y cambio desde el primer año con dato ${N.del} en la misma fuente. Los valores ${N.del} son agregados propios de sus secciones.</p>
 ${dest.length ? `<p><b>Donde más se aparta de ${N.otros}.</b> ${esc(dest.join('; '))}.</p>` : ''}
 <div class="scroll" tabindex="0" role="region" aria-label="Tabla del informe, desplazable"><table id="inf"><caption class="meta" style="text-align:left;padding:0 0 6px">${esc(nm(c))}: valores del último año con dato de cada indicador.</caption><thead><tr><th scope="col">Indicador</th><th scope="col" class="r">${N.col}</th><th scope="col" class="r">${esc(mun ? nm(mun) : 'Municipio')}</th><th scope="col" class="r">Provincia</th><th scope="col" class="r">${N.puesto}</th><th scope="col" class="r">Cambio</th><th scope="col" class="r">Año</th></tr></thead>
 <tbody>${filas.map(f => `<tr><th scope="row">${esc(f[0])}</th>${f.slice(1).map(x => `<td class="r">${esc(x)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>
 ${sinValor.length ? `<p class="meta" style="margin-top:8px"><b>Sin valor exacto ${N.del}</b> (alguna de sus secciones solo tiene cota o está oculta; si todas tienen valor o una cota del mismo signo, se da la cota ${N.del}, con «≤» o «≥»): ${esc(sinValor.join('. '))}. Los valores de cada sección están en su ficha.</p>` : ''}
 ${secs.length ? `<p class="meta" style="margin-top:8px"><b>Trayectoria de ${secs.length === 1 ? 'su sección' : `sus ${secs.length} secciones`}</b> (índice propio, bloque Trayectoria): ${esc(Object.entries(T).sort((a, b) => b[1] - a[1]).map(([t, n]) => `${t}, ${n}`).join('; '))}.</p>` : ''}</div>`;
  const cajas = v.querySelectorAll('.box'); (cajas.length > 1 ? cajas[cajas.length - 1] : v.lastElementChild || v).insertAdjacentHTML('beforebegin', html) }
 // ---------- informe de la sección: la misma caja en la Ficha de una sección censal. Valores publicados por el INE (o el IECA) para
 // la sección y para las unidades que la contienen, puesto entre las secciones de su municipio y de la provincia con el mismo orden
 // del ranking (D2 incluido) y cambio desde el primer año con valor. Las cotas se muestran con su signo y no se comparan.
 let infsGen = -1;
 const infR = (k, lv, c, y) => { const s = srcFor(IND[k], lv, y); return s ? { s, r: recF(s.f, lv, c, y) } : { s: null, r: null } };
 const vTxt = (I, r) => r ? fmt(I, r) : 'sin dato';
 async function informeSeccion() {
  const v = $('view'), c = S.c; if (S.b !== 'ficha' || U[c]?.l !== 'seccion' || !v || $('infb')) return;
  const g = GEN; if (infsGen === g) return; infsGen = g;
  const ks = INFI.filter(k => IND[k] && okLev(IND[k], 'seccion'));
  await Promise.all([...ks.map(loadInd), ...(IND.ittipo ? [loadInd('ittipo')] : [])]); if (g !== GEN || S.b !== 'ficha' || S.c !== c || $('infb')) return;
  const ps = parents(c), en = ['barrio', 'eracis'].map(l => [l, ps.find(x => U[x]?.l === l)]).filter(([, x]) => x), dis = ps.find(x => U[x]?.l === 'distrito'), mun = ps.find(x => U[x]?.l === 'municipio'), clM = LV.municipio?.clave;
  const filas = [], extremos_ = [], conCota = [];
  for (const k of ks) { const I = IND[k], ys = yearsFor(I, 'seccion'); if (!ys.length) continue;
   // último año en que la fuente trae algo para la sección (dato, cota u oculto); si no hay ninguno, el último de la serie
   const yL = [...ys].reverse().find(y => { const x = st(infR(k, 'seccion', c, y).r); return x !== 'nd' }) || ys[ys.length - 1];
   const u = infR(k, 'seccion', c, yL); if (!u.s) continue; const x = st(u.r);
   const col = lv => { const q = lv === RAIZ ? RC : lv === 'distrito' ? dis : mun; if (!q) return 'sin dato'; const w = infR(k, lv, q, yL); return w.s ? vTxt(I, w.r) : 'sin dato' };
   let val = vTxt(I, u.r);
   // recuento: su peso en el municipio, no la diferencia (regla 6)
   if ((I.parte || k === 'pob') && x === 'ok' && mun) { const m = infR(k, 'municipio', mun, yL); if (st(m.r) === 'ok' && m.r[0] > 0) val += ` (${nf(100 * u.r[0] / m.r[0], 1)} % del municipio)` }
   let pst = '';
   if (typeof u.r?.[0] === 'number' && ['ok', 'ci', 'cs'].includes(x)) { const D = cache['d:' + u.s.f], todas = Object.keys(D.valores.seccion || {}), delM = clM ? todas.filter(z => U[z]?.[clM] === mun) : [];
    const rM = delM.length > 1 ? puestoEn(u.s.f, 'seccion', yL, delM, c) : null, rP = puestoEn(u.s.f, 'seccion', yL, todas, c);
    pst = [rM ? `${rM.t} en el municipio` : '', rP ? `${rP.t} en la provincia` : ''].filter(Boolean).join('; ');
    if (rP && rP.fuera) pst += ` (${nf(rP.fuera)} fuera por cota, oculto o sin dato)`;
    if (rP && rP.n > 4) extremos_.push([Math.min(rP.p - 1, rP.n - rP.q), I.t, rP]) }
   if (!pst) pst = x === 'oc' ? 'oculto: no se ordena' : x === 'ci' || x === 'cs' ? 'cota fuera de ordenación' : '';
   if (x === 'ci' || x === 'cs') conCota.push(I.t);
   let cambio = '';
   if (x === 'ok') { const p0 = primero(u.s, 'seccion', c), t = p0 && p0.y !== yL ? cambioT(I, u.r[0], p0.v) : ''; if (t) cambio = `${t} (desde ${perC(p0.y)})` }
   filas.push([I.t, val, col('distrito'), col('municipio'), col(RAIZ), pst, cambio, perC(yL)]) }
  const T = IND.ittipo ? recF('ittipo', 'seccion', c, '2024') : null, tray = st(T) === 'ok' ? catN(T[0]) : null;
  extremos_.sort((a, b) => a[0] - b[0]);
  const dest = extremos_.filter(([d, , r]) => d < r.n / 10).slice(0, 3).map(([, t, r]) => `${t}: puesto ${r.p === r.q ? r.p : r.p + '–' + r.q} de ${r.n}`);
  const nS = mun && clM ? kids('seccion').filter(z => U[z][clM] === mun).length : 0;
  const html = `<div class="box" id="infb"><h2 class="mt">Informe de la sección: ${esc(nm(c))}${en.length ? ` (${esc(en.map(([l, x]) => l === 'barrio' ? unidadT('barrio {n}', x) : `zona ERACIS ${nm(x)}`).join('; '))})` : ''}</h2>
 <p class="meta">Valores que publica la fuente para la sección${dis ? `, su distrito (${esc(nm(dis))})` : ''}${mun ? `, su municipio (${esc(nm(mun))}${nS ? `, ${nf(nS)} ${nS === 1 ? 'sección' : 'secciones'}` : ''})` : ''} y la provincia, en el último año con valor de cada indicador. El puesto ordena las secciones con valor publicado (1 es el valor más alto; no es un juicio: en unos indicadores más es mejor y en otros, peor) con la regla del ranking; las cotas solo entran en su extremo cuando la fuente lo garantiza.</p>
 ${dest.length ? `<p><b>Donde más se aparta de las demás secciones de la provincia.</b> ${esc(dest.join('; '))}.</p>` : ''}
 <div class="scroll" tabindex="0" role="region" aria-label="Tabla del informe, desplazable"><table id="inf"><caption class="meta" style="text-align:left;padding:0 0 6px">${esc(nm(c))}: valores del último año con dato de cada indicador.</caption><thead><tr><th scope="col">Indicador</th><th scope="col" class="r">Sección</th><th scope="col" class="r">${esc(dis ? nm(dis) : 'Distrito')}</th><th scope="col" class="r">${esc(mun ? nm(mun) : 'Municipio')}</th><th scope="col" class="r">Provincia</th><th scope="col" class="r">Puesto entre las secciones</th><th scope="col" class="r">Cambio</th><th scope="col" class="r">Año</th></tr></thead>
 <tbody>${filas.map(f => `<tr><th scope="row">${esc(f[0])}</th>${f.slice(1).map(x => `<td class="r">${esc(x)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>
 <p class="meta" style="margin-top:8px">${conCota.length ? `<b>Con cota</b> (≤ o ≥: el valor real es igual o menor, o igual o mayor; no se calcula diferencia): ${esc(conCota.join(', '))}. ` : ''}El cambio solo se da entre años con valor publicado de la misma tabla; el contorno de la sección puede haber cambiado entre esos años, así que para una evolución robusta conviene mirar el distrito o el municipio.</p>
 ${IND.ittipo ? `<p class="meta" style="margin-top:8px"><b>Trayectoria</b> (índice propio, bloque Trayectoria): ${tray ? esc(tray) : 'sin índice: la sección no tiene valores publicados suficientes en las dos ventanas (las cotas no entran)'}.</p>` : ''}</div>`;
  const cajas = v.querySelectorAll('.box'); (cajas.length > 1 ? cajas[cajas.length - 1] : v.lastElementChild || v).insertAdjacentHTML('beforebegin', html) }
 new MutationObserver(() => { const f = U[S.c]?.l === 'seccion' ? informeSeccion : informe; f().catch(e => { try { console.warn('js/informe.js: ' + e.message) } catch (x) {} }) }).observe($('view'), { childList: true, subtree: false });
} catch (e) { try { console.warn('js/informe.js: ' + e.message) } catch (x) {} }
