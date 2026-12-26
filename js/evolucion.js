// ATLAS ALMERÍA · js/evolucion.js
// Evolución, pirámide y Buscar.
// Script clásico: lo carga js/carga.js, en orden, cuando ya están M (manifiesto) y UJ (unidades).
// ---------- evolución (E9): colores fijos por papel, provincia siempre, la unidad siempre en la leyenda
// fuente abreviada de cada punto de la serie (antes, todo lo que no era Atlas ni elecciones se rotulaba «Censo»)
const FTE_C={adrh:'Atlas',censo:'Censo',padron:'Padrón',epabra:'IECA, EPABRA',alq:'SERPAVI',sima:'IECA, SIMA',simap:'IECA, SIMA',vt:'INE, viviendas turísticas',est:'IECA, Directorio',degurba:'IECA, DEGURBA',degurbam:'IECA, grado de urbanización'};
// con varias fuentes, el trazo es el de su orden en el indicador, y qué población mide cada una
const TRAZOS=['','6 4','10 3 2 3'],TRAZON=['continua','discontinua','de raya y punto'],QUE_MIDE={adrh:'el Atlas, la población de las viviendas familiares',censo:'el Censo, la población residente a 1 de enero',padron:'el Padrón, la inscrita en los municipios a 1 de enero'};
const muestraT=(col,d)=>`<svg class="sw tz" viewBox="0 0 18 13" aria-hidden="true" focusable="false"><path d="M0 6.5H18" stroke="${col}" stroke-width="2.6"${d?` stroke-dasharray="${d}"`:''}/></svg>`;
const fteC=(s,p)=>s.g==='elec'?(s.tabla||(/^a/.test(String(p))?'SIEL':'Ministerio del Interior')):(FTE_C[s.g]||s.g);
function marcas(lo,hi){const r=hi-lo||Math.abs(hi)||1,e=Math.pow(10,Math.floor(Math.log10(r/5))),m=r/5/e,p=(m<1.5?1:m<2.25?2:m<3.5?2.5:m<7.5?5:10)*e;const a=Math.floor(
 lo/p)*p,b=Math.ceil(hi/p)*p,t=[];for(let v=a;v<=b+p/2;v+=p)t.push(+v.toFixed(10));return {t,p}}
// decimales que hacen falta para escribir las marcas sin redondearlas: con paso 2,5, la de 22,5 no puede leerse 23
const decPaso=p=>{let d=0;while(d<4&&Math.abs(p*10**d-Math.round(p*10**d))>1e-6)d++;return d};
const unidadEje=I=>I.f===eur?' €':I.f===pct||I.pp&&/%/.test(I.u)?' %':I.u==='años'?' años':I.u==='veces'?' veces':'';
function resumenEstados(sts,ys){const g={};sts.forEach((x,i)=>{if(x==='ok')return;const k=x==='ci'||x==='cs'?'acotada':x==='oc'?'oculta':x==='nc'?`no calculable`:x==='np'?`no procede`:`sin dato`;(g[k]??=[]).push(ys[i])});return Object.entries(g).map(([k,a])=>{const t=todosAnios(a)?tramos(a.map(Number)):a.map(perC);return `${k} ${t.length===1&&t[
 0].includes(' a ')?'de '+t[0]:'en '+lista(t)}`}).join('; ')}
// M15: control «Comparar con otra unidad»: lista de todas las unidades, con su nivel; la elección viaja en la dirección (~v=)
function cmpCtl(){return `<div class="cmpv"><label class="lbl" for="cmpq">Comparar con otra unidad</label><div class="cmpf"><input id="cmpq" type="text" list="cmpl" autocomplete="off" spellcheck="false" value="${CMPV&&U[CMPV]?esc(cmpNom(CMPV)):''}" aria-describedby="cmph"><button type="button" class="ch" id="cmpa">Comparar</button>${CMPV?'<button type="button" class="ch" id="cmpx">Quitar</button>':''}</div><small id="cmph" class="meta">Cualquier unidad de cualquier nivel; su línea se dibuja en morado y entra en la tabla de datos. Solo se comparan valores publicados del mismo indicador.</small><p id="cmpe" class="err" role="alert"></p></div>`}
const cmpNom=c=>`${nm(c)} (${LVN[U[c].l]})`;
let CMPI=null;
function cmpEngancha(fn){const q=$('cmpq');if(!q)return;
 if(!$('cmpl')){const d=document.createElement('datalist');d.id='cmpl';document.body.appendChild(d)}
 if(!CMPI){CMPI=new Map();for(const c of Object.keys(U))CMPI.set(cmpNom(c).toLowerCase(),c);$('cmpl').innerHTML=[...Object.keys(U)].sort((a,b)=>nmINE(a).localeCompare(nmINE(b),'es')).map(c=>`<option value="${esc(cmpNom(c))}"></option>`).join('')}
 const pon=v=>{const f={id:v?'cmpx':'cmpq'};CMPV=v;marcaH();if(fn)Promise.resolve(fn()).then(()=>reFoco(f));else{evolucion();reFoco(f)}};
 const ap=()=>{const t=q.value.trim().toLowerCase();if(!t){pon(null);return}const c=CMPI.get(t)||(U[q.value.trim()]?q.value.trim():null)||[...CMPI].find(([k])=>k.startsWith(t))?.[1];
  if(!c){$('cmpe').textContent='No encuentro esa unidad: elige una de la lista.';return}if(c===S.c){$('cmpe').textContent='Es la unidad elegida: elige otra.';return}pon(c)};
 $('cmpa').onclick=ap;q.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();ap()}};q.onchange=()=>{if(CMPI.get(q.value.trim().toLowerCase()))ap()};
 if($('cmpx'))$('cmpx').onclick=()=>pon(null)}
// P07: clase de cada sección y distrito en cada seccionado de 2012 a 2026 (igual, cambio, nueva, suprimida), con polígonos del INE sin simplificar (datos/cambios_seccionado.json)
let CSG=null;get('datos/cambios_seccionado.json').then(x=>{CSG=x;if(ANUAL.includes(U[S.c]?.l)&&$('evs'))evolucion()}).catch(()=>{});
const tCamb=(y,k,x)=>x.tipo==='nueva'||x.tipo==='nuevo'?`${perC(y)}: código nuevo en el seccionado de ${k}`:x.tipo==='suprimida'?`${perC(y)}: código suprimido en el seccionado de ${k}`:`${perC(y)}: contorno distinto en el seccionado de ${k} (${x.iou>=.995?`difiere en ${nf(x.dif_m2??0)} m²`:`comparte el ${nf(100*x.iou,0)} % de la superficie con el anterior`})`;
// seccionado con el que casa de verdad el periodo: el manifiesto da el que se dibuja; un año anterior a 2026 dibujado con el de 2026 por tener códigos idénticos casa con el de 2025, que la página no carga
const realSec=(s,lv,y)=>{const g=geoYear(s,lv,y);if(g!==2026)return g;const c=M.fuentes[s.g]?.casado?.[lv]?.[y];return c?.codigos_identicos&&+String(PE(y).fecha).slice(0,4)<2026?2025:g};
// H01: los cambios de contorno de una unidad en los seccionados de una fuente: en las secciones con el contorno corregido, los de la cartografía que usa la fuente
// («c», las que siguen al código; «f», EPABRA); en lo demás, los de los ficheros del INE
const cambG=(s,lv,c)=>CSG?.corregidos?.[Object.values(M.fuentes[s?.g]?.casado?.[lv]||{}).map(x=>x.cartografia).find(Boolean)?.slice(-1)]?.[lv]?.[c]||CSG?.niveles?.[lv]?.[c]||{};
// cambios entre los seccionados con que casan dos periodos seguidos: todos los del intervalo, no solo el último
const cambiosEv=(c,lv,s)=>{const C=cambG(s,lv,c);if(!CSG||!s)return [];const out=[];let g0=null;
 for(const y of s.per){const g=realSec(s,lv,y);if(g==null)continue;if(g0!=null&&g!==g0){for(const k of Object.keys(C).map(Number).filter(k=>k>Math.min(g0,g)&&k<=Math.max(g0,g)).sort())out.push({y,g:k,t:tCamb(y,k,C[String(k)])})}g0=g}return out};
// serie robusta: mismo contorno en todos los seccionados con que casan los periodos con valor o cota de la serie
const robustaEv=(c,lv,x)=>{if(!CSG||!x)return null;const C=cambG(x.s,lv,c),gs=x.s.per.map((y,i)=>x.v[i]!=null||x.cot[i]?realSec(x.s,lv,y):null).filter(g=>g!=null);if(gs.length<2)return null;
 const lo=Math.min(...gs),hi=Math.max(...gs),ks=Object.keys(C).map(Number).filter(k=>k>lo&&k<=hi);
 const glob=!Object.entries(C).some(([k,v])=>+k>=2016||v.tipo==='suprimida');return {lo,hi,ok:!ks.length,glob,corr:corrEv(c,x.s,lo,hi)}};
// los seccionados de ese intervalo en los que el contorno de la sección es el corregido, si la fuente lo usa
const corrEv=(c,s,lo,hi)=>{const T=Object.values(M.fuentes[s.g]?.casado?.[BASEN]||{}).some(z=>/c$/.test(z.cartografia||''))?(M.geometria.contornos_corregidos?.secciones[c]||[]).filter(([a,b])=>b>=lo&&a<=hi):[];return T.length?[Math.max(lo,T[0][0]),Math.min(hi,T[T.length-1][1])]:null};
function evolucion(){
 const I=ind(),box=$('evb');
 if(S.fb){box.innerHTML=`<h2>Evolución</h2><p class="meta">Sin evolución para ${esc(nm(S.c))}. ${esc(levOff(I,S.l))}</p>`;return}
 {const sE=srcFor(I,effLv(),S.y);if(sE&&escala(sE)==='categorica'){box.innerHTML=`<h2>Evolución</h2><p class="meta">Una variable de categorías no tiene línea de evolución: la categoría de cada unidad, periodo a periodo, está en el mapa y en «Unidades por categoría».</p>`;if($(`calc-e`))$(`calc-e`).innerHTML='';return}}
 const u=U[S.c],il=LV[u.l].intermedio,inter=il?u[LV[il].clave]||null:null;
 const ROL=[{c:S.c,rol:'Unidad',col:css('--acc'),nom:nm(S.c)},...(inter?[{c:inter,rol:LVN[U[inter].l],col:css('--ink'),nom:`${LVN[U[inter].l]} ${nm(inter)}`}]:[]),...(
 S.c!==RC?[{c:RC,rol:LV[RAIZ].corto,col:css(`--prov`),nom:LV[RAIZ].corto}]:[]),
 // M15: una unidad cualquiera, de cualquier nivel, elegida por quien lee (no la contiene ni la contiene a ella necesariamente)
 ...(CMPV&&U[CMPV]&&![S.c,inter,RC].includes(CMPV)?[{c:CMPV,rol:'Comparada',col:css('--cmp'),nom:`${LVN[U[CMPV].l]} ${nm(CMPV)}`,cmp:true}]:[])];
 const XS=[...new Set(I.src.flatMap(s=>s.per))].sort(cmpP),dos=I.src.length>1,esc1=S.i==='pob';
 const ser=[],ley=[];
 for(const R0 of ROL){const lv=U[R0.c].l,mias=[];
  if(!okLev(I,lv)){ley.push({...R0,txt:`${R0.nom}: ${I.noagg?'no se agrega':'sin dato en este ámbito'}`});continue}
  for(const s of I.src){if(!s.niv.includes(lv))continue;const rs=s.per.map(y=>recF(s.f,lv,R0.c,y)),sts=rs.map(st);mias.push({...R0,s,v:rs.map((r,i)=>sts[i]==='ok'?r[0]:
 null),cot:rs.map((r,i)=>sts[i]==='ci'||sts[i]==='cs'?r:null),sts})}
  const conV=mias.filter(x=>x.v.some(v=>v!=null)||x.cot.some(Boolean));
  const nombre=R0.nom;
  if(esc1&&R0.c!==S.c){const ul=mias.flatMap(x=>x.s.per.map((y,i)=>[y,x.v[i]])).filter(([y,v])=>v!=null).sort((a,b)=>cmpP(b[0],a[0]))[0];ley.push({...R0,txt:`${nombre}: otra escala, no se dibuja${ul?` (${nf(ul[1])} en ${perC(ul[0])})`:''}`});continue}
  if(!conV.length){const m=mias[0];ley.push({...R0,txt:`${nombre}: sin valores publicados${m?': '+resumenEstados(m.sts,m.s.per):''}`});continue}
  for(const x of conV){ser.push(x);const nada=!x.v.some(v=>v!=null);ley.push({...R0,s:x.s,txt:`${nombre}${dos?` (${fteC(x.s,'')})`:''}${nada?`: sin valores publicados: ${resumenEstados(x.sts,x.s.per)}`:x.v.some(v=>v==null)?`; ${resumenEstados(x.sts,x.s.per)}`:''}`,tz:dos?TRAZOS[I.src.indexOf(x.s)]:null})}}
 const pts=ser.flatMap(x=>[...x.v.filter(v=>v!=null),...x.cot.filter(Boolean).map(r=>r[0])]);
 const lg=`<ul class="leg">${ley.map(x=>`<li>${x.tz!=null?muestraT(x.col,x.tz):`<span class="sw" style="background:${x.col};border:2px solid ${x.col}"></span>`}<span>${esc(x.txt)}</span><small></small></li>`).join('')}</ul>`+cmpCtl();
 if(XS.length<2||!pts.length){box.innerHTML=`<h2>Evolución</h2>${lg}<p class="meta">Sin serie de varios años para esta unidad e indicador: algunos indicadores solo se publican o se ofrecen para un año, y en algunos años un agregado propio no llega al 95 % de la población cubierta.</p>`;if($(`calc-e`))$(`calc-e`).innerHTML='';cmpEngancha();return}
 box.innerHTML=`<h2>Evolución, ${esc(perC(XS[0]))} a ${esc(perC(XS[XS.length-1]))}</h2>${lg}<div class="fig"><svg id="evs" role="img" aria-label="Evolución ${esc(deX(sujeto(S.i)[0]))}; los valores de cada línea están en la tabla de datos que sigue al gráfico"></svg></div><p class="meta">${I.elec?`Recuentos oficiales de cada convocatoria (${esc(ind().src[0].fu)}) y sumas propias a partir de ellos`:`Valores publicados por el INE o agregados propios a partir de ellos`}. Círculo hueco: cota (≤ o ≥), sin unir a la línea; en blanco, los años ocultos o sin dato.</p>${tablaEv(I,XS,ser,dos)}`;desborda(box);cmpEngancha();
 if($('calc-e'))$('calc-e').innerHTML=`<p><b>Evolución.</b> ${dos?`${lista(I.src.map(x=>fteC(x,'')))} miden poblaciones distintas (${I.src.map(x=>QUE_MIDE[x.g]).join('; ')}), así que sus valores no se encadenan: cada fuente lleva su propia línea, ${lista(I.src.map((x,i)=>`${TRAZON[i]} la del ${fteC(x,'')}`))}. `:''}Colores fijos por papel: la unidad elegida, en el color de acento; ${listaC([...new Set([...ALL].reverse().map(l=>LV[
 l].intermedio).filter(Boolean))].map(l=>`${art(l)} ${cto(l)}`),'o')} que la contiene, en tinta; ${art(RAIZ)} ${cto(RAIZ)}, en azul${CMPV&&U[CMPV]?`; ${esc(nm(CMPV))}, la unidad comparada, en morado (no tiene por qué contener ni estar contenida en la elegida)`:''}. ${I.elec?`Recuentos oficiales de cada convocatoria (${esc(ind().src[0].fu)}) y sumas propias a partir de ellos`:`Valores publicados por el INE o agregados propios a partir de ellos`}; los años con cota se marcan con un círculo hueco y los ocultos o sin dato quedan en blanco. ${ANUAL.includes(u.l)?`La serie de ${listaC(ANUAL.map(l=>`${uno(l)} ${cto(l)}`),'o')} sigue a su código: su contorno ha podido cambiar entre años.`:''}</p>`;
 // serie que la fuente parte en un periodo (manifiesto: corte): la línea no une lo de antes con lo de después
 const CO=I.src.map(s=>MF(s.f).corte).find(Boolean);
 if(CO&&ser.some(x=>x.v.some((v,i)=>v!=null&&cmpP(x.s.per[i],CO.periodo)<0)&&x.v.some((v,i)=>v!=null&&cmpP(x.s.per[i],CO.periodo)>=0)))box.querySelector('.fig').insertAdjacentHTML('afterend',`<p class="meta" id="evcorte"><b>La serie se corta en ${esc(perL(CO.periodo))}.</b> ${esc(may(CO.motivo))}.</p>`);
 // P07: todas las líneas de la unidad (Atlas, Censo y Padrón casan con seccionados distintos)
 const sus=ser.filter(x=>x.rol==='Unidad'),su=sus[0],CAMB=ANUAL.includes(u.l)?[...new Map(sus.flatMap(x=>cambiosEv(S.c,u.l,x.s).map(c=>({...c,t:dos?`${c.t.replace(/^([^:]+):/,`$1 (${fteC(x.s,'')}):`)}`:c.t}))).map(c=>[c.t,c])).values()]:[];
 const RBs=ANUAL.includes(u.l)?sus.map(x=>robustaEv(S.c,u.l,x)).filter(Boolean):[],RB=RBs.length?{lo:Math.min(...RBs.map(r=>r.lo)),hi:Math.max(...RBs.map(r=>r.hi)),ok:RBs.every(r=>r.ok),glob:RBs[0].glob,corr:RBs.map(r=>r.corr).find(Boolean)}:null;
 if(RB&&RB.ok)box.querySelector('.fig').insertAdjacentHTML('afterend',`<p class="meta" id="evcamb"><b>Serie robusta.</b> ${esc(nm(S.c))} tiene el mismo contorno ${RB.lo===RB.hi?`en el seccionado de ${RB.lo}, con el que casan`:`en los seccionados de ${RB.lo} a ${RB.hi}, con los que casan`} los años de esta serie${RB.glob?`, y en todos los de 2015 a 2026`:''}: sus valores se refieren al mismo territorio.${RB.corr?` El ${RB.corr[0]===RB.corr[1]?`del seccionado de ${RB.corr[0]}`:`de los seccionados de ${RB.corr[0]} a ${RB.corr[1]}`} es el contorno corregido${AY('g:contorno_corregido','Contorno corregido')}.`:''}</p>`);
 else if(CAMB.length)box.querySelector('.fig').insertAdjacentHTML('afterend',`<p class="meta" id="evcamb"><b>La serie cruza un cambio de contorno.</b> El tramo de la línea que lo cruza va en trazo discontinuo (de puntos, si la línea ya es discontinua) y una línea vertical de puntos marca el año: el valor de después no se refiere exactamente al mismo territorio que el de antes. ${esc(CAMB.map(x=>x.t).join('; '))}. No se reparten valores entre secciones: para una evolución sobre el mismo territorio, mejor ${u.l===ANUAL[0]?`el distrito o el municipio`:`el municipio`}.</p>`);
 // años en que el territorio de la unidad es aproximado (alguna sección de su seccionado cruza el límite actual)
 const AX=sus.flatMap(x=>x.s.per.map((y,i)=>x.v[i]!=null?{y,...aproxU(x.s,S.c,y)}:{}).filter(a=>a.k)),mxA=k=>Math.max(...AX.map(a=>a[k]));
 if(AX.length)box.querySelector('.fig').insertAdjacentHTML('afterend',`<p class="meta" id="evaprox"><b>Territorio aproximado en ${esc(rangoP(AX.map(a=>a.y)))}.</b> En el seccionado con el que casan esos ${todosAnios(XS)?'años':'periodos'}, alguna sección cruza el límite de la unidad y cuenta entera donde vive la mayoría de su población: ${esc([mxA('fuera')?`hasta el ${nf(mxA('fuera'),1)} % de la población contada vive fuera`:'',mxA('falta')?`falta hasta el ${nf(mxA('falta'),1)} % de la propia`:''].filter(Boolean).join(' y '))}. Un salto entre dos años puede venir de ahí.</p>`);
 // a la derecha se rotulan las fuentes que se siguen publicando; la línea de una serie terminada se identifica por su trazo en la leyenda
 const sinRotulo=x=>!!M.fuentes[x.s.g]?.cerrada&&ser.some(z=>z.c===x.c&&z.s!==x.s);
 const sv=$('evs'),fmtE=(v,p)=>nf(v,decPaso(p))+unidadEje(I),draw=()=>{const W=sv.clientWidth,H=sv.clientHeight;if(!W)return;
  let lo=Math.min(...pts),hi=Math.max(...pts);if(lo===hi){lo-=1;hi+=1}const M=marcas(lo,hi);lo=M.t[0];hi=M.t[M.t.length-1];if(lo<0&&Math.min(...pts)>=0)lo=0;
  const ancho=W>=560,R0=ancho?150:12,L0=W<520?62:86,T0=PE(XS[0]).t,TN=PE(XS[XS.length-1]).t,X=y=>L0+(PE(y).t-T0)*(W-L0-R0)/(TN-T0),EJ=todosAnios(XS),BOT=EJ?40:72,TOP=unidadEje(I)?12:28,Yv=v=>
 TOP+(hi-v)*(H-BOT+12-TOP)/(hi-lo),mute=css(`--mute`),line=css(`--line`);let g='';
  for(const v of M.t)if(v>=lo&&v<=hi)g+=`<line x1="${L0}" x2="${W-R0}" y1="${Yv(v)}" y2="${Yv(v)}" stroke="${line}"/><text x="${L0-6}" y="${Yv(v)+4}" font-size="13" text-anchor="end" fill="${mute}">${esc(fmtE(v,M.p))}</text>`;
  // la unidad del eje, cuando no va en las marcas, se escribe arriba a la izquierda y el gráfico empieza 16 px más abajo (TOP), con la marca del periodo elegido: antes pisaba la primera marca y las unidades largas se cortaban por la izquierda
  if(!unidadEje(I))g+=`<text x="0" y="11" font-size="13" fill="${mute}">${esc(I.u)}</text>`;
  if(XS.includes(S.y)){const x=X(S.y),fin=x>W-R0-50;g+=`<line x1="${x}" x2="${x}" y1="${TOP-4}" y2="${H-(EJ?26:58)}" stroke="${mute}" stroke-dasharray="2 3"/><text x="${fin?x-5:x+5}" y="${TOP+10}" font-size="13" text-anchor="${fin?'end':`start`}" fill="${mute}">${esc(perC(S.y))}</text>`}
  for(const c of CAMB)if(XS.includes(c.y)){const x=X(c.y);g+=`<line x1="${x}" x2="${x}" y1="${TOP}" y2="${H-(EJ?26:58)}" stroke="${css('--acc')}" stroke-width="1.5" stroke-dasharray="1 4"><title>${esc(c.t)}</title></line>`}
  if(EJ)XS.forEach((y,i)=>{if(W>=520||i%3===0||i===XS.length-1)g+=`<text x="${X(y)}" y="${H-8}" font-size="13" text-anchor="middle" fill="${mute}">${esc(perC(y))}</text>`});
  // con periodos que no son años: los años en una fila y los demás en dos filas debajo; la etiqueta que pisaría a otra no se escribe; van primero la del periodo elegido, la primera y la última
  else{const pon=(ids,fy)=>{const oc=fy.map(()=>[]);for(const p of ids.length?[...new Set([...ids.filter(p=>p===S.y),ids[0],ids[ids.length-1],...ids])]:[]){const t=perC(
 p),w=t.length*7.2+8,x=X(p),a=x-w/2,b=x+w/2,f=oc.findIndex(o=>!o.some(([c,d])=>a<d&&b>c));if(f<0)continue;oc[f].push([a,b]);g+=`<text x="${x}" y="${fy[f]}" font-size="13" text-anchor="middle" fill="${mute}">${esc(t)}</text>`}};
   pon(XS.filter(esAnio),[H-40]);pon(XS.filter(p=>!esAnio(p)),[H-24,H-8])}
  if(CO&&XS.includes(CO.periodo)){const x=X(CO.periodo);g+=`<line x1="${x}" x2="${x}" y1="${TOP}" y2="${H-(EJ?26:58)}" stroke="${mute}" stroke-width="1.5" stroke-dasharray="1 4"><title>${esc(`${perL(CO.periodo)}: ${CO.motivo}`)}</title></line>`}
  const eti=[];
  const cruza=(s,a,b)=>{const ga=realSec(s,u.l,a),gb=realSec(s,u.l,b);return ANUAL.includes(u.l)&&ga!=null&&gb!=null&&Object.keys(cambG(s,u.l,S.c)).some(k=>+k>Math.min(ga,gb)&&+k<=Math.max(ga,gb))};
  ser.forEach(x=>{const tz=dos?TRAZOS[I.src.indexOf(x.s)]:'',dash=tz?` stroke-dasharray="${tz}"`:'';let d='',dc='',pen=false,pv=null,pi=-1;x.v.forEach((v,i)=>{if(v==null||x.s.per[i]===CO?.periodo)pen=false;if(v==null)return;const P=X(x.s.per[i])+' '+Yv(v);
   // P07: el tramo de la unidad que cruza un cambio de contorno se dibuja aparte, discontinuo
   if(pen&&x.rol==='Unidad'&&cruza(x.s,x.s.per[pi],x.s.per[i])){dc+='M'+pv+' L'+P+' ';d+='M'+P+' '}else d+=(pen?'L':'M')+P+' ';pen=true;pv=P;pi=i});
   g+=`<path d="${d}" fill="none" stroke="${x.col}" stroke-width="${x.rol==='Unidad'?2.6:2}"${dash}/>`+(dc?`<path d="${dc}" fill="none" stroke="${x.col}" stroke-width="2" stroke-dasharray="${dash?'1 4':'5 4'}" stroke-linecap="round" opacity=".8"><title>Tramo que cruza un cambio de contorno</title></path>`:'')+x.v.map((v,i)=>v==null?'':`<circle cx="${X(x.s.per[i])}" cy="${Yv(v)}" r="${x.rol===`Unidad`?3.6:3}" fill="${x.col}"><title>${esc(nm(x.c))}, ${esc(perC(x.s.per[i]))} (${fteC(x.s,x.s.per[i])}): ${esc(I.f(v))}</title></circle>`).join('')
    +x.cot.map((r,i)=>!r?'':`<circle cx="${X(x.s.per[i])}" cy="${Yv(r[0])}" r="4.2" fill="${css('--pan')}" stroke="${x.col}" stroke-width="2"><title>${esc(nm(x.c))}, ${esc(perC(x.s.per[i]))}: ${esc(fmt(I,r))} (cota ${cotDe(x.s,U[x.c].l)})</title></circle>`).join('');
   const li=x.v.map((v,i)=>[v,i]).filter(([v])=>v!=null).pop();if(li&&!sinRotulo(x))eti.push({x:X(x.s.per[li[1]]),y:Yv(li[0]),t:(f=>(x.nom.length+f.length>22?x.nom.slice(0,21-f.length).trimEnd()+'…':x.nom)+f)(dos?` (${fteC(x.s,'')})`:''),col:x.col})});
  eti.sort((a,b)=>a.y-b.y);for(let i=1;i<eti.length;i++)if(eti[i].y-eti[i-1].y<15)eti[i].y=eti[i-1].y+15;
  for(const e of eti)g+=ancho?`<text x="${W-R0+8}" y="${e.y+4}" font-size="13" font-weight="600" fill="${e.col}">${esc(e.t)}</text><line x1="${e.x+5}" x2="${W-R0+4}" y1="${e.y}" y2="${e.y}" stroke="${line}"/>`:'';
  sv.innerHTML=g};
 evolucion.ro?.disconnect();evolucion.ro=new ResizeObserver(draw);evolucion.ro.observe(sv);
}
// M04 y T04b: la tabla de datos del gráfico de evolución, con el estado de cada celda (cota, oculto, sin dato) como en el resto de la página
function tablaEv(I,XS,ser,dos){if(!ser.length)return '';const col=x=>`${x.nom}${dos?` (${fteC(x.s,'')})`:''}`;
 return `<details class="mas"><summary>Tabla de datos del gráfico</summary><div class="scroll"><table><caption class="meta" style="text-align:left;padding:0 0 6px">${esc(I.t)} (${esc(I.u)}), por ${todosAnios(XS)?'año':'periodo'}. Celda vacía: la fuente no tiene ese ${todosAnios(XS)?'año':'periodo'}.</caption><thead><tr><th scope="col">${todosAnios(XS)?'Año':'Periodo'}</th>${ser.map(x=>`<th scope="col">${esc(col(x))}</th>`).join('')}</tr></thead><tbody>${XS.map(y=>`<tr><th scope="row">${esc(perC(y))}</th>${ser.map(x=>{const i=x.s.per.indexOf(y);return `<td class="r">${i<0?'':esc(fmt(I,recF(x.s.f,U[x.c].l,x.c,y)))}</td>`}).join('')}</tr>`).join('')}</tbody></table></div></details>`}
// ---------- pirámide (E11): porcentajes de la unidad, dos tonos que no son el acento, contorno de la provincia del mismo año.
// Desde 2021, del Censo Anual; de 2011 a 2020, del Padrón. Con un año que no da ninguno de los dos, el último del Censo
const PERF=[['perfil','Censo Anual de Población','Censo','Grupos tal como los publica el INE.'],
 ['perfil_padron','Padrón continuo','Padrón','Países tal como los publica el INE; «Otros países» es el resto de cada continente. Desde 2021, el Censo da menos países por separado.']];
async function perfil(){
 const g=GEN;$('pyb').innerHTML=`<h2>Pirámide de población</h2><p class="meta prog" id="pyst" aria-live="polite"></p><div id="pyc"></div>`;
 const da=f=>MF(f).anios.map(String).includes(S.y),[f,fu,fc,nota]=PERF.find(x=>da(x[0]))||PERF[0],F=MF(f),y=da(f)?S.y:String(F.ultimo);
 const P=await getP(`datos/${f}.json`,prog($('pyst'),'Datos de la pirámide'));if(f==='perfil_padron')await loadF('pdpob');if(g!==GEN)return;$('pyst').textContent='';const u=P.u[S.c]?.[y],pv=S.c!==RC?P.u[RC]?.[y]:null;
 if(!u){const r=f==='perfil_padron'?recF('pdpob',S.l,S.c,y):null;$('pyc').innerHTML=`<p class="meta">${r?.[2]?`Sin pirámide de ${esc(nm(S.c))} en ${y}: ${esc(r[2])}.`:`Sin dato del ${fc} para ${esc(nm(S.c))} en ${y}.`}</p>`;$('nab').innerHTML='';return}
 const sh=(x,i,k)=>100*x.p[k][i]/x.t,mx=Math.max(...[0,1].flatMap(k=>u.p[k].map((v,i)=>sh(u,i,k))),...(pv?[0,1].flatMap(k=>pv.p[k].map((v,i)=>sh(pv,i,k))):[])),M=marcas(
 0,mx),top=M.t[M.t.length-1],pc=v=>nf(100*v/u.t,1);
 const lado=(k,i)=>`<span class="${k?'r':'l'}" title="${k?'Mujeres':'Hombres'}, ${esc(P.grupos[i])}: ${esc(nf(u.p[k][i]))} (${esc(nf(sh(u,i,k),1))} %)${pv?`; provincia ${esc(nf(sh(pv,i,k),1))} %`:''}"><i style="width:${(100*sh(u,i,k)/top).toFixed(2)}%"></i>${pv?`<b style="width:${(100*sh(pv,i,k)/top).toFixed(2)}%"></b>`:''}</span>`;
 const ax=k=>`<span class="ax ${k?'r':'l'}" aria-hidden="true"><span>0 %</span><span>${nf(top/2,top/2%1?1:0)} %</span><span>${nf(top,top%1?1:0)} %</span></span>`;
 $('pyb').querySelector('h2').textContent=`Pirámide de población, ${y}`;
 $('pyc').innerHTML=`<p class="meta">${fu}, tabla ${F.tablas.piramide}, a 1 de enero. Población total: ${esc(nf(u.t))} personas. Cada barra es el porcentaje de la población de ${esc(nm(S.c))} en ese grupo de edad${pv?`; el contorno, el de la provincia el mismo año`:''}.</p><div class="pyr" role="img" aria-label="Pirámide de población de ${esc(nm(S.c))} en ${y}, en porcentaje; hombres a la izquierda, mujeres a la derecha${pv?`, con el contorno de la provincia`:''}"><span class="hd l">Hombres</span><span></span><span class="hd">Mujeres</span>${P.grupos.map((g,i)=>i).reverse().map(i=>lado(0,i)+`<span class="g">${esc(P.grupos[i].replace('De ','').replace(` años`,'').replace(' a ','-').replace(`100 y más`,`100+`))}</span>`+lado(1,i)).join('')}${ax(0)}<span></span>${ax(1)}</div><p class="meta">Hombres ${pc(u.p[0].reduce((a,b)=>a+b,0))} %, mujeres ${pc(u.p[1].reduce((a,b)=>a+b,0))} %.</p>`;
 const tp=P.nacionalidades.map((n,i)=>[n,u.n[i]]).filter(x=>x[1]>0).sort((a,b)=>b[1]-a[1]);const m2=tp.length?tp[0][1]:1;
 $('nab').innerHTML=`<h2>Nacionalidades extranjeras, ${y}</h2><p class="meta">${fc}, tabla ${F.tablas.nacionalidades}. ${esc(nf(u.e))} personas de nacionalidad extranjera, ${pc(u.e)} % de la población. ${nota}</p><ol class="nac">${tp.slice(0,10).map(([n,v],i)=>`<li><span class="p">${i+1}</span><span>${esc(n)}</span><span class="t"><i style="width:${(100*v/m2).toFixed(1)}%"></i></span><span class="v">${esc(nf(v))}</span></li>`).join('')||`<li class="meta">Sin población extranjera.</li>`}</ol>`;
}
// ---------- buscar
// cada filtro, con el último año de su fichero
const yF=k=>String(MF(k).ultimo);
const FB=[['pob',yF('pob'),`Población ${perC(yF('pob'))} (Atlas)`],['cpob',yF('cpob'),`Población ${perC(yF('cpob'))} (Censo)`],['cm65',yF('cm65'),`65 y más años ${perC(yF('cm65'))} (%)`],['ext',yF('ext'),`Extranjeros ${perC(yF('ext'))} (%)`],['rnp',yF('rnp'),`Renta neta por persona ${perC(yF('rnp'))} (€)`],['u10',yF('u10'),`${PUC} bajo 10.000 € ${perC(yF('u10'))} (%)`]];
const FI0={pob:IND.pob,cpob:IND.pob,cm65:IND.cm65,ext:IND.ext,rnp:IND.rnp,u10:IND.u10},FF0={pob:'pob',cpob:'cpob',cm65:'cm65',ext:'ext',rnp:'rnp',u10:'u10'};
// P9 (auditoría 2) y P16 (plan 18-12): además de los seis indicadores básicos, cualquier indicador numérico de los bloques temáticos
// (no las elecciones, que van por convocatoria, ni los cruces por edad y nacionalidad, ni los categóricos): su último periodo con
// valor en el ámbito elegido
const FXL=()=>BLK.filter(b=>b.ind&&!b.elec).map(b=>[b.t,[...new Set(b.ind)].filter(k=>IND[k]&&!IND[k].elec&&!XK.includes(k))]).filter(([,ks])=>ks.length);
const FXK=k=>{const I=IND[k];if(!I||!okLev(I,FS.l))return null;const ys=yearsFor(I,FS.l),y=ys[ys.length-1];if(y==null)return null;const s=srcFor(I,FS.l,y);return s&&escala(s)!=='categorica'?{y:String(y),f:s.f,t:`${I.t} ${perC(y)} (${I.u})`}:null};
let F=[],FI={},FF={},FY={};
// P16: constructor de condiciones «indicador, operador, valor». Cada condición: k (clave de columna: una de las seis básicas
// o «x:indicador»), op y uno o dos valores. Se combinan con «todas» (y) o «alguna» (o)
const FOP=[['ge','al menos (≥)'],['le','como mucho (≤)'],['gt','más de (>)'],['lt','menos de (<)'],['eq','igual a (=)'],['bt','entre (ambos incluidos)']];
const FOPT=Object.fromEntries(FOP.map(([o,t])=>[o,t.replace(/ \(.*$/,'')]));
const fcmp=(op,v,a,b)=>op==='ge'?v>=a:op==='le'?v<=a:op==='gt'?v>a:op==='lt'?v<a:op==='eq'?v===a:v>=Math.min(a,b)&&v<=Math.max(a,b);
const fcomp=q=>q.k&&FY[q.k]&&q.a!=null&&(q.op!=='bt'||q.b!=null);
function setF(){F=FB.slice();FI={...FI0};FF={...FF0};FS.xo=[];const xs=[...new Set(FS.q.map(q=>q.k).filter(k=>k&&k.startsWith('x:')))];
 for(const q of xs){const k=q.slice(2),o=FXK(k);if(!o){FS.xo.push(k);continue}F.push([q,o.y,o.t]);FI[q]=IND[k];FF[q]=o.f}FY=Object.fromEntries(F.map(([k,y])=>[k,y]))}
// filtros de Buscar: uno por nivel marcado «filtro» en el registro, con su clave de pertenencia
let FS={l:'municipio',fx:Object.fromEntries(NIV.filter(n=>n.filtro).map(n=>[n.clave,''])),q:[{k:'',op:'ge',a:null,b:null}],y:'y',sort:'rnp',dir:-1,xo:[]};
const fnum=v=>v==null?'':hoja(nf(v,v%1?2:0));
async function buscar(foco){
 // E8: el ámbito de Buscar sigue al de la barra hasta que se aplica uno propio
 if(!FS.propio&&S.l!==RAIZ&&ALL.includes(S.l))FS.l=S.l;
 const g=GEN;setF();for(const [k] of F)await loadF(FF[k]);if(g!==GEN)return;
 // la columna de filtros queda fija bajo la barra, que también es fija en pantallas anchas
 try{document.documentElement.style.setProperty('--bh',($('barra')&&getComputedStyle($('barra')).position==='sticky'?$('barra').offsetHeight:0)+'px')}catch(e){}
 const ops=q=>FOP.map(([o,t])=>`<option value="${o}"${q.op===o?' selected':''}>${esc(t)}</option>`).join('');
 const inds=q=>`<option value="">Elige un indicador…</option><optgroup label="Básicos">${FB.map(([k,y,t])=>`<option value="${k}"${q.k===k?' selected':''}>${esc(t)}</option>`).join('')}</optgroup>${FXL().map(([t,ks])=>`<optgroup label="${esc(t)}">${ks.map(k=>{const o=FXK(k),v='x:'+k;return `<option value="${v}"${q.k===v?' selected':''}${o||q.k===v?'':' disabled'}>${esc(o?o.t:IND[k].t+' (no en este ámbito)')}</option>`}).join('')}</optgroup>`).join('')}`;
 const cnd=(q,i)=>{const no=q.k&&!FY[q.k];return `<fieldset class="cnd" data-i="${i}"><legend>Condición ${i+1}</legend>
 <label class="lbl" for="fqk${i}">Indicador</label><select id="fqk${i}" data-q="k">${inds(q)}</select>
 <div class="cop"><div><label class="lbl" for="fqo${i}">Operador</label><select id="fqo${i}" data-q="op">${ops(q)}</select></div>
 <div><label class="lbl" for="fqa${i}">${q.op==='bt'?'Desde':'Valor'}</label><input id="fqa${i}" data-q="a" inputmode="decimal" autocomplete="off" value="${esc(fnum(q.a))}"></div>
 ${q.op==='bt'?`<div><label class="lbl" for="fqb${i}">Hasta</label><input id="fqb${i}" data-q="b" inputmode="decimal" autocomplete="off" value="${esc(fnum(q.b))}"></div>`:''}</div>
 ${no?`<p class="why">No se ofrece en ${esc(min(LVN[FS.l]))}: no se aplica.</p>`:''}<button type="button" class="lnk" data-x="${i}">Quitar la condición ${i+1}</button></fieldset>`};
 $('view').innerHTML=`<div class="box"><h2>Buscar unidades que cumplen condiciones</h2><p class="meta">Elige un ámbito y una o varias condiciones «indicador, operador, valor», y combínalas. La búsqueda sigue el modelo del Sistema Integrado de Datos Municipales (SIDAMUN), aplicado a Almería y por debajo del municipio. Cada indicador usa su último periodo con valor en el ámbito elegido. Las cotas y los ocultos no entran en las condiciones: las unidades que no se pueden evaluar se cuentan aparte.</p>
 <div class="bus"><form id="ff" class="busf" aria-label="Condiciones de la búsqueda"><div class="busg"><div><label class="lbl" for="fl">Ámbito</label><select id="fl">${[...ALL].reverse().filter(l=>l!==RAIZ).map(l=>`<option value="${l}"${l===FS.l?' selected':''}>${LVN[l]}</option>`).join('')}</select></div></div>
 <details class="busd"${Object.values(FS.fx).some(Boolean)?' open':''}><summary>Limitar a una parte de la provincia${(n=>n?` (${n} ${n===1?'límite':'límites'})`:'')(Object.values(FS.fx).filter(Boolean).length)}</summary><div class="busg">${NIV.filter(n=>n.filtro).map(n=>`
 <div><label class="lbl" for="f${n.clave}">${esc(n.nombre)}</label><select id="f${n.clave}"><option value="">${n.genero==='f'?'Todas':'Todos'}</option>${kids(n.id).map(c=>`<option value="${esc(c)}"${c===FS.fx[n.clave]?` selected`:''}>${esc(nm(c))}</option>`).join('')}</select></div>`).join('')}</div></details>
 <div class="comb"><label class="lbl" for="fy">Combinar las condiciones</label><select id="fy"><option value="y"${FS.y==='y'?' selected':''}>Que se cumplan todas (y)</option><option value="o"${FS.y==='o'?' selected':''}>Que se cumpla alguna (o)</option></select></div>
 ${FS.q.map(cnd).join('')}
 <p class="busb"><button type="button" class="btn sec" id="fqn">Añadir una condición</button> <button class="btn" type="submit">Aplicar</button></p></form>
 <div class="busr"><p class="meta" id="fm" aria-live="polite"></p><p class="busb"><button class="btn sec" type="button" id="fc">Copiar resultados</button></p>
 <div class="scroll fres" tabindex="0" role="region" aria-label="Resultado de la búsqueda"><table id="ft"></table></div></div></div></div>`;
 // lee el formulario; si cambia el ámbito, los periodos de las condiciones pueden cambiar: se vuelve a dibujar
 const lee=()=>{const l0=FS.l;if($('fl').value!==FS.l)FS.propio=true;FS.l=$('fl').value;for(const k in FS.fx)FS.fx[k]=$('f'+k).value;FS.y=$('fy').value;
  $('ff').querySelectorAll('fieldset.cnd').forEach(fs=>{const q=FS.q[+fs.dataset.i];q.k=fs.querySelector('[data-q=k]').value;q.op=fs.querySelector('[data-q=op]').value;q.a=numES(fs.querySelector('[data-q=a]').value);const b=fs.querySelector('[data-q=b]');q.b=b?numES(b.value):q.op==='bt'?q.b:null});
  return l0!==FS.l};
 const otra=id=>{lee();buscar(id)};
 $('ff').onsubmit=e=>{e.preventDefault();if(lee())buscar();else res()};
 $('fl').onchange=()=>otra('fl');
 $('ff').querySelectorAll('[data-q=k]').forEach(s=>s.onchange=()=>otra(s.id));
 $('ff').querySelectorAll('[data-q=op]').forEach(s=>s.onchange=()=>{const was=FS.q[+s.closest('fieldset').dataset.i].op;lee();if((was==='bt')!==(s.value==='bt'))buscar(s.id);else res()});
 $('fy').onchange=()=>{lee();res()};
 $('fqn').onclick=()=>{lee();FS.q.push({k:'',op:'ge',a:null,b:null});buscar('fqk'+(FS.q.length-1))};
 $('ff').querySelectorAll('button[data-x]').forEach(b=>b.onclick=()=>{lee();const i=+b.dataset.x,k=FS.q[i].k;FS.q.splice(i,1);if(!FS.q.length)FS.q.push({k:'',op:'ge',a:null,b:null});if(FS.sort===k&&!FS.q.some(q=>q.k===k)&&!FB.some(f=>f[0]===k))FS.sort='rnp';buscar(FS.q.length?'fqk'+Math.min(i,FS.q.length-1):'fqn')});
 $('fc').onclick=copy;res();
 if(foco&&$(foco))$(foco).focus();
}
// M06 y T06b: número escrito a la española o con punto decimal: «12,5» y «12.5» son 12,5; «1.250» y «1.250,5», miles
const numES=t=>{let v=String(t).trim().replace(/\s/g,'');if(!v)return null;if(v.includes(','))v=v.replace(/\./g,'').replace(',','.');else if(/^-?\d{1,3}(\.\d{3})+$/.test(v))v=v.replace(/\./g,'');return isNaN(+v)?null:+v};
let FR=[];
const fr=(k,lv,c)=>recF(FF[k],lv,c,FY[k]);
function res(){
 const lv=FS.l;let cs=kids(lv);for(const [k,v] of Object.entries(FS.fx))if(v)cs=cs.filter(c=>c===v||U[c][k]===v);let ne=0;
 // P16: lógica de tres valores. Cada condición vale «se cumple», «no se cumple» o «no se puede evaluar» (cota, oculto, sin dato,
 // no calculable o no procede: solo cuentan los valores publicados). Con «todas», una condición que no se cumple decide; con
 // «alguna», una que se cumple. Si no decide ninguna y alguna queda sin evaluar, la unidad se cuenta aparte, una vez, por su
 // caso más informativo: cota, oculto u otro
 const NE={cota:0,oculto:0,otro:0},qs=FS.q.filter(fcomp),Y=FS.y!=='o';
 FR=qs.length?cs.filter(c=>{let si=0,no=0;const es=[];for(const q of qs){const r=fr(q.k,lv,c),x=st(r);if(x!=='ok'){es.push(x);continue}if(fcmp(q.op,r[0],q.a,q.b))si++;else no++}
  if(Y?no:si)return !Y;if(!es.length)return Y;ne++;NE[es.some(e=>e==='ci'||e==='cs')?'cota':es.includes('oc')?'oculto':'otro']++;return false}):cs.slice();
 const v=(c,k)=>{const r=fr(k,lv,c);return st(r)==='ok'?r[0]:null};
 FR.sort((a,b)=>{if(FS.sort==='n')return FS.dir*nm(a).localeCompare(nm(b),'es');const x=v(a,FS.sort),y=v(b,FS.sort);if(x==null&&y==null)return nm(a).localeCompare(nm(b),'es');if(x==null)return 1;if(y==null)return -1;return FS.dir*(x-y)});
 // primero las columnas de las condiciones, después el resto de los básicos
 const qk=[...new Set(qs.map(q=>q.k))],COL=[...qk.map(k=>F.find(f=>f[0]===k)),...F.filter(f=>!qk.includes(f[0]))];
 const th=(k,t,r)=>`<th scope="col" class="${r?'r':''}" aria-sort="${FS.sort===k?(FS.dir>0?'ascending':'descending'):'none'}"><button type="button" data-s="${k}">${esc(t)}${FS.sort===k?(FS.dir>0?' ▲':' ▼'):''}</button></th>`;
 $('ft').innerHTML=`<thead><tr><th scope="col">Código</th>${th('n','Unidad')}${COL.map(([k,y,t])=>th(k,t,1)).join('')}</tr></thead><tbody>${FR.map(c=>`<tr><td>${esc(c)}</td><td><button type="button" class="ch" data-c="${esc(c)}">${esc(nm(c))}</button></td>${COL.map(([k])=>`<td class="r">${esc(fmt(FI[k],fr(k,lv,c)))}</td>`).join('')}</tr>`).join('')}</tbody>`;
 const ent=qs.map(q=>{const t=F.find(f=>f[0]===q.k)[2],v=x=>fnum(x).replace('-','−');return `${t} ${q.op==='bt'?`entre ${v(Math.min(q.a,q.b))} y ${v(Math.max(q.a,q.b))}`:`${FOPT[q.op]} ${v(q.a)}`}`});
 const inc=FS.q.filter(q=>(q.k||q.a!=null)&&!fcomp(q)).length;
 $('fm').textContent=`${FR.length} de ${cs.length} ${PL[lv]} ${qs.length?`${FR.length===1?'cumple':'cumplen'} las condiciones`:'en el ámbito (sin condiciones aplicadas)'}${ne?`; ${ne} no se ${ne===1?'puede':'pueden'} evaluar (${[[NE.cota,'con cota'],[NE.oculto,'con valor oculto por secreto estadístico'],[NE.otro,'sin dato (o no calculable, o no procede)']].filter(x=>x[0]).map(([n,t])=>`${n} ${t}`).join('; ')})`:''}.${ent.length?` Condiciones aplicadas${ent.length>1?(Y?', todas a la vez':', basta una'):''}: ${ent.join(Y?'; y ':'; o ')}.`:''}${inc?` ${inc===1?'Una condición está incompleta y no se aplica':inc+' condiciones están incompletas y no se aplican'}.`:''}`;
 $('ft').querySelector('thead').onclick=e=>{const b=e.target.closest('button');if(!b)return;const k=b.dataset.s;if(FS.sort===k)FS.dir=-FS.dir;else{FS.sort=k;FS.dir=k==='n'?1:-1}res();$('ft').querySelector(`button[data-s="${k}"]`)?.focus()};
 // T06c: el resultado abre el bloque de la primera condición aplicada (o de la columna ordenada), no siempre Renta
 $('ft').querySelector('tbody').onclick=e=>{const b=e.target.closest('button');if(b){const k0=qs[0]?.k||(FS.sort!=='n'&&FY[FS.sort]?FS.sort:'rnp'),ki=k0==='cpob'?'pob':k0.replace(/^x:/,''),B=BLK.find(x=>x.ind&&x.ind.includes(ki))||BLK.find(x=>x.k==='renta');S.c=b.dataset.c;S.l=lv;S.b=B.k;S.i=B.ind.includes(ki)?ki:'rnp';go()}};
}
// tablas y años de los filtros de una fuente, para la nota de «Copiar resultados»
const fuF=g=>{const fs=F.filter(([k])=>MF(FF[k]).fuente===g);return `(${[...new Set(fs.map(([k])=>MF(FF[k]).tabla))].sort().join(', ')}), ${rangoP([...new Set(fs.map(([,y])=>y))])}`};
const FUN={adrh:'INE, Atlas de distribución de renta de los hogares',censo:'INE, Censo Anual de Población',vt:'INE, estadística experimental de viviendas turísticas'};
const fuentesF=()=>Object.keys(FUN).filter(g=>F.some(([k])=>MF(FF[k]).fuente===g)).map(g=>`${FUN[g]} ${fuF(g)}`).join('; ');
async function copy(){const lv=FS.l,t=['Código\tUnidad\t'+F.map(f=>f[2]).join('\t'),...FR.map(c=>[c,nm(c),...F.map(([k])=>fmt(FI[k],fr(k,lv,c)))].join('\t'))].join('\n')+`\nFuentes: ${fuentesF()}. Seccionado cedido por el Instituto Nacional de Estadística.`;
 await copiar(t,'fm',filasC(FR.length))}
