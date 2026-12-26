// ATLAS ALMERÍA · js/mapa.js
// Mapa: contexto, tramas, colores, clasificación (marcas P04-clasificacion) y mapa temático.
// Script clásico: lo carga js/carga.js, en orden, cuando ya están M (manifiesto) y UJ (unidades).
// ---------- mapa (E7)
let map=null,lay=null,ctx=null,labs=null,brk=null,SELC='';
function mkMap(svg){if(typeof L==='undefined')throw new Error('no cargó la biblioteca de mapas Leaflet');if(map){map.remove();map=null}map=L.map('map',{preferCanvas:!svg,
 zoomSnap:.25,attributionControl:false,scrollWheelZoom:false});fondoAdd(map,!!svg);map.on(`zoomend`,()=>{showLabs();reEdge()});
 // E2: la rueda desplaza la página; con Ctrl (⌘ en Mac) acerca o aleja alrededor del puntero, y con el mapa enfocado por teclado, también.
 // Pulsar el mapa elige una unidad y lo redibuja, así que no sirve para activar la rueda.
 const ct=map.getContainer();ct.onwheel=e=>{if(!(e.ctrlKey||e.metaKey||document.activeElement===ct))return;e.preventDefault();
  map.setZoomAround(map.mouseEventToContainerPoint(e),map.getZoom()+(e.deltaY<0?.5:-.5))};
 const el=$('map');if(el&&!(el.nextElementSibling?.classList.contains('wz')))el.insertAdjacentHTML('afterend',`<p class="meta wz">${matchMedia('(hover: none) and (pointer: coarse)').matches?'Para acercar o alejar, separa o junta dos dedos sobre el mapa; los botones + y − funcionan siempre.':'Para acercar con la rueda, mantén pulsada Ctrl (⌘ en Mac); los botones + y − funcionan siempre.'}</p>`)}
// T04e: con «reducir movimiento» el mapa salta al encuadre sin animación
const QUIETO=()=>matchMedia('(prefers-reduced-motion: reduce)').matches;
const probe=document.createElement('i');probe.hidden=true;document.body.appendChild(probe);
const css=v=>{probe.style.color=`var(${v})`;return getComputedStyle(probe).color};
// escala secuencial de un solo tono (azul), distinta del acento: más valor, más contraste con el fondo en los dos temas
const rampa=()=>[0,1,2,3,4].map(i=>css('--r'+i));
// tramas (D2): clases extremas con cota comprobada; y gris con rayas para las cotas que no pasan la comprobación (≤ y ≥ en sentidos opuestos)
function patrones(lo,hi){const R=rampa(),na=css('--na'),ink=css('--ink');lo=lo||R[0];hi=hi||R[4];
 $('pat').innerHTML=[[0,lo],[4,hi]].map(([i,c])=>`<pattern id="tr${i}" patternUnits="userSpaceOnUse" width="6" height="6" patternTransform="rotate(45)"><rect width="6" height="6" fill="${c}"/><rect width="2" height="6" fill="${contra(c)}" fill-opacity=".6"/></pattern>`).join('')
  +[['pci',45],['pcs',-45]].map(([id,a])=>`<pattern id="${id}" patternUnits="userSpaceOnUse" width="6" height="6" patternTransform="rotate(${a})"><rect width="6" height="6" fill="${na}"/><rect width="2" height="6" fill="${ink}" fill-opacity=".55"/></pattern>`).join('')
  +TRAMAS.map(([id,t,f,l])=>trama1(id,t,css(f),css(l))).join('')}
// P04: tramas propias, cada una distinta de las demás y de las de las cotas (rayas a 45° y −45° sobre gris): sin dato, oculto y no
// calculable (gris con guiones), no procede (fondo del panel con aspas) y las categorías (8, «otras» y «empate»), con la línea en el
// color del panel, que contrasta con cada relleno; la leyenda usa las mismas definiciones
const TRAMAS=[['pnd','gu','--na','--ink'],['pnp','x','--pan','--mute'],...['d45','d135','h','v','pt','mal','malx','ani'].map((t,i)=>['pk'+(i+1),t,'--k'+(i+1),'--pan']),['pkot','zz','--kot',`--pan`],[`pkem`,'aj',`--kem`,`--pan`]];
function trama1(id,tipo,c,l){const P=(w,h,rot,b)=>`<pattern id="${id}" patternUnits="userSpaceOnUse" width="${w}" height="${h}"${rot?` patternTransform="rotate(${rot})"`:''}><rect width="${w}" height="${h}" fill="${c}"/>${b}</pattern>`,R=(w,h,x=0,y=0)=>`<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${l}"/>`;
 return tipo==='d45'?P(6,6,45,R(1.6,6)):tipo==='d135'?P(6,6,-45,R(1.6,6)):tipo==='h'?P(6,6,0,R(6,1.6)):tipo==='v'?P(6,6,0,R(1.6,6))
  :tipo==='pt'?P(6,6,0,`<circle cx="3" cy="3" r="1.3" fill="${l}"/>`):tipo==='mal'?P(6,6,0,R(6,1.2)+R(1.2,6)):tipo==='malx'?P(6,6,45,R(6,1.2)+R(1.2,6))
  :tipo==='ani'?P(8,8,0,`<circle cx="4" cy="4" r="2.3" fill="none" stroke="${l}" stroke-width="1.1"/>`):tipo==='zz'?P(8,6,0,`<path d="M0 4.5L2 1.5L4 4.5L6 1.5L8 4.5" fill="none" stroke="${l}" stroke-width="1.1"/>`)
  :tipo==='aj'?P(6,6,0,R(2.4,2.4)+R(2.4,2.4,3,3)):tipo==='gu'?P(8,6,0,R(4,1.3,0,1)+R(4,1.3,4,4)):P(8,8,0,`<path d="M2.5 2.5L5.5 5.5M5.5 2.5L2.5 5.5" stroke="${l}" stroke-width="1.1"/>`)}
const swP=id=>`<svg class="sw" viewBox="0 0 18 13" aria-hidden="true" focusable="false"><rect width="18" height="13" fill="url(#${id})"/></svg>`;
// P04: color de cada clase (rampa secuencial repartida entre las clases; divergente por ranura, con tonos intermedios en OKLab
// cuando un lado tiene más de dos valores) y el color de trazo que más contrasta con un relleno (tinta o panel)
const rgbA=c=>(String(c).match(/[\d.]+/g)||[0,0,0]).slice(0,3).map(Number);
const linC=u=>{u/=255;return u<=.04045?u/12.92:((u+.055)/1.055)**2.4};
const lumC=c=>{const [r,g,b]=rgbA(c).map(linC);return .2126*r+.7152*g+.0722*b};
const razon=(a,b)=>{const x=lumC(a),y=lumC(b);return (Math.max(x,y)+.05)/(Math.min(x,y)+.05)};
const contra=c=>{const i=css('--ink'),p=css('--pan');return razon(c,i)>=razon(c,p)?i:p};
function mezcla(c1,c2,t){const ok=c=>{const [r,g,b]=rgbA(c).map(linC),l=Math.cbrt(.4122214708*r+.5363325363*g+.0514459929*b),m=Math.cbrt(.2119034982*r+.6806995451*g+
 .1073969566*b),s=Math.cbrt(.0883024619*r+.2817188376*g+.6299787005*b);return [.2104542553*l+.793617785*m-.0040720468*s,1.9779984951*l-2.428592205*m+.4505937099*s,
 .0259040371*l+.7827717662*m-.808675766*s]};
 const A=ok(c1),B=ok(c2),[L,a,b]=A.map((x,i)=>x+(B[i]-x)*t),l=(L+.3963377774*a+.2158037573*b)**3,m=(L-.1055613458*a-.0638541728*b)**3,q=(
 L-.0894841775*a-1.291485548*b)**3,g=u=>Math.round(255*Math.max(0,Math.min(1,u<=.0031308?12.92*u:1.055*u**(1/2.4)-.055)));
 return `rgb(${g(4.0767416621*l-3.3077115913*m+.2309699292*q)}, ${g(-1.2684380046*l+2.6097574011*m-.3413193965*q)}, ${g(-.0041960863*l-.7034186147*m+1.707614701*q)})`}
function colores(B,E){const R=rampa();if(E!=='divergente')return B.clases.map((_,i)=>R[B.tono(i).r]);const D=[0,1,2,3,4].map(i=>css('--dv'+i));
 return B.clases.map((_,i)=>{const t=B.tono(i),q=Math.sign(t.ranura);return t.mezcla!=null?mezcla(D[2+q],D[2+2*q],t.mezcla):D[t.ranura+2]})}
const trama=(c,o)=>`repeating-linear-gradient(45deg,${c} 0 3px,${o} 3px 5px)`;
const edge=()=>css('--ink').replace(/^rgb\(([^)]+)\)$/,'rgba($1,.5)');
function bw(lv){const z=map?map.getZoom():9,s=LV[lv]?.trazo==='fino';return z>=12?(s?1.1:1.4):z>=10.5?(s?.9:1.2):(s?.55:.9)}
function reEdge(){if(!lay||!lay.eachLayer||!map||!map.hasLayer(lay))return;const lv=lvx(S.l);lay.eachLayer(l=>{if(!l.feature||l.options.color===SELC)return;l.setStyle({color:edge(),weight:bw(lv)})})}
function showLabs(){if(!labs||!map)return;const z=map.getZoom()>=9.75;if(z&&!map.hasLayer(labs))labs.addTo(map);if(!z&&map.hasLayer(labs))map.removeLayer(labs)}
// nombre de cada capa en los avisos de carga: el del registro y, en las anuales, el año de su seccionado
const CAPA={};for(const n of NIV){if(n.geometria?.anual)for(const [y,x] of Object.entries(M.geometria[n.id]||{}))CAPA[x.fichero]=`${n.geometria.capa} de ${y}`;else if(
 n.geometria&&M.geometria[n.id])CAPA[M.geometria[n.id].fichero]=n.geometria.capa}
const capa=f=>CAPA[f]||f;
// T02: las capas anuales de sección y distrito salen de un almacén de polígonos únicos (manifiesto.almacen_geometria);
// se reconstruye el fichero del año, idéntico al original, y se guarda en caché con su nombre
const ALMG={};for(const [n,a] of Object.entries(M.almacen_geometria||{}))for(const y of a.anios)ALMG[M.geometria[n][y].fichero]=[a.fichero,y];
const getG=f=>{const a=ALMG[f];if(!a)return getP(f,prog($('mapst'),'Capa de '+capa(f)));return cache['g:'+f]??=getP(a[0],prog($('mapst'),'Capas de '+capa(f).replace(/ de \d{4}$/,'')+' (todos los años)')).then(A=>{const x=A.anios[a[1]];if(!x)throw new Error(a[0]+' no trae '+a[1]);return {type:'FeatureCollection',procedencia:x.procedencia,features:x.f.map(i=>A.features[i])}}).catch(e=>{delete cache['g:'+f];throw e})};
// contexto del mapa: la capa base del registro, con sus rótulos, y las líneas del esquema del ámbito elegido (las del esquema por defecto si es el de la raíz)
async function context(){const m0=map,fm=M.geometria[ESQ.contexto.base].fichero,fc=M.geometria[LV[S.l].esq===ESQR?ESQ.contexto.lineas:S.l].fichero,mun=await getG(fm),com=
 await getG(fc);if(map!==m0)return;const ink=css(`--ink`);
 ctx=L.layerGroup([L.geoJSON(mun,{interactive:false,style:{color:ink,weight:1.2,opacity:.85,fill:false}}),L.geoJSON(com,{interactive:false,style:{color:ink,weight:1.8,
 opacity:.8,fill:false}})]).addTo(map);
 labs=L.layerGroup(mun.features.map(f=>L.marker([f.properties.ly,f.properties.lx],{interactive:false,keyboard:false,icon:L.divIcon({className:'mlab',html:esc(
 f.properties.n),iconSize:null})})));showLabs();
 if($('mapst'))$('mapst').textContent=''}
async function locator(){
 const g=GEN;await LEAF;if(g!==GEN)return;mkMap();const m0=map,lv=lvx(S.l);const gj=await getG(geoFile(IND.pob,lv,MF('pob').ultimo));if(g!==GEN||map!==m0)return;
 lay=L.geoJSON(gj,{style:()=>({color:edge(),weight:bw(lv),fillColor:css('--na'),fillOpacity:.35}),onEachFeature:(f,l)=>{l.bindTooltip(()=>esc(nm(f.properties.c)),{sticky:
 true});l.on('click',()=>{S.c=f.properties.c;S.l=lv;go()})}}).addTo(map);
 await context();if(g!==GEN)return;SELC=css('--acc');let sel=null;lay.eachLayer(l=>{const c=l.feature.properties.c;if(S.c===RC||c===S.c){l.setStyle({fillColor:SELC,
 fillOpacity:.8,color:SELC,weight:1.5});sel=sel?sel.extend(l.getBounds()):l.getBounds()}});
 map.fitBounds(lay.getBounds(),{padding:[8,8]});if(sel&&S.c!==RC)setTimeout(()=>(QUIETO()?map.fitBounds(sel,{maxZoom:12,padding:[40,40],animate:false}):map.flyToBounds(sel,{maxZoom:12,padding:[40,40],duration:.6})),150);
}
// P04-clasificacion-inicio
// Clasificación del mapa (P04: H04, H05 y parte de H16). Bloque sin dependencias de la página: scripts/comprobar_clases.cjs
// lo extrae de este fichero y lo ejecuta tal cual. Secuencial: los quintiles de siempre (el corte q es el valor de la
// posición ⌊q·n/5⌋ de los valores ordenados) cuando sus cuatro cortes son distintos y la clase más baja no queda vacía; si
// los empates repiten un corte o vacían la clase más baja, cuatro cortes entre valores distintos que dejan las cinco clases
// lo más parejas posible (un cero estructural queda en su propia clase); con menos de cinco valores distintos, una clase por
// valor; con uno solo, una clase con su valor. Dos valores que se rotulan igual cuentan como el mismo valor, así que ninguna
// clase queda vacía, ningún corte se repite y ningún rótulo dice «x a < x». La divergente, en divergente().
function clasificar(v0,tipo,f){
 const v=[...v0].sort((a,b)=>a-b),n=v.length,F=f||String,G=[];
 for(const x of v){const k=F(x),u=G[G.length-1];if(u&&u.k===k)u.n++;else G.push({k,x,n:1})}
 if(!n)return {modo:'vacio',n,cortes:[],clases:[],clase:()=>0,etiqueta:()=>'',tono:()=>({r:2})};
 if(tipo==='divergente')return divergente(v,G,F);
 const rep=x=>{const k=F(x);return G.find(g=>g.k===k).x};
 if(G.length<5)return hacer(v,G.length===1?'constante':'valores',G.slice(1).map(g=>g.x),F);
 const b=[1,2,3,4].map(q=>rep(v[Math.floor(q*n/5)]));
 if(F(b[0])!==F(v[0])&&b.every((x,i)=>!i||F(x)!==F(b[i-1])))return hacer(v,'quintiles',b,F);
 return hacer(v,'empates',empates(G,n),F)}
const claseDe=c=>x=>{let i=0;while(i<c.length&&x>=c[i])i++;return i};
function hacer(v,modo,c,F){
 const n=v.length,cl=claseDe(c),K=c.length+1,clases=[...Array(K)].map((_,i)=>({lo:i?c[i-1]:v[0],hi:-Infinity,n:0}));
 for(const x of v){const C=clases[cl(x)];C.n++;if(x>C.hi)C.hi=x}
 const etiqueta=i=>{const C=clases[i],ult=i===K-1;if(modo==='constante'||modo==='valores'||(modo==='empates'&&F(C.lo)===F(C.hi)))return F(C.lo);
  const a=F(C.lo),z=F(ult?v[n-1]:c[i]);return ult?(a===z?a:`${a} a ${z}`):`${a} a < ${z}`};
 return {modo,n,min:v[0],max:v[n-1],cortes:c,clases,clase:cl,etiqueta,tono:i=>({r:K===1?2:Math.round(i*4/(K-1))})}}
// cuatro cortes, cada uno en un valor distinto, que minimizan la suma de (tamaño de la clase − n/5)²: programación dinámica sobre
// los grupos de valores iguales. Puede haber corte al inicio de cualquier grupo; con más de 3.000 grupos, para no tardar, solo al
// inicio de cada grupo grande (n/1.000 valores o más), del grupo que le sigue y de uno cada n/1.000 valores
function empates(G,n,K=5){
 const m=G.length,pre=[0];for(const g of G)pre.push(pre[pre.length-1]+g.n);const obj=n/K,coste=(a,b)=>{const s=pre[b]-pre[a]-obj;return s*s};
 let N=[...Array(m+1).keys()];
 if(m>3000){const c=new Set([0,m]),paso=n/1000;let sig=paso;for(let i=0;i<m;i++){if(G[i].n>=paso){c.add(i);c.add(i+1)}if(pre[i]>=sig){c.add(i);while(sig<=pre[i])sig+=paso}}N=[...c].sort((x,y)=>x-y)}
 const M=N.length-1,T=[...Array(K+1)].map(()=>new Float64Array(M+1).fill(Infinity)),P=[...Array(K+1)].map(()=>new Int32Array(M+1).fill(-1));T[0][0]=0;
 for(let k=1;k<=K;k++)for(let i=k;i<=M-(K-k);i++)for(let a=k-1;a<i;a++){const x=T[k-1][a]+coste(N[a],N[i]);if(x<T[k][i]){T[k][i]=x;P[k][i]=a}}
 const c=[];let i=M;for(let k=K;k>1;k--){i=P[k][i];c.unshift(G[N[i]].x)}return c}
// Divergente (P04, tarea 3): simétrica y con neutro en 0. Umbrales de magnitud t1 y t2: los valores de las posiciones ⌊n/5⌋ y
// ⌊3n/5⌋ de |v| ordenado (con datos simétricos salen cinco clases iguales). Neutro: 0 y |v| < t1; tono débil: t1 ≤ |v| < t2;
// tono fuerte: |v| ≥ t2; ocre los negativos y azul los positivos, así que x y −x caen en clases simétricas. Con menos de cinco
// valores distintos, una clase por valor con el tono de su signo y de su orden de magnitud; con uno solo, una clase.
function divergente(v,G,F){
 const n=v.length,m=v.map(Math.abs).sort((a,b)=>a-b),t1=m[Math.floor(n/5)],t2=m[Math.floor(3*n/5)];
 const niv=x=>{const a=Math.abs(x);return x===0||(t1>0&&a<t1)?0:a<t2?1:2},ran=x=>Math.sign(x)*niv(x);
 if(G.length<5){const d=G.map(g=>g.x),cl=claseDe(d.slice(1)),lado=s=>d.filter(x=>Math.sign(x)===s).sort((a,b)=>Math.abs(a)-Math.abs(b));
  const tono=x=>{if(x===0||d.length===1)return {ranura:Math.sign(x)};const s=Math.sign(x),L=lado(s),k=L.length,j=L.indexOf(x);return k===1?{ranura:s*Math.max(1,niv(x))}:
 k===2?{ranura:s*(j+1)}:{ranura:s,mezcla:j/(k-1)}};
  return {modo:d.length===1?'constante':'valores',n,min:v[0],max:v[n-1],t1,t2,cortes:d.slice(1),clases:G.map(g=>({lo:g.x,hi:g.x,n:g.n,...tono(g.x)})),clase:cl,etiqueta:i=>F(d[i]),tono:i=>tono(d[i])}}
 const Q=[-2,-1,0,1,2].filter(q=>v.some(x=>ran(x)===q)),cl=x=>Q.indexOf(ran(x)),clases=Q.map(q=>({ranura:q,lo:Infinity,hi:-Infinity,n:0}));
 for(const x of v){const C=clases[cl(x)];C.n++;if(x<C.lo)C.lo=x;if(x>C.hi)C.hi=x}
 const et=q=>q===-2?(t2>0?`${F(-t2)} o menos`:`Menos de ${F(0)}`):q===-1?(t1>0?`Más de ${F(-t2)} a ${F(-t1)}`:`Más de ${F(-t2)} y menos de ${F(0)}`):q===0?(t1>0?`Más de ${F(-t1)} y menos de ${F(t1)}`:F(0)):q===1?(t1>0?`${F(t1)} a < ${F(t2)}`:`Más de ${F(0)} y menos de ${F(t2)}`):(t2>0?`${F(t2)} o más`:`Más de ${F(0)}`);
 return {modo:'divergente',n,min:v[0],max:v[n-1],t1,t2,cortes:[...new Set([t1,t2].filter(t=>t>0))],clases,clase:cl,etiqueta:i=>et(Q[i]),tono:i=>({ranura:Q[i]})}}
// P19 (P-M2): tramos del mapa. TM.m: 'q' quintiles (por defecto, el clasificar() de siempre), 'c' cuantiles de k clases, 'i' intervalos
// iguales de k clases, 'n' cortes naturales de Jenks de k clases (M15), 'd' media ± 1 desviación típica, 'm' cortes manuales (2 a 4, crecientes, entre el mínimo, excluido, y el máximo
// publicados). Tope de 5 clases, las de la rampa. En escala divergente solo quintiles simétricos o cortes manuales que incluyan el 0.
// Las cotas nunca entran en los cortes (D2): se clasifican solo los valores publicados.
let TM={m:'q',k:5,c:[],i:null},TMOPEN=false,TMERR='';
const TMN={q:'Quintiles (por defecto)',c:'Cuantiles',n:'Cortes naturales (Jenks)',i:'Intervalos iguales',d:'Media ± 1 desviación típica',m:'Cortes manuales'};
function tmSuf(){if(TM.m==='q')return '';return '~t='+(TM.m==='m'?'m:'+TM.c.join(','):TM.m==='d'?'d':TM.m+TM.k)}
function tmLee(suf,ind){TM={m:'q',k:5,c:[],i:null};if(!suf)return;const x=/^t=(?:([cin])([345])|(d)|m:(-?[\d.]+(?:,-?[\d.]+){1,3}))$/.exec(suf);if(!x)return;
 if(x[1]==='c'&&x[2]==='5')return;if(x[1])TM={m:x[1],k:+x[2],c:[],i:ind};else if(x[3])TM={m:'d',k:4,c:[],i:ind};else{const c=x[4].split(',').map(Number);if(c.every(Number.isFinite))TM={m:'m',k:c.length+1,c,i:ind}}}
// números escritos en español: «12.000», «12,5», «-3»; separados por «;»
function tmNum(t){t=t.trim().replace(/\s/g,'').replace('−','-');if(!t)return NaN;if(t.includes(','))t=t.replace(/\./g,'').replace(',','.');else if(/^-?\d{1,3}(\.\d{3})+$/.test(t))t=t.replace(/\./g,'');
 return /^-?\d+(\.\d+)?$/.test(t)?Number(t):NaN}
function tmValida(c,v,E,F){if(c.length<2||c.length>4)return 'escribe entre 2 y 4 cortes';if(c.some(x=>!Number.isFinite(x)))return 'algún corte no es un número';
 for(let i=1;i<c.length;i++)if(!(c[i]>c[i-1]))return 'los cortes deben ir de menor a mayor, sin repetir';
 if(!v.length)return 'no hay valores publicados';const lo=Math.min(...v),hi=Math.max(...v);
 if(c.some(x=>!(x>lo&&x<=hi)))return `cada corte debe estar por encima del mínimo publicado (${F(lo)}) y no por encima del máximo (${F(hi)})`;
 if(E==='divergente'&&!c.includes(0))return 'en una escala divergente los cortes deben incluir el 0';return ''}
function clasificarTM(v0,E,F){
 if(TM.m==='q'||E==='categorica')return clasificar(v0,E,F);
 const v=[...v0].sort((a,b)=>a-b),n=v.length;if(!n)return clasificar(v0,E,F);
 if(E==='divergente'&&TM.m!=='m')return clasificar(v0,E,F);
 const G=[];for(const x of v){const k=F(x),u=G[G.length-1];if(u&&u.k===k)u.n++;else G.push({k,x,n:1})}
 if(TM.m==='m'){const B=hacer(v,'manual',TM.c,F);if(E!=='divergente')return B;
  // divergente manual: ocre por debajo de 0 y azul desde 0, más intenso cuanto más lejos del 0
  const K=B.clases.length,z=TM.c.indexOf(0)+1,neg=z,pos=K-z;B.tono=i=>i<z?(neg===1?{ranura:-2}:{ranura:-1,mezcla:(z-1-i)/(neg-1)}):(pos===1?{ranura:2}:{ranura:1,mezcla:(i-z)/(pos-1)});B.modo='manual';return B}
 if(G.length<2)return hacer(v,'constante',[],F);
 const K=Math.min(TM.k,G.length),rep=x=>{const k=F(x);return G.find(g=>g.k===k).x};
 if(TM.m==='c'){if(G.length<=K)return hacer(v,'valores',G.slice(1).map(g=>g.x),F);const b=[...Array(K-1)].map((_,q)=>rep(v[Math.floor((q+1)*n/K)]));
  return F(b[0])!==F(v[0])&&b.every((x,i)=>!i||F(x)!==F(b[i-1]))?hacer(v,'cuantiles',b,F):hacer(v,'cuantiles-empates',empates(G,n,K),F)}
 if(TM.m==='n')return hacer(v,'naturales',jenks(G,K),F);
 if(TM.m==='i'){const lo=v[0],hi=v[n-1];return hacer(v,'iguales',[...Array(TM.k-1)].map((_,i)=>lo+(i+1)*(hi-lo)/TM.k),F)}
 const m=v.reduce((a,b)=>a+b,0)/n,sd=Math.sqrt(v.reduce((a,b)=>a+(b-m)**2,0)/n);
 return hacer(v,'dt',[m-sd,m,m+sd].filter(c=>c>v[0]&&c<=v[n-1]),F)}
// M15: cortes naturales de Fisher-Jenks: K clases que minimizan la suma de cuadrados dentro de cada clase. Se calcula sobre los
// grupos de valores iguales a la vista (G), con su peso, para que dos unidades con el mismo valor mostrado no caigan en clases distintas.
// Devuelve los K-1 cortes: el primer valor de cada clase a partir de la segunda.
function jenks(G,K){const m=G.length,N=[0],S1=[0],S2=[0];for(const g of G){N.push(N[N.length-1]+g.n);S1.push(S1[S1.length-1]+g.n*g.x);S2.push(S2[S2.length-1]+g.n*g.x*g.x)}
 const ssd=(a,b)=>{const n=N[b]-N[a],s=S1[b]-S1[a];return S2[b]-S2[a]-s*s/n};// grupos a..b-1
 const D=[...Array(K+1)].map(()=>new Float64Array(m+1).fill(Infinity)),P=[...Array(K+1)].map(()=>new Int32Array(m+1));D[0][0]=0;
 for(let k=1;k<=K;k++)for(let b=k;b<=m;b++)for(let a=k-1;a<b;a++){const t=D[k-1][a]+ssd(a,b);if(t<D[k][b]){D[k][b]=t;P[k][b]=a}}
 const cut=[];let b=m;for(let k=K;k>1;k--){const a=P[k][b];cut.unshift(G[a].x);b=a}return cut}
function tmPanel(k,E,v,F){const el=$('tramos');if(!el)return;if(E==='categorica'){el.innerHTML='';return}
 const dv=E==='divergente',ops=(dv?['q','m']:['q','c','n','i','d','m']).map(m=>`<option value="${m}"${TM.m===m?' selected':''}>${esc(TMN[m])}</option>`).join('');
 const kk=TM.m==='c'||TM.m==='i'||TM.m==='n';
 el.innerHTML=`<details class="tramos"${TMOPEN?' open':''}><summary>Tramos: ${esc(TM.m==='q'?'quintiles':min(TMN[TM.m])+(kk?`, ${TM.k} clases`:''))}</summary><div class="trf"><label class="lbl" for="trm">Método</label><select id="trm">${ops}</select>`+
 (kk?`<label class="lbl" for="trk">Clases</label><select id="trk">${[3,4,5].map(x=>`<option${x===TM.k?' selected':''}>${x}</option>`).join('')}</select>`:'')+
 (TM.m==='m'?`<label class="lbl" for="trc">Cortes, de 2 a 4, separados por «;»${dv?', con el 0':''}</label><input id="trc" type="text" inputmode="decimal" autocomplete="off" value="${esc(TM.c.map(x=>String(x).replace('.',',')).join('; '))}" aria-describedby="trh trerr"><button type="button" id="tra">Aplicar</button><small id="trh" class="meta">Entre ${esc(F(Math.min(...v)))} (excluido) y ${esc(F(Math.max(...v)))}, los valores publicados que se pintan. Las cotas no cuentan.</small>`:'')+
 `<p id="trerr" class="err" role="alert">${esc(TMERR)}</p>${TM.m!=='q'?'<button type="button" id="trq">Volver a quintiles</button>':''}</div>`+
 `${dv?'<p class="meta">Escala divergente: solo los quintiles simétricos o cortes manuales con el 0.</p>':''}</details>`;
 const re=()=>{TMERR='';const f=foco();TM.i=S.i;try{history.replaceState(null,'','#'+H())}catch(e){}thematic(k).then(()=>reFoco(f))};
 el.querySelector('details').ontoggle=e=>{TMOPEN=e.target.open};
 $('trm').onchange=e=>{const m=e.target.value;if(m==='m'){TM={m:'m',k:TM.k,c:TM.c.length?TM.c:[],i:S.i};TMERR='';const f=foco();tmPanel(k,E,v,F);reFoco(f);$('trc')?.focus();return}
  TM={m,k:m==='q'?5:m==='d'?4:Math.min(TM.k,5)||5,c:[],i:S.i};if(m==='c'&&TM.k===5)TM.k=4;re()};
 if($('trk'))$('trk').onchange=e=>{TM.k=+e.target.value;if(TM.m==='c'&&TM.k===5){TM={m:'q',k:5,c:[],i:S.i}}re()};
 if($('tra')){const ap=()=>{const c=$('trc').value.split(';').map(tmNum).filter((x,i,a)=>!(Number.isNaN(x)&&a.length>1&&$('trc').value.split(';')[i].trim()===''));const m=tmValida(c,v,E,F);
  if(m){TMERR='No se aplican los cortes: '+m+'. Se mantiene el método anterior.';$('trerr').textContent=TMERR;return}TM={m:'m',k:c.length+1,c,i:S.i};re()};
  $('tra').onclick=ap;$('trc').onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();ap()}}}
 if($('trq'))$('trq').onclick=()=>{TM={m:'q',k:5,c:[],i:S.i};re();setTimeout(()=>$('trm')?.focus(),300)}}
// P04-clasificacion-fin
// P04: valores publicados que clasifica el mapa (los mismos que tomaba breaks(): estado «dato» y valor no nulo), de uno o varios periodos
function valoresMapa(f,lv,ys){const D=cache['d:'+f],v=[];for(const y of ys){const i=D.ids.indexOf(String(y));for(const a of Object.values(D.valores[lv]||{}))if(a[i]&&a[
 i][1]==='dato'&&a[i][0]!=null)v.push(a[i][0])}return v}
async function thematic(k){
 const g=GEN,I=IND[k],lv=effLv();await loadInd(k);await LEAF;if(g!==GEN)return;const s=srcFor(I,lv,S.y);
 const E=escala(s),sy=srcYears(s,lv),fixed=E!=='categorica'&&CL==='fija'&&sy.length>1,bys=fixed?sy:[S.y];
 $('mapt').innerHTML=esc(`${I.t} por ${min(LVN[lv])}${S.fb?` de ${nm(S.c)}`:''}, ${perC(S.y)}`)+AY('i:'+k,I.t);
 const gjA=await getG(geoFile(I,lv,S.y));if(g!==GEN)return;
 // P07: un polígono con sin:true no es una unidad (secciones que la fuente deja fuera del nivel): se dibuja aparte y no cuenta en la leyenda
 const sinF=gjA.features.filter(f=>f.properties.sin),gj0=sinF.length?{...gjA,features:gjA.features.filter(f=>!f.properties.sin)}:gjA;
 const keep=S.fb?new Set(S.fb.codes):null,gj=keep?{type:'FeatureCollection',features:gj0.features.filter(f=>keep.has(f.properties.c))}:gj0;
 // P04: clases con cortes únicos (o categorías), color de cada clase y tramas con los colores de las clases extremas
 const VM=E==='categorica'?[]:valoresMapa(s.f,lv,bys);
 if(TM.m!=='q'&&(TM.i&&TM.i!==S.i||(TM.m==='m'&&tmValida(TM.c,VM,E,I.f))||(E==='divergente'&&TM.m!=='m'))){if(TM.m==='m'||TM.i!==S.i)TMERR=TM.i&&TM.i!==S.i?'':`Los cortes manuales (${TM.c.map(I.f).join('; ')}) no valen para ${perC(S.y)}: ${tmValida(TM.c,VM,E,I.f)}. Se vuelve a los quintiles.`;TM={m:'q',k:5,c:[],i:S.i};try{history.replaceState(null,'','#'+H())}catch(e){}}
 brk=E==='categorica'?null:clasificarTM(VM,E,I.f);mkMap(true);const TON=brk?colores(brk,E):[],K=TON.length,U1=K-1;patrones(TON[0],TON[U1]);SELC=css('--acc');
 const R=c=>recF(s.f,lv,c,S.y),agg=!LOW.includes(lv),cls=x=>brk.clase(x);
 const codes=gj.features.map(f=>f.properties.c),n={ok:Array(K).fill(0),t:Array(K).fill(0),ci:0,cs:0,oc:0,nd:0,nb:0,np:0,nc:{},sd:{},cat:{}};
 const CAT=E==='categorica'?MF(s.f).categorias||[]:[],POS=Object.fromEntries(CAT.map((c,i)=>[c.id,i])),ran=v=>v==='empate'?'em':POS[v]<8?POS[v]+1:'ot';
 let fill,X={ok:false},xc=()=>null,lab=null;
 if(E==='categorica'){
  for(const c of codes){const r=R(c),x=st(r);if(x==='ok'){const q=ran(r[0]);n.cat[q]=(n.cat[q]||0)+1}else if(x==='nc'){const m=r[2]||'';n.nc[m]=(n.nc[m]||0)+1}else if(x==='nd'&&bajaCob(s.f,lv,c,S.y))n.nb++;else if(x==='nd'&&r?.[2])n.sd[r[2]]=(n.sd[r[2]]||0)+1;else n[x]++}
  fill=r=>{const x=st(r);return x==='ok'?`url(#pk${ran(r[0])})`:x==='np'?'url(#pnp)':'url(#pnd)'};
 }else{
  X=extremos(s.f,lv,S.y);
  xc=r=>{const x=st(r);return K>1&&X.ok&&x==='ci'&&cls(r[0])===0?0:K>1&&X.ok&&x==='cs'&&cls(r[0])===U1?U1:null};
  for(const c of codes){const r=R(c),x=st(r),e=xc(r);if(x==='ok')n.ok[cls(r[0])]++;else if(e!=null){n.ok[e]++;n.t[e]++}else if(x==='nc'){const m=r[2]||'';n.nc[m]=(n.nc[m]||0)+1}else if(x==='nd'&&bajaCob(s.f,lv,c,S.y))n.nb++;else if(x==='nd'&&r?.[2])n.sd[r[2]]=(n.sd[r[2]]||0)+1;else n[x]++}
  fill=r=>{const e=xc(r);if(e!=null)return `url(#tr${e?4:0})`;const x=st(r);return x==='ok'?TON[cls(r[0])]:x==='ci'?'url(#pci)':x==='cs'?'url(#pcs)':x==='np'?'url(#pnp)':'url(#pnd)'};
 }
 lay=L.geoJSON(gj,{style:f=>({color:edge(),weight:bw(lv),fillColor:fill(R(f.properties.c)),fillOpacity:opTem()}),
  onEachFeature:(f,l)=>{l.bindTooltip(()=>{const p=pobR(s,lv,f.properties.c,S.y);return esc(nm(f.properties.c))+' · '+esc(fmt(I,R(f.properties.c)))+' · '+esc(pobTxt(p,true))+(peq(p)?`, base pequeña`:'')},{sticky:true});l.on(`click`,()=>{if(U[f.properties.c]){S.c=f.properties.c;S.l=lv;go()}})}}).addTo(map);
 const sinL=sinF.length&&!keep?L.geoJSON({type:'FeatureCollection',features:sinF},{style:{color:css('--ink'),weight:1.6,dashArray:'5 4',fillColor:css('--ink'),fillOpacity:.22},onEachFeature:(f,l)=>l.bindTooltip(esc(may(LV[lv].sin_unidad||f.properties.n))+' · '+esc(pal(f.properties.ns||0,true))+' secciones',{sticky:true})}).addTo(map):null;
 await context();if(g!==GEN)return;
 if(S.fb&&S.l!==RAIZ){const gu=await getG(geoFile(I,S.l,S.y));if(g!==GEN)return;L.geoJSON(gu,{filter:f=>f.properties.c===S.c,interactive:false,style:{color:SELC,weight:3,
 opacity:1,fill:false}}).addTo(map)}
 map.fitBounds(sinL?lay.getBounds().extend(sinL.getBounds()):lay.getBounds(),{padding:[8,8]});let found=!!S.fb;
 // el acento queda para la unidad elegida
 lay.eachLayer(l=>{if(l.feature.properties.c===S.c){found=true;l.setStyle({color:SELC,weight:3,opacity:1});l.bringToFront();if(LV[lv].acercar)setTimeout(()=>
 (QUIETO()?map.fitBounds(l.getBounds(),{maxZoom:13,padding:[60,60],animate:false}):map.flyToBounds(l.getBounds(),{maxZoom:13,padding:[60,60],duration:.6})),150)}});
 const pan=css('--pan'),ink=css('--ink'),na=css('--na');let h,ok;
 if(E==='categorica'){
  // P04: leyenda de categorías en el orden del fichero, solo las que aparecen, con su recuento; el resto, en «otras»; los empates, aparte
  ok=Object.values(n.cat).reduce((a,b)=>a+b,0);
  const otras=CAT.slice(8).filter(c=>codes.some(u=>{const r=R(u);return st(r)==='ok'&&r[0]===c.id})).map(c=>c.nombre);
  h=[...CAT.slice(0,8).map((c,i)=>[i+1,c.nombre]),['ot',`Otras: ${lista(otras)}`],['em','Empate']].filter(([q])=>n.cat[q]).map(([q,t])=>`<li>${swP('pk'+q)}<span>${esc(t)}</span><small>${n.cat[q]}</small></li>`).join('');
 }else{
  // P04: solo las clases con unidades dibujadas; sus rótulos, de clasificar(); con cota comprobada en una clase extrema, «Menos de» y «o más»
  ok=n.ok.reduce((a,b)=>a+b,0);
  lab=i=>i===0&&n.t[0]?`Menos de ${I.f(brk.cortes[0])}`:i===U1&&n.t[U1]?`${I.f(brk.cortes[U1-1])} o más`:brk.etiqueta(i);
  h=(TM.m!=='q'?`<li class="sub"><span></span><span>Método: ${esc(min(TMN[TM.m]))}${brk.cortes.length?`; cortes: ${esc(brk.cortes.map(I.f).join('; '))}`:''}</span><small></small></li>`:'')+TON.map((c,i)=>n.ok[i]||TM.m!=='q'?`<li><span class="sw" style="background:${c}"></span><span>${esc(lab(i))}${n.ok[i]?'':' (clase vacía)'}</span><small>${n.ok[i]}</small></li>`+(n.t[i]?`<li class="sub"><span class="sw" style="background:${trama(c,contra(c))}"></span><span>Con trama: ${n.t[i]===1?`1 de ellas tiene`:n.t[i]+` de ellas tienen`} cota ${cotDe(s,lv)} (${i?'≥':'≤'}) y está${n.t[i]===1?'':'n'} con certeza en esta clase${AYC()}</span><small></small></li>`:''):'').join('');
  if(n.ci)h+=`<li><span class="sw" style="background:${trama(na,ink)}"></span><span>Cota inferior ${cotDe(s,lv)} (≤), fuera de tramos${AYC()}</span><small>${n.ci}</small></li>`;
  if(n.cs)h+=`<li><span class="sw" style="background:repeating-linear-gradient(-45deg,${na} 0 3px,${ink} 3px 5px)"></span><span>Cota superior ${cotDe(s,lv)} (≥), fuera de tramos${AYC()}</span><small>${n.cs}</small></li>`;
 }
 if(n.oc)h+=`<li>${swP('pnd')}<span>Oculto por secreto estadístico${AY('g:oculto','Oculto')}</span><small>${n.oc}</small></li>`;
 for(const[m,v]of Object.entries(n.nc))h+=`<li>${swP('pnd')}<span>No calculable${m?': '+esc(m):''}${AY('g:no_calculable','No calculable')}</span><small>${v}</small></li>`;
 if(n.nd)h+=`<li>${swP('pnd')}<span>Sin dato en el fichero${AY('g:sin_dato','Sin dato')}</span><small>${n.nd}</small></li>`;
 for(const[m,v]of Object.entries(n.sd))h+=`<li>${swP('pnd')}<span>Agregado sin valor: ${esc(m)}${AY('g:sin_dato','Sin dato')}</span><small>${v}</small></li>`;
 if(n.nb)h+=`<li>${swP('pnd')}<span>Agregado sin valor: cubriría menos del 95 % de la población${AY('g:cobertura_95','Agregado sin valor por cobertura')}</span><small>${n.nb}</small></li>`;
 if(n.np)h+=`<li>${swP('pnp')}<span>No procede${AY('g:no_procede','No procede')}</span><small>${n.np}</small></li>`;
 if(sinF.length&&!keep)h+=`<li><span class="sw" style="background:${ink};opacity:.35;outline:1px dashed ${ink}"></span><span>${esc(may(LV[lv].sin_unidad||'fuera de las unidades'))}: ${esc(pal(sinF.reduce((t,f)=>t+(f.properties.ns||0),0),true))} secciones, que no son ${esc(PL[lv])} (no es «sin dato»)</span><small></small></li>`;
 h+=`<li><span></span><b>Unidades dibujadas</b><small>${codes.length}</small></li>`;
 $('leg').innerHTML=h;
 if($('legav')){const av=E!=='categorica'?avisoD2(X.hay!=null?X:extremos(s.f,lv,S.y),I,cotDe(s,lv)):'';$('legav').textContent=av;$('legav').hidden=!av}
 // cobertura: lo que no procede no cuenta como falta de dato
 const gy=geoYear(s,lv,S.y),den=codes.length-n.np,cob=den?`${ok} de ${den} (${nf(100*ok/den,1)} %)`:'0',npT=n.np?`; no procede en ${n.np}`:'';
 $('legm').innerHTML=`${esc(s.fu+tabT(s)+orT(s,lv))}${gy?`, seccionado de ${gy}`:''}. Con valor: ${cob}${npT}.${found||S.c===RC?'':` ${esc(nm(S.c))} no figura en el seccionado de este año.`}${E!==`categorica`&&sy.length>1?`<label class="lbl" for="cl" style="margin-top:6px">Tramos</label><select id="cl"><option value="anio"${CL===`anio`?` selected`:''}>Quintiles del ${esAnio(S.y)?'año':`periodo`} elegido</option><option value="fija"${CL===`fija`?` selected`:''}>Tramos fijos ${perC(sy[0])}-${perC(sy[sy.length-1])}, para comparar ${todosAnios(sy)?`años`:`periodos`}</option></select>`:''}`;
 if($('cl'))$('cl').onchange=e=>{const f=foco();CL=e.target.value;thematic(k).then(()=>reFoco(f))};
 tmPanel(k,E,VM,I.f);
 const perT=bys.length>1?`de ${esc(perC(bys[0]))} a ${esc(perC(bys[bys.length-1]))}`:`en ${esc(perC(bys[0]))}`,fijT=bys.length>1?`; tramos fijos, iguales para todos los años de esta fuente`:'',nv=brk?(brk.n===1?`el único valor publicado ${perT} en este ámbito${fijT}`:`los ${nf(brk.n)} valores publicados ${perT} en este ámbito${fijT}`):'';
 const clasT=E==='categorica'?`categorías del fichero: las ocho primeras, en el orden del fichero, llevan cada una su color y su trama; el resto se junta en «otras» y los empates van aparte, con su propia trama`
  :brk.modo==='manual'?`cortes manuales elegidos por quien consulta (${esc(brk.cortes.map(I.f).join('; '))}) sobre ${nv}; las clases pueden quedar vacías o desequilibradas`
  :brk.modo==='cuantiles'?`cuantiles de ${brk.clases.length} clases de ${nv}`
  :brk.modo==='cuantiles-empates'?`cuantiles de ${brk.clases.length} clases ajustados a los empates de ${nv}`
  :brk.modo==='naturales'?`${brk.clases.length} clases de cortes naturales (Jenks) de ${nv}`
  :brk.modo==='iguales'?`${brk.clases.length} intervalos iguales entre el mínimo y el máximo de ${nv}`
  :brk.modo==='dt'?`media ± 1 desviación típica de ${nv} (cortes en ${esc(brk.cortes.map(I.f).join('; '))})`
  :brk.modo==='quintiles'?`quintiles de ${nv}`
  :brk.modo==='empates'?`quintiles ajustados a los empates de ${nv}: los cortes de los quintiles se repetían o dejaban vacía la clase más baja, así que cada corte va entre dos valores distintos y las clases quedan lo más parejas posible`
  :brk.modo==='valores'?`una clase por valor: ${nv} solo toman ${brk.clases.length} valores distintos`
  :brk.modo==='constante'?brk.n===1?`una sola clase, con ${nv}: ${esc(I.f(brk.min))}`:`una sola clase: ${nv} valen todos ${esc(I.f(brk.min))}`
  :brk.modo==='divergente'?`escala divergente simétrica sobre ${nv}: neutro ${brk.t1>0?`por debajo de ${esc(I.f(brk.t1))} en valor absoluto`:'en 0'}, tono débil ${brk.t1>0?`desde ${esc(I.f(brk.t1))}`:`por encima de 0`} y tono fuerte desde ${esc(I.f(brk.t2))} en valor absoluto, umbrales que son los valores de las posiciones n/5 y 3n/5 de las magnitudes ordenadas`
  :'sin valores publicados';
 const escT=E==='divergente'?`Escala divergente: ocre para los valores negativos y azul para los positivos, con un gris neutro en 0; cuanto mayor la diferencia, más contraste con el fondo, en tema claro y oscuro.`
  :E==='categorica'?'Cada categoría lleva color y trama propios, así que se distinguen también en gris; todas contrastan al menos 3:1 con el fondo, en tema claro y oscuro.'
  :'Escala de un solo tono: cuanto más alto el valor, más contraste con el fondo, en tema claro y oscuro.';
 if($('calc-m'))$('calc-m').innerHTML=`<p><b>Mapa.</b> ${esc(I.t)} (${esc(I.u)}), ${esc(min(LVN[lv]))}, ${esc(perC(S.y))}. Fuente: ${esc(s.fu+tabT(s)+orT(s,lv))}${gy?`, seccionado de ${gy}${s.g===`censo`&&String(gy)!==S.y&&M.fuentes.censo.casado[lv]?.[S.y]?.codigos_identicos?` (códigos idénticos a los de ${esc(perC(S.y))})`:''}`:''}. Cobertura: ${den?`${ok} de ${den} con valor (${nf(100*ok/den,1)} %)`:`ninguna unidad con valor`}${npT}${S.fb?`, ${esc(PL[lv])} de ${esc(nm(S.c))}`:''}. Clasificación: ${clasT}. ${may([n.t[0]||n.t[U1]?`las cotas ${cotDe(s,lv)} que superan la comprobación de extremos van en su clase extrema, con trama; `:'',n.ci||n.cs?`las cotas ${cotDe(s,lv)} que no superan esa comprobación, `:'',`los ocultos, los no calculables y los que no tienen dato van aparte, en gris con trama de guiones`].join(''))}${n.np?`; lo que no procede, aparte y con aspas, porque no es un valor ni un 0`:''}. ${escT} <span id="fnota">${fNota()}</span></p>`;
 // P16: filas de «Ver como tabla» (verTabla, js/tabla.js), las mismas unidades, estados y tramos que el mapa y la leyenda
 const QN={ot:'Otras categorías',em:'Empate'},QO=q=>q==='ot'?9:q==='em'?10:q;
 MTAB={t:`${I.t} por ${min(LVN[lv])}${S.fb?` de ${nm(S.c)}`:''}, ${perC(S.y)}`,u:I.u,fu:s.fu+tabT(s)+orT(s,lv)+(gy?`, seccionado de ${gy}`:''),clas:clasT,cat:E==='categorica',lv,
  sel:S.c,filas:codes.map(c=>{const r=R(c),x=st(r),e=xc(r),b=x==='nd'&&!!bajaCob(s.f,lv,c,S.y);let t,o,sw,v=null;
  if(E==='categorica'){if(x==='ok'){const q=ran(r[0]);t=q==='ot'||q==='em'?QN[q]:CAT[q-1].nombre;o=QO(q);sw=swP('pk'+q);v=POS[r[0]]??99}}
  else if(x==='ok'){const i=cls(r[0]);t=lab(i);o=i;sw=`<span class="sw" style="background:${TON[i]}"></span>`;v=r[0]}
  else if(e!=null){t=`${lab(e)}, con trama (cota en el extremo)`;o=e;sw=`<span class="sw" style="background:${trama(TON[e],contra(TON[e]))}"></span>`;v=e?Infinity:-Infinity}
  const es=x==='ok'?'Dato publicado':x==='ci'||x==='cs'?`Cota ${x==='ci'?'inferior':'superior'} ${cotDe(s,lv)} (${x==='ci'?'≤':'≥'})${e!=null?', en la clase extrema':', fuera de tramos'}`
   :x==='oc'?'Oculto por secreto estadístico':x==='nc'?'No calculable'+(r[2]?': '+r[2]:''):x==='np'?'No procede'+(r[2]?': '+motNP(r):''):b?'Agregado sin valor: cubriría menos del 95 % de la población':x==='nd'&&r?.[2]?'Agregado sin valor: '+r[2]:'Sin dato en el fichero';
  if(t==null){t='Fuera de tramos';o=100+['ci','cs','oc','nc','nd','np'].indexOf(x);sw=x==='ci'?`<span class="sw" style="background:${trama(na,ink)}"></span>`:x==='cs'?`<span class="sw" style="background:repeating-linear-gradient(-45deg,${na} 0 3px,${ink} 3px 5px)"></span>`:swP(x==='np'?'pnp':'pnd')}
  return {c,n:nm(c),val:fmt(I,r),v,x,es,t,o,sw}})};
 if(typeof verTabla==='function')verTabla();
}
