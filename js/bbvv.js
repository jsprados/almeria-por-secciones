// Almería por secciones · js/bbvv.js
// P09: capa histórica del Catálogo de Barrios Vulnerables 2011 del Ministerio de Vivienda y Agenda Urbana (Observatorio de la
// Vulnerabilidad Urbana; Instituto Juan de Herrera, UPM) en el bloque Vulnerabilidad. Lee geo/bbvv_2011.json, que genera
// scripts/atlas-p09-vulnerabilidad/scripts/build_bbvv2011.py: cada área es la unión de sus secciones del seccionado del Censo 2011,
// con los valores tal como los publica el catálogo. No se pasa a las secciones actuales ni se recalcula nada.
// Script clásico: lo carga js/carga.js antes de estado.js. Tiene su propio mapa (bvmap), sin fondo de imagen.
const BVF='geo/bbvv_2011.json';
let BVC='bbvv',bvMap=null;
const BVCAT={
 bbvv:{t:'Barrios vulnerables',area:'áreas vulnerables',niv:[['VC','Crítica'],['VS','Severa'],['V','Media'],['VL','Leve']],
  col:[['c','Código'],['n','Nombre'],['mun','Municipio'],['pob','Población'],['ns','Secciones'],['iest','IEST'],['ipar','IPAR'],['iviv','IVIV'],['tipo','Dimensiones'],['nivel','Nivel']]},
 binm:{t:'Barrios de inmigración',area:'áreas de inmigración',niv:[['D','D'],['C','C'],['B','B']],
  col:[['c','Código'],['n','Nombre'],['mun','Municipio'],['pob','Población'],['ns','Secciones'],['iinm','IINM'],['nivel','Nivel']]}
};
const BVMUN={'04013':'Almería','04079':'Roquetas de Mar','04902':'El Ejido'};
const bvPc=v=>nf(v,2)+' %';
const bvNom=p=>p.n||(p.nueva?'Área estadística nueva de 2011':'');
// tono por nivel: más severo, más contraste (rampa secuencial de la página); orden de BVCAT[].niv, del más alto al más bajo
const bvTono=(cat,n)=>{const R=rampa(),i=BVCAT[cat].niv.findIndex(x=>x[0]===n),k=BVCAT[cat].niv.length;return R[4-Math.round(i*3/(k-1))]};
function bvCelda(p,k){
 if(k==='mun')return BVMUN[p.mun];if(k==='n')return bvNom(p);if(k==='pob')return nf(p.pob);if(k==='ns')return nf(p.secc.length);
 if(k==='tipo')return (p.tipo||[]).join(' ');if(k==='nivel')return BVCAT[p.cat].niv.find(x=>x[0]===p.nivel)?.[1]||p.nivel;
 if(['iest','ipar','iviv','iinm'].includes(k))return bvPc(p[k]);return p[k]}
async function bbvv(){
 const g=GEN,el=$('bvb');if(!el)return;
 let G;try{G=await get(BVF)}catch(e){el.innerHTML=`<h2>Barrios vulnerables del Ministerio, 2011</h2><p class="aviso" role="note">No se pudo cargar la capa (${esc(e.message)}).</p>`;return}
 if(g!==GEN)return;
 const C=BVCAT[BVC],F=G.features.filter(f=>f.properties.cat===BVC),P=F.map(f=>f.properties),
  pob=P.reduce((t,p)=>t+p.pob,0),sec=P.reduce((t,p)=>t+p.secc.length,0),ctl=G.procedencia.controles;
 el.innerHTML=`<h2 id="bvt">Barrios vulnerables del Ministerio, 2011: capa histórica</h2>
 <p class="meta">Catálogo de Barrios Vulnerables de España 2011 del Ministerio de Vivienda y Agenda Urbana (Observatorio de la Vulnerabilidad Urbana; Instituto Juan de Herrera, Universidad Politécnica de Madrid), con datos del Censo de Población y Viviendas 2011. Solo analiza los municipios de más de 50.000 habitantes: en Almería, la capital, Roquetas de Mar y El Ejido. Cada área es un grupo de secciones del seccionado de 2011 y se dibuja con esos contornos, que no son los de hoy. Los valores son los que publica el catálogo; la página no los recalcula ni los pasa a las secciones actuales.</p>
 <div class="fila"><span class="lbl" id="bvl">Catálogo</span><div class="grp" id="bvg" role="group" aria-labelledby="bvl">${Object.entries(BVCAT).map(([k,c])=>`<button class="ch" type="button" data-k="${k}" aria-pressed="${k===BVC}">${esc(c.t)}</button>`).join('')}</div></div>
 <div class="grid"><div><div id="bvmap" role="region" aria-label="Mapa de las ${esc(C.area)} de 2011; la tabla ofrece los mismos datos en texto" style="height:420px"></div>
 <ul class="leg" id="bvleg"></ul><p class="meta" id="bvlm"></p></div>
 <div><div class="scroll" tabindex="0" role="region" aria-label="Tabla de las áreas del catálogo"><table id="bvtab"><caption class="meta" style="text-align:left;padding:0 0 6px">${esc(C.t)} de 2011: ${nf(F.length)} ${esc(C.area)}, ${nf(sec)} secciones de 2011 y ${nf(pob)} habitantes en 2011.</caption>
 <thead><tr>${C.col.map(([k,t])=>`<th scope="col"${['pob','ns','iest','ipar','iviv','iinm'].includes(k)?' class="r"':''}>${esc(t)}</th>`).join('')}</tr></thead>
 <tbody>${P.map(p=>`<tr>${C.col.map(([k])=>`<td${['pob','ns','iest','ipar','iviv','iinm'].includes(k)?' class="r"':''}>${esc(bvCelda(p,k))}</td>`).join('')}</tr>`).join('')}</tbody></table></div>
 <div class="acc"><button class="ch" type="button" id="bvcp">Copiar</button></div><p class="meta" id="bvcpm" aria-live="polite"></p></div></div>
 <p class="meta">${BVC==='bbvv'
  ?`IEST: población de 16 y más años analfabeta o sin estudios, sobre la de 16 y más (valor de referencia 16,38 %). IPAR: parados de 16 y más años sobre la población activa de esa edad (42,33 %). IVIV: viviendas familiares en edificios en estado ruinoso, malo o deficiente, sobre el total de viviendas familiares (17,50 %). Un área entra en el catálogo cuando supera el valor de referencia en al menos uno de los tres; las dimensiones son los indicadores que lo superan. El nivel (crítica, severa, media, leve) es la clasificación del catálogo.`
  :`IINM: población nacida fuera de la Unión Europea de los quince sobre la población total (valor de referencia 20 %; en las fichas el catálogo la define respecto a la UE-14). Nivel del catálogo, con MN la media nacional de 2011 (10,34 % en las ciudades de más de 50.000 habitantes y capitales): B, del 20 % a cuatro veces MN; C, de cuatro a ocho veces MN; D, más de ocho veces MN.`}
 Las áreas sin nombre son áreas estadísticas nuevas de 2011, que el catálogo identifica solo por su código. Fuente: Ministerio de Vivienda y Agenda Urbana, Observatorio de la Vulnerabilidad Urbana, Catálogo de Barrios Vulnerables 2011 (edición 05/2021), consultado el ${esc(G.procedencia.consulta.split('-').reverse().join('-'))}. Contornos: unión de las secciones del Censo 2011; seccionado cedido por el Instituto Nacional de Estadística.</p>`;
 $('bvg').onclick=e=>{const b=e.target.closest('button');if(!b||b.dataset.k===BVC)return;BVC=b.dataset.k;bbvv().then(()=>$('bvg').querySelector(`[data-k="${BVC}"]`)?.focus())};
 $('bvcp').onclick=async()=>{const t=[[...C.col.map(x=>x[1]),'Secciones de 2011'].join('\t'),...P.map(p=>[...C.col.map(([k])=>bvCelda(p,k)),p.secc.join(' ')].join('\t'))].join('\n')
  +`\nFuente: Ministerio de Vivienda y Agenda Urbana, Observatorio de la Vulnerabilidad Urbana, Catálogo de Barrios Vulnerables 2011 (${C.t.toLowerCase()}), edición 05/2021. Censo de Población y Viviendas 2011. Seccionado cedido por el Instituto Nacional de Estadística.`;
  try{await navigator.clipboard.writeText(t);$('bvcpm').textContent='Tabla copiada.'}catch(e){$('bvcpm').textContent='El navegador no deja copiar desde esta página.'}};
 // leyenda: cada nivel con sus áreas y su población; la suma es la de las áreas dibujadas
 const cu=C.niv.map(([k,t])=>[k,t,P.filter(p=>p.nivel===k)]).filter(x=>x[2].length);
 $('bvleg').innerHTML=cu.map(([k,t,ps])=>`<li><span class="sw" style="background:${bvTono(BVC,k)}"></span><span>Nivel ${esc(BVC==='bbvv'?t.toLowerCase():t)}</span><small>${nf(ps.length)} · ${nf(ps.reduce((a,p)=>a+p.pob,0))} hab.</small></li>`).join('');
 const sumN=cu.reduce((a,x)=>a+x[2].length,0);
 $('bvlm').textContent=`Clases del catálogo. Dibujadas ${nf(sumN)} de ${nf(F.length)} ${C.area}, ${nf(pob)} habitantes en 2011. Municipios analizados: 3 de 103; secciones de 2011 en ${C.area}: ${nf(sec)} de las ${nf(ctl.secciones_2011_municipios_analizados)} de esos tres municipios.`;
 await LEAF;if(g!==GEN)return;
 if(bvMap){bvMap.remove();bvMap=null}
 bvMap=L.map('bvmap',{zoomSnap:.25,attributionControl:false,scrollWheelZoom:false});
 const mun=await getG(M.geometria.municipio.fichero);if(g!==GEN||!$('bvmap'))return;
 const ink=css('--ink');
 L.geoJSON(mun,{interactive:false,filter:f=>BVMUN[f.properties.c],style:{color:ink,weight:1.2,opacity:.85,fillColor:css('--na'),fillOpacity:.15}}).addTo(bvMap);
 const lay=L.geoJSON({type:'FeatureCollection',features:F},{style:f=>({color:ink,weight:1,fillColor:bvTono(BVC,f.properties.nivel),fillOpacity:.85}),
  onEachFeature:(f,l)=>{const p=f.properties;l.bindTooltip(esc(`${p.c} ${bvNom(p)} (${BVMUN[p.mun]}) · nivel ${p.cat==='bbvv'?bvCelda(p,'nivel').toLowerCase():bvCelda(p,'nivel')} · ${nf(p.pob)} hab. en 2011`),{sticky:true})}}).addTo(bvMap);
 const foco=BVMUN[S.c]?lay.getLayers().filter(l=>l.feature.properties.mun===S.c):[];
 const b=foco.length?L.featureGroup(foco).getBounds():lay.getBounds();
 bvMap.fitBounds(b,{padding:[12,12],animate:false});
}
