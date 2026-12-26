// ATLAS ALMERÍA · js/tabla.js
// P16 (plan de mejora 18-12): «Ver como tabla», la alternativa textual del mapa (WCAG 1.1.1). Muestra las mismas unidades
// que dibuja el mapa, con su valor, su estado y su tramo, en el orden que se elija, y debajo la leyenda en texto.
// mapa.js deja las filas en MTAB al terminar cada mapa; aquí solo se presentan. Las cotas que superan la comprobación
// de extremos (excepción D2) van en su extremo al ordenar por valor; las demás cotas, los ocultos y los que no tienen dato
// no se ordenan por valor: van al final, como en el ranking. «Copiar tabla» y «Descargar CSV» los pone js/salida.js, como en las demás tablas.
let MTAB=null;
const MTO={k:'v',d:-1,open:false};
const MTC=[['n','Unidad',0],['c','Código',0],['v','Valor',1],['e','Estado',0],['t','Tramo del mapa',0]];
function mtOrden(F){
 const {k,d}=MTO,pn=(a,b)=>a.n.localeCompare(b.n,'es')||a.c.localeCompare(b.c);
 const f=k==='n'?(a,b)=>d*pn(a,b):k==='c'?(a,b)=>d*a.c.localeCompare(b.c):k==='e'?(a,b)=>d*a.es.localeCompare(b.es,'es')||pn(a,b)
  :k==='t'?(a,b)=>d*(a.o-b.o)||pn(a,b)
  :(a,b)=>a.v==null&&b.v==null?a.o-b.o||pn(a,b):a.v==null?1:b.v==null?-1:a.v===b.v?pn(a,b):d*(a.v<b.v?-1:1);
 return F.slice().sort(f);
}
// la leyenda en texto: cada tramo o estado con su recuento, en el orden de la leyenda; suma las unidades dibujadas
function mtLeyenda(F){const g=new Map();for(const r of F.slice().sort((a,b)=>a.o-b.o)){const k=r.t==='Fuera de tramos'?`${r.t}, ${r.es[0].toLowerCase()+r.es.slice(1)}`:r.t;g.set(k,(g.get(k)||0)+1)}
 return [...g].map(([t,n])=>`${t}: ${nf(n)}`).join('; ')}
function verTabla(){
 const el=$('mtab');if(!el)return;if(!MTAB||!MTAB.filas.length){el.innerHTML='';return}
 const T=MTAB,F=mtOrden(T.filas),N=T.filas.length,fem=FEM.includes(T.lv),quien=N===1?`${solo(T.lv)} ${fem?'dibujada':'dibujado'}`:`${fem?'las':'los'} ${nf(N)} ${PL[T.lv]} ${fem?'dibujadas':'dibujados'}`,ord=MTC.find(c=>c[0]===MTO.k)[1].toLowerCase();
 const th=([k,t,r])=>`<th scope="col"${r?' class="r"':''} aria-sort="${MTO.k===k?(MTO.d>0?'ascending':'descending'):'none'}"><button type="button" data-k="${k}">${esc(t)}${MTO.k===k?(MTO.d>0?' ▲':' ▼'):''}</button></th>`;
 el.innerHTML=`<div class="mtbar"><button type="button" class="btn sec" id="mtb" aria-expanded="${MTO.open}" aria-controls="mtw">${MTO.open?'Ocultar la tabla':'Ver como tabla'}</button><span class="meta">${nf(N)} ${N===1?'unidad':'unidades'}, las mismas del mapa</span></div>
 <div id="mtw"${MTO.open?'':' hidden'}>${MTO.open?`<p class="meta" id="mtst" aria-live="polite">Ordenada por ${esc(ord)}, ${MTO.d>0?'de menor a mayor':'de mayor a menor'}${MTO.k==='v'?'. Las cotas en la clase extrema van en su extremo; las demás cotas, los ocultos y los que no tienen dato, al final':''}.</p>
 <p class="mtcap" id="mtcap">${esc(T.t)} (${esc(T.u)}): ${esc(quien)} en el mapa</p>
 <div class="scroll mtsc" tabindex="0" role="region" aria-labelledby="mtcap"><table id="mtt"><caption class="sr">${esc(T.t)} (${esc(T.u)}): ${esc(quien)} en el mapa</caption>
 <thead><tr>${MTC.map(th).join('')}</tr></thead><tbody>${F.map(r=>`<tr${r.c===T.sel?' class="on"':''}><td>${esc(r.n)}</td><td>${esc(r.c)}</td><td class="r">${esc(r.val)}</td><td>${esc(r.es)}</td><td><span class="mtsw" aria-hidden="true">${r.sw}</span>${esc(r.t)}</td></tr>`).join('')}</tbody>
 <tfoot><tr><th scope="row" colspan="4">Unidades dibujadas</th><td>${nf(N)}</td></tr></tfoot></table></div>
 <p class="meta"><b>Leyenda.</b> ${esc(mtLeyenda(T.filas))}. Total: ${nf(N)}.</p><p class="meta"><b>Clasificación.</b> ${may(T.clas)}. Fuente: ${esc(T.fu)}. Seccionado cedido por el Instituto Nacional de Estadística.</p>
`:''}</div>`;
 $('mtb').onclick=()=>{MTO.open=!MTO.open;verTabla();$('mtb').focus()};
 if(!MTO.open)return;
 $('mtt').querySelector('thead').onclick=e=>{const b=e.target.closest('button');if(!b)return;const k=b.dataset.k;if(MTO.k===k)MTO.d=-MTO.d;else{MTO.k=k;MTO.d=k==='v'?-1:1}verTabla();$('mtt').querySelector(`button[data-k="${k}"]`).focus()};
}
