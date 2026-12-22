// Almería por secciones · js/barra.js
// Barra territorial, búsqueda de unidades, información básica, pestañas y ficha.
// Script clásico: lo carga js/carga.js, en orden, cuando ya están M (manifiesto) y UJ (unidades).
// ---------- barra territorial (E3)
// P02: la barra agrupa los niveles por esquema; los del esquema de la raíz van en botones y los de los demás, en una lista de ancho fijo, así que no crece al añadir esquemas
const OTROS=ESQ.lista.filter(e=>e!==ESQR),opcN=(I,n)=>`<option value="${n.id}"${n.id===S.l?' selected':''}>${esc(n.corto)}${levOff(I,n.id)?' (sin dato)':''}</option>`;
function bar(){
 const I=BLK.find(b=>b.k===S.b)?.ind?ind():null,enOtro=LV[S.l]?.esq!==ESQR;
 $('lv').innerHTML=`<span class="seg" role="group" aria-label="${esc(ESQR.nombre)}">${NIV.filter(n=>n.esq===ESQR).map(n=>{const off=levOff(I,n.id);return `<button class="ch" type="button" data-k="${n.id}" aria-pressed="${n.id===S.l}"${off?` aria-disabled="true" title="${esc(off)}" data-why="${esc(off)}"`:''}>${esc(n.corto)}</button>`}).join('')}</span>`+
  (OTROS.length?`<select id="lvo" class="${enOtro?'on':''}" aria-label="Otras divisiones territoriales">${enOtro?'':`<option value="" selected>Otras divisiones</option>`}${OTROS.map(e=>`<optgroup label="${esc(e.nombre)}">${NIV.filter(n=>n.esq===e).map(n=>opcN(I,n)).join('')}</optgroup>`).join('')}${typeof eraOpt==='function'?eraOpt():''}</select>`:'');
 // P10: al final de cada lista, las agrupaciones desactivadas (js/eracis.js), que no se pueden elegir y dicen su motivo
 // en pantallas estrechas, el mismo ámbito en una lista desplegable, agrupada por esquema; los ámbitos sin dato llevan su aviso
 $('lvs').innerHTML=ESQ.lista.map(e=>`<optgroup label="${esc(e.nombre)}">${NIV.filter(n=>n.esq===e).map(n=>opcN(I,n)).join('')}</optgroup>`).join('')+(typeof eraOpt==='function'?eraOpt():'');
 if(document.activeElement!==$('q'))$('q').value=nm(S.c);
 qVisto(S.c);
}
function cambiaLv(lv){const I=BLK.find(b=>b.k===S.b)?.ind?ind():null,off=levOff(I,lv);if(off){$('wl').innerHTML='<b>No disponible.</b> '+esc(off);$('lvs').value=S.l;
 const o=$('lvo');if(o)o.value=[...o.options].some(x=>x.value===S.l)?S.l:'';return}
 if(lv===S.l)return;const old=S.c;S.l=lv;S.c=elegir(old,lv);go(`${LVN[lv]}: se muestra ${nm(S.c)}, ${relacion(old,S.c)}.`)}
$('lv').onclick=e=>{const b=e.target.closest('button');if(b)cambiaLv(b.dataset.k)};
$('lv').onchange=e=>{if(e.target.id==='lvo'&&e.target.value)cambiaLv(e.target.value)};
$('lvs').onchange=e=>cambiaLv(e.target.value);
// P15: selector de unidad con lista completa. Combobox (#q) con listbox (#qlist) virtualizado: la lista completa del ámbito se abre al enfocar el campo
// o con el botón #qb, agrupada por ámbito y, en los niveles con «acercar» e «intermedio» en el registro de esquemas (sección y distrito), por la
// unidad intermedia (municipio). La lista y la búsqueda son del ámbito elegido en la barra (P-M1); al escribir, una última fila «Buscar en todos los ámbitos» amplía la búsqueda
// a todos los niveles del registro (datos/unidades.json, «esquemas»), sin desplegable propio que se solape con la lista (P22, opción A de Juanse):
// aquí no se escribe ninguna lista de niveles. Solo existen en el DOM las filas visibles más un margen: como mucho 60 opciones (QMAX).
const sinT=v=>String(v).normalize('NFD').replace(/[̀-ͯ]/g,'').toLowerCase().trim();
const QCOL=new Intl.Collator('es',{numeric:true,sensitivity:'base'}),QMAX=60,QH={h1:34,h2:30,o:44},QREC='almeria-por-secciones.recientes.v1';
let QI=[],QR=[],QTOP=[],QOP=[],QA=-1,QF=null,QN=0,QNU=0,QMAS=0,QRAF=0,QSIN=false;
function indexQ(){QI=Object.keys(U).map(c=>({c,t:nm(c),o:nmINE(c),s:sinT(nm(c)+' '+nmINE(c)+' '+c+(U[c].tfm?' '+U[c].tfm:'')),l:U[c].l})).sort((a,b)=>QCOL.compare(a.o,b.o))}
const qRecientes=()=>{try{const a=JSON.parse(localStorage.getItem(QREC)||'[]');return Array.isArray(a)?a.filter(c=>typeof c==='string'&&U[c]).slice(0,5):[]}catch(e){return []}};
function qVisto(c){try{const a=qRecientes().filter(x=>x!==c);a.unshift(c);localStorage.setItem(QREC,JSON.stringify(a.slice(0,5)))}catch(e){}}
const qTexto=()=>{const v=$('q').value;return v===nm(S.c)?'':sinT(v)};
// filas: cabecera de ámbito (h1), cabecera intermedia (h2) y opción (o); QTOP guarda la posición de cada fila y QOP, la fila de cada opción
function qFilas(){const t=qTexto(),ws=t?t.split(/\s+/):[],R=[];
 if(!t){const rc=qRecientes();if(rc.length){R.push({k:'h1',t:'Recientes'});for(const c of rc)R.push({k:'o',c,g:'Recientes'})}}
 const lvs=QF==='*'?NIV.map(n=>n.id):[QF];
 for(const l of lvs){const xs=QI.filter(x=>x.l===l&&(!ws.length||ws.every(p=>x.s.includes(p))));if(!xs.length)continue;
  R.push({k:'h1',t:`${may(LV[l].plural)} (${nf(xs.length)})`});const sub=LV[l].acercar&&LV[l].intermedio&&LV[LV[l].intermedio]?.clave?LV[l].intermedio:null;
  if(!sub){for(const x of xs)R.push({k:'o',c:x.c,g:may(LV[l].plural)});continue}
  const cl=LV[sub].clave,gr=new Map();for(const x of xs){const p=U[x.c][cl]||'';if(!gr.has(p))gr.set(p,[]);gr.get(p).push(x)}
  for(const p of [...gr.keys()].sort((a,b)=>QCOL.compare(a?nmINE(a):'',b?nmINE(b):''))){R.push({k:'h2',t:p2n(p),g:may(LV[l].plural)});for(const x of gr.get(p))R.push({k:'o',c:x.c,g:`${may(LV[l].plural)} · ${p2n(p)}`})}}
 // con texto y ámbito concreto: última fila para buscar en todos los ámbitos, con cuántas unidades más encontraría
 QNU=R.filter(r=>r.k==='o'&&r.g!=='Recientes').length;QMAS=0;
 if(ws.length&&QF!=='*'){QMAS=QI.filter(x=>x.l!==QF&&ws.every(p=>x.s.includes(p))).length;if(QMAS)R.push({k:'o',todos:true,g:''})}
 QR=R;QTOP=[];QOP=[];let y=0;R.forEach((r,i)=>{QTOP.push(y);y+=QH[r.k];if(r.k==='o'){r.n=QOP.length;QOP.push(i)}});QTOP.push(y);QN=QOP.length}
const p2n=p=>p?nm(p):'Sin unidad intermedia';
const qFila=y=>{let a=0,b=QR.length-1;while(a<b){const m=(a+b+1)>>1;if(QTOP[m]<=y)a=m;else b=m-1}return a};
function qPintar(){QRAF=0;const L=$('qlist');
 // alto de la lista: lo que ocupa, hasta el 60 % de la ventana menos la cabecera de la caja; en la hoja inferior, el resto de la pantalla
 if(!$('qpop').classList.contains('hoja')){const resto=$('qpop').offsetHeight-L.offsetHeight,max=Math.max(132,innerHeight*.6-resto);L.style.height=Math.min(QN?QTOP[QR.length]:44,max)+'px'}else L.style.height='';
 if(!QN){const t=$('q').value.trim();
  L.style.height='';L.innerHTML=`<li class="vacio" role="option" aria-disabled="true" aria-selected="false">Ninguna unidad contiene «${esc(t)}».</li>`;
  $('qhd').textContent='';$('q').removeAttribute('aria-activedescendant');return}
 const st=L.scrollTop,h=L.clientHeight||400,r0=qFila(st),r1=qFila(st+h);let a=r0,b=r1,n=0;for(let i=a;i<=b;i++)if(QR[i].k==='o')n++;
 // margen alrededor de lo visible hasta QMAX-1 opciones; la activa se añade siempre, aunque esté fuera de la ventana
 while(n<QMAX-1&&(a>0||b<QR.length-1)){if(b<QR.length-1){b++;if(QR[b].k==='o')n++}if(n<QMAX-1&&a>0){a--;if(QR[a].k==='o')n++}}
 while(n>QMAX-1){if(QR[b].k==='o')n--;b--}
 const idx=[];for(let i=a;i<=b;i++)idx.push(i);const ia=QA>=0?QOP[QA]:-1;if(ia>=0&&(ia<a||ia>b))idx.push(ia);
 L.innerHTML=idx.map(i=>{const r=QR[i],y=QTOP[i];if(r.k!=='o')return `<li role="presentation" class="${r.k}" style="top:${y}px">${esc(r.t)}</li>`;
  const act=r.n===QA;if(r.todos)return `<li role="option" id="qo${r.n}" data-t="1" aria-selected="${act}" aria-setsize="${QN}" aria-posinset="${r.n+1}" class="todos${act?' act':''}" style="top:${y}px"><span>Buscar «${esc($('q').value.trim())}» en todos los ámbitos</span><small>${nf(QMAS)} más en otros ámbitos${QNU?'':`; ninguna en ${esc(LV[QF].plural)}`}</small></li>`;
  const u=U[r.c],cur=r.c===S.c;return `<li role="option" id="qo${r.n}" data-c="${esc(r.c)}" aria-selected="${act}" aria-setsize="${QN}" aria-posinset="${r.n+1}" class="${[act?'act':'',cur?'cur':''].filter(Boolean).join(' ')}" style="top:${y}px"><span>${esc(nm(r.c))}</span><small>${esc(LVN[u.l])} · ${esc(r.c)}${u.tfm?' · '+esc(u.tfm):''}${cur?' · unidad actual':''}</small></li>`}).join('')+
  `<li role="presentation" aria-hidden="true" class="sz" style="top:${QTOP[QR.length]}px"></li>`;
 // cabecera fija: el ámbito y, si lo hay, el municipio de la primera fila visible
 const f=QR[r0];$('qhd').textContent=st>0&&f?(f.k==='h1'?'':f.k==='h2'?(QR.slice(0,r0).reverse().find(x=>x.k==='h1')?.t||''):f.g):'';$('qhd').hidden=!$('qhd').textContent;
 if(QA>=0)$('q').setAttribute('aria-activedescendant','qo'+QA);else $('q').removeAttribute('aria-activedescendant')}
const qPedir=()=>{if(!QRAF)QRAF=requestAnimationFrame(qPintar)};
function qVer(centro){if(QA<0)return;const L=$('qlist'),i=QOP[QA],y=QTOP[i],h=QH.o,cab=i>0&&QR[i-1].k!=='o'?QH[QR[i-1].k]:0;
 if(centro)L.scrollTop=Math.max(0,y-(L.clientHeight-h)/2);else if(y<L.scrollTop)L.scrollTop=Math.max(0,y-cab);else if(y+h>L.scrollTop+L.clientHeight)L.scrollTop=y+h-L.clientHeight}
function qAnunciar(){const t=qTexto(),mas=QMAS?`; ${nf(QMAS)} más en otros ámbitos (última fila)`:'';$('qn').textContent=!QN?'Ninguna unidad':t?`${nf(QNU)} ${QNU===1?'resultado':'resultados'}${QF==='*'?' en todos los ámbitos':' en '+LV[QF].plural}${mas}`:
 `${nf(QNU)} ${QF==='*'?'unidades':LV[QF].plural}${QR[0]?.t==='Recientes'?', con las recientes primero':''}. Flechas para recorrer, Intro para elegir.`}
function qAbrir(){if(QSIN){QSIN=false;return}if(!$('qpop').hidden)return;QF=S.l;qFilas();
 QA=QOP.findIndex(i=>QR[i].c===S.c&&QR[i].g!=='Recientes');$('qpop').hidden=false;$('q').setAttribute('aria-expanded','true');$('qb').setAttribute('aria-expanded','true');
 qMovil();qPintar();qVer(true);qPintar();qAnunciar()}
function qCerrar(){$('qpop').hidden=true;$('q').setAttribute('aria-expanded','false');$('qb').setAttribute('aria-expanded','false');$('q').removeAttribute('aria-activedescendant');QA=-1;$('qn').textContent=''}
// en pantallas estrechas, hoja inferior desde el campo hasta el pie de la ventana
function qMovil(){const m=matchMedia('(max-width:600px)').matches;$('qpop').classList.toggle('hoja',m);if(m){const r=$('q').getBoundingClientRect();$('qpop').style.top=Math.round(r.bottom+4)+'px'}else $('qpop').style.top=''}
// la fila «todos» amplía la búsqueda sin cerrar la lista; volver a escribir desde vacío devuelve al ámbito de la barra
function qTodos(){QF='*';qFilas();QA=-1;$('qlist').scrollTop=0;qPintar();qAnunciar()}
const qFilaElegir=r=>{if(r.todos)qTodos();else qElegir(r.c)};
function qElegir(c){if(!U[c])return;qCerrar();S.c=c;S.l=U[c].l;go()}
function qMover(i){if(!QN)return;QA=Math.max(0,Math.min(QN-1,i));qVer(false);qPintar()}
$('q').oninput=()=>{if($('qpop').hidden){QSIN=false;qAbrir()}if(!qTexto())QF=S.l;QA=-1;qFilas();$('qlist').scrollTop=0;qPintar();qAnunciar()};
$('q').onkeydown=e=>{const abierto=!$('qpop').hidden,k=e.key;
 if(k==='ArrowDown'||k==='ArrowUp'){e.preventDefault();if(!abierto){QSIN=false;qAbrir();return}if(e.altKey&&k==='ArrowUp'){qCerrar();return}qMover(QA<0?(k==='ArrowDown'?0:QN-1):k==='ArrowDown'?(QA+1)%QN:(QA-1+QN)%QN)}
 else if(abierto&&(k==='Home'||k==='End')){e.preventDefault();qMover(k==='Home'?0:QN-1)}
 else if(abierto&&(k==='PageDown'||k==='PageUp')){e.preventDefault();qMover((QA<0?0:QA)+(k==='PageDown'?10:-10))}
 else if(k==='Enter'){e.preventDefault();if(abierto&&QA>=0&&QR[QOP[QA]])qFilaElegir(QR[QOP[QA]]);else if(QN===1)qFilaElegir(QR[QOP[0]]);else{const t=sinT($('q').value),x=QI.find(
 x=>sinT(x.t)===t||x.c===t);if(x)qElegir(x.c);else if(!abierto){QSIN=false;qAbrir()}}}
 else if(k==='Escape'){if(abierto){e.preventDefault();qCerrar()}else $('q').value=nm(S.c)}};
$('q').onfocus=()=>{$('q').select();qAbrir()};
$('q').onclick=()=>{QSIN=false;qAbrir()};
$('qb').onclick=()=>{if($('qpop').hidden){$('q').value=nm(S.c);QSIN=true;$('q').focus();QSIN=false;qAbrir()}else qCerrar()};
$('qb').onmousedown=e=>e.preventDefault();
$('qx').onclick=()=>{qCerrar();QSIN=true;$('q').focus()};
$('cbx').addEventListener('focusout',e=>{if($('cbx').contains(e.relatedTarget))return;setTimeout(()=>{if(!$('cbx').contains(document.activeElement)){qCerrar();$('q').value=nm(S.c)}},0)});
$('qlist').onscroll=qPintar;
$('qlist').onmousedown=e=>e.preventDefault();
$('qlist').onclick=e=>{const li=e.target.closest('li[data-c],li[data-t]');if(!li)return;if(li.dataset.t)qTodos();else qElegir(li.dataset.c)};
addEventListener('resize',()=>{if(!$('qpop').hidden){qMovil();qPedir()}});
$('wl').onclick=e=>{const b=e.target.closest('button[data-c]');if(b&&U[b.dataset.c]){S.c=b.dataset.c;S.l=U[S.c].l;go()}};
// ---------- información básica
// E10: un nombre que empieza por las iniciales de una unidad que lo contiene («NA - Zona 4», dentro de la zona básica Nueva Andalucía) lleva ese nombre al lado
function nmLargo(c){const n=nm(c),m=/^([A-ZÁÉÍÓÚÑ]{2,4}) - /.exec(n);if(!m)return n;const ini=s=>s.split(/[\s-]+/).filter(w=>/^[A-ZÁÉÍÓÚÑ]/.test(w)).map(w=>w[0]).join('');
 const p=parents(c).find(x=>x!==RC&&ini(nm(x))===m[1]);return p?`${n} (${nm(p)})`:n}
function head(){
 const u=U[S.c],yP=MF('pob').ultimo,yC=MF('cpob').ultimo,yD=MF('den').ultimo;const P=recF('pob',S.l,S.c,yP),P26=recF('cpob',S.l,S.c,yC),Dn=recF('den',S.l,S.c,yD);
 // E10: pertenencias en pares nivel y unidad; con más de 3, el resto se pliega tras «Ver todas»
 const pp=[...parents(S.c).filter(c=>c!==RC).map(c=>[LVN[U[c].l],nmLargo(c)]),...LV[u.l].contenido_en.filter(l=>LV[l].sin_unidad&&LV[l].clave&&u[LV[l].clave]===null).map(l=>[LVN[l],LV[l].sin_unidad])],
  dl=a=>`<dl class="par">${a.map(([k,v])=>`<div><dt>${esc(k)}</dt><dd>${esc(v)}</dd></div>`).join('')}</dl>`,
  // P13 (plan 18-12): para que la tira quepa en una fila, las pertenencias y las notas de la unidad van plegadas tras un
  // resumen que dice cuántas hay; abiertas, se ven todas, como antes. Al imprimir se abren (js/salida.js).
  notas=(u.nota?`<small class="nota">${esc(u.nota)}</small>`:'')+(u.e?`<small>Entre paréntesis, la entidad singular con más tramos de calle en la sección, según el callejero del INE</small>`:''),
  res=[pp.length?`Pertenece a ${pp.length===1?'1 unidad':pp.length+' unidades'}`:'',notas?(pp.length?'notas':'Notas de la unidad'):''].filter(Boolean).join(' y '),
  par=res?`<details class="parx"><summary>${esc(res)}</summary>${pp.length?dl(pp):''}${notas}</details>`:'';
 const cells=[`<small>${esc(LVN[u.l])} · ${esc(S.c)}</small><span class="big">${esc(nm(S.c))}</span>${pp.length?'':`<small class="par">Provincia de Almería</small>`}${par}`,
  `<small>Población ${yP} <span class="srcg"><span class="src">Atlas</span>${AY('f:adrh','Atlas de renta (ADRH)')}</span></small><b>${esc(fmt(IND.pob,P))}</b>`,`<small>Población ${yC} <span class="srcg"><span class="src">Censo</span>${AY('f:censo','Censo Anual de Población')}</span></small><b>${esc(fmt(IND.pob,P26))}</b>`,
  (LV[u.l].superficie_no_procede?`<small>Superficie</small><b>no procede</b><small>${esc(LV[u.l].superficie_no_procede)}</small>`:`<small>Superficie</small><b>${esc(nf(u.km2,u.km2<10?2:0))} km²</b>`),`<small>Densidad ${yD}</small>${(t=>{const m=/^no procede: */.exec(t);return m?`<b>no procede</b><small>${esc(t.slice(m[0].length))}</small>`:`<b${t.length>24?' class="tx"':''}>${esc(t)}</b><small>hab./km²</small>`})(fmt(IND.den,Dn))}`];
 for(const n of NIV)if(n.recuento&&u[n.recuento])cells.push(`<small>${esc(may(n.plural))}</small><b>${esc(u[n.recuento])}</b>`);
 $('head').innerHTML=cells.map(c=>`<div>${c}</div>`).join('');
}
// ---------- pestañas (E2): patrón ARIA con tabindex itinerante; las flechas mueven el foco e Intro o Espacio activan
// P12 (plan 18-12): las pestañas se agrupan en un menú de dos niveles. La primera fila elige el grupo y abre la última
// pestaña vista de ese grupo (la primera, si no se ha visto ninguna); la segunda es la lista de pestañas del grupo, con el
// mismo patrón ARIA de antes. Las claves de las pestañas no cambian, así que las direcciones antiguas abren la misma vista.
// Una pestaña que no esté en ningún grupo (por ejemplo, un bloque nuevo) va a Herramientas, para que nunca quede oculta.
const GRUPOS=[
 {g:'inicio',t:'Inicio',b:['inicio','ficha']},
 {g:'pob',t:'Población y hogares',b:['poblacion','estudios','nacion','segreg']},
 {g:'renta',t:'Renta y desigualdad',b:['renta','desig','umbrales','trayect','vulner']},
 {g:'trab',t:'Trabajo y economía',b:['empleo','activ']},
 {g:'viv',t:'Vivienda y territorio',b:['vivienda','vtur','alquiler','urban']},
 {g:'elec',t:'Elecciones',b:['elec']},
 {g:'herr',t:'Herramientas',b:['buscar','zona','metodo']}];
const GULT={};
function grupoDe(k){return GRUPOS.find(G=>G.b.includes(k))||GRUPOS[GRUPOS.length-1]}
function bloquesDe(G){const ks=G.b.filter(k=>BLK.some(b=>b.k===k));if(G===GRUPOS[GRUPOS.length-1])for(const b of BLK)if(!GRUPOS.some(H=>H.b.includes(b.k)))ks.splice(ks.length-1,0,b.k);return ks.map(k=>BLK.find(b=>b.k===k))}
function tabs(){const G=grupoDe(S.b);GULT[G.g]=S.b;
 $('grupos').innerHTML=`<ul>${GRUPOS.filter(H=>bloquesDe(H).length).map(H=>`<li><button type="button" id="grp-${H.g}" data-g="${H.g}" aria-controls="tabs"${H===G?' aria-current="true"':''}${lG(H)}>${esc(tG(H))}</button></li>`).join('')}</ul>`;
 $('tabs').setAttribute('aria-label',EN()?`Blocks in ${tG(G)}`:`Bloques de ${G.t}`);
 $('tabs').innerHTML=bloquesDe(G).map(b=>`<button type="button" role="tab" id="tab-${b.k}" data-k="${b.k}" aria-selected="${b.k===S.b}" aria-controls="view" tabindex="${b.k===S.b?0:-1}"${lB(b)}>${esc(tB(b))}</button>`).join('');$(`view`).setAttribute(`aria-labelledby`,`tab-`+S.b);tabVer()}
$('grupos').onclick=e=>{const x=e.target.closest('button[data-g]');if(!x)return;const G=GRUPOS.find(H=>H.g===x.dataset.g),bs=bloquesDe(G),k=bs.some(b=>b.k===GULT[G.g])?GULT[G.g]:bs[0].k;if(k!==S.b){abrirB(k);arriba()}};
// P7 (auditoría 2): en pantallas estrechas la tira de pestañas se desplaza; un degradado en el borde avisa de que hay más
// pestañas a ese lado, y la pestaña activa se trae a la vista
function tabSombra(){const t=$('tabs');t.classList.toggle('mas-d',t.scrollLeft+t.clientWidth<t.scrollWidth-2);t.classList.toggle('mas-i',t.scrollLeft>2)}
function tabVer(){const t=$('tabs'),a=t.querySelector('[aria-selected=true]');if(a&&t.scrollWidth>t.clientWidth){const l=a.offsetLeft,r=l+a.offsetWidth;if(l<t.scrollLeft+24)t.scrollLeft=Math.max(0,l-24);else if(r>t.scrollLeft+t.clientWidth-24)t.scrollLeft=r-t.clientWidth+24}tabSombra()}
$('tabs').addEventListener('scroll',tabSombra,{passive:true});addEventListener('resize',tabSombra);
function abrirB(k,i){S.b=k;const B=BLK.find(x=>x.k===k);if(i&&B.ind?.includes(i))S.i=i;if(B.ind&&!B.ind.includes(S.i))S.i=B.ind[0];go()}
// E9: al cambiar de pestaña, si el contenido había quedado arriba de la ventana, se vuelve al principio del bloque
const arriba=()=>{const y=$('wl').getBoundingClientRect().top+scrollY-($('barra').getBoundingClientRect().top<=0&&getComputedStyle($('barra')).position==='sticky'?$('barra').offsetHeight:0);if(scrollY>y)scrollTo(0,Math.max(0,y))};
$('tabs').onclick=e=>{const b=e.target.closest('[role=tab]');if(b&&b.dataset.k!==S.b){abrirB(b.dataset.k);arriba()}};
$('tabs').onkeydown=e=>{const ts=[...$('tabs').querySelectorAll('[role=tab]')],i=ts.indexOf(document.activeElement);if(i<0)return;let j=null;
 if(e.key==='ArrowRight')j=(i+1)%ts.length;else if(e.key==='ArrowLeft')j=(i-1+ts.length)%ts.length;else if(e.key==='Home')j=0;else if(e.key==='End')j=ts.length-1;
 if(j==null)return;e.preventDefault();ts.forEach((t,k)=>t.tabIndex=k===j?0:-1);ts[j].focus()};
// ---------- ficha (E10): indicadores titulares de la unidad frente a la provincia
const FICHA=['pob','ext','edad','cm65','rnp','mduc','gini','r60','u10'];
const bloqueDe=k=>BLK.find(b=>b.ind?.includes(k))?.k;
// diferencia entre la unidad y una referencia, con la misma regla que los KPI: puntos para porcentajes, % para el resto, parte para recuentos
// A3 (auditoría 2): una diferencia que se escribe como 0 es «igual», con cualquier signo
function difer(k,me,r){const d=difer0(k,me,r);if(!d.parte&&/^[+−]0(,0+)?( |$)/.test(d.t)){d.t='igual';d.cero=true}else d.cero=false;return d}
function difer0(k,me,r){const I=IND[k];if(k==='pob'||k==='cpob'||IND[k]?.parte)return {t:`${nf(100*me[0]/r[0],1)} %`,parte:true};
 // E11: una diferencia de edades se da en años, no en porcentaje
 if(I.u==='años'){const x=me[0]-r[0];return {t:`${x>=0?'+':'−'}${nf(Math.abs(x),1)} ${Math.abs(x)===1?'año':'años'}`,x,abs:true}}if(I.f===pct||I.pp){const x=me[0]-r[0],dd=I.pp||1;return {t:`${x>=0?'+':'−'}${nf(Math.abs(x),dd)} puntos`,x}}// P04: en una variable con signo (escala divergente) o con la referencia en 0, la diferencia va en unidades, no en porcentaje
 if(r[0]===0||I.src.some(s=>MF(s.f).escala==='divergente')){const x=me[0]-r[0];return {t:`${x>=0?'+':'−'}${I.f(Math.abs(x))}`,x,abs:true}}
 const x=100*(me[0]/r[0]-1);return {t:`${x>=0?'+':'−'}${nf(Math.abs(x),1)} %`,x}}
// A3: motivo de un «sin dato», el mismo que da la frase del bloque
const ndMot=(s,lv,c,y)=>{if(!s)return '';if(s.g==='adrh'&&PROP.includes(lv)&&!s.ay.includes(String(y)))return `agregado solo para ${rangoP(s.ay)}`;return bajaCob(s.f,lv,c,y)||cobMot(s.f,lv,c,y)?motivoND(s.f,lv,c,y).replace(/^sin valor: /,''):''};
// P6 (auditoría 2): la ficha lee datos/ficha.json, extracto literal de las celdas que muestra, en vez de los ficheros completos.
// Si falta alguna celda en el extracto, carga los ficheros completos (nunca muestra un «sin dato» por falta de extracto).
let FXP=null;
async function fichaDatos(lv,pv){const need=[];for(const k of FICHA){const I=IND[k];if(!okLev(I,lv))continue;const ys=yearsFor(I,lv),y=ys[ys.length-1];if(y==null)continue;const s=srcFor(I,lv,y);if(s)need.push([s.f,String(y),lv]);
  if(!pv&&okLev(I,RAIZ)){const sp=srcFor(I,RAIZ,y);if(sp)need.push([sp.f,String(y),RAIZ])}}
 const falta=need.filter(([f])=>!cache['d:'+f]);if(!falta.length)return [];
 try{FXP=FXP||await get('datos/ficha.json')}catch(e){FXP={ficheros:{}}}
 // falta el año o falta el nivel: un nivel ausente del extracto no es un «sin dato» (pasó con r60 en las zonas ERACIS en la versión 1.4.0)
 if(falta.some(([f,y,l])=>!FXP.ficheros[f]?.ids.includes(y)||!FXP.ficheros[f].valores?.[l])){await Promise.all(FICHA.map(loadInd));return []}
 return [...new Set(falta.map(([f])=>f))]}
async function ficha(){
 const g=GEN,lv=S.l,c=S.c,pv=c===RC;const tmp=await fichaDatos(lv,pv);if(g!==GEN)return;
 // el extracto entra en la caché solo mientras se escribe la tabla (código síncrono) y sale después: ningún otro bloque lo ve
 // la columna y la leyenda dicen «Año» si el último dato de cada indicador es un año (como hasta ahora) y «Periodo» si alguno no lo es
 const fU=FICHA.map(k=>okLev(IND[k],lv)?yearsFor(IND[k],lv).slice(-1)[0]:null).filter(y=>y!=null),fA=todosAnios(fU),fT=fA?'Año':'Periodo';
 const fila=k=>{const I=IND[k],ab=`<button type="button" class="lnk" data-b="${bloqueDe(k)}" data-k="${k}">${esc(I.t)}</button>${AY('i:'+k,I.t)}`;
  if(!okLev(I,lv))return `<tr role="row"><th scope="row" role="rowheader">${ab}</th><td colspan="5" role="cell" data-l="Unidad">${esc(I.noagg?`No se agrega en este ámbito`:`Sin dato en este ámbito`)}</td></tr>`;
  const ys=yearsFor(I,lv),y=ys[ys.length-1],s=srcFor(I,lv,y),r=s?recF(s.f,lv,c,y):null;
  let pc='',dc='',pAg=false;if(pv)pc='Es la provincia';else if(!okLev(I,RAIZ))pc='No se agrega';else{const sp=srcFor(I,RAIZ,y),rp=sp?recF(sp.f,RAIZ,RC,y):null;pc=fmt(I,rp);pAg=!!sp&&orig(sp,RAIZ)==='propio'&&['ok','ci','cs'].includes(st(rp)); // E7
   if(sp&&s&&sp.f===s.f&&st(r)==='ok'&&st(rp)==='ok'&&typeof r[0]==='number'&&typeof rp[0]==='number'){const d=difer(k,r,rp);dc=d.parte?`${d.t} de la provincia`:d.t}else if(st(r)!=='ok'||st(rp)!=='ok')dc=''}
  const uAg=s&&orig(s,lv)==='propio'&&['ok','ci','cs'].includes(st(r)),nd=st(r)==='nd'?ndMot(s,lv,c,y):'';
  return `<tr role="row"><th scope="row" role="rowheader">${ab}</th><td class="r" role="cell" data-l="Unidad">${esc(fmt(I,r))}${uAg?'<small class="ap">agregado propio</small>':''}${nd?`<small class="ap">${esc(nd)}</small>`:''}</td><td class="r" role="cell" data-l="Provincia">${esc(pc)}${pAg?'<small class="ap">agregado propio</small>':''}</td><td class="r" role="cell" data-l="Diferencia">${esc(dc)}</td><td class="r" role="cell" data-l="${fT}">${esc(perC(y))}</td><td class="fu" role="cell" data-l="Fuente">${s?(s.g===`adrh`?`Atlas`:`Censo`)+', '+esc(tablaL(s,lv))+AY('f:'+s.g,s.fu||(s.g===`adrh`?`Atlas`:`Censo`)):''}</td></tr>`};
 for(const f of tmp)cache['d:'+f]=FXP.ficheros[f];let filas;try{filas=FICHA.map(k=>fila(k)).join('')}finally{for(const f of tmp)if(cache['d:'+f]===FXP.ficheros[f])delete cache['d:'+f]}
 $('view').innerHTML=`<div class="grid"><div class="box"><h2>${esc(nm(c))}: datos titulares</h2>${U[c]&&U[c].tfm?`<p class="meta" style="margin:-4px 0 8px">Zona local: ${esc(U[c].tfm)} (rótulo según un trabajo fin de máster de 2024; ver Método, «Zonas locales de La Mojonera»).</p>`:''}
 <div class="scroll"><table class="ftab" role="table"><caption class="meta" style="text-align:left;padding:0 0 6px">${esc(kpiT(lv,c,nm(c)))}. Último ${fA?'año':'periodo'} disponible de cada indicador en este ámbito. Diferencia con la provincia: para porcentajes, en puntos; para la población, la parte de la provincia; para el resto, en porcentaje; solo entre valores publicados de la misma fuente.</caption><thead><tr role="row"><th scope="col" role="columnheader">Indicador</th><th scope="col" role="columnheader" class="r">Unidad</th><th scope="col" role="columnheader" class="r">Provincia</th><th scope="col" role="columnheader" class="r">Diferencia</th><th scope="col" role="columnheader" class="r">${fT}</th><th scope="col" role="columnheader">Fuente</th></tr></thead><tbody>${filas}</tbody></table></div>
 <p class="meta" style="margin:10px 0 0">Cada indicador abre su bloque.</p><p class="meta" style="margin:4px 0 0">Niveles: ${[...ALL].reverse().filter(l=>l!==RAIZ).map(
 l=>{const n=kids(l).length;return `${n} ${n===1?cto(l):LV[l].plural_corto}`}).join(', ')} y ${art(RAIZ)} ${cto(RAIZ)} (seccionado de ${esc(anioSecc())}).</p></div>
 <div class="box"><h2 class="mt">Dónde está ${esc(nm(c))}</h2><p class="meta prog" id="mapst" aria-live="polite"></p><div id="map" role="region" aria-label="Mapa de situación de ${esc(nm(c))}"></div><p class="meta">Contorno de la unidad elegida sobre los límites municipales y comarcales. Pulsa una unidad para elegirla.</p></div></div>
 <div class="box" id="fcmp" style="margin-top:14px"></div>`;
 $('view').querySelectorAll('button[data-b]').forEach(x=>x.onclick=()=>{const k=x.dataset.k,I=IND[k],ys=yearsFor(I,S.l);if(ys.length)S.y=ys[ys.length-1];abrirB(x.dataset.b,k)});
 // P15: comparador de dos unidades (js/compara.js), sin esperar al mapa
 if(typeof fichaCmp==='function')fichaCmp().catch(e=>{if($('cmps'))$('cmps').textContent='No se pudo cargar la comparación ('+e.message+').'});
 await locator();
}
