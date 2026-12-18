// Almería por secciones · js/eracis.js
// P10: agrupaciones territoriales desactivadas con su motivo. Lee datos/agrupaciones_desactivadas.json, que genera
// scripts/atlas-p10-eracis/build_eracis.py. Primera entrada: las zonas desfavorecidas de la ERACIS (Junta de Andalucía).
// No dibuja ni agrega nada: la barra las lista sin poder elegirlas y el bloque Vulnerabilidad da la tabla de zonas y planes locales.
// Script clásico: lo carga js/carga.js antes de estado.js.
const ERAF='datos/agrupaciones_desactivadas.json';
let ERA=null;
const ERADL={secciones:'Lista de secciones',texto:'Descripción con texto',mapa:'Mapa',sin_plan:'Sin plan localizado',no_accesible:'Plan no accesible'};
// barra: un grupo por agrupación desactivada, con una opción que no se puede elegir y dice el motivo
const eraOpt=()=>ERA?ERA.agrupaciones.filter(a=>a.estado==='desactivado').map(a=>`<optgroup label="${esc(a.nombre)}"><option value="" disabled title="${esc(a.motivo)}">No disponible: falta la delimitación por secciones</option></optgroup>`).join(''):'';
get(ERAF).then(d=>{ERA=d;if(typeof bar==='function'&&$('lv')&&$('lv').innerHTML)bar()}).catch(()=>{});
const eraFecha=s=>String(s).split('-').reverse().join('-');
async function eracis(){
 const g=GEN,el=$('erb');if(!el)return;
 let D;try{D=await get(ERAF)}catch(e){el.innerHTML=`<h2>Zonas desfavorecidas (ERACIS)</h2><p class="aviso" role="note">No se pudo cargar el registro (${esc(e.message)}).</p>`;return}
 if(g!==GEN)return;
 const A=D.agrupaciones.find(a=>a.id==='eracis');if(!A){el.remove();return}
 const Z=A.zonas,ns=Z.filter(z=>z.delimitacion==='secciones').length;
 el.innerHTML=`<h2 id="ert">Zonas desfavorecidas de la ERACIS: nivel desactivado</h2>
 <p class="aviso" role="note"><b>No disponible como división territorial.</b> ${esc(A.motivo)} ${esc(A.regla)}</p>
 <div class="scroll" tabindex="0" role="region" aria-label="Tabla de las zonas de la ERACIS en Almería"><table id="ertab"><caption class="meta" style="text-align:left;padding:0 0 6px">${nf(Z.length)} zonas en ${nf(new Set(Z.map(z=>z.municipio)).size)} municipios; con lista de secciones en su plan local: ${nf(ns)}.</caption>
 <thead><tr><th scope="col">Código</th><th scope="col">Municipio</th><th scope="col">Zona</th><th scope="col">Entidad local</th><th scope="col" class="r">Población del área, Censo 2011</th><th scope="col">Delimitación en el plan local</th></tr></thead>
 <tbody>${Z.map(z=>`<tr><td>${esc(z.codigo)}</td><td>${esc(z.municipio_nombre)}</td><td>${esc(z.zona)}</td><td>${esc(z.entidad)}</td><td class="r">${nf(z.pob_censo2011)}</td><td>${esc(ERADL[z.delimitacion]||z.delimitacion)}</td></tr>`).join('')}</tbody></table></div>
 <ul class="meta">${A.planes.map(p=>`<li><b>${esc(p.municipio_nombre)}.</b> ${p.plan?(p.url?`<a href="${esc(p.url)}" rel="noopener" target="_blank">${esc(p.plan)}</a>`:esc(p.plan))+'. ':''}${esc(p.nota)}</li>`).join('')}</ul>
 <p class="meta">La población es la del área estadística con la que la Estrategia identificó cada zona: secciones contiguas del Censo 2011 que, según la propia Estrategia, abarcan más que la zona. No se dibuja, no se compara con otras unidades y no se agrega. Fuente: ${esc(D.procedencia.fuentes.join('; '))}. Consultado el ${esc(eraFecha(D.procedencia.consulta))}.</p>`;
}
