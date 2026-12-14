// Almería por secciones · js/fondo.js
// Fondos de imagen bajo el mapa: satélite Sentinel-2 y ortofoto PNOA máxima actualidad, del Instituto Geográfico Nacional.
// La página no puede pedir teselas a otros sitios, así que las imágenes van como ficheros propios: teselas de 256 px en
// proyección web (EPSG:3857), tomadas del WMS del IGN el 14/12/2026 y recortadas a las que tocan la provincia, en láminas
// WebP de hasta 8×8 teselas, 8×16 en el zoom 14 (fondo/{capa}/{z}/{x>>3}_{y>>3}.webp; y>>4 en el 14). fondo/indice.json da, por capa, zoom y lámina, la tesela
// de su esquina [x0, y0] y las presentes como «dx.dy» separadas por comas. Sentinel-2: capa SENTINEL.2026verano_432-1184 del WMS
// de mosaicos de satélite históricos, zooms 7 a 13 (hasta 15 m/px). PNOA: capa OI.OrthoimageCoverage del WMS pnoa-ma,
// zoom 14 (7,6 m/px); por debajo del 14 esa capa del IGN ya sirve Sentinel-2, así que se usan las mismas láminas. Al acercar
// más, la imagen del último zoom guardado se amplía: no hay más detalle que ese.
let FONDO='no',OPAC=.7,FIDX=null,FCAPA=null,FTEM=false;
try{const f=localStorage.getItem('ap-fondo'),o=+localStorage.getItem('ap-opac');if(f==='s2'||f==='pnoa')FONDO=f;if(o>=.2&&o<=1)OPAC=o}catch(e){}
const FN={no:'Sin fondo',s2:'Satélite Sentinel-2',pnoa:'Ortofoto PNOA'};
const FAT={s2:'Fondo: Sentinel-2, verano de 2026, hasta 15 m por píxel. Contiene datos Copernicus Sentinel-2 modificados, © Instituto Geográfico Nacional.',
 pnoa:'Fondo: PNOA máxima actualidad cedido por © Instituto Geográfico Nacional, hasta 7,6 m por píxel; con menos zoom, Sentinel-2 de verano de 2026 (datos Copernicus modificados, © IGN).'};
const FAC={s2:'Sentinel-2 verano 2026, datos Copernicus modificados · © IGN',pnoa:'PNOA máxima actualidad · Sentinel-2 verano 2026, datos Copernicus modificados · © IGN'};
// opacidad del relleno temático: opaco sin fondo, la elegida con fondo
const opTem=()=>FONDO==='no'?.95:OPAC;
const fIdx=()=>FIDX??=fetch('fondo/indice.json').then(r=>{if(!r.ok)throw new Error('fondo/indice.json '+r.status);return r.json()}).catch(e=>{FIDX=null;throw e});
// láminas ya pedidas: como mucho 12 a la vez en memoria (cada una ocupa hasta 32 MB descodificada)
const LAM=new Map();
function lamina(p){if(LAM.has(p)){const v=LAM.get(p);LAM.delete(p);LAM.set(p,v);return v}
 const v=new Promise((ok,ko)=>{const i=new Image();i.decoding='async';i.onload=()=>ok(i);i.onerror=()=>{LAM.delete(p);ko(new Error(p))};i.src=p});
 LAM.set(p,v);while(LAM.size>12)LAM.delete(LAM.keys().next().value);return v}
function capaFondo(cap){
 const G=L.GridLayer.extend({createTile(c,done){const t=document.createElement('canvas');t.width=t.height=256;
  const cp=cap==='pnoa'&&c.z>=14?'pnoa':'s2',k=`${c.x>>3}_${c.y>>(c.z===14?4:3)}`;
  fIdx().then(I=>{const e=I[cp]?.[c.z]?.[k],d=e&&`${c.x-e[0]}.${c.y-e[1]}`;
   if(!e||!e[2].split(',').includes(d))return done(null,t);
   return lamina(`fondo/${cp}/${c.z}/${k}.webp`).then(im=>{t.getContext('2d').drawImage(im,(c.x-e[0])*256,(c.y-e[1])*256,256,256,0,0,256,256);done(null,t)})})
   .catch(()=>done(null,t));return t}});
 return new G({minNativeZoom:7,maxNativeZoom:cap==='pnoa'?14:13,maxZoom:19,keepBuffer:1,bounds:L.latLngBounds([36.55,-3.25],[38.05,-1.5])})}
// nota del método del mapa
function fNota(){return FONDO==='no'?'El mar y el terreno comparten el fondo neutro: la página no tiene el contorno de las provincias vecinas.'
 :esc(FAT[FONDO])+` El relleno del mapa se pinta al ${Math.round(OPAC*100)} % de opacidad para dejar ver la imagen, así que sus colores se mezclan con ella; la leyenda los muestra opacos.`}
function fApl(m){if(FCAPA&&m.hasLayer(FCAPA))m.removeLayer(FCAPA);FCAPA=FONDO==='no'?null:capaFondo(FONDO).addTo(m);
 m.getContainer().classList.toggle('confondo',FONDO!=='no');
 if(FTEM&&lay&&lay.eachLayer)lay.eachLayer(l=>{if(l.feature&&l.setStyle)l.setStyle({fillOpacity:opTem()})});
 const a=$('fat');if(a){a.textContent=FONDO==='no'?'':FAC[FONDO];a.hidden=FONDO==='no'}
 const o=$('fopw');if(o)o.hidden=!(FTEM&&FONDO!=='no');if($('fnota'))$('fnota').innerHTML=fNota()}
function fondoAdd(m,tem){FTEM=tem;FCAPA=null;
 const C=L.control({position:'topright'});C.onAdd=()=>{const d=L.DomUtil.create('div','fondo');L.DomEvent.disableClickPropagation(d);L.DomEvent.disableScrollPropagation(d);
  d.innerHTML=`<label class="lbl" for="fsel">Fondo</label><select id="fsel">${Object.entries(FN).map(([v,t])=>`<option value="${v}"${v===FONDO?' selected':''}>${t}</option>`).join('')}</select>`+
   (tem?`<div id="fopw"><label class="lbl" for="fop">Opacidad del mapa: <span id="fopv">${Math.round(OPAC*100)} %</span></label><input id="fop" type="range" min="20" max="100" step="5" value="${Math.round(OPAC*100)}"></div>`:'');
  return d};C.addTo(m);
 const A=L.control({position:'bottomright'});A.onAdd=()=>{const d=L.DomUtil.create('p','fat');d.id='fat';L.DomEvent.disableClickPropagation(d);return d};A.addTo(m);
 const guarda=()=>{try{localStorage.setItem('ap-fondo',FONDO);localStorage.setItem('ap-opac',String(OPAC))}catch(e){}};
 $('fsel').onchange=e=>{FONDO=e.target.value;guarda();fApl(m)};
 if($('fop'))$('fop').oninput=e=>{OPAC=+e.target.value/100;$('fopv').textContent=e.target.value+' %';guarda();fApl(m)};
 fApl(m)}
