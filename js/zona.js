// Almería por secciones · js/zona.js
// P09: zona a medida. El visitante elige hasta 60 municipios o secciones y la página calcula sus agregados.
// La zona se guarda solo en este navegador (localStorage, dentro de try y catch) y no viaja en la dirección.
// Script clásico: lo carga js/carga.js después de metodo.js y antes de estado.js.

// P09-motor-inicio
// Motor de agregación. Sin dependencias de la página: banco/p09_control.mjs lo extrae de este fichero y lo ejecuta
// tal cual contra los agregados publicados de comarca y provincia.
// Reglas copiadas de scripts/p06_agregados.py (que copia las de build_30850.py), con el mismo orden de suma y el
// mismo redondeo que Python (mitad al par sobre el valor exacto del número).
// ZREGLA decide qué hacer con las cotas: 'herencia' (pipeline: la cota entra con su valor y el agregado hereda su
// sentido) o 'regla4' (instrucciones del proyecto: la unidad con cota queda fuera). null = sin decidir.
let ZREGLA = 'regla4';  // decidido por el responsable el 2026-12-08 (regla 4 en pipeline y página)
const ZPESO = {edad:'p',m18:'p',m65a:'p',ext:'p',u5:'p',u75:'p',u10:'p',r40:'p',r50:'p',r60:'p',r140:'p',r160:'p',r200:'p',ruc:'p',rnp:'p',rbp:'p',fsal:'rb',fpen:'rb',fdes:'rb',fopr:'rb',fotr:'rb',thog:'h',unip:'h',rnh:'h',rbh:'h'};
const ZRND = {pob:0,den:1,edad:1,m18:1,m65a:1,ext:1,thog:2,unip:1,rnp:0,rbp:0,rnh:0,rbh:0,ruc:0,u5:1,u75:1,u10:1,r40:1,r50:1,r60:1,r140:1,r160:1,r200:1,fsal:1,fpen:1,fdes:1,fopr:1,fotr:1,cpob:0};
const ZFLIP = {cota_inferior:'cota_superior',cota_superior:'cota_inferior'};
const ZMIN = 95;
// round(x, n) de Python: redondeo del valor exacto del doble, con empate al par
function pyRound(x, n){
 if(!isFinite(x))return x;const neg=x<0,s=Math.abs(x).toFixed(100),[ent,dec]=s.split('.');
 const keep=BigInt(ent+dec.slice(0,n)),rest=dec.slice(n);let up=false;
 if(rest[0]>'5')up=true;else if(rest[0]==='5')up=/[1-9]/.test(rest.slice(1))||(keep%2n===1n);
 const k=up?keep+1n:keep,v=Number(k)/10**n;return neg?-v:v}
// suma de recuentos
function zSuma(vals, regla){
 const st=new Set(vals.map(v=>v[1]));
 if([...st].every(s=>s==='dato'))return {r:[vals.reduce((a,v)=>a+v[0],0),'dato'],motivo:null};
 if(regla==='regla4')return {r:[null,'sin_dato'],motivo:'una o más unidades con cota u oculto: el recuento quedaría incompleto'};
 const miss=vals.some(v=>v[0]==null),cots=new Set(vals.filter(v=>String(v[1]).startsWith('cota')).map(v=>v[1]));if(miss)cots.add('cota_superior');
 if(cots.size===1)return {r:[vals.filter(v=>v[0]!=null).reduce((a,v)=>a+v[0],0),[...cots][0]],motivo:null};
 return {r:[null,'sin_dato'],motivo:'cotas en los dos sentidos'}}
// media ponderada; los pesos nulos o cero no cuentan en el denominador de la cobertura (como en el pipeline)
// wok[i]: el ponderador de la unidad es «dato» (regla 4: una unidad con la población o el tamaño del hogar en cota tampoco entra)
function zMedia(vals, ws, regla, wok){
 const inc=[];vals.forEach((v,i)=>{const w=ws[i];if(v[0]!=null&&w&&(regla!=='regla4'||(v[1]==='dato'&&wok[i])))inc.push([v[0],v[1],w])});
 const wt=ws.reduce((a,w)=>a+(w||0),0),wi=inc.reduce((a,x)=>a+x[2],0);
 if(!inc.length||!wt)return {r:[null,'sin_dato'],cob:0,motivo:'ninguna unidad con valor'};
 const cob=100*wi/wt,cots=new Set(inc.filter(x=>x[1]!=='dato').map(x=>x[1]));
 if(cob<ZMIN)return {r:[null,'sin_dato'],cob,motivo:`la cobertura queda por debajo del ${ZMIN} %`};
 if(cots.size>1)return {r:[null,'sin_dato'],cob,motivo:'cotas en los dos sentidos'};
 return {r:[inc.reduce((a,x)=>a+x[0]*x[2],0)/wi,cots.size?[...cots][0]:'dato'],cob,motivo:null}}
// k: clave del indicador (pob, den, ext, edad, ...); mm: códigos; y: año; celda(f,c,y) -> [valor, estado] o [null,'sin_dato'];
// km2: superficie de la zona (solo para den). Devuelve {r, cob, motivo, excluidos, conCota, sinPeso}.
function zAgrega(k, mm, y, celda, regla, km2){
 const kk=k==='den'?'pob':k;
 const esp=r=>r[0]!=null?[pyRound(100-r[0],1),ZFLIP[r[1]]||r[1]]:[null,r[1]];
 const vals=mm.map(c=>{const r=celda(kk,c,y);return kk==='ext'?esp(r):r});
 let o;
 if(kk==='pob')o=zSuma(vals,regla);
 else{const ws=mm.map(c=>{const p=celda('pob',c,y)[0];if(ZPESO[kk]==='p')return p;if(ZPESO[kk]==='rb'){const b=celda('rbp',c,y)[0];return p!=null&&b!=null?p*b:null}const t=celda('thog',c,y)[0];return p!=null&&t?p/t:null});
  const wok=mm.map(c=>celda('pob',c,y)[1]==='dato'&&(ZPESO[kk]==='p'||(ZPESO[kk]==='rb'?celda('rbp',c,y)[1]==='dato':celda('thog',c,y)[1]==='dato')));
  o=zMedia(vals,ws,regla,wok);o.sinPeso=mm.filter((c,i)=>!ws[i]);o.pesoCota=mm.filter((c,i)=>ws[i]&&!wok[i]&&vals[i][1]==='dato')}
 let r=o.r;
 if(r[0]!=null){r=[ZRND[kk]?pyRound(r[0],ZRND[kk]):pyRound(r[0],0),r[1]];
  if(kk==='ext')r=[pyRound(100-r[0],1),ZFLIP[r[1]]||r[1]];
  if(k==='den')r=km2?[pyRound(r[0]/km2,1),r[1]]:[null,'sin_dato']}
 return {r,cob:o.cob??null,motivo:o.motivo,pesoCota:o.pesoCota||[],excluidos:mm.filter((c,i)=>vals[i][0]==null),conCota:mm.filter((c,i)=>String(vals[i][1]).startsWith('cota')),sinPeso:o.sinPeso||[]}}
// P09-motor-fin

// ---------- estado de la zona
const ZMAX=60,ZKEY='almeria-por-secciones.zona.v1',ZLV=['municipio',BASEN];
let Z={l:'municipio',c:[]},ZOK=null,ZYA=null,ZYC=null,ZMSG='',zLay=null;
const zValida=x=>{if(!x||!ZLV.includes(x.l)||!Array.isArray(x.c))return null;const c=[...new Set(x.c.map(String))].filter(k=>U[k]&&U[k].l===x.l).slice(0,ZMAX);return {l:x.l,c}};
function zLeer(){try{const t=localStorage.getItem(ZKEY);ZOK=true;const x=zValida(t?JSON.parse(t):null);if(x)Z=x}catch(e){ZOK=false}}
function zGuardar(){try{localStorage.setItem(ZKEY,JSON.stringify(Z));ZOK=true}catch(e){ZOK=false}}
let zLeida=false;
// ---------- reglas por indicador
const ZADRH=['pob','den','ext','edad','m18','cm65','thog','unip','rnp','rnh','rbp','rbh','ruc','fsal','fpen','fdes','fopr','fotr','u5','u75','u10','r40','r50','r60','r140','r160','r200'];
const ZFILE={cm65:'m65a'};
const zF=k=>ZFILE[k]||k;
const ZNOC={cext:1,cnx:1,cm15:1,cenv:1,cdep:1,cmasc:1,cden:1};
const ZNOCT='No se agrega en la página: el agregado del Censo se calcula con los recuentos de las tablas originales, que la página no carga; rehacerlo con los porcentajes redondeados no reproduce las cifras publicadas.';
const zCelda=(f,c,y)=>recF(f,Z.l,c,y)||[null,'sin_dato'];
const zKm2=()=>Z.l==='municipio'?pyRound(Z.c.reduce((a,c)=>a+U[c].km2,0),5):null;
const ZDENS='No se calcula para secciones: la superficie de una sección cambia con el seccionado de cada año y la página solo guarda la de 2026.';
const zAnios=f=>MF(f).agregado_propio.map(String);
// secciones de la zona sin fila en los datos de un año del Atlas (el seccionado de ese año es otro)
const zFaltanY=y=>Z.l==='municipio'?[]:Z.c.filter(c=>{const r=recF('pob',BASEN,c,y);return !r||(r[0]==null&&r[1]==='sin_dato')});
function zFila(k){
 const I=IND[k],f=zF(k),y=ZYA;
 if(!zAnios(f).includes(y))return {k,t:I.t,v:'sin agregado',m:`Solo se agrega en ${rango(MF(f).agregado_propio)}.`};
 if(k==='den'&&Z.l!=='municipio')return {k,t:I.t,v:'no se calcula',m:ZDENS};
 const fal=zFaltanY(y);if(fal.length)return {k,t:I.t,v:'no procede',m:`${fal.length} de las secciones elegidas no existen en los datos de ${y} (${fal.slice(0,4).join(', ')}${fal.length>4?'…':''}); el seccionado de ese año es otro.`};
 if(!ZREGLA)return {k,t:I.t,v:'pendiente',m:'Falta decidir la regla de las cotas (heredar su sentido o dejarlas fuera).'};
 const o=zAgrega(f,Z.c,y,zCelda,ZREGLA,zKm2());
 const ex=o.excluidos.length?` Fuera: ${o.excluidos.length} (${o.excluidos.slice(0,3).map(nm).join(', ')}${o.excluidos.length>3?'…':''}).`:'';
 const cc=o.conCota.length&&ZREGLA==='herencia'?` Con cota: ${o.conCota.length}, el agregado hereda su sentido.`:o.conCota.length?` Con cota, fuera: ${o.conCota.length}.`:'';
 const cob=o.cob!=null?`Cubre el ${nf(pyRound(o.cob,2),2)} % ${ZPESO[f]==='h'?'de los hogares':'de la población'}.`:'';
 const pc=o.pesoCota.length&&ZREGLA==='regla4'?` Con ${ZPESO[f]==='h'?'la población o el tamaño del hogar':'la población'} en cota, fuera: ${o.pesoCota.length}.`:'';
 const sp=o.sinPeso.length?` Sin ${ZPESO[f]==='h'?'hogares':'población'} conocida: ${o.sinPeso.length}.`:'';
 return {k,t:I.t,g:'adrh',v:o.r[0]==null?'sin valor':fmt(I,o.r),m:(o.r[0]==null?may(o.motivo||'sin dato')+'. ':'')+cob+ex+cc+pc+sp}}
// filas del Censo: fichero y su indicador en la página
const ZCEN=[['cpob','pob'],['cden','den'],['cext','ext'],['cnx','cnx'],['cm15','cm15'],['cm65','cm65'],['cenv','cenv'],['cdep','cdep'],['cmasc','cmasc']];
function zFilaC([f,k]){const I=IND[k],y=ZYC,o={k:f,t:I.t,g:'censo'};
 if(ZNOC[f])return {...o,v:'no se agrega',m:ZNOCT};
 const fal=Z.c.filter(c=>{const r=recF('cpob',Z.l,c,y);return !r||r[0]==null});
 if(fal.length)return {...o,v:'sin valor',m:`${fal.length} unidades sin dato en ${y}${Z.l!=='municipio'?' (el seccionado de ese año es otro)':''}.`};
 return {...o,v:fmt(I,[Z.c.reduce((a,c)=>a+recF('cpob',Z.l,c,y)[0],0),'dato']),m:'Suma de los recuentos; el Censo no tiene secreto estadístico.'}}
const ZNOA=['mduc','gini','p8020','n60e','n60x'];
// ---------- pintado
async function zona(){
 if(!zLeida){zLeer();zLeida=true}
 await Promise.all([...new Set([...ZADRH.map(zF),'thog','cpob'])].map(loadF));
 const ya=zAnios('pob');if(!ya.includes(ZYA))ZYA=ya[ya.length-1];const yc=MF('cpob').anios.map(String);if(!yc.includes(ZYC))ZYC=yc[yc.length-1];
 const opL=ZLV.map(l=>`<option value="${l}"${l===Z.l?' selected':''}>${esc(LVN[l])}</option>`).join('');
 const grp=Z.l==='municipio'?kids('comarca'):kids('municipio');
 $('view').innerHTML=`<div class="box zaviso" role="note"><b>Agregado calculado por la página, no publicado por el INE.</b> Se calcula en tu navegador con los valores publicados de cada unidad y las mismas reglas que los agregados propios de comarca y provincia.</div>
 <div class="two"><div class="box"><h2>Zona a medida</h2>
 <div class="f4"><div><label class="lbl" for="zl">Unidades</label><select id="zl">${opL}</select></div>
 <div><label class="lbl" for="zq">Añadir por nombre o código</label><input id="zq" list="zql" autocomplete="off"><datalist id="zql">${kids(Z.l).map(c=>`<option value="${esc(c)}">${esc(nm(c))}</option>`).join('')}</datalist></div>
 <div><label class="lbl" for="zg">Añadir ${Z.l==='municipio'?'los municipios de una comarca':'las secciones de un municipio'}</label><select id="zg"><option value="">Elegir…</option>${grp.map(c=>`<option value="${esc(c)}">${esc(nm(c))}</option>`).join('')}</select></div></div>
 <p class="meta" id="zcnt" aria-live="polite"></p><p class="meta" id="zmsg" aria-live="polite"></p>
 <div class="grp" id="zsel" role="group" aria-label="Unidades de la zona"></div>
 <p><button class="btn sec" type="button" id="zcp">Copiar códigos</button> <button class="btn sec" type="button" id="zvac">Vaciar</button></p>
 <details><summary>Pegar una lista de códigos</summary><label class="lbl" for="zpeg">Códigos separados por comas, espacios o saltos de línea</label><textarea id="zpeg" rows="3" style="width:100%"></textarea><button class="btn sec" type="button" id="zpb">Añadir los códigos</button></details>
 <p class="meta" id="zst"></p></div>
 <div class="box"><p class="meta prog" id="mapst" aria-live="polite"></p><div id="map" role="region" aria-label="Mapa para elegir unidades: un clic añade o quita"></div></div></div>
 <div class="box"><h2>Agregados de la zona</h2>
 <div class="f4"><div><label class="lbl" for="zya">Año del Atlas de renta</label><select id="zya">${ya.map(y=>`<option${y===ZYA?' selected':''}>${y}</option>`).join('')}</select></div>
 <div><label class="lbl" for="zyc">Año del Censo</label><select id="zyc">${yc.map(y=>`<option${y===ZYC?' selected':''}>${y}</option>`).join('')}</select></div></div>
 <div class="scroll" tabindex="0" role="region" aria-label="Tabla de agregados de la zona"><table id="zt"></table></div>
 <p class="meta" id="znota"></p></div>`;
 $('zl').onchange=()=>{const l=$('zl').value;if(Z.c.length)ZMSG=`Se vació la zona: una zona usa un solo tipo de unidad (tenía ${Z.c.length} ${PL[Z.l]}).`;Z={l,c:[]};zGuardar();zona()};
 $('zq').onchange=()=>{const v=$('zq').value.trim();const c=U[v]&&U[v].l===Z.l?v:kids(Z.l).find(x=>sinT(nm(x))===sinT(v));if(c)zAdd([c]);else ZMSG=`No hay ${uno(Z.l)} ${min(LVN[Z.l])} con ese nombre o código.`;$('zq').value='';zRef()};
 $('zg').onchange=()=>{const g=$('zg').value;if(!g)return;zAdd(kids(Z.l).filter(c=>Z.l==='municipio'?U[c].k===g:U[c].m===g));$('zg').value='';zRef()};
 $('zvac').onclick=()=>{Z.c=[];ZMSG='Zona vacía.';zGuardar();zRef()};
 $('zcp').onclick=async()=>{const t=Z.c.join('\n');try{await navigator.clipboard.writeText(t);ZMSG=`${Z.c.length} códigos copiados.`}catch(e){ZMSG='El navegador no permitió copiar: estos son los códigos, selecciónalos a mano: '+Z.c.join(' ')}zRef()};
 $('zpb').onclick=()=>{const t=$('zpeg').value.split(/[\s,;]+/).filter(Boolean),ok=t.filter(c=>U[c]&&U[c].l===Z.l),no=t.filter(c=>!(U[c]&&U[c].l===Z.l));zAdd(ok);if(no.length)ZMSG+=` No se añaden ${no.length} códigos que no son ${PL[Z.l]} (${no.slice(0,4).join(', ')}${no.length>4?'…':''}).`;zRef()};
 $('zsel').onclick=e=>{const b=e.target.closest('button[data-c]');if(b){Z.c=Z.c.filter(c=>c!==b.dataset.c);zGuardar();zRef()}};
 $('zya').onchange=()=>{ZYA=$('zya').value;zTabla()};$('zyc').onchange=()=>{ZYC=$('zyc').value;zTabla()};
 zRef();await zMapa();
}
function zAdd(cs){let n=0,tope=0;for(const c of cs){if(Z.c.includes(c))continue;if(Z.c.length>=ZMAX){tope++;continue}Z.c.push(c);n++}
 ZMSG=(n?`${n===1?'1 unidad añadida':n+' unidades añadidas'}.`:'Nada nuevo que añadir.')+(tope?` ${tope} no caben: el máximo es ${ZMAX} unidades.`:'');zGuardar()}
function zRef(){
 const y=MF('cpob').ultimo;let p=0,nd=0;for(const c of Z.c){const r=recF('cpob',Z.l,c,y);if(r&&r[0]!=null)p+=r[0];else nd++}
 $('zcnt').textContent=`${Z.c.length} de ${ZMAX} ${PL[Z.l]} · ${nf(p)} habitantes según el Censo a 1 de enero de ${y}${nd?` (${nd} sin dato ese año, fuera de la suma)`:''}.`;
 $('zmsg').textContent=ZMSG;ZMSG='';
 $('zsel').innerHTML=Z.c.map(c=>`<button type="button" class="ch" data-c="${esc(c)}" aria-label="Quitar ${esc(nm(c))}">${esc(nm(c))} ✕</button>`).join('');
 $('zst').textContent=ZOK===false?'Este navegador no deja guardar: la zona se perderá al cerrar la página. Copia los códigos para conservarla.':'La zona se guarda solo en este navegador; no viaja en la dirección de la página.';
 zEstilo();zTabla()}
function zTabla(){
 const th='<thead><tr><th scope="col">Indicador</th><th scope="col" class="r">Valor</th><th scope="col">Cómo se obtiene</th></tr></thead>';
 if(!Z.c.length){$('zt').innerHTML=th+'<tbody><tr><td colspan="3">Elige unidades en el mapa o en la lista.</td></tr></tbody>';$('znota').textContent='';return}
 const R=[...ZADRH.map(zFila),...ZCEN.map(zFilaC)];
 const N=ZNOA.map(k=>({k,t:IND[k].t,v:'no se agrega',m:IND[k].noagg||(k==='n60e'||k==='n60x'?'En la zona a medida no se agrega: necesita la población española o extranjera de cada unidad. En los ámbitos fijos sí se agrega.':'')}));
 const tab=x=>x.g==='censo'?MF(x.k).tabla:MF(zF(x.k)).tabla;
 const row=x=>`<tr><th scope="row">${esc(x.t)}<br><small class="meta">${x.g==='censo'?'Censo '+ZYC:'Atlas '+ZYA} · tabla ${esc(tab(x))}</small></th><td class="r">${esc(x.v)}</td><td><small>${esc(x.m)}</small></td></tr>`;
 $('zt').innerHTML=th+'<tbody>'+[...R,...N].map(row).join('')+'</tbody>';
 $('znota').textContent=`Reglas: un recuento se suma; un porcentaje o una media por persona se pondera por la población del mismo año; una media por hogar, por el número de hogares del mismo año (población entre tamaño medio del hogar). Las unidades con cota u oculto quedan fuera y el agregado declara la población que cubre; por debajo del ${ZMIN} % no se publica. Un recuento solo se publica si todas las unidades tienen dato. El peso de cada fuente de ingreso se pondera por la renta bruta total (renta bruta media por persona por población). Medianas, Gini y P80/P20 no se agregan.${Z.l!=='municipio'?' Las secciones se eligen sobre el seccionado de 2026; en otros años un mismo código puede tener otro contorno.':''} ${Z.l==='municipio'?'La densidad usa la suma de las superficies municipales: frente a la publicada de una comarca puede diferir en 0,1 hab./km². ':''}Seccionado cedido por el Instituto Nacional de Estadística.`}
async function zMapa(){
 const g=GEN;await LEAF;if(g!==GEN)return;mkMap();const m0=map;
 const f=Z.l==='municipio'?M.geometria.municipio.fichero:geoFile(IND.pob,BASEN,String(MF('cpob').ultimo));
 const gj=await getG(f);if(g!==GEN||map!==m0)return;
 zLay=L.geoJSON(gj,{style:()=>({color:edge(),weight:bw(Z.l),fillColor:css('--na'),fillOpacity:.3}),onEachFeature:(ft,l)=>{l.bindTooltip(()=>esc(nm(ft.properties.c)),{sticky:true});
  l.on('click',()=>{const c=ft.properties.c;if(!U[c]||U[c].l!==Z.l)return;if(Z.c.includes(c)){Z.c=Z.c.filter(x=>x!==c);ZMSG='';zGuardar()}else zAdd([c]);zRef()})}}).addTo(map);
 await context();if(g!==GEN)return;map.fitBounds(zLay.getBounds(),{padding:[8,8]});zEstilo()}
function zEstilo(){if(!zLay||!map||!map.hasLayer(zLay))return;const a=css('--acc'),s=new Set(Z.c);zLay.eachLayer(l=>{const on=s.has(l.feature.properties.c);
 l.setStyle(on?{fillColor:a,fillOpacity:.75,color:a,weight:1.5}:{fillColor:css('--na'),fillOpacity:.3,color:edge(),weight:bw(Z.l)})})}
// ---------- apartado de Método
const ZDENT='Densidad de una zona de municipios: población agregada entre la suma de las superficies de sus municipios (EPSG:3035). La superficie publicada de una comarca o de la provincia es la de su polígono disuelto y es entre 0,01 y 0,47 km² menor que esa suma, porque los contornos municipales se solapan ligeramente; por eso la densidad de una zona igual a una comarca puede diferir en 0,1 hab./km² de la publicada (4 de 80 cifras de densidad).';
function metodoZona(){
 const cot=ZREGLA==='herencia'?'Las cotas entran con su valor y el agregado hereda su sentido; con cotas de los dos sentidos queda sin valor.':ZREGLA==='regla4'?'Las unidades con cota quedan fuera, como los ocultos, también cuando la cota está en su población o en su tamaño del hogar; un recuento solo se publica si todas las unidades tienen dato.':'La regla para las cotas está pendiente de decisión: mientras tanto, la página no muestra los agregados de la zona.';
 return `<section id="m-zona" aria-labelledby="h-m-zona"><h3 id="h-m-zona" tabindex="-1">Zona a medida: agregados calculados por la página, no publicados por el INE</h3><p>El visitante elige hasta ${ZMAX} municipios o ${ZMAX} secciones (un solo tipo de unidad por zona). Los agregados siguen las reglas de los agregados propios de comarca y provincia: un recuento se suma; un porcentaje o una media por persona se pondera por la población del mismo año; una media por hogar, por el número de hogares del mismo año (población entre tamaño medio del hogar). Los ocultos quedan fuera y la zona declara la población que cubre; por debajo del ${ZMIN} % no hay valor. ${cot}</p><p>${esc(ZDENT)} En zonas de secciones la densidad no se calcula. Medianas, Gini y P80/P20 y los porcentajes del Censo no se agregan; las fuentes de ingreso se ponderan por la renta bruta total; la población del Censo se suma.</p><p>La zona se guarda solo en el navegador del visitante y no viaja en la dirección de la página. Las secciones se eligen sobre el seccionado de 2026; en un año cuyo seccionado no tenga alguno de esos códigos, la zona no procede.</p></section>`}
