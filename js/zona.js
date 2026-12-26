// ATLAS ALMERÍA · js/zona.js
// P09: zona a medida. El visitante elige hasta 60 municipios o secciones y la página calcula sus agregados.
// La zona se guarda solo en este navegador (localStorage, dentro de try y catch) y no viaja en la dirección.
// Script clásico: lo carga js/carga.js después de metodo.js y antes de estado.js.

// P09-motor-inicio
// Motor de agregación. Sin dependencias de la página: pruebas/navegador/zona.mjs lo extrae de este fichero y lo ejecuta tal cual
// contra los agregados propios publicados, que son zonas ya hechas.
// Son las reglas de construir/agregados.py, construir/densidad.py y construir/censo.py, con el mismo orden de suma y el mismo
// redondeo que Python (mitad al par sobre el valor exacto del número). Las unidades con cota u oculto quedan fuera (regla 4,
// decidida por el responsable el 2026-12-08); donde no se llega al mínimo, el agregado lleva «≤» o «≥» si es seguro (2026-12-23).
const ZMIN=95; // cobertura mínima de población, en %
const zDeclarada=c=>{const r=pyRound(c,2);return c<ZMIN&&r>=ZMIN?ZMIN-.01:r}; // la que no llega al mínimo no se redondea hasta él
// ponderador de cada media: p, población; h, hogares; rb, renta bruta total; esp y ext, población española y extranjera
const ZPESO={edad:'p',m18:'p',m65a:'p',ext:'p',u5:'p',u75:'p',u10:'p',r40:'p',r50:'p',r60:'p',r140:'p',r160:'p',r200:'p',ruc:'p',rnp:'p',rbp:'p',fsal:'rb',fpen:'rb',fdes:'rb',fopr:'rb',fotr:'rb',thog:'h',unip:'h',rnh:'h',rbh:'h',n60e:'esp',n60x:'ext'};
const ZRND={thog:2,ruc:0,rnp:0,rbp:0,rnh:0,rbh:0}; // decimales de las medias; las demás, uno
// round(x, n) de Python: redondeo del valor exacto del doble, con empate al par
function pyRound(x,n){
 if(!isFinite(x))return x;const neg=x<0,s=Math.abs(x).toFixed(100),[ent,dec]=s.split('.');
 const keep=BigInt(ent+dec.slice(0,n)),rest=dec.slice(n);let up=false;
 if(rest[0]>'5')up=true;else if(rest[0]==='5')up=/[1-9]/.test(rest.slice(1))||(keep%2n===1n);
 const k=up?keep+1n:keep,v=Number(k)/10**n;return neg?-v:v}
const zSum=a=>a.reduce((t,x)=>t+x,0);
// secciones de un seccionado que forman una zona de secciones de hoy: las que tienen dentro a la mayoría de su población.
// eq: equivalencia de ese seccionado en datos/zona.json. Devuelve también las que cruzan el límite, con la parte que cae dentro
function zMiembros(cs,eq){
 const Z=new Set(cs),parte=c=>eq[c]?zSum(Object.entries(eq[c]).filter(([h])=>Z.has(h)).map(x=>x[1])):Z.has(c)?1:0;
 const pp=[...new Set([...cs,...Object.keys(eq)])].sort().map(c=>[c,parte(c)]);
 return {mm:pp.filter(x=>x[1]>.5).map(x=>x[0]),cruzan:pp.filter(x=>x[1]>=.005&&x[1]<.995)}}
// recuento: suma de las unidades con dato. hab: población de cada una en otra fuente de la misma fecha, para saber qué parte cubren
function zSuma(vals,hab){
 const ok=vals.map(v=>v[1]==='dato'),T=zSum(hab.map(h=>h||0)),cob=ok.every(Boolean)?100:T?100*zSum(hab.map((h,i)=>ok[i]?h||0:0))/T:0;
 return {cob,v:vals.length&&cob>=ZMIN?zSum(vals.map((v,i)=>ok[i]?v[0]:0)):null}}
// media ponderada. ok[i]: el valor y su ponderador son «dato». Las unidades sin ponderador no cuentan en la cobertura
function zMedia(vals,pesos,ok){
 const w=pesos.map(x=>x||0),T=zSum(w),D=zSum(w.map((x,i)=>ok[i]?x:0)),cob=T?100*D/T:0;
 return {cob,v:D&&cob>=ZMIN?zSum(vals.map((x,i)=>ok[i]&&w[i]?x[0]*w[i]:0))/D:null}}
// el agregado que solo se puede acotar (cota4 de construir/agregados.py): todas las unidades que pesan tienen dato o una cota del mismo
// signo y se conoce el peso de todas; la cota entra como si fuera el valor. Se redondea hacia el lado en el que sigue siendo cierta
const zEsCota=e=>e==='cota_inferior'||e==='cota_superior';
function zCota(vals,pesos,conocido,suma){
 const q=vals.map((v,i)=>({v:v[0],e:v[1],w:pesos[i],ok:conocido[i]})).filter(x=>x.w!==0||!x.ok),sg=[...new Set(q.map(x=>x.e).filter(e=>e!=='dato'))];
 if(sg.length!==1||!zEsCota(sg[0])||q.some(x=>x.v==null||x.w==null||!x.ok))return null;
 const T=zSum(q.map(x=>x.v*x.w));return {v:suma?T:T/zSum(q.map(x=>x.w)),e:sg[0]}}
const zHacia=(v,e,n)=>e==='cota_inferior'?Math.ceil(v*10**n-1e-6)/10**n:Math.floor(v*10**n+1e-6)/10**n;
// k: indicador del Atlas; mm: unidades; celda(f,c): [valor, estado] del año; hab(c): habitantes en el Padrón o el Censo; km2(c): superficie.
// Devuelve el valor con su estado, la parte cubierta con dato (cob), lo que queda fuera y, si el resultado es una cota, las unidades acotadas
function zAgrega(k,mm,celda,hab,km2){
 const suma=k==='pob'||k==='den',V=(f,c)=>celda(f,c)[0],es=(f,c)=>celda(f,c)[1]==='dato',vals=mm.map(c=>celda(suma?'pob':k,c));
 const una=mm.length===1&&!suma; // nada que ponderar: vale aunque su peso sea una cota
 if(una&&vals[0][1]==='dato')return {r:vals[0].slice(0,2),cob:100,fuera:[],sinPeso:[]};
 const m=ZPESO[k],otro={h:'thog',rb:'rbp',esp:'ext',ext:'ext'}[m]; // el otro fichero del que sale el ponderador, con la población
 const peso=c=>{const p=V('pob',c),x=otro?V(otro,c):0;return p==null||x==null?null:m==='p'?p:m==='h'?(x?p/x:null):m==='rb'?p*x:p*(m==='ext'?x:100-x)/100};
 const pesos=suma?mm.map(hab):mm.map(peso),ok=vals.map((v,i)=>v[1]==='dato'&&(suma||es('pob',mm[i])&&(!otro||es(otro,mm[i]))));
 const o=suma?zSuma(vals,pesos):zMedia(vals,pesos,ok),fuera=mm.filter((c,i)=>!ok[i]);
 if(o.v==null){ // el tamaño medio del hogar está en su propio peso: la media sube y baja con él, así que su cota también vale como peso
  const unos=mm.map(()=>1),q=una||suma?zCota(vals,unos,unos,suma):zCota(vals,pesos,mm.map(c=>es('pob',c)&&(!otro||es(otro,c)||k==='thog'&&zEsCota(celda(k,c)[1]))));
  if(q)return {r:[zHacia(k==='den'?q.v/zSum(mm.map(km2)):q.v,q.e,k==='pob'?0:ZRND[k]??1),q.e],cob:o.cob,fuera:[],sinPeso:[],cotas:mm.filter((c,i)=>vals[i][1]===q.e)}}
 if(o.v!=null&&k==='den')o.v=pyRound(o.v/fuera.reduce((a,c)=>a-km2(c),zSum(mm.map(km2))),1);
 if(o.v!=null&&!suma)o.v=pyRound(o.v,ZRND[k]??1);
 return {r:o.v==null?[null,'sin_dato']:[o.v,'dato'],cob:o.cob,fuera,sinPeso:suma?[]:mm.filter((c,i)=>!pesos[i])}}
// indicador del Censo Anual desde los recuentos de datos/perfil.json (p, [hombres, mujeres] por grupos quinquenales de edad; t, total;
// e, extranjeros; x, nacidos en el extranjero) de cada unidad. km2: superficie de la zona
function zCenso(k,filas,km2){
 const n=f=>zSum(filas.map(r=>r[f])),ed=(a,b,ss=[0,1])=>zSum(filas.flatMap(r=>ss.map(s=>zSum(r.p[s].slice(a,b))))),J=ed(0,3),V=ed(13,21),A=ed(3,13);
 if(k==='cpob')return [n('t'),'dato'];
 if(k==='cden')return [pyRound(n('t')/km2,1),'dato'];
 const [a,b,falta]={cext:[n('e'),n('t'),'población'],cnx:[n('x'),n('t'),'población'],cm15:[J,J+A+V,'población'],cm65:[V,J+A+V,'población'],
  cenv:[V,J,'población de 0 a 14 años'],cdep:[J+V,A,'población de 15 a 64 años'],cmasc:[ed(0,21,[0]),ed(0,21,[1]),'mujeres']}[k];
 return b?[pyRound(100*a/b,1),'dato']:[null,'no_calculable','la zona no tiene '+falta]}
// P09-motor-fin

// ---------- estado de la zona
const ZMAX=60,ZKEY='almeria-por-secciones.zona.v1',ZLV=['municipio',BASEN];
let Z={l:'municipio',c:[]},ZOK=null,ZYA=null,ZYC=null,ZMSG='',zLay=null;
const zValida=x=>{if(!x||!ZLV.includes(x.l)||!Array.isArray(x.c))return null;const c=[...new Set(x.c.map(String))].filter(k=>U[k]&&U[k].l===x.l).slice(0,ZMAX);return {l:x.l,c}};
function zLeer(){try{const t=localStorage.getItem(ZKEY);ZOK=true;const x=zValida(t?JSON.parse(t):null);if(x)Z=x}catch(e){ZOK=false}}
function zGuardar(){try{localStorage.setItem(ZKEY,JSON.stringify(Z));ZOK=true}catch(e){ZOK=false}}
let zLeida=false;
// ---------- reglas por indicador
const ZADRH=['pob','den','ext','edad','m18','cm65','thog','unip','rnp','rnh','rbp','rbh','ruc','fsal','fpen','fdes','fopr','fotr','u5','u75','u10','r40','r50','r60','n60e','n60x','r140','r160','r200'];
const ZFILE={cm65:'m65a'};
const zF=k=>ZFILE[k]||k;
// filas del Censo: fichero, su indicador en la página y cómo se obtiene
const ZCT='Cociente de los recuentos del Censo, después de sumarlos.';
const ZCEN=[['cpob','pob','Suma de los recuentos; el Censo no tiene secreto estadístico.'],['cden','den','Población sumada entre la superficie de la zona.'],['cext','ext',ZCT],['cnx','cnx',ZCT],['cm15','cm15',ZCT],['cm65','cm65',ZCT],['cenv','cenv',ZCT],['cdep','cdep',ZCT],['cmasc','cmasc',ZCT]];
const ZNOA=['mduc','gini','p8020'];
let ZD=null,ZP=null; // datos/zona.json y datos/perfil.json
const zAnios=f=>MF(f).agregado_propio.map(String);
// con qué unidades se calcula la zona en un año del Atlas (adrh) o del Censo: en las de secciones, las de su seccionado (s).
// hab: habitantes en la fecha del dato, los del Censo o, si no casan con el mismo seccionado, los del Padrón.
// ajena y falta: % de la población contada que vive fuera de la zona y % de la propia que queda en secciones de fuera
function zTerr(g,y){
 // k: el seccionado, o su cartografía corregida; con ella, los habitantes de cada código en el Censo, que cuenta por el contorno, van en ZD.habitantes
 const K=f=>M.fuentes[f].casado.seccion,s=K(g)[y].seccionado,k=cartoK(K(g)[y]),f=g==='censo'?y:String(+y+1),pop=g==='censo'||K('censo')[f]?.seccionado===s?'cpob':'pdpob';
 const hab=c=>(Z.l===BASEN&&pop==='cpob'?ZD.habitantes?.[k]?.[c]:null)??recF(pop,Z.l,c,f)?.[0]??null;
 if(Z.l==='municipio')return {s,hab,mm:[...Z.c].sort(),km2:c=>U[c].km2,ajena:0,falta:0};
 const {mm,cruzan}=zMiembros(Z.c,ZD.equivalencia[k]||{}),en=new Set(mm),dentro=zSum(mm.map(hab)),de=(q,h)=>zSum(cruzan.filter(([c])=>en.has(c)===q).map(([c,p])=>h(p)*hab(c)));
 const ajena=de(true,p=>1-p),falta=de(false,p=>p),propia=dentro-ajena+falta;
 return {s,hab,mm,km2:c=>ZD.km2[k][c]??ZD.km2[ZD.referencia][c],ajena:dentro?100*ajena/dentro:0,falta:propia?100*falta/propia:0}}
const zVacia=s=>`Ninguna sección del seccionado de ${s} tiene dentro de la zona a la mayoría de su población.`;
function zFila(k){
 const I=IND[k],f=zF(k),y=ZYA,b={k,t:I.t,g:'adrh'};
 if(!zAnios(f).includes(y))return {...b,v:'sin agregado',m:`Solo se agrega en ${rango(MF(f).agregado_propio)}.`};
 const T=zTerr('adrh',y),sk=k==='den'&&Z.l!=='municipio'?T.mm.find(c=>ZD.sin_superficie.adrh?.[y]?.includes(c)):null;
 if(!T.mm.length)return {...b,v:'sin valor',m:zVacia(T.s)};
 if(sk)return {...b,v:'sin valor',m:`En ${y} el INE da a ${nm(sk)} también la población de la sección que se separó de ella, y su superficie es solo la suya.`};
 const h=['h','rb'].includes(ZPESO[f]),o=zAgrega(f,T.mm,(g,c)=>recF(g,Z.l,c,y)||[null,'sin_dato'],T.hab,T.km2);
 const tres=a=>`${a.slice(0,3).map(nm).join(', ')}${a.length>3?'…':''}`,parte=`el ${nf(zDeclarada(o.cob),2)} % ${ZPESO[f]==='h'?'de los hogares':ZPESO[f]==='rb'?'de la renta':ZPESO[f]==='esp'?'de la población española':ZPESO[f]==='ext'?'de la población extranjera':'de la población'}`;
 if(o.cotas){const n=o.cotas.length,N=T.mm.length;return {...b,r:o.r,cob:o.cob,v:fmt(I,o.r),m:N===1?'Es la cota del INE para su única unidad.':`Es una cota: el INE solo acota ${n===N?`sus ${nf(N)} unidades`:`${nf(n)} de sus ${nf(N)} unidades (${tres(o.cotas)}); las demás, con dato, reúnen ${parte}`}.`}}
 const fuera=o.fuera.length?` Fuera, por cota, oculto o sin dato: ${nf(o.fuera.length)} (${tres(o.fuera)}).`:'';
 const sp=o.sinPeso.length?` Sin ${h?'población, hogares o renta conocidos':'población conocida'}: ${nf(o.sinPeso.length)}.`:'';
 return {...b,r:o.r,cob:o.cob,v:o.r[0]==null?'sin valor':fmt(I,o.r),m:`${o.r[0]==null?`No llega al ${ZMIN} % de cobertura. `:''}Cubre ${parte}.${fuera}${sp}`}}
function zFilaC([f,k,m]){
 const I=IND[k],y=ZYC,T=zTerr('censo',y),b={k:f,t:I.t,g:'censo'};
 if(!T.mm.length)return {...b,v:'sin valor',m:zVacia(T.s)};
 const filas=T.mm.map(c=>ZP.u[c]?.[y]),fal=filas.filter(x=>!x).length;
 if(fal)return {...b,v:'sin valor',m:`${fal===1?'1 unidad':nf(fal)+' unidades'} sin dato en ${y}.`};
 const r=zCenso(f,filas,zSum(T.mm.map(T.km2)));return {...b,r,v:fmt(I,r),m}}
// ---------- pintado
async function zona(){
 if(!zLeida){zLeer();zLeida=true}
 [ZD,ZP]=await Promise.all([get('datos/zona.json'),get('datos/perfil.json'),...[...ZADRH.map(zF),'cpob','pdpob'].map(loadF)]);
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
 $('zl').onchange=()=>{const l=$('zl').value;if(Z.c.length)ZMSG=`Se vació la zona: una zona usa un solo tipo de unidad (tenía ${Z.c.length===1?`${uno(Z.l)} ${min(LVN[Z.l])}`:`${Z.c.length} ${PL[Z.l]}`}).`;Z={l,c:[]};zGuardar();zona()};
 $('zq').onchange=()=>{const v=$('zq').value.trim();const c=U[v]&&U[v].l===Z.l?v:kids(Z.l).find(x=>sinT(nm(x))===sinT(v));if(c)zAdd([c]);else ZMSG=`No hay ${uno(Z.l)} ${min(LVN[Z.l])} con ese nombre o código.`;$('zq').value='';zRef()};
 $('zg').onchange=()=>{const g=$('zg').value;if(!g)return;zAdd(kids(Z.l).filter(c=>Z.l==='municipio'?U[c].k===g:U[c].m===g));$('zg').value='';zRef()};
 $('zvac').onclick=()=>{Z.c=[];ZMSG='Zona vacía.';zGuardar();zRef()};
 $('zcp').onclick=async()=>{const t=Z.c.join('\n');try{await navigator.clipboard.writeText(t);ZMSG=Z.c.length===1?'1 código copiado.':`${Z.c.length} códigos copiados.`}catch(e){ZMSG='El navegador no permitió copiar: estos son los códigos, selecciónalos a mano: '+Z.c.join(' ')}zRef()};
 $('zpb').onclick=()=>{const t=$('zpeg').value.split(/[\s,;]+/).filter(Boolean),ok=t.filter(c=>U[c]&&U[c].l===Z.l),no=t.filter(c=>!(U[c]&&U[c].l===Z.l));zAdd(ok);if(no.length)ZMSG+=` ${no.length===1?`No se añade 1 código que no es ${uno(Z.l)} ${min(LVN[Z.l])}`:`No se añaden ${no.length} códigos que no son ${PL[Z.l]}`} (${no.slice(0,4).join(', ')}${no.length>4?'…':''}).`;zRef()};
 $('zsel').onclick=e=>{const b=e.target.closest('button[data-c]');if(b){Z.c=Z.c.filter(c=>c!==b.dataset.c);zGuardar();zRef()}};
 $('zya').onchange=()=>{ZYA=$('zya').value;zTabla()};$('zyc').onchange=()=>{ZYC=$('zyc').value;zTabla()};
 zRef();await zMapa();
}
function zAdd(cs){let n=0,tope=0;for(const c of cs){if(Z.c.includes(c))continue;if(Z.c.length>=ZMAX){tope++;continue}Z.c.push(c);n++}
 ZMSG=(n?`${n===1?'1 unidad añadida':n+' unidades añadidas'}.`:'Nada nuevo que añadir.')+(tope?` ${tope===1?'1 no cabe':tope+' no caben'}: el máximo es ${ZMAX} unidades.`:'');zGuardar()}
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
 const R=[...ZADRH.map(zFila),...ZCEN.map(zFilaC),...ZNOA.map(k=>({k,t:IND[k].t,g:'adrh',v:'no se agrega',m:IND[k].noagg}))];
 const row=x=>{const c=x.g==='censo';return `<tr><th scope="row">${esc(x.t)}<br><small class="meta">${c?'Censo '+ZYC:'Atlas '+ZYA} · tabla ${esc(MF(c?x.k:zF(x.k)).tabla)}</small></th><td class="r">${esc(x.v)}</td><td><small>${esc(x.m)}</small></td></tr>`};
 $('zt').innerHTML=th+'<tbody>'+R.map(row).join('')+'</tbody>';
 const de=(t,g,y)=>{const T=zTerr(g,y);return T.mm.length&&Math.max(T.ajena,T.falta)>=.5?`Territorio aproximado en ${t} de ${y}, con el seccionado de ${T.s}: el ${nf(pyRound(T.ajena,1),1)} % de la población contada vive fuera de la zona y falta el ${nf(pyRound(T.falta,1),1)} % de la propia. `:''};
 $('znota').textContent=`${de('el Atlas','adrh',ZYA)}${de('el Censo','censo',ZYC)}${ZREG}${Z.l==='municipio'?'':` ${zSecT()} La superficie es la de las secciones enteras, que puede incluir monte, puerto, rambla o suelo rústico.`} Medianas, Gini y P80/P20 no se agregan. Seccionado cedido por el Instituto Nacional de Estadística.`}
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
const ZREG=`Un recuento se suma; un porcentaje o una media por persona se pondera por la población del mismo año, y el de la población española o extranjera, por la de ese grupo; una media por hogar, por el número de hogares (población entre tamaño medio del hogar); el peso de cada fuente de ingreso, por la renta bruta total (renta bruta media por persona por población). Las unidades con cota u oculto quedan fuera y el agregado declara la parte que cubre; ${R4C}. Los porcentajes del Censo son el cociente de los recuentos sumados.`;
const zSecT=()=>`Las secciones se eligen sobre el seccionado de ${geoYear({g:'censo'},BASEN,ultC())}; en los demás años se usan las de su seccionado, y la que cruza el límite de la zona entra si la mayoría de su población vive dentro.`;
function metodoZona(){
 return `<section id="m-zona" aria-labelledby="h-m-zona"><h3 id="h-m-zona" tabindex="-1">Zona a medida: agregados calculados por la página, no publicados por el INE</h3><p>El visitante elige hasta ${ZMAX} municipios o ${ZMAX} secciones (un solo tipo de unidad por zona). La página calcula sus agregados con las mismas reglas que los agregados propios. ${esc(ZREG)} Medianas, Gini y P80/P20 no se agregan.</p><p>${esc(zSecT())} Es la regla de los barrios: una zona con las secciones de un barrio, o con los municipios de una comarca, da sus mismas cifras todos los años. Si en un año hay secciones que cruzan el límite, la zona dice qué porcentaje de la población contada vive fuera y qué porcentaje de la propia falta.</p><p>Densidad: población entre la suma de las superficies (EPSG:3035); en una zona de secciones, las de sus secciones enteras en el seccionado de cada año, que pueden incluir monte, puerto, rambla o suelo rústico.</p><p>La zona se guarda solo en el navegador del visitante y no viaja en la dirección de la página.</p></section>`}
